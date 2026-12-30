"""🔔 Alertes de prix : posées depuis l'aperçu du tableau (cryptos et actions), vérifiées toutes les 2 minutes,
envoyées sur le téléphone (ntfy) et par e-mail. Garde aussi la photo quotidienne du portefeuille (pour la courbe)."""
import os, json, time, html, datetime, threading
import nexus

esc = lambda s: html.escape(str(s or ""))
DATA = os.path.expanduser("~/nexus-data")
FILE = os.path.join(DATA, "price_alerts.json")
_lock = threading.Lock()
SEEDED = os.path.join(DATA, "price_alerts_demandees.json")
# alertes demandées à Claude dans la conversation : posées une seule fois, supprimables sur le site
DEMANDEES = [{"id": "20261231-btc-haut", "s": "BTC", "k": "c", "px": 51100.0, "dir": "gt"},
             {"id": "20261231-btc-bas", "s": "BTC", "k": "c", "px": 42500.0, "dir": "lt"}]


def load():
    try:
        return json.load(open(FILE))
    except Exception:
        return []


def save(L):
    os.makedirs(DATA, exist_ok=True)
    json.dump(L, open(FILE, "w"))


def poser_demandees():
    with _lock:
        try:
            deja = json.load(open(SEEDED))
        except Exception:
            deja = []
        new = [a for a in DEMANDEES if a["id"] not in deja]
        if new:
            save(load() + [dict(a, at=time.time(), done=None) for a in new])
            json.dump(deja + [a["id"] for a in new], open(SEEDED, "w"))


def price(sym, kind):
    import movers
    if kind == "a":
        for x in movers.stocks():
            if x["s"] == sym:
                return x["p"]
        return None
    for x in movers.data():
        if x["s"] == sym:
            return x["p"]
    return None


def _num(s):
    try:
        return float(str(s).replace(" ", "").replace(" ", "").replace("$", "").replace(",", "."))
    except Exception:
        return None


def post(form):
    import qg
    g = lambda k: (form.get(k, [""])[0] or "").strip()
    with _lock:
        L = load()
        if g("act") == "pxadd":
            sym, kind, px = g("sym").upper()[:20], ("a" if g("k") == "a" else "c"), _num(g("px"))
            now = price(sym, kind)
            if sym and px and px > 0:
                L.append({"id": str(int(time.time() * 1000)), "s": sym, "k": kind, "px": px,
                          "dir": "lt" if (now is not None and px < now) else "gt", "at": time.time(), "done": None})
                save(L)
        elif g("act") == "pxdel":
            L = [a for a in L if a["id"] != g("id")]
            save(L)
    return qg.marche_page()


def _fmt(p):
    import movers
    return movers._px(p)


def card():
    L = load()
    act = [a for a in L if not a.get("done")]
    hit = sorted([a for a in L if a.get("done")], key=lambda a: -a["done"])[:3]
    if not L:
        return ""
    rows = ""
    for a in act:
        now = price(a["s"], a["k"])
        dist = f' · encore {abs(a["px"] / now - 1) * 100:.1f} %'.replace(".", ",") if now else ""
        rows += (f'<div class=kv><span><b>{esc(a["s"])}</b> <span class=sub>{"sous" if a["dir"] == "lt" else "au-dessus de"} {_fmt(a["px"])}'
                 f' · maintenant {_fmt(now)}{dist}</span></span>'
                 f'<form method=post action="/qg" style="margin:0"><input type=hidden name=act value=pxdel><input type=hidden name=id value="{esc(a["id"])}">'
                 f'<button style="background:none;border:0;color:#ff7b86;font-size:18px">✕</button></form></div>')
    for a in hit:
        rows += (f'<div class=kv style="opacity:.7"><span>✅ <b>{esc(a["s"])}</b> <span class=sub>a touché {_fmt(a["px"])} le '
                 f'{datetime.datetime.fromtimestamp(a["done"]):%d/%m à %H:%M}</span></span>'
                 f'<form method=post action="/qg" style="margin:0"><input type=hidden name=act value=pxdel><input type=hidden name=id value="{esc(a["id"])}">'
                 f'<button style="background:none;border:0;color:#8a9bb0;font-size:18px">✕</button></form></div>')
    return rows + '<div class=sub style="margin-top:6px">Ajoute une alerte en touchant une ligne du tableau, puis 🔔. Vérifié toutes les 2 min, notification sur ton téléphone et par e-mail.</div>'


def check_once():
    with _lock:
        L = load()
        changed = False
        for a in L:
            if a.get("done"):
                continue
            now = price(a["s"], a["k"])
            if now is None:
                continue
            if (a["dir"] == "lt" and now <= a["px"]) or (a["dir"] == "gt" and now >= a["px"]):
                a["done"], a["hitpx"] = time.time(), now
                changed = True
                t = f'🔔 {a["s"]} {"est passé sous" if a["dir"] == "lt" else "a dépassé"} {_fmt(a["px"])}'
                body = f'Prix actuel : {_fmt(now)}. Alerte posée le {datetime.datetime.fromtimestamp(a["at"]):%d/%m}. Information, pas un conseil.'
                try:
                    import actions
                    actions.push(t, body)
                except Exception:
                    pass
                try:
                    import plan
                    plan._mail(f'{t} – {datetime.date.today():%d/%m/%Y}',
                               f'<div style="font-family:Arial;background:#0f1720;color:#e8eef5;padding:18px;border-radius:12px"><h2 style="margin:0 0 10px;color:#5aa9ff">{esc(t)}</h2>'
                               f'<p style="font-size:15px">{esc(body)}</p><p style="color:#8b9bab;font-size:12px">Mon QG · alerte de prix.</p></div>')
                except Exception:
                    pass
        if changed:
            save(L)
            try:
                __import__("fast").invalidate()
            except Exception:
                pass


def loop():
    try:
        poser_demandees()
    except Exception:
        pass
    time.sleep(90)
    while True:
        try:
            check_once()
        except Exception:
            pass
        try:
            import qg
            qg.pf_snapshot()
        except Exception:
            pass
        time.sleep(120)
