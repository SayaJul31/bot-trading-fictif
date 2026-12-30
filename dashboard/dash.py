#!/usr/bin/env python3
"""Tableau de bord simple et lisible (style des e-mails). Se met a jour tout seul."""
import os, json, csv, html, base64, time, re, imaplib, email, threading, datetime, sys, hmac, hashlib, urllib.parse
from email.header import decode_header, make_header
os.environ["TZ"] = "Europe/Paris"   # l'heure affichee est celle de Paris (le serveur est en heure de Londres)
time.tzset()
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

H = os.path.expanduser("~")
LIVE = os.environ.get("QA_DATA", H + "/live-data")
FAST = H + "/fastbots"
ALOG = H + "/alertes-data/log.jsonl"
PWD = os.environ.get("DASH_PASSWORD", "")
ME = os.path.abspath(__file__)
BORN = os.path.getmtime(ME)
sys.path.insert(0, os.path.dirname(ME))
import nexus
NX = os.path.join(os.path.dirname(ME), "nexus.py")
NX_BORN = os.path.getmtime(NX)
G, R, O, B = "#2ea36b", "#e0574c", "#e0a030", "#4f9bd9"
TASKS = [("Synthèse marchés", "🧭", "Synthèse du soir"), ("Opportunités DCA", "📈", "Opportunités DCA"),
         ("Radar marchés", "📊", "Radar marchés"), ("Vols pas chers", "✈️", "Vols pas chers"),
         ("Bons plans", "🛍️", "Promos et bons plans"), ("Immobilier", "🏠", "Immobilier"),
         ("Point hebdo Salwa", "🕌", "Salwa Paris (hebdo)"), ("Dzair", "🇩🇿", "Dzair Héritage (hebdo)"),
         ("Études santé", "💪", "Santé et muscu (hebdo)"), ("administratif", "📅", "Administratif et fiscal"),
         ("Bilan financier", "💰", "Bilan du mois")]
REG = {"tendance_haussiere": ("📈", "Le marché monte", G), "tendance_baissiere": ("📉", "Le marché baisse", R),
       "consolidation": ("😴", "Marché calme, sans direction", B), "accumulation_potentielle": ("🧲", "Les acheteurs accumulent", G),
       "distribution_potentielle": ("📤", "Les vendeurs se placent", O), "panique": ("🚨", "Panique sur le marché", R),
       "volatilite_extreme": ("⚡", "Marché très agité", O), "indecis": ("🤷", "Pas de direction claire", B),
       "chauffe": ("⏳", "Démarrage en cours", B)}
cache = {"mails": [], "at": 0, "err": ""}


def esc(x):
    return html.escape(str(x))


def jload(p):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return None


def ago(ts):
    s = time.time() - ts
    if s < 90:
        return "à l'instant"
    if s < 3600:
        return f"il y a {int(s // 60)} min"
    if s < 86400:
        return f"il y a {int(s // 3600)} h"
    return f"il y a {int(s // 86400)} j"


def svc(n):
    return os.popen(f"systemctl is-active {n} 2>/dev/null").read().strip()


def pct(eq):
    p = (eq / 1000 - 1) * 100
    return f'<span style="color:{G if p >= 0 else R};font-weight:700">{p:+.1f} %</span>'.replace(".", ",")


# ---------- e-mails des taches (lecture seule, IMAP Gmail) ----------
def creds():
    d = {}
    try:
        for l in open(H + "/.alertes.env"):
            if "=" in l:
                k, v = l.strip().split("=", 1)
                d[k] = v
    except Exception:
        pass
    return d.get("GMAIL_USER"), d.get("GMAIL_APP_PASSWORD")


def dec(s):
    try:
        return str(make_header(decode_header(s or "")))
    except Exception:
        return s or ""


def parts(msg):
    h = t = ""
    for p in (msg.walk() if msg.is_multipart() else [msg]):
        ct = p.get_content_type()
        try:
            payload = p.get_payload(decode=True)
            if payload is None:
                continue
            txt = payload.decode(p.get_content_charset() or "utf-8", "replace")
        except Exception:
            continue
        if ct == "text/html" and not h:
            h = txt
        elif ct == "text/plain" and not t:
            t = txt
    return h, t


def fetch_mails():
    u, p = creds()
    if not (u and p):
        cache["err"] = "e-mail non configuré"
        return
    M = imaplib.IMAP4_SSL("imap.gmail.com", timeout=40)
    try:
        M.login(u, p)
        M.select("INBOX", readonly=True)
        since = (datetime.date.today() - datetime.timedelta(days=9)).strftime("%d-%b-%Y")
        typ, data = M.search(None, "SINCE", since, "FROM", u)
        ids = data[0].split()[-400:]
        latest, found = {}, []
        for i in range(0, len(ids), 100):
            chunk = b",".join(ids[i:i + 100])
            typ, hd = M.fetch(chunk, "(BODY.PEEK[HEADER.FIELDS (SUBJECT DATE)])")
            for item in hd:
                if not isinstance(item, tuple):
                    continue
                mid = item[0].split()[0]
                h = email.message_from_bytes(item[1])
                subj = dec(h.get("Subject"))
                for key, emo, label in TASKS:
                    if key.lower() in subj.lower() and "serveur oracle" not in subj.lower():
                        latest[key] = (mid, subj, h.get("Date"))
                        found.append((mid, key, emo, label, subj, h.get("Date")))
                        break
        bodies = cache.setdefault("bodies", {})

        def body_of(mid, date):
            k = mid.decode()
            if k not in bodies:
                typ, full = M.fetch(mid, "(BODY.PEEK[])")
                msg = email.message_from_bytes(full[0][1])
                h, t = parts(msg)
                h = re.sub(r"(?is)<(script|style|iframe|object|embed)[^>]*>.*?</\1>", "", h)
                h = re.sub(r"(?i)\son\w+\s*=", " data-x=", h)
                lines = [l.strip() for l in t.splitlines() if l.strip() and not l.strip().startswith(("http", "-" * 3))]
                summary = " ".join(lines[1:4])[:220] if len(lines) > 1 else ""
                try:
                    ts = email.utils.parsedate_to_datetime(date).timestamp()
                except Exception:
                    ts = time.time()
                bodies[k] = (h, summary, ts)
            return bodies[k]

        hist = []
        for mid, key, emo, label, subj, date in found[-120:]:
            h, summary, ts = body_of(mid, date)
            hist.append(dict(key=key, emo=emo, label=label, subj=subj, ts=ts, html=h, summary=summary))
        keep = {m.decode() for m, *_ in found[-120:]}
        for k in list(bodies):
            if k not in keep:
                del bodies[k]
        cache["hist"] = hist
        out = []
        for key, emo, label in TASKS:
            if key not in latest:
                out.append(dict(key=key, emo=emo, label=label, none=True))
                continue
            mid, subj, date = latest[key]
            h, summary, ts = body_of(mid, date)
            out.append(dict(key=key, emo=emo, label=label, subj=subj, ts=ts, html=h, summary=summary))
        cache.update(mails=out, at=time.time(), err="")
    finally:
        try:
            M.logout()
        except Exception:
            pass


def mail_loop():
    while True:
        try:
            fetch_mails()
        except Exception as e:
            cache["err"] = f"lecture Gmail impossible ({type(e).__name__})"
        time.sleep(600)


# ---------- donnees des bots ----------
def bots():
    rows = {}
    try:
        for l in open(FAST + "/README.md", encoding="utf-8"):
            c = [x.strip() for x in l.split("|")]
            if len(c) > 5 and c[1].isdigit():
                m = re.match(r"([\d.]+)", c[3])
                if m:
                    rows[c[2]] = float(m.group(1))
    except Exception:
        pass
    rows = {k: v for k, v in rows.items() if not k.startswith("EQUIPE")}
    for f, name in (("state_memes.json", "Memecoins original"), ("state_memes_v2.json", "Memecoins V2"),
                    ("state_memes_safe.json", "Memecoins sécurisé"), ("state_zl1h.json", "Zero Lag 1h")):
        for k in list(rows):
            if (name.split()[0] in k and ("V2" in name) == ("V2" in k) and ("curis" in name) == ("curis" in k)
                    and ("1h" in name) == ("1h" in k)) or (name == "Memecoins original" and "Pump" in k):
                rows.pop(k, None)
        st = jload(FAST + "/" + f)
        if st and st.get("history"):
            rows[name + " ⚡"] = st["history"][-1]["equity"]
        elif st is not None:
            rows[name + " ⚡"] = 1000.0
    st = jload(LIVE + "/qa_state.json")
    sv = jload(H + "/nexus-data/suiveur.json")
    if sv:
        import suiveur
        rows["Le Suiveur ⚡"] = suiveur.equity(sv)
    qa = None
    if st:
        eq = st.get("cash", 1000) + sum(p.get("notional", 0) for p in st.get("pos", {}).values())
        rows["Quantum Alpha ⚡"] = eq
        qa = (st, eq)
    return sorted(rows.items(), key=lambda kv: -kv[1]), qa


def regime():
    try:
        last = None
        for r in csv.reader(open(LIVE + "/qa_journal.csv", encoding="utf-8")):
            if len(r) > 4 and r[1] == "REGIME":
                last = r
        return last[4] if last else "chauffe"
    except Exception:
        return "chauffe"


def qa_card(qa):
    if not qa:
        return ""
    st, eq = qa
    sys.path.insert(0, H + "/bot-trading-fictif/quantum")
    try:
        from qa.brain import summary, status
        res = st.get("results", {})
        names = ["desequilibre_flux", "retour_moyenne", "momentum_adaptatif", "rebond_liquidations", "funding_carry", "arbitrage_plateformes"]
        stats = [(n, summary(res.get(n, []))) for n in names]
        active = [n for n, s in stats if status(s) == "ACTIVE"]
        seen = sum(s["n"] for _, s in stats)
    except Exception:
        active, seen = [], 0
    money = f"{eq:,.2f}".replace(",", " ").replace(".", ",")
    emo, txt, col = REG.get(regime(), REG["chauffe"])
    npos = len(st.get("pos", {}))
    if active:
        what = f"✅ {len(active)} stratégie(s) ont prouvé un avantage et tradent : {', '.join(a.replace('_', ' ') for a in active)}."
    else:
        what = f"🔍 Il observe encore : {seen} signaux testés en fantôme, aucune stratégie validée pour l'instant (il faut 30 résultats positifs). Il ne risque donc rien."
    return f"""<div class=card style="border-left:5px solid {col}">
<div class=t>🧠 Quantum Alpha <span class=sub>temps réel</span></div>
<div class=big>{money} € {pct(eq)}</div>
<div class=line>{emo} <b style="color:{col}">{txt}</b></div>
<div class=line>{what}</div>
<div class=line>💼 {npos} position(s) ouverte(s)</div></div>"""


def alerts_card():
    items = []
    try:
        lines = open(ALOG, encoding="utf-8").read().splitlines()[-10:][::-1]
        for l in lines:
            a = json.loads(l)
            col = {"hausse": G, "baisse": R, "alerte": O}.get(a.get("kind"), B)
            link = f' <a href="{esc(a["url"])}">voir</a>' if a.get("url") else ""
            items.append(f'<div class=al style="border-left:4px solid {col}"><b>{esc(a.get("emoji", ""))} {esc(a.get("title", ""))}</b>'
                         f'<div class=sub>{esc(a.get("text", ""))}{link} · {ago(a.get("t", time.time()))}</div></div>')
    except Exception:
        pass
    body = "".join(items) or '<div class=line>😌 Aucune alerte pour l\'instant. Elles apparaîtront ici dès qu\'il se passe quelque chose.</div>'
    return f'<div class=card><div class=t>🚨 Dernières alertes</div>{body}</div>'


def page():
    services = [("quantum-alpha", "Quantum Alpha"), ("alertes", "Alertes"), ("fastbots", "Bots rapides"), ("veille", "Veille promos")]
    down = [lbl for s, lbl in services if svc(s) != "active"]
    if down:
        banner = f'<div class=banner style="background:{R}">⚠️ À l\'arrêt : {", ".join(down)}</div>'
    else:
        banner = f'<div class=banner style="background:{G}">✅ Tout tourne · mis à jour {datetime.datetime.now():%H:%M}</div>'
    ranking, qa = bots()
    rows = ""
    for i, (n, eq) in enumerate(ranking):
        medal = ["🥇", "🥈", "🥉"][i] if i < 3 else f"{i + 1}."
        money = f"{eq:,.0f}".replace(",", " ")
        rows += f'<div class=row><span>{medal} {esc(n)}</span><span>{money} € {pct(eq)}</span></div>'
    bots_card = (f'<div class=card><div class=t>🤖 Classement de mes bots <span class=sub>départ 1 000 € chacun</span></div>{rows}'
                 f'<div class=sub style="margin-top:8px">⚡ = tourne en continu sur ton serveur. Les autres tournent sur GitHub toutes les 2-3 h.</div></div>')
    mails = ""
    for m in cache["mails"]:
        if m.get("none"):
            mails += f'<div class=task><div class=tt>{m["emo"]} {esc(m["label"])}</div><div class=sub>😴 Rien de neuf ces derniers jours.</div></div>'
            continue
        mails += (f'<details class=task><summary><div class=tt>{m["emo"]} {esc(m["label"])} <span class=sub>· {ago(m["ts"])}</span></div>'
                  f'<div class=sub>{esc(m["summary"])}</div><div class=more>Lire le rapport ▾</div></summary>'
                  f'<div class=mail>{m["html"]}</div></details>')
    if not mails:
        mails = f'<div class=line>⏳ Chargement des rapports… {esc(cache["err"])}</div>'
    tasks_card = f'<div class=card><div class=t>📬 Mes rapports</div>{mails}</div>'
    import qg
    return shell(f'''<h1>📈 Trading</h1>{qg.tabs("trading")}{banner}{qa_card(qa)}{bots_card}{alerts_card()}{tasks_card}
<a class=histbtn href="/nexus" style="background:#2ea36b">✅ Mes actions à faire et ma liste de suivi</a>
<a class=histbtn href="/nexus" style="background:#4f9bd9">📊 Ouvrir Market Nexus</a>
<a class=histbtn href="/historique">🗂️ Voir l\'historique des 7 derniers jours</a>
<div class=sub style="text-align:center;margin:14px">La page se met à jour toute seule chaque minute.</div>''')



# icônes décoratives devant les titres : retirées partout d'un coup (les ronds de couleur 🟢🟡🔴 restent, ils veulent dire quelque chose)
DECO = re.compile(r"(<h[12][^>]*>|<div class=(?:t|sec|day)\b[^>]*>)\s*(?:(?![\U0001F534-\U0001F535\U0001F7E0-\U0001F7EB])[\u2300-\u27BF\u2B00-\u2BFF\U0001F000-\U0001FAFF][\uFE0F\u200D\U0001F3FB-\U0001F3FF]*)+\s*")


def shell(inner, refresh=60):
    inner = DECO.sub(r"\1", inner)
    return f"""<!doctype html><html lang=fr><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1"><meta http-equiv=refresh content={refresh}>
<meta name=apple-mobile-web-app-capable content=yes><meta name=apple-mobile-web-app-title content="Mon QG">
<title>Mon QG</title><link rel=apple-touch-icon href=/icon.png><link rel=icon href=/icon.png><style>
:root{{--bg:#0a0f16;--card:#141c27;--card2:#1a2433;--line:rgba(255,255,255,.07);--mut:#93a3b5;--acc:#5aa9ff;--acc2:#8b6cff;--up:#2fd08a;--dn:#ff5c6c}}
body{{margin:0;color:#eaf0f6;font:16px/1.45 -apple-system,system-ui,sans-serif;background:var(--bg);
background-image:radial-gradient(900px 500px at 10% -10%,var(--mood1,rgba(90,169,255,.16)),transparent 60%),radial-gradient(700px 500px at 110% 10%,var(--mood2,rgba(139,108,255,.14)),transparent 60%);background-attachment:fixed;min-height:100vh}}
.wrap{{max-width:640px;margin:auto;padding:12px 12px 40px}}
h1{{font-size:26px;margin:8px 4px 8px;font-weight:800;letter-spacing:-.3px;color:#fff}}
.banner{{color:#fff;font-weight:700;padding:12px 14px;border-radius:16px;margin-bottom:12px;box-shadow:0 6px 20px rgba(0,0,0,.25)}}
.card{{background:linear-gradient(160deg,var(--card2),var(--card));border:1px solid var(--line);border-radius:20px;padding:15px 16px;margin-bottom:14px;
box-shadow:0 10px 30px rgba(0,0,0,.28);animation:up .45s ease both;position:relative;overflow:hidden}}
.card:nth-of-type(2){{animation-delay:.04s}}.card:nth-of-type(3){{animation-delay:.08s}}.card:nth-of-type(4){{animation-delay:.12s}}.card:nth-of-type(5){{animation-delay:.16s}}.card:nth-of-type(n+6){{animation-delay:.2s}}
@keyframes up{{from{{opacity:0;transform:translateY(10px)}}to{{opacity:1;transform:none}}}}
.t{{font-size:18px;font-weight:800;margin-bottom:8px;letter-spacing:-.2px}}
.sub{{color:var(--mut);font-size:13px;font-weight:400}}
.big{{font-size:32px;font-weight:800;margin:4px 0 8px;letter-spacing:-.5px}}
.line{{margin:6px 0}}
.row{{display:flex;justify-content:space-between;gap:8px;padding:8px 0;border-bottom:1px solid var(--line);font-size:15px}}
.al{{background:rgba(255,255,255,.04);border-radius:12px;padding:8px 10px;margin:8px 0}}
.task{{background:rgba(255,255,255,.04);border-radius:14px;padding:10px 12px;margin:8px 0}}
.tt{{font-weight:700}} summary{{list-style:none;cursor:pointer}} summary::-webkit-details-marker{{display:none}}
.more{{color:var(--acc);font-size:13px;margin-top:4px}} details[open] .more{{display:none}}
.mail{{background:#fff;color:#222;border-radius:10px;margin-top:10px;overflow-x:auto;padding:4px}}
a{{color:var(--acc)}}
.histbtn{{display:block;text-align:center;background:linear-gradient(135deg,var(--acc),var(--acc2));color:#fff;text-decoration:none;font-weight:800;padding:15px;border-radius:16px;margin:4px 0 12px;box-shadow:0 8px 24px rgba(90,120,255,.35)}}
.day{{font-size:17px;font-weight:800;margin:18px 4px 8px;color:#fff}}
.flash-up{{animation:fu 1.6s ease}}.flash-dn{{animation:fd 1.6s ease}}
@keyframes fu{{0%{{background:rgba(47,208,138,.45)}}100%{{background:transparent}}}}@keyframes fd{{0%{{background:rgba(255,92,108,.45)}}100%{{background:transparent}}}}
</style></head><body><div class=wrap>{inner}</div>
<script>try{{var S=JSON.parse(localStorage.qgv||"{{}}");document.querySelectorAll("[data-k]").forEach(function(e){{var k=e.dataset.k,v=parseFloat(e.dataset.v);if(S[k]!=null&&v!==S[k])e.classList.add(v>S[k]?"flash-up":"flash-dn");S[k]=v}});localStorage.qgv=JSON.stringify(S)}}catch(x){{}}</script></body></html>"""


JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


def day_label(d):
    today = datetime.date.today()
    if d == today:
        return "Aujourd'hui"
    if d == today - datetime.timedelta(days=1):
        return "Hier"
    return f"{JOURS[d.weekday()].capitalize()} {d.day} {MOIS[d.month - 1]}"


def hist_page():
    lim = time.time() - 7 * 86400
    days = {}
    for m in cache.get("hist", []):
        if m["ts"] >= lim:
            days.setdefault(datetime.date.fromtimestamp(m["ts"]), []).append(("r", m["ts"], m))
    try:
        for l in open(ALOG, encoding="utf-8").read().splitlines():
            try:
                al = json.loads(l)
            except Exception:
                continue
            t = al.get("t", 0)
            if t >= lim:
                days.setdefault(datetime.date.fromtimestamp(t), []).append(("a", t, al))
    except Exception:
        pass
    out = ""
    for d in sorted(days, reverse=True):
        items = sorted(days[d], key=lambda x: -x[1])
        reps = [x for x in items if x[0] == "r"]
        als = [x for x in items if x[0] == "a"]
        out += f'<div class=day>📅 {day_label(d)}</div><div class=card>'
        for _, t, m in reps:
            out += (f'<details class=task><summary><div class=tt>{m["emo"]} {esc(m["label"])} <span class=sub>· {datetime.datetime.fromtimestamp(t):%H:%M}</span></div>'
                    f'<div class=sub>{esc(m["summary"])}</div><div class=more>Lire le rapport ▾</div></summary>'
                    f'<div class=mail>{m["html"]}</div></details>')
        if als:
            rows = ""
            for _, t, al in als:
                col = {"hausse": G, "baisse": R, "alerte": O}.get(al.get("kind"), B)
                link = f' <a href="{esc(al["url"])}">voir</a>' if al.get("url") else ""
                rows += (f'<div class=al style="border-left:4px solid {col}"><b>{esc(al.get("emoji", ""))} {esc(al.get("title", ""))}</b>'
                         f'<div class=sub>{esc(al.get("text", ""))}{link} · {datetime.datetime.fromtimestamp(t):%H:%M}</div></div>')
            out += f'<details class=task><summary><div class=tt>🚨 {len(als)} alerte{"s" if len(als) > 1 else ""}</div><div class=more>Voir les alertes ▾</div></summary>{rows}</details>'
        if not reps and not als:
            out += '<div class=sub>Rien ce jour-là.</div>'
        out += "</div>"
    if not out:
        out = f'<div class=card>⏳ Chargement… {esc(cache.get("err", ""))}</div>'
    return shell(f'<h1>🗂️ Historique</h1><a class=histbtn href="/">← Retour à Mon QG</a>'
                 f'<div class=sub style="margin:0 4px 6px">Tous tes rapports et alertes des 7 derniers jours. Tout reste aussi dans ton Gmail.</div>{out}', refresh=300)


LOGIN = """<!doctype html><html lang=fr><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<meta name=apple-mobile-web-app-capable content=yes><meta name=apple-mobile-web-app-title content="Mon QG">
<title>Mon QG</title><link rel=apple-touch-icon href=/icon.png><link rel=icon href=/icon.png><style>
body{margin:0;background:#0f1720;color:#e8edf2;font:17px/1.45 -apple-system,system-ui,sans-serif}
.box{max-width:360px;margin:16vh auto 0;padding:24px;background:#18222d;border-radius:18px}
h1{font-size:24px;margin:0 0 18px;text-align:center}
label{display:block;font-size:14px;color:#9fb0c0;margin:12px 0 6px}
input{width:100%;box-sizing:border-box;font-size:18px;padding:13px;border-radius:12px;border:1px solid #2c3a48;background:#0f1720;color:#fff}
button{width:100%;margin-top:20px;padding:14px;font-size:18px;font-weight:700;border:0;border-radius:12px;background:#2ea36b;color:#fff}
.err{background:#e0574c;color:#fff;padding:10px;border-radius:10px;margin-bottom:8px;text-align:center}
.sub{font-size:13px;color:#9fb0c0;text-align:center;margin-top:14px}
</style></head><body><form class=box method=post action=/login autocomplete=on>
<h1>🏠 Mon QG</h1>%ERR%
<label for=u>Identifiant</label><input id=u name=username autocomplete=username value=julien autocapitalize=none autocorrect=off>
<label for=p>Mot de passe</label><input id=p name=password type=password autocomplete=current-password autofocus>
<button type=submit>Entrer</button>
<div class=sub>Tu restes connecté 1 an sur cet appareil.</div></form></body></html>"""


def token():
    return hmac.new(PWD.encode(), b"mon-qg-v1", hashlib.sha256).hexdigest()


class Hnd(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def logged(self):
        if not PWD:
            return False
        for part in self.headers.get("Cookie", "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == "qg" and hmac.compare_digest(v, token()):
                return True
        return False

    def send(self, code, body, ctype="text/html; charset=utf-8", extra=()):
        self.send_response(code)
        for k, v in extra:
            self.send_header(k, v)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def login_page(self, err=""):
        msg = '<div class=err>Mot de passe incorrect</div>' if err else ""
        self.send(200, LOGIN.replace("%ERR%", msg).encode())

    def do_POST(self):
        if self.path.startswith("/api/calphoto"):
            if not self.logged() or self.headers.get("X-QG") != "1":
                return self.send(401, b'{"ok":false}', "application/json")
            n = min(int(self.headers.get("Content-Length", 0) or 0), 6_000_000)
            try:
                b = json.loads(self.rfile.read(n).decode() or "{}")
                import qg2, fast
                ok, msg = qg2.calphoto(b.get("img", ""), (b.get("c") or "").strip())
                if ok:
                    fast._rebuild("sante")
                return self.send(200, json.dumps({"ok": ok, "msg": msg}, ensure_ascii=False).encode(), "application/json; charset=utf-8")
            except Exception as e:
                return self.send(200, json.dumps({"ok": False, "msg": type(e).__name__}).encode(), "application/json")
        if self.path.startswith("/api/done"):
            if not self.logged() or self.headers.get("X-QG") != "1":
                return self.send(401, b'{"ok":false}', "application/json")
            import actions
            n = min(int(self.headers.get("Content-Length", 0) or 0), 2000)
            try:
                b = json.loads(self.rfile.read(n).decode() or "{}")
                actions.mark_done(b.get("id", ""), undo=bool(b.get("undo")))
                __import__("fast").invalidate()
                return self.send(200, b'{"ok":true}', "application/json")
            except Exception as e:
                return self.send(400, json.dumps({"ok": False, "msg": repr(e)}).encode(), "application/json")
        if self.path.startswith("/qg"):
            if not self.logged():
                return self.send(401, b"")
            import qg2
            n = min(int(self.headers.get("Content-Length", 0) or 0), 4000)
            try:
                out = qg2.post(urllib.parse.parse_qs(self.rfile.read(n).decode(errors="ignore")))
            except Exception as e:
                out = qg2.biz_page("Erreur : vérifie ta saisie (" + type(e).__name__ + ")")
            __import__("fast").invalidate()
            return self.send(200, out.encode())
        if self.path.startswith("/pf"):
            if not self.logged():
                return self.send(401, b"")
            import qg
            n = min(int(self.headers.get("Content-Length", 0) or 0), 4000)
            try:
                msg = qg.pf_post(urllib.parse.parse_qs(self.rfile.read(n).decode(errors="ignore")))
            except Exception as e:
                msg = "Erreur : vérifie les nombres (" + type(e).__name__ + ")"
            __import__("fast").invalidate()
            return self.send(200, qg.pf_page(msg).encode())
        if self.path.startswith("/api/qa/"):
            if not self.logged() or self.headers.get("X-QG") != "1":
                return self.send(401, b'{"ok":false,"msg":"non connecte"}', "application/json")
            ok, msg = nexus.qa_control(self.path.rsplit("/", 1)[1])
            return self.send(200, json.dumps({"ok": ok, "msg": msg}).encode(), "application/json")
        if self.path != "/login":
            return self.send(404, b"")
        n = min(int(self.headers.get("Content-Length", 0) or 0), 4096)
        f = urllib.parse.parse_qs(self.rfile.read(n).decode(errors="ignore"))
        pw = f.get("password", [""])[0]
        if PWD and hmac.compare_digest(pw.encode(), PWD.encode()):
            ck = f"qg={token()}; Max-Age=31536000; Path=/; HttpOnly; SameSite=Lax"
            return self.send(303, b"", extra=[("Set-Cookie", ck), ("Location", "/")])
        time.sleep(2)
        self.login_page(err=True)

    def do_GET(self):
        if self.path.startswith(("/icon.png", "/apple-touch-icon")):
            try:
                return self.send(200, open(os.path.join(os.path.dirname(ME), "icon.png"), "rb").read(), "image/png", extra=[("Cache-Control", "max-age=86400")])
            except Exception:
                return self.send(404, b"")
        if self.path.startswith("/logout"):
            return self.send(303, b"", extra=[("Set-Cookie", "qg=; Max-Age=0; Path=/"), ("Location", "/")])
        if not self.logged():
            if self.path.startswith("/api/"):
                return self.send(401, b'{"err":"login"}', "application/json")
            return self.login_page()
        if self.path.startswith("/api/"):
            try:
                qs = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
                body = json.dumps(nexus.handle(urllib.parse.urlsplit(self.path).path, qs), ensure_ascii=False, default=str).encode()
                return self.send(200, body, "application/json; charset=utf-8")
            except Exception as e:
                return self.send(500, json.dumps({"err": repr(e), "data": None}).encode(), "application/json")
        if self.path.startswith("/photo/"):
            nm = self.path[7:].split("?")[0]
            pth = os.path.join(os.path.expanduser("~/nexus-data/photos"), nm)
            if re.fullmatch(r"[0-9-]+\.jpg", nm) and os.path.exists(pth):
                return self.send(200, open(pth, "rb").read(), "image/jpeg", extra=[("Cache-Control", "max-age=86400")])
            return self.send(404, b"")
        if self.path.startswith("/nexus"):
            return self.send(200, open(os.path.join(os.path.dirname(ME), "nexus.html"), "rb").read())
        try:
            import qg
            if self.path.startswith("/historique"):
                out = hist_page()
            else:
                t = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get("t", ["today"])[0]
                import qg2
                import fast
                out = page() if t == "trading" else fast.get(t)
            self.send(200, out.encode())
        except Exception as e:
            self.send(500, f"Erreur : {esc(repr(e))}".encode())


def watcher(srv):
    while True:
        time.sleep(60)
        if os.path.getmtime(ME) != BORN or os.path.getmtime(NX) != NX_BORN:
            srv.shutdown()
            os._exit(0)


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("0.0.0.0", 8080), Hnd)
    threading.Thread(target=mail_loop, daemon=True).start()
    threading.Thread(target=nexus.radar_loop, daemon=True).start()
    import actions
    threading.Thread(target=actions.notify_loop, daemon=True).start()
    import vie
    threading.Thread(target=vie.tri_loop, daemon=True).start()
    import baleines
    threading.Thread(target=baleines.loop, daemon=True).start()
    import pepites
    threading.Thread(target=pepites.loop, daemon=True).start()
    import plan
    threading.Thread(target=plan.loop, daemon=True).start()
    import sharia
    threading.Thread(target=sharia.loop, daemon=True).start()
    import memes
    threading.Thread(target=memes.loop, daemon=True).start()
    import alertes_prix
    threading.Thread(target=alertes_prix.loop, daemon=True).start()
    import ia
    threading.Thread(target=ia.loop, daemon=True).start()
    import suiveur
    threading.Thread(target=suiveur.loop, daemon=True).start()
    import fast
    threading.Thread(target=fast.loop, daemon=True).start()
    threading.Thread(target=watcher, args=(srv,), daemon=True).start()
    srv.serve_forever()
