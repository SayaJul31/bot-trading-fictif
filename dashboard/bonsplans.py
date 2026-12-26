"""🎁 Bons plans : toutes les offres trouvées par les tâches du soir (mode, sneakers, montres, Pokémon, vols, forfaits)
et par la veille du serveur, rangées par rubrique et gardées 7 jours. Aucun crédit en plus : on affiche ce qui est déjà trouvé.
📬 En plus : les annonces lues dans les mails d'alerte (eBay, Catawiki, Chrono24…) par mailwatch.py, toutes les 10 minutes."""
import os, json, time, html, re, threading
import __main__ as D

esc = lambda s: html.escape(str(s or ""))
DATA = os.path.expanduser("~/nexus-data")
FILE = os.path.join(DATA, "bp_hist.json")
MAIL = os.path.join(DATA, "mail_items.json")
MSTAT = os.path.join(DATA, "mailwatch_status.json")
KEEP = 7 * 86400
MAIL_KEEP = 2 * 86400
OG = os.path.join(DATA, "og_cache.json")
_og_busy = [False]
NOPIC = ("/search", "/sch/", "search_text", "?q=", "query=", "catalog?", "mail.google", "dealabs.com/groupe")


def _og_load():
    try:
        return json.load(open(OG, encoding="utf-8"))
    except Exception:
        return {}


def _og_fetch(urls):
    """Va chercher la photo d'aperçu (og:image) des annonces du soir, en tâche de fond, sans crédit."""
    import urllib.request
    try:
        c = _og_load()
        for u in urls[:20]:
            img = ""
            try:
                req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36",
                                                         "Accept-Language": "fr-FR,fr;q=0.9"})
                h = urllib.request.urlopen(req, timeout=8).read(500000).decode("utf-8", "ignore")
                m = (re.search(r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)(?::src)?["\'][^>]*content=["\']([^"\']+)', h, re.I)
                     or re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*(?:property|name)=["\'](?:og:image|twitter:image)', h, re.I))
                if m:
                    img = html.unescape(m.group(1)).strip()
                    if img.startswith("//"):
                        img = "https:" + img
                    if not img.startswith("https://") or re.search(r"(logo|favicon|default|placeholder)", img, re.I):
                        img = ""
            except Exception:
                pass
            c[u] = {"img": img, "t": time.time()}
        now = time.time()
        c = {k: v for k, v in c.items() if now - v.get("t", 0) < 14 * 86400}
        os.makedirs(DATA, exist_ok=True)
        json.dump(c, open(OG, "w", encoding="utf-8"), ensure_ascii=False)
    except Exception:
        pass
    finally:
        _og_busy[0] = False


STOPW = {"montre", "vintage", "neuf", "enchere", "rarete", "must", "stylo", "briquet", "accessoire", "bagagerie", "occasion",
         "automatic", "automatique", "cadran", "tres", "bon", "etat", "coffret", "avec", "pour", "the", "and", "full", "set", "ref"}


def _tok(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    s = s.split(" : ", 1)[-1] if " : " in s else s
    return {w for w in re.findall(r"[a-z0-9]+", s) if (len(w) >= 3 or w.isdigit()) and w not in STOPW}


def _mail_match(h):
    """Offre du soir vintage ou enchère (jamais le neuf) sans photo ni lien exact : reprend la photo et le lien d'une annonce reçue par mail sur le même modèle."""
    try:
        items = list(json.load(open(MAIL, encoding="utf-8")).get("items", {}).values())
    except Exception:
        return
    pool = [(it, _tok(it.get("title"))) for it in items if it.get("img")]
    for x in h.values():
        if x.get("img") or _rub(x)[1] not in ("vintage", "enchere"):
            continue
        tx = _tok(x.get("title"))
        refs = {w for w in tx if w.isdigit() and len(w) >= 4}
        best, score = None, 0
        for it, ti in pool:
            common = tx & ti
            if refs and not (refs & ti):
                continue
            sc = len(common) + (3 if refs & ti else 0)
            if sc > score and len(common) >= (2 if refs & ti else max(2, min(3, len(tx)))):
                best, score = it, sc
        if best:
            x["img"] = best["img"]
            if any(n in str(x.get("url", "")) for n in NOPIC) and best.get("url"):
                x["url"] = best["url"]


def _og_pics(h):
    c = _og_load()
    todo = [x["url"] for x in h.values() if str(x.get("url", "")).startswith("http") and not x.get("img")
            and x["url"] not in c and not any(n in x["url"] for n in NOPIC)]
    if todo and not _og_busy[0]:
        _og_busy[0] = True
        threading.Thread(target=_og_fetch, args=(todo,), daemon=True).start()
    return {k: v.get("img", "") for k, v in c.items()}
from urllib.parse import quote

NV = [("neuf", "Neuf"), ("vintage", "Vintage"), ("enchere", "⏳ Enchères")]
VSUB = [("montre", "⌚ Montres"), ("stylo", "🖋️ Stylos"), ("bag", "🧳 Bagagerie"), ("acc", "👜 Accessoires"), ("briquet", "🔥 Briquets")]
TABS = [("vinted", "🟢 Vinted", VSUB), ("pokemon", "🃏 Pokémon", [("offres", "Offres"), ("ext", "Extensions")]),
        ("montre", "⌚ Montres", NV), ("stylo", "🖋️ Stylos", NV), ("briquet", "🔥 Briquets", NV),
        ("acc", "👜 Accessoires", NV), ("bag", "🧳 Bagagerie", NV),
        ("mode", "👕 Mode", [("promo", "Promos"), ("sortie", "Sorties")]), ("vol", "✈️ Vols", []), ("forfait", "📱 Forfaits", [])]
RUBS = [(k, n) for k, n, _ in TABS]
WORDS = (("stylo", "stylo"), ("briquet", "briquet"), ("bagagerie", "bag"), ("accessoire", "acc"), ("montre", "montre"))


def _s(site, q):
    q = quote(q)
    return {"Catawiki": f"https://www.catawiki.com/fr/s?q={q}", "eBay": f"https://www.ebay.fr/sch/i.html?_nkw={q}",
            "Vinted": f"https://www.vinted.fr/catalog?search_text={q}", "Vestiaire": f"https://fr.vestiairecollective.com/search/?q={q}",
            "Chrono24": f"https://www.chrono24.fr/search/index.htm?query={q}"}[site]


V4 = ("Catawiki", "eBay", "Vinted", "Vestiaire")
LINKS = {
    "pokemon": [("Réassorts et promos", [("Dealabs Pokémon", "https://www.dealabs.com/groupe/pokemon"),
                                          ("Fnac", "https://www.fnac.com/SearchResult/ResultList.aspx?Search=pokemon%20display"),
                                          ("Cultura", "https://www.cultura.com/search/results?search_query=pokemon%20coffret")]),
                ("Cotes des cartes", [("Cardmarket", "https://www.cardmarket.com/fr/Pokemon"), ("Pokécardex", "https://www.pokecardex.com/")])],
    "montre": [(m, [(s, _s(s, m)) for s in ("Chrono24", "Catawiki", "eBay", "Vinted")]) for m in
               ("Omega Seamaster vintage", "Omega Constellation", "Longines vintage", "Zenith vintage", "Cartier Santos", "Jaeger-LeCoultre vintage", "Seiko 6139", "A. Lange & Söhne")],
    "stylo": [(m, [(s, _s(s, m)) for s in V4]) for m in
              ("Montblanc Meisterstück 149", "Montblanc Meisterstück 146", "Cartier stylo", "S.T. Dupont stylo", "Chopard stylo", "Dior stylo", "Yves Saint Laurent stylo", "Montblanc édition limitée")],
    "briquet": [(m, [(s, _s(s, m)) for s in V4]) for m in
                ("S.T. Dupont Ligne 2", "S.T. Dupont laque de Chine", "Cartier briquet", "Dior briquet", "Yves Saint Laurent briquet", "Chopard briquet")],
    "acc": [(m, [(s, _s(s, m)) for s in V4]) for m in
            ("Cartier boutons de manchette", "Must de Cartier porte-cartes", "Hermès ceinture", "Hermès carré", "Louis Vuitton porte-cartes", "Chanel vintage", "Bottega Veneta portefeuille", "Prada vintage")],
    "bag": [(m, [(s, _s(s, m)) for s in V4]) for m in
            ("Louis Vuitton Keepall", "Goyard sac", "Hermès sac de voyage", "Gucci vintage sac", "Dior vintage sac", "Celine vintage sac", "Fendi vintage", "Prada sac de voyage")],
}


# 🟢 Vinted : recherches rapides (nom, mots cherchés, prix maximum ou None), ouvertes sur les dernières annonces
VLINKS = {
    "montre": [("Michel Herbelin", "montre michel herbelin", 60), ("Lip", "montre lip vintage", None), ("Seiko", "montre seiko vintage", None),
               ("Omega", "montre omega vintage", None), ("Longines", "montre longines vintage", None), ("Tissot", "montre tissot vintage", None),
               ("Zenith", "montre zenith vintage", None), ("Cartier", "montre cartier", None)],
    "stylo": [("Waterman plume or", "waterman plume or", 50), ("Waterman Philéas", "waterman phileas", 40), ("Waterman Concorde", "waterman concorde", 50),
              ("Écrin Waterman", "ecrin waterman", 15), ("S.T. Dupont", "stylo st dupont", None), ("Montblanc", "stylo montblanc", None),
              ("Cartier", "stylo cartier", None), ("Dior / YSL", "stylo dior ysl", None)],
    "bag": [("Louis Vuitton", "sac louis vuitton vintage", None), ("Goyard", "goyard", None), ("Gucci", "pochette gucci vintage", None),
            ("Cartier", "portefeuille cartier", None), ("Hermès", "sac hermes vintage", None), ("Prada", "prada vintage sac", None),
            ("Celine", "celine vintage sac", None), ("Bottega Veneta", "bottega veneta intrecciato", None)],
    "acc": [("Hermès", "hermes accessoire homme", None), ("Cartier", "must de cartier", None), ("Boutons de manchette", "boutons de manchette cartier dupont", None),
            ("Ceintures luxe", "ceinture hermes gucci", None), ("Vide-poches", "vide poche hermes cartier", None), ("Bulgari", "bulgari vintage", None)],
    "briquet": [("S.T. Dupont", "briquet st dupont", None), ("Cartier", "briquet cartier", None), ("Dior", "briquet dior", None), ("YSL", "briquet yves saint laurent", None)],
}


def _vlinks(k):
    b = ""
    for n, q, mx in VLINKS.get(k, []):
        u = f"https://www.vinted.fr/catalog?search_text={quote(q)}&order=newest_first" + (f"&price_to={mx}&currency=EUR" if mx else "")
        b += (f'<a href="{esc(u)}" target=_blank style="display:block;padding:9px 10px;border-radius:12px;background:#12443f;color:#eaf0f6;text-decoration:none">'
              f'<b style="font-size:13px">{esc(n)} ↗</b><div class=sub style="font-size:11px">{"max " + str(mx) + " €" if mx else "dernières annonces"}</div></a>')
    return ('<div style="font-weight:700;margin:14px 0 6px">🔎 Les plus récentes sur Vinted</div>'
            f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px">{b}</div>')


def _is_v(x):
    return "vinted." in str(x.get("url") or "")


def _vput(d, k, x, now):
    """Range une annonce Vinted par type d'objet, sans distinguer neuf et vintage."""
    x = dict(x, title=re.sub(r"^(Montre|Stylo|Briquet|Accessoire|Bagagerie) (vintage|neuf|enchère) : ", "", x.get("title") or ""))
    L = d.setdefault(k, [])
    if not any(y.get("url") == x.get("url") for y in L):
        L.append(x)
        L.sort(key=lambda y: -y.get("first", now))


MAROQ = ("sac", "sacoche", "pochette", "portefeuille", "porte-cartes", "porte cartes", "porte-carte", "porte-monnaie", "porte monnaie",
         "trousse", "clutch", "wallet", "keepall", "speedy", "neverfull", "saint-louis", "saint louis", "besace", "cabas", "maroquinerie")


def _rub(x):
    """Renvoie (onglet, sous-onglet). La petite maroquinerie (portefeuilles, pochettes, sacoches…) va dans Bagagerie."""
    k, s = _rub0(x)
    if k == "acc":
        ti = (x.get("title") or "").lower()
        if any(w in ti for w in MAROQ) and "💎" not in ti:
            return "bag", s
    return k, s


def _rub0(x):
    ti = (x.get("title") or "").lower().strip()
    t = ti + " " + (x.get("detail") or "").lower()
    c = x.get("cat") or "promo"
    if "pokémon" in t or "pokemon" in t:
        return "pokemon", ("ext" if c == "sortie" else "offres")
    for w, k in WORDS:
        if ti.startswith(w) and (c in ("vintage", "luxe", "montre", "enchere") or any(m in ti[:30] for m in ("vintage", "neuf", "enchère", "enchere"))):
            if c == "enchere" or "enchère" in ti[:30] or "enchere" in ti[:30]:
                return k, "enchere"
            return k, ("vintage" if (c == "vintage" or "vintage" in ti[:30]) else "neuf")
    if c == "vintage":
        return "acc", "vintage"
    if c == "montre":
        return "montre", "neuf"
    if c in ("promo", "sortie"):
        return "mode", c
    if c in ("vol", "forfait"):
        return c, ""
    return "mode", "promo"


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


def _eur(v):
    return (f"{v:,.2f}".replace(",", " ").replace(".", ",").replace(",00", "") + " €") if isinstance(v, (int, float)) else ""


def _mail():
    """Annonces lues dans les mails d'alerte (48 dernières heures), converties au format des lignes du site."""
    try:
        items = json.load(open(MAIL, encoding="utf-8")).get("items", {})
    except Exception:
        return []
    now, out = time.time(), []
    for it in items.values():
        if now - it.get("t", 0) > MAIL_KEEP:
            continue
        m = it.get("must")
        good = bool(m and m.get("good"))
        price = _eur(it.get("price"))
        if it.get("auction"):
            price = (price + " · enchère en cours") if price else "enchère en cours"
        det = f'Vinted · {it["kind"]}' if it.get("kind") else f'{it.get("src", "")} · ta recherche « {it.get("search", "")} »'
        if it.get("seller"):
            det += " · " + it["seller"]
        if m:
            det += f' · fourchette catalogue {m["lo"]}–{m["hi"]} €'
        k = it.get("tab") or "acc"
        if k == "acc" and any(w in (it.get("title") or "").lower() for w in MAROQ):
            k = "bag"
        s = "offres" if k == "pokemon" else ("enchere" if it.get("auction") else "vintage")
        out.append({"title": ("🎯 Must · " if good else "📬 ") + it.get("title", ""), "price": price, "detail": det,
                    "url": it.get("url"), "img": it.get("img") or "", "best": bool(good and isinstance(it.get("price"), (int, float)) and it["price"] < m["lo"]),
                    "first": it.get("t", now), "_k": k, "_s": s, "_must": good})
    return sorted(out, key=lambda x: -x["first"])


def _mstat(n):
    try:
        st = json.load(open(MSTAT, encoding="utf-8"))
    except Exception:
        return ""
    h = time.strftime("%Hh%M", time.localtime(st.get("t", 0)))
    if st.get("ok"):
        return f'<div class=sub style="margin:0 4px 10px">📬 Mails d' + chr(39) + f'alerte lus à {h} · {n} annonces sur 48 h · 🎯 = pièce de ton catalogue à bon prix</div>'
    return f'<div class=sub style="margin:0 4px 10px;color:#ffb3b3">📬 Lecture des mails en pause ({esc(st.get("msg"))}) · dernier essai à {h}</div>'


def _age(t):
    d = (time.time() - t) / 86400
    if d < 1 and t:
        return "reçu à " + time.strftime("%Hh%M", time.localtime(t)) if d < 0.5 else "aujourd" + chr(39) + "hui"
    return "aujourd" + chr(39) + "hui" if d < 1 else "hier" if d < 2 else f"il y a {int(d)} j"


def _row(x, now):
    badge = ('<span style="background:#5a1f26;color:#ffb3b3;border-radius:6px;padding:1px 6px;font-size:11px;font-weight:800">🔥 exceptionnel</span> ' if x.get("best") else "")
    badge += ('<span style="background:#1d3b2c;color:#8ff0bf;border-radius:6px;padding:1px 6px;font-size:11px;font-weight:800">nouveau</span> ' if now - x.get("first", 0) < 86400 and not x.get("_k") else "")
    price = f'<div style="margin-top:2px"><b class=up>{esc(x["price"])}</b></div>' if x.get("price") else ""
    u = esc(x.get("url"))
    title = f'<a href="{u}" target=_blank style="color:#eaf0f6"><b>{esc(x.get("title"))}</b></a> <a href="{u}" target=_blank style="font-size:12px">Voir ↗</a>' if x.get("url") else f'<b>{esc(x.get("title"))}</b>'
    txt = (f'{badge}{title}{price}<div class=sub>{esc(x.get("detail") or "")}</div>'
           f'<div class=sub style="font-size:11px;margin-top:2px">{_age(x.get("first", now))}</div>')
    im = str(x.get("img") or "")
    if im.startswith("https://"):
        pic = (f'<a href="{u or esc(im)}" target=_blank style="flex:0 0 72px"><img src="{esc(im)}" loading=lazy referrerpolicy=no-referrer '
               f'style="width:72px;height:72px;object-fit:cover;border-radius:10px;background:#1b2633;display:block" onerror="this.parentNode.remove()"></a>')
        return f'<div style="display:flex;gap:10px;align-items:flex-start;padding:9px 2px;border-bottom:1px solid rgba(255,255,255,.07)">{pic}<div style="min-width:0;flex:1">{txt}</div></div>'
    return f'<div style="padding:9px 2px;border-bottom:1px solid rgba(255,255,255,.07)">{txt}</div>'



def _links(k):
    L = LINKS.get(k)
    if not L:
        return ""
    rows = "".join(f'<div style="padding:6px 0;border-bottom:1px solid rgba(255,255,255,.06)"><b style="font-size:13px">{esc(n)}</b>'
                   '<div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:4px">'
                   + "".join(f'<a href="{esc(u)}" target=_blank style="padding:4px 9px;border-radius:9px;background:#24384d;color:#eaf0f6;text-decoration:none;font-size:12px">{esc(s)} ↗</a>' for s, u in sites)
                   + '</div></div>' for n, sites in L)
    return f'<details style="margin-top:10px"><summary style="cursor:pointer;font-weight:700">🔗 Liens directs pour chercher toi-même</summary>{rows}</details>'


def _inbox(L, now):
    """Bloc repliable des annonces reçues par mail pour un onglet (25 dernières)."""
    if not L:
        return ""
    rows = "".join(_row(x, now) for x in L[:25])
    more = f'<div class=sub style="padding:6px 0">+ {len(L) - 25} autres dans tes mails</div>' if len(L) > 25 else ""
    return f'<details style="margin-top:10px"><summary style="cursor:pointer;font-weight:700">📬 Reçu dans tes mails ({len(L)}, 48 h)</summary>{rows}{more}</details>'


BTN = "flex:0 0 auto;padding:7px 11px;border-radius:12px;border:0;background:rgba(255,255,255,.07);color:#eaf0f6;font-size:13px;font-weight:700;cursor:pointer"
EMPTY = '<div class=sub style="padding:6px 0">Rien pour l' + chr(39) + 'instant : seulement les vraies affaires vérifiées.</div>'


def page():
    import qg
    h = refresh()
    now = time.time()
    _mail_match(h)
    pics = _og_pics(h)
    for x in h.values():
        if not x.get("img") and pics.get(x.get("url")):
            x["img"] = pics[x["url"]]
    by = {}
    for x in sorted(h.values(), key=lambda x: (not x.get("best"), -x.get("first", 0))):
        k, s = _rub(x)
        if _is_v(x) and k in VLINKS:
            _vput(by.setdefault("vinted", {}), k, x, now)
            continue
        by.setdefault(k, {}).setdefault(s, []).append(x)
    mail = _mail()
    box = {}
    for x in mail:
        if _is_v(x) and x["_k"] in VLINKS:
            _vput(by.setdefault("vinted", {}), x["_k"], x, now)
        elif x["_must"]:
            by.setdefault(x["_k"], {}).setdefault(x["_s"], []).insert(0, x)
        else:
            box.setdefault(x["_k"], []).append(x)
    nav = '<div style="display:flex;gap:6px;overflow-x:auto;margin:0 0 12px;padding-bottom:2px">' + "".join(
        f'<button class=bpt data-t="{k}" style="{BTN}">{n} <span class=sub>{sum(len(v) for v in by.get(k, {}).values())}</span></button>' for k, n, _ in TABS) + "</div>"
    body = ""
    for k, n, subs in TABS:
        d = by.get(k, {})
        if subs:
            inner = ('<div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px">' + "".join(
                f'<button class=bps data-p="{k}" data-s="{s}" style="{BTN};font-size:12px">{sl} <span class=sub>{len(d.get(s, []))}</span></button>' for s, sl in subs) + "</div>"
                + "".join(f'<div class=bpsub data-p="{k}" data-s="{s}">' + ("".join(_row(x, now) for x in d.get(s, [])) or EMPTY) + (_vlinks(s) if k == "vinted" else "") + "</div>" for s, _ in subs))
        else:
            inner = "".join(_row(x, now) for L in d.values() for x in L) or EMPTY
        body += f'<div class=bptab data-t="{k}">' + qg.card(n, inner + _inbox(box.get(k, []), now) + _links(k)) + "</div>"
    js = """<script>(function(){var T=document.querySelectorAll('.bpt'),P=document.querySelectorAll('.bptab'),A='#4b6cff',N='rgba(255,255,255,.07)';
function sub(p,s){document.querySelectorAll('.bpsub[data-p="'+p+'"]').forEach(function(e){e.style.display=e.dataset.s==s?'':'none'});
document.querySelectorAll('.bps[data-p="'+p+'"]').forEach(function(b){b.style.background=b.dataset.s==s?A:N})}
function show(t){P.forEach(function(e){e.style.display=e.dataset.t==t?'':'none'});T.forEach(function(b){b.style.background=b.dataset.t==t?A:N});try{localStorage.bpt2=t}catch(e){}}
T.forEach(function(b){b.onclick=function(){show(b.dataset.t)}});
var seen={};document.querySelectorAll('.bps').forEach(function(b){b.onclick=function(){sub(b.dataset.p,b.dataset.s)};if(!seen[b.dataset.p]){seen[b.dataset.p]=1;sub(b.dataset.p,b.dataset.s)}});
var t='vinted';try{t=localStorage.bpt2||t}catch(e){}if(!document.querySelector('.bptab[data-t="'+t+'"]'))t='vinted';show(t)})()</script>"""
    info = '<div class=sub style="margin:0 4px 6px">Offres trouvées chaque soir par tes tâches, gardées 7 jours. Prix et stocks à vérifier sur le site du vendeur.</div>'
    return D.shell('<h1>🎁 Bons plans</h1>' + qg.tabs("bp") + info + _mstat(len(mail)) + nav + body + js, refresh=900)
