"""🎁 Bons plans : toutes les offres trouvées par les tâches du soir (mode, sneakers, montres, Pokémon, vols, forfaits)
et par la veille du serveur, rangées par rubrique et gardées 7 jours. Aucun crédit en plus : on affiche ce qui est déjà trouvé."""
import os, json, time, html
import __main__ as D

esc = lambda s: html.escape(str(s or ""))
DATA = os.path.expanduser("~/nexus-data")
FILE = os.path.join(DATA, "bp_hist.json")
KEEP = 7 * 86400
RUBS = [("pokemon", "🃏 Pokémon"), ("montre", "⌚ Montres"), ("vintage", "🕰️ Vintage : montres, stylos, briquets"), ("promo", "👕 Mode et sneakers"), ("sortie", "👟 Sorties à venir"),
        ("vol", "✈️ Vols"), ("forfait", "📱 Forfaits et abonnements")]


def _rub(x):
    t = ((x.get("title") or "") + " " + (x.get("detail") or "")).lower()
    if "pokémon" in t or "pokemon" in t:
        return "pokemon"
    c = x.get("cat") or "promo"
    return c if c in dict(RUBS) else "promo"


def refresh():
    try:
        import plus
        new = plus.bons_plans()
    except Exception:
        new = []
    try:
        h = json.load(open(FILE, encoding="utf-8"))
    except Exception:
        h = {}
    now = time.time()
    for x in new:
        k = (x.get("title") or "")[:60].lower().strip()
        if not k:
            continue
        old = h.get(k, {})
        h[k] = dict(x, first=old.get("first", now), last=now, t=None)
    h = {k: v for k, v in h.items() if now - v.get("last", 0) < KEEP}
    os.makedirs(DATA, exist_ok=True)
    json.dump(h, open(FILE, "w", encoding="utf-8"), ensure_ascii=False)
    return h


def _age(t):
    d = (time.time() - t) / 86400
    return "aujourd" + chr(39) + "hui" if d < 1 else "hier" if d < 2 else f"il y a {int(d)} j"


def page():
    import qg
    h = refresh()
    by = {}
    for x in sorted(h.values(), key=lambda x: (not x.get("best"), -x.get("first", 0))):
        by.setdefault(_rub(x), []).append(x)
    now = time.time()
    nav = '<div style="display:flex;gap:6px;overflow-x:auto;margin:0 0 12px;padding-bottom:2px">' + "".join(
        f'<a href="#bp-{k}" style="flex:0 0 auto;padding:7px 11px;border-radius:12px;background:rgba(255,255,255,.07);color:#eaf0f6;text-decoration:none;font-size:13px;font-weight:700">'
        f'{n} <span class=sub>{len(by[k])}</span></a>' for k, n in RUBS if by.get(k)) + "</div>"
    body = ""
    for k, n in RUBS:
        L = by.get(k)
        if not L:
            continue
        rows = ""
        for x in L:
            badge = ('<span style="background:#5a1f26;color:#ffb3b3;border-radius:6px;padding:1px 6px;font-size:11px;font-weight:800">🔥 exceptionnel</span> ' if x.get("best") else "")
            badge += ('<span style="background:#1d3b2c;color:#8ff0bf;border-radius:6px;padding:1px 6px;font-size:11px;font-weight:800">nouveau</span> ' if now - x.get("first", 0) < 86400 else "")
            price = f'<div style="margin-top:2px"><b class=up>{esc(x["price"])}</b></div>' if x.get("price") else ""
            title = f'<a href="{esc(x.get("url"))}" target=_blank style="color:#eaf0f6"><b>{esc(x.get("title"))}</b></a>' if x.get("url") else f'<b>{esc(x.get("title"))}</b>'
            rows += (f'<div style="padding:9px 2px;border-bottom:1px solid rgba(255,255,255,.07)">{badge}{title}{price}'
                     f'<div class=sub>{esc(x.get("detail") or "")}</div><div class=sub style="font-size:11px;margin-top:2px">{_age(x.get("first", now))}</div></div>')
        body += f'<div id="bp-{k}">' + qg.card(f"{n} <span class=sub>({len(L)})</span>", rows) + "</div>"
    if not body:
        body = qg.card("🎁 Rien pour l" + chr(39) + "instant", '<div class=sub>Les tâches du soir remplissent cette page vers 20 h 30 : seulement les vraies affaires vérifiées.</div>')
    info = '<div class=sub style="margin:0 4px 10px">Toutes les offres trouvées chaque soir par tes tâches et ta veille, gardées 7 jours. Prix et stocks à vérifier sur le site du vendeur.</div>'
    return D.shell('<h1>🎁 Bons plans</h1>' + qg.tabs("bp") + info + nav + body, refresh=900)
