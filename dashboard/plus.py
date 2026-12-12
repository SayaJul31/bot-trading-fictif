"""Bons plans d'hier, bilan des baleines (les 🔥 ont-ils vraiment monté ?) et morceaux du résumé vocal enrichi."""
import os, json, time, datetime, html
import nexus

LOG = os.path.expanduser("~/alertes-data/log.jsonl")
DATA = os.path.expanduser("~/nexus-data")
HIST = os.path.join(DATA, "whale_hist.json")
esc = lambda x: html.escape(str(x if x is not None else ""))
CATS = {"vol": "✈️", "promo": "🏷️", "sortie": "👟", "forfait": "📱", "montre": "⌚"}


# ---------------- bons plans ----------------
def _task_items(name):
    try:
        import actions
        d = actions.raw_json(name) or {}
    except Exception:
        return []
    cut = time.time() - 48 * 3600
    out = []
    for x in d.get("items", []):
        x = dict(x, src="tâche du soir")
        try:
            t = datetime.datetime.fromisoformat(str(d.get("updated", ""))[:19]).timestamp()
        except Exception:
            t = time.time()
        if t >= cut:
            out.append(dict(x, t=t))
    return out


def bons_plans():
    items = _task_items("bonsplans_vols.json") + _task_items("bonsplans_promos.json") + _task_items("bonsplans_extra.json")
    cut = time.time() - 36 * 3600
    try:
        for l in open(LOG, encoding="utf-8").read().splitlines()[-1500:]:
            a = json.loads(l)
            if a.get("t", 0) >= cut and a.get("emoji") in ("✈️", "👕", "⌚", "👟"):
                cat = {"✈️": "vol", "👕": "promo", "⌚": "montre", "👟": "sortie"}[a["emoji"]]
                items.append({"cat": cat, "title": a.get("text", "")[:110], "price": "", "detail": a.get("title", ""), "url": a.get("url", ""),
                              "t": a.get("t"), "src": "veille", "best": a.get("urgent", False)})
    except Exception:
        pass
    seen, out = set(), []
    for x in sorted(items, key=lambda x: (not x.get("best"), x.get("src") != "tâche du soir", -(x.get("t") or 0))):
        k = (x.get("title") or "")[:40].lower()
        if k in seen:
            continue
        seen.add(k)
        out.append(x)
    return out


def bons_plans_card():
    L = bons_plans()
    if not L:
        return ('<div class=card style="border-left:5px solid #2ea36b"><div class=t>🛍️ Bons plans d' + chr(39) + 'hier</div>'
                '<div class=sub>Rien de vraiment intéressant depuis hier : tes tâches et ta veille ne retiennent que les vraies affaires.</div></div>')
    rows = ""
    for x in L[:6]:
        price = f' · <b class=up>{esc(x["price"])}</b>' if x.get("price") else ""
        rows += (f'<div class=hot><span style="font-size:20px">{CATS.get(x.get("cat"), "🛍️")}</span><div><a href="{esc(x.get("url"))}" target=_blank style="color:#e6edf3">'
                 f'<b>{esc(x.get("title"))}</b></a>{price}<div class=sub>{esc(x.get("detail") or "")[:120]}</div></div></div>')
    more = f'<div class=sub>… et {len(L) - 6} autre(s)</div>' if len(L) > 6 else ""
    return '<div class=card style="border-left:5px solid #2ea36b"><div class=t>🛍️ Bons plans d' + chr(39) + 'hier</div>' + rows + more + '</div>'


# ---------------- bilan des baleines ----------------
def _hist():
    try:
        return json.load(open(HIST, encoding="utf-8"))
    except Exception:
        return []


def _px(sym):
    def f():
        return float(nexus.get(f"{nexus.BIN}/api/v3/ticker/price?symbol={sym}USDT")["price"])
    return nexus.cached("px:" + sym, 900, f)["data"]


def snapshot():
    """Une fois par jour : note les cryptos 🔥 du jour et leur prix, pour les juger 7 jours plus tard."""
    import baleines
    h = _hist()
    today = datetime.date.today().isoformat()
    if any(x["d"] == today for x in h):
        return
    s = baleines.synthese(7)
    coins = []
    for c, net, g in s["hot"][:8]:
        if net < 2e6:
            continue
        try:
            coins.append({"sym": c, "net": round(net), "px": _px(c)})
        except Exception:
            pass
    try:
        btc = _px("BTC")
    except Exception:
        btc = None
    h.append({"d": today, "btc": btc, "coins": coins})
    os.makedirs(DATA, exist_ok=True)
    json.dump(h[-120:], open(HIST, "w", encoding="utf-8"))


def bilan():
    h = _hist()
    today = datetime.date.today()
    res = []
    for x in h:
        age = (today - datetime.date.fromisoformat(x["d"])).days
        if age < 7 or not x.get("btc") or not x["coins"]:
            continue
        try:
            b_now = _px("BTC")
        except Exception:
            continue
        rb = (b_now / x["btc"] - 1) * 100
        for c in x["coins"]:
            try:
                r = (_px(c["sym"]) / c["px"] - 1) * 100
            except Exception:
                continue
            res.append({"d": x["d"], "sym": c["sym"], "r": r, "rb": rb, "age": age})
    return res


def bilan_html():
    res = bilan()
    if not res:
        h = _hist()
        n = len(h)
        return (f'<div class=t style="margin-top:14px">🧪 Les 🔥 ont-ils vraiment monté ?</div><div class=sub>Bilan en préparation : chaque jour, ton serveur note '
                f'les cryptos 🔥 et leur prix. Premier verdict 7 jours après la première note ({n} jour(s) noté(s) pour l' + chr(39) + 'instant).</div>')
    last = max(r["d"] for r in res if r["age"] <= 9) if any(r["age"] <= 9 for r in res) else None
    rows = ""
    if last:
        for r in [r for r in res if r["d"] == last][:6]:
            col = "up" if r["r"] >= 0 else "dn"
            rows += (f'<div class=kv><span>{esc(r["sym"])} 🔥 <span class=sub>le {last[8:10]}/{last[5:7]}</span></span>'
                     f'<span><b class={col}>{r["r"]:+.1f} %</b> <span class=sub>BTC {r["rb"]:+.1f} %</span></span></div>').replace(".", ",")
    win = sum(1 for r in res if r["r"] > r["rb"])
    avg = sum(r["r"] - r["rb"] for r in res) / len(res)
    verdict = ("👍 Jusqu" + chr(39) + "ici, les 🔥 font mieux que le Bitcoin." if avg > 1 and win / len(res) > 0.55 else
               "👎 Jusqu" + chr(39) + "ici, suivre les 🔥 ne fait pas mieux que le Bitcoin." if avg < -1 else
               "🤷 Pas de différence nette avec le Bitcoin pour l" + chr(39) + "instant.")
    return (f'<div class=t style="margin-top:14px">🧪 Les 🔥 ont-ils vraiment monté ? (7 jours après)</div>{rows}'
            f'<div class=line style="margin-top:6px">Sur {len(res)} signaux : <b>{win}</b> ont fait mieux que le BTC, écart moyen <b>{avg:+.1f} points</b>. {verdict}</div>'
            '<div class=sub>Il faut plusieurs semaines de données avant de conclure.</div>').replace("+-", "-")


# ---------------- résumé vocal enrichi ----------------
def resume_extra():
    import actions, moi, qg2, baleines
    s = []
    try:
        d = qg2.load()
        today = datetime.date.today()
        monday = today - datetime.timedelta(days=today.weekday())
        n = len([x for x in d["seances"] if x >= monday.isoformat()])
        reste = max(0, 4 - n)
        if today.isoformat() in d["seances"]:
            s.append(f"Muscu : séance du jour déjà notée, {n} sur 4 cette semaine.")
        elif reste:
            jours_restants = 7 - today.weekday()
            s.append(f"Muscu : {n} séance{'s' if n > 1 else ''} sur 4 cette semaine, il t'en reste {reste} en {jours_restants} jour{'s' if jours_restants > 1 else ''}.")
        else:
            s.append("Muscu : tes 4 séances de la semaine sont faites, bravo.")
    except Exception:
        pass
    try:
        im = nexus.cached("mails-important", 900, actions.important_mails)["data"] or []
        new = [x for x in im if x.get("t", 0) > time.time() - 24 * 3600]
        if new:
            names = []
            for x in new:
                n = x["title"].split(" : ", 1)[-1]
                if n not in names:
                    names.append(n)
            s.append(f"Côté mails, {len(new)} message{'s' if len(new) > 1 else ''} important{'s' if len(new) > 1 else ''} depuis hier, de {', '.join(names[:3])}.")
    except Exception:
        pass
    try:
        w = nexus.cached("moi:watch", 600, moi.moi)["data"]["watch"]
        zone = [x["label"] for x in w if any("Dans sa zone" in t for _, t in x["why"])]
        if zone:
            s.append(f"Dans ta liste, {', '.join(zone[:4])} {'sont' if len(zone) > 1 else 'est'} dans {'leur' if len(zone) > 1 else 'sa'} zone d'achat repérée.")
    except Exception:
        pass
    try:
        sy = baleines.synthese(7)
        if sy["hot"]:
            c, net, g = sy["hot"][0]
            s.append(f"Les baleines achètent surtout du {c} cette semaine, pour {baleines.money(net).replace('M$', 'millions de dollars').replace('Md$', 'milliards de dollars')}.")
        lst = [e for e in sy["cmc"]["events"] if e.get("kind") == "listing"]
        if lst:
            s.append(f"À venir : {lst[0]['sym']}, {lst[0].get('title', '')}.")
    except Exception:
        pass
    try:
        bp = bons_plans()
        v = [x for x in bp if x.get("cat") == "vol"]
        o = [x for x in bp if x.get("cat") != "vol"]
        if v:
            s.append(f"Meilleur vol repéré : {v[0]['title']}" + (f", {v[0]['price']}" if v[0].get("price") else "") + ".")
        if o:
            s.append(f"Et côté bons plans : {o[0]['title']}" + (f", {o[0]['price']}" if o[0].get("price") else "") + ".")
    except Exception:
        pass
    return s
