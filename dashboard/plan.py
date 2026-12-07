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
    h = by.get("HYPE")
    if h and ((h.get("c7") or 0) <= -15 or (h.get("c24") or 0) <= -8) and lv >= 1:
        opp = ("HYPE", TR, f'HYPE {(h.get("c7") or 0):+.0f} % en 7 j'.replace(".", ","))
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


def card():
    p = plan()
    by = p["by"]
    body = f'<div class=line style="font-size:17px"><b>{p["title"]}</b></div><div class=line>{esc(p["txt"])}</div>'
    if p["why"]:
        body += f'<div class=sub>Pourquoi : {esc(" · ".join(p["why"]))}</div>'
    if p["split"]:
        body += '<div style="margin-top:8px">' + "".join(
            f'<div class=kv><span>🛒 <b>{s}</b> <span class=sub>{movers._px((by.get(s) or {}).get("p"))}</span></span><b>{a} $</b></div>' for s, a in p["split"]) + "</div>"
    if p["opp"]:
        body += f'<div class=kv><span>🎯 <b>Opportunité</b> <span class=sub>{esc(p["opp"][2])}, sur ta poche de {OPP} $</span></span><b>{p["opp"][1]} $</b></div>'
        try:
            import sharia
            if sharia.note(p["opp"][0]):
                body += f'<div class=sub style="color:#ffd78a">{esc(sharia.note(p["opp"][0]))}</div>'
        except Exception:
            pass
    pct = min(100, p["spent"] / MONTH * 100)
    body += (f'<div class=sub style="margin-top:8px">Budget du mois : <b>{p["spent"]:.0f} $</b> dépensés sur {MONTH} $ · reste <b>{p["left"]:.0f} $</b></div>'
             f'<div class=bar style="margin-top:4px"><i style="width:{pct:.0f}%;background:#2fd08a"></i></div>'
             '<div class=sub style="margin-top:6px">Achats en tranches de 50 $ (Bitcoin 50 %, Ethereum 30 %, Solana 20 %). Ajoute tes achats dans Portefeuille pour que le budget se mette à jour. Information, pas un conseil.</div>')
    return body, p["lv"]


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
