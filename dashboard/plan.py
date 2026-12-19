"""« Que faire aujourd'hui » : ta règle DCA traduite en montants concrets (tranches de 50 $), et alertes push + e-mail
quand une de tes cryptos chute fortement. Information, pas un conseil : c'est toi qui achètes."""
import os, json, time, datetime, html, smtplib
from email.mime.text import MIMEText
import nexus, movers

MONTH = 550          # budget crypto par mois ($, environ 500 €)
OPP = 160            # dont poche d'opportunités (HYPE, autres)
TR = 50              # une tranche = 50 $
CORE = (("BTC", 0.5), ("ETH", 0.3), ("SOL", 0.2))
DATA = os.path.expanduser("~/nexus-data")
SENT = os.path.join(DATA, "plan_alerts.json")
esc = lambda s: html.escape(str(s or ""))


def spent(days=None):
    """Achats crypto saisis dans le Portefeuille : ce mois-ci (days=None) ou sur les N derniers jours."""
    try:
        import qg
        fx = qg.eurusd()
        today = datetime.date.today()
        def keep(d):
            if days is None:
                return d.startswith(today.strftime("%Y-%m"))
            try:
                return (today - datetime.date.fromisoformat(d[:10])).days < days
            except Exception:
                return False
        return sum(qg.to_usd(p["qty"] * p["price"], p.get("cur", "USD"), fx) for p in qg.pf_load().get("pos", [])
                   if p.get("env") == "Crypto" and keep(str(p.get("date", ""))))
    except Exception:
        return 0.0


def level():
    """0 calme, 1 peur, 2 peur extreme, 3 chute rare."""
    by = {x["s"]: x for x in movers.data()}
    f = movers.fng()
    b = by.get("BTC", {})
    c24, c7 = b.get("c24") or 0, b.get("c7") or 0
    why = []
    lv = 0
    if f is not None:
        lv = 1 if f <= 45 else 0
        lv = 2 if f <= 25 else lv
        why.append(f"peur {f}/100")
    if (f is not None and f <= 10) or c7 <= -20 or c24 <= -10:
        lv = 3
        if c7 <= -20:
            why.append(f"Bitcoin {c7:+.0f} % en 7 j".replace(".", ","))
        if c24 <= -10:
            why.append(f"Bitcoin {c24:+.0f} % en 24 h".replace(".", ","))
    return lv, f, by, why


def split(amount):
    out, left = [], amount
    for i, (s, w) in enumerate(CORE):
        a = left if i == len(CORE) - 1 else max(5, round(amount * w / 5) * 5)
        a = min(a, left)
        if a > 0:
            out.append((s, a))
        left -= a
    return out


def opportunities(by=None, n=3):
    """Idées pour la poche d'opportunités : cryptos solides (top 150, grosse capitalisation) de ta liste de suivi,
    des narratifs qui montent, ou du top 100, qui ont nettement baissé. Les cryptos marquées ⛔ sont écartées."""
    by = by or {x["s"]: x for x in movers.data()}
    pool = set(movers.watchlist())
    try:
        import narratifs
        for nr in (narratifs.top() if hasattr(narratifs, "top") else [])[:4]:
            pool.update(nr.get("coins", []))
    except Exception:
        pass
    pool.update(s for s, x in by.items() if (x.get("r") or 999) <= 100)
    core = {s for s, _ in CORE}
    out = []
    for s in pool:
        x = by.get(s)
        if not x or s in core or (x.get("r") or 999) > 150 or (x.get("mc") or 0) < 500e6:
            continue
        c7, c24 = x.get("c7") or 0, x.get("c24") or 0
        if c7 > -15 and c24 > -8:
            continue
        if c24 <= -15 or c24 >= 20:          # chute encore en cours, ou rebond déjà parti : on attend
            continue
        try:
            import sharia
            f = sharia.flag(s)
            if f and f[0] == "x":
                continue
        except Exception:
            pass
        score = -c7 + (10 if s in movers.watchlist() else 0) + (5 if c24 > 0 else 0)
        out.append(dict(x, score=score))
    return sorted(out, key=lambda x: -x["score"])[:n]


def plan():
    lv, f, by, why = level()
    sp, week = spent(), spent(7)
    left = max(0, MONTH - sp)
    n = {0: 0, 1: 1, 2: 2, 3: 5}[lv]
    amount = min(max(0, n * TR - week), left)      # ce que tu as deja achete cette semaine est deduit
    amount = int(amount // 5 * 5)
    title = {0: "⚪ Rien d'urgent", 1: "🟡 Tranche normale", 2: "🟢 Renfort : peur extrême", 3: "🔥 Chute rare : grosse tranche"}[lv]
    txt = {0: "Marché calme : ta tranche de la semaine (50 $) suffit, rien de plus.",
           1: "Le marché a peur : une tranche de 50 $ aujourd'hui.",
           2: "Peur extrême : deux tranches (100 $) aujourd'hui, et tu gardes le reste pour plus bas.",
           3: "Chute comme on en voit peu : jusqu'à 5 tranches (250 $), en une ou deux fois. Le prix peut encore baisser, c'est pour ça qu'on ne met pas tout."}[lv]
    opp = None
    ideas = opportunities(by) if lv >= 1 else []
    if ideas:
        x = ideas[0]
        opp = (x["s"], TR, f'{x["s"]} {(x.get("c7") or 0):+.0f} % en 7 j, rang {x.get("r")}'.replace(".", ","))
    if week >= 5 and n:
        if amount < TR / 2:
            title = "✅ Déjà fait cette semaine"
            txt = (f"Tu as déjà acheté {week:.0f} $ ces 7 derniers jours : c'est ce que demandait ce niveau de marché. Rien de plus pour l'instant. "
                   "Si ça rechute fort, la carte te le dira.")
        else:
            txt += f" Tu as déjà acheté {week:.0f} $ ces 7 derniers jours : c'est déduit."
    if amount < TR / 2:
        amount = 0
    return dict(lv=lv, f=f, why=why, title=title, txt=txt, amount=amount, split=split(amount) if amount else [],
                spent=sp, left=left, opp=opp, by=by)


def buy_button(p, small=False):
    """Bouton « J'ai acheté » : enregistre l'achat proposé dans le Portefeuille (au prix du moment) et met le budget à jour."""
    if not p.get("split"):
        return ""
    items = ",".join(f"{s}:{a}" for s, a in p["split"])
    st = "padding:6px 10px;font-size:13px" if small else "width:100%;margin-top:8px"
    return (f'<form method=post action="/qg" style="margin:0"><input type=hidden name=act value=dcabuy><input type=hidden name=items value="{esc(items)}">'
            f'<button class=btn style="{st};background:linear-gradient(135deg,#2fd08a,#1f9e68)">✅ J' + chr(39) + f'ai acheté ({p["amount"]}\u00a0$)</button></form>')


def buy(form):
    """Ajoute au Portefeuille les achats du DCA du jour, au prix actuel, et retire le montant des liquidités Phantom."""
    import qg
    g = lambda k: (form.get(k, [""])[0] or "").strip()
    by = {x["s"]: x for x in movers.data()}
    pf = qg.pf_load()
    tot, done = 0, []
    for part in g("items").split(","):
        try:
            s, a = part.split(":")
            s, a = s.strip().upper()[:12], float(a)
        except Exception:
            continue
        px = (by.get(s) or {}).get("p")
        if not px or a <= 0:
            continue
        pf["pos"].append({"id": f"{s}-{int(time.time() * 1000)}", "env": "Crypto", "sym": s, "label": s, "qty": round(a / px, 8),
                          "price": px, "cur": "USD", "date": datetime.date.today().isoformat()})
        tot += a
        done.append(f"{s} {a:g} $")
    for c in pf.get("cash", []):
        if "phantom" in c.get("label", "").lower() and c.get("cur", "USD") == "USD":
            c["amount"] = max(0, round(c["amount"] - tot, 2))
            break
    qg.pf_save(pf)
    return ("Achat noté : " + ", ".join(done) + " ✅") if done else "Rien à noter."


def card():
    p = plan()
    by = p["by"]
    try:
        record(p)
    except Exception:
        pass
    body = f'<div class=line style="font-size:17px"><b>{p["title"]}</b></div><div class=line>{esc(p["txt"])}</div>'
    if p["why"]:
        body += f'<div class=sub>Pourquoi : {esc(" · ".join(p["why"]))}</div>'
    if p["split"]:
        body += ('<div class=line style="margin-top:8px;background:rgba(47,208,138,.12);border-radius:10px;padding:8px 10px">👉 <b>À acheter aujourd' + chr(39) + 'hui sur Phantom : '
                 + f'{p["amount"]}\u00a0$</b></div>')
        body += '<div style="margin-top:6px">' + "".join(
            f'<div class=kv><span>🛒 <b>{s}</b> <span class=sub>{movers._px((by.get(s) or {}).get("p"))}</span></span><b>{a} $</b></div>' for s, a in p["split"]) + "</div>"
        body += buy_button(p)
    if p["opp"]:
        body += f'<div class=kv><span>🎯 <b>Opportunité : {esc(p["opp"][0])}</b> <span class=sub>{esc(p["opp"][2])}, sur ta poche de {OPP}\u00a0$</span></span><b>{p["opp"][1]}\u00a0$</b></div>'
        try:
            import sharia
            if sharia.note(p["opp"][0]):
                body += f'<div class=sub style="color:#ffd78a">{esc(sharia.note(p["opp"][0]))}</div>'
        except Exception:
            pass
        more = opportunities(by)[1:]
        if more:
            body += '<div class=sub>Autres idées : ' + ", ".join(f'{esc(x["s"])} {(x.get("c7") or 0):+.0f} %'.replace(".", ",") for x in more) + ' (7 j)</div>'
    pct = min(100, p["spent"] / MONTH * 100)
    body += (f'<div class=sub style="margin-top:8px">Budget du mois : <b>{p["spent"]:.0f} $</b> dépensés sur {MONTH} $ · reste <b>{p["left"]:.0f} $</b></div>'
             f'<div class=bar style="margin-top:4px"><i style="width:{pct:.0f}%;background:#2fd08a"></i></div>'
             '<div class=sub style="margin-top:6px">Achats en tranches de 50 $ (Bitcoin 50 %, Ethereum 30 %, Solana 20 %). Ajoute tes achats dans Portefeuille pour que le budget se mette à jour. Information, pas un conseil.</div>')
    try:
        body += hist_html(by)
    except Exception:
        pass
    return body, p["lv"]


# ---------- historique des propositions ----------
HIST = os.path.join(DATA, "plan_hist.json")
CG = {"BTC": "bitcoin", "ETH": "ethereum", "SOL": "solana"}
# propositions passées retrouvées dans les e-mails d'alerte (prix complétés automatiquement)
SEED = {"2026-12-12": (3, [("BTC", 110), ("ETH", 70), ("SOL", 45)]),
        **{f"2026-12-{d}": (3, [("BTC", 125), ("ETH", 75), ("SOL", 50)]) for d in range(13, 19)},
        "2026-12-19": (3, [("BTC", 125), ("ETH", 75), ("SOL", 50)])}


def hist_load():
    try:
        return json.load(open(HIST))
    except Exception:
        return {}


def hist_save(h):
    try:
        os.makedirs(DATA, exist_ok=True)
        keep = dict(sorted(h.items())[-120:])
        json.dump(keep, open(HIST, "w"))
    except Exception:
        pass


def record(p):
    """Note la proposition du jour (montants et prix du moment) et l'opportunité affichée."""
    h = hist_load()
    for d, (lv, its) in SEED.items():
        h.setdefault(d, {"lv": lv, "items": [[s, a, None] for s, a in its], "opp": []})
    day = datetime.date.today().isoformat()
    by = p["by"]
    px = lambda s: (by.get(s) or {}).get("p")
    e = h.setdefault(day, {"lv": 0, "items": [], "opp": []})
    if p["split"] and (not e.get("items") or p["lv"] > e.get("lv", 0)):
        e["lv"], e["items"] = p["lv"], [[s, a, px(s)] for s, a in p["split"]]
    if p.get("opp"):
        s = p["opp"][0]
        if s not in [o[0] for o in e.get("opp", [])]:
            e.setdefault("opp", []).append([s, p["opp"][1], px(s)])
    if not e.get("items") and not e.get("opp"):
        h.pop(day, None)
    hist_save(h)


def fill_prices(maxn=6):
    """Complète le prix d'époque des propositions retrouvées (cours de clôture CoinGecko du jour)."""
    import urllib.request
    h, n = hist_load(), 0
    for d, e in h.items():
        for it in e.get("items", []) + e.get("opp", []):
            if it[2] is None and it[0] in CG and n < maxn:
                n += 1
                try:
                    dd = datetime.date.fromisoformat(d).strftime("%d-%m-%Y")
                    u = f"https://api.coingecko.com/api/v3/coins/{CG[it[0]]}/history?date={dd}&localization=false"
                    r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=15)
                    it[2] = json.loads(r.read().decode())["market_data"]["current_price"]["usd"]
                    time.sleep(3)
                except Exception:
                    pass
    if n:
        hist_save(h)


def hist_html(by):
    h = hist_load()
    if not h:
        return ""
    def row(s, a, p0):
        now = (by.get(s) or {}).get("p")
        ch = ""
        if p0 and now:
            v = (now / p0 - 1) * 100
            ch = f' <b style="color:{"#2fd08a" if v >= 0 else "#ff6b6b"}">{v:+.1f} %</b>'.replace(".", ",")
        then = movers._px(p0) if p0 else "prix en cours de calcul"
        return (f'<div class=kv><span><b>{esc(s)}</b> {a}\u00a0$ <span class=sub>à {then}'
                + (f' → {movers._px(now)}' if now else "") + f'</span>{ch}</span></div>')
    out = ""
    for d in sorted(h, reverse=True)[:30]:
        e = h[d]
        tot = sum(a for _, a, _ in e.get("items", []))
        lab = {1: "🟡", 2: "🟢", 3: "🔥"}.get(e.get("lv"), "⚪")
        out += f'<div class=sub style="margin-top:8px"><b>{datetime.date.fromisoformat(d).strftime("%d/%m")}</b> {lab} ' + (f"{tot} $ proposés" if tot else "") + "</div>"
        out += "".join(row(*it) for it in e.get("items", []))
        out += "".join(row(o[0], o[1], o[2]).replace("<b>", "<b>🎯 ", 1) for o in e.get("opp", []))
    return ('<details style="margin-top:10px"><summary class=sub style="cursor:pointer">📜 Historique des propositions (prix proposé → prix actuel)</summary>'
            + out + '<div class=sub style="margin-top:6px">Avant le 19/12, les opportunités 🎯 n' + chr(39) + 'étaient pas enregistrées. Information, pas un conseil.</div></details>')


# ---------- alertes ----------
def _mail(subject, html_body):
    try:
        import actions
        u, pw = actions._creds()
        if not (u and pw):
            return
        msg = MIMEText(html_body, "html", "utf-8")
        msg["Subject"], msg["From"], msg["To"] = subject, u, u
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as s:
            s.login(u, pw)
            s.sendmail(u, [u], msg.as_string())
    except Exception:
        pass


def _alert(key, title, lines, sent):
    if key in sent:
        return
    sent.add(key)
    try:
        import actions
        actions.push(title, " · ".join(lines))
    except Exception:
        pass
    day = datetime.date.today().strftime("%d/%m/%Y")
    rows = "".join(f'<p style="margin:6px 0;font-size:15px">{esc(l)}</p>' for l in lines)
    _mail(f"{title} – {day}", f'<div style="font-family:Arial;background:#0f1720;color:#e8eef5;padding:18px;border-radius:12px">'
          f'<h2 style="margin:0 0 10px;color:#2fd08a">{esc(title)}</h2>{rows}'
          f'<p style="color:#8b9bab;font-size:12px;margin-top:14px">Mon QG · alerte automatique · information, pas un conseil.</p></div>')


def check_once():
    os.makedirs(DATA, exist_ok=True)
    try:
        sent = set(json.load(open(SENT)))
    except Exception:
        sent = set()
    day = datetime.date.today().isoformat()
    p = plan()
    by = p["by"]
    try:
        record(p)
        fill_prices()
    except Exception:
        pass
    if p["lv"] >= 2:
        lines = [p["txt"]] + [f"🛒 {s} : {a} $" for s, a in p["split"]] + [f'Budget restant du mois : {p["left"]:.0f} $']
        _alert(f"{day}:lv{p['lv']}", "🟢 DCA : moment de renforcer" if p["lv"] == 2 else "🔥 DCA : chute rare", lines, sent)
    for s in movers.watchlist():
        x = by.get(s)
        if not x:
            continue
        c24, c7 = x.get("c24") or 0, x.get("c7") or 0
        if c24 <= -8 or c7 <= -20:
            _alert(f"{day}:{s}", f"🚨 {s} chute fortement",
                   [f"{s} à {movers._px(x.get('p'))} : {c24:+.1f} % en 24 h, {c7:+.1f} % en 7 jours".replace(".", ",")], sent)
        if movers._recent(x.get("atld"), 24):
            _alert(f"{day}:{s}:atl", f"🕳️ {s} au plus bas historique", [f"{s} vient de faire un nouveau plus bas historique ({movers._px(x.get('atl'))})."], sent)
    json.dump(sorted(sent)[-500:], open(SENT, "w"))


def loop():
    time.sleep(90)
    while True:
        try:
            check_once()
        except Exception:
            pass
        time.sleep(600)
