"""🕵️ Avant la news : l'argent des baleines a-t-il bougé AVANT la grosse news ?
Croise deux choses déjà enregistrées par alertes.py (rien n'y est changé) :
les news crypto 📰 (CoinDesk, Cointelegraph) et les mouvements des baleines, chacun avec son heure.
Ajoute les grandes infos mondiales 🌍 (flux RSS gratuits), gardées si au moins 3 rédactions en parlent.
Garde ensuite le prix 24 h après, pour savoir honnêtement si ce signal vaut quelque chose."""
import os, re, json, time, datetime, html, unicodedata, urllib.request, email.utils
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
import nexus, baleines

F = os.path.join(os.path.expanduser("~/nexus-data"), "avantnews.json")
PASSE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "avantnews_passe.json")
WF = os.path.join(os.path.expanduser("~/nexus-data"), "infos_monde.json")
FEEDS = [("France 24", "https://www.france24.com/fr/rss"), ("Le Monde", "https://www.lemonde.fr/international/rss_full.xml"),
         ("Franceinfo", "https://www.francetvinfo.fr/monde.rss"), ("RFI", "https://www.rfi.fr/fr/rss"), ("Euronews", "https://fr.euronews.com/rss"),
         ("BFM", "https://www.bfmtv.com/rss/international/"), ("BFM", "https://www.bfmtv.com/rss/economie/"),
         ("Le Figaro", "https://www.lefigaro.fr/rss/figaro_international.xml")]
MONDE = "MARCHÉ"     # une info mondiale touche tout le marché : on additionne toutes les cryptos suivies
REDACS = 3           # nombre de rédactions pour parler d'une « grande info »
H = 3600
WIN = 12 * H        # on regarde les 12 h avant la news
MARGE = 15 * 60     # la news est captée avec jusqu'à 10 min de retard : trop près, on ne compte pas
MIN = 2e6           # en dessous de 2 M$ nets, c'est du bruit
RATIO = 2           # et il faut au moins 2 fois l'activité habituelle de cette crypto
ASSEZ = 20          # nombre de cas avant de donner un taux de réussite
esc = lambda x: html.escape(str(x if x is not None else ""))
SAME = {"WETH": "ETH", "STETH": "ETH", "WSTETH": "ETH", "WBTC": "BTC", "CBBTC": "BTC", "KPEPE": "PEPE", "KSHIB": "SHIB", "KBONK": "BONK"}
NAMES = {"BTC": "bitcoin|btc", "ETH": "ethereum|ether|eth", "SOL": "solana|sol", "XRP": "xrp|ripple", "BNB": "bnb|binance coin", "DOGE": "dogecoin|doge",
         "ADA": "cardano", "AVAX": "avalanche|avax", "LINK": "chainlink", "HYPE": "hyperliquid", "WLFI": "wlfi|world liberty", "SUI": "sui", "TRX": "tron|trx",
         "AAVE": "aave", "ENA": "ethena", "LTC": "litecoin", "TON": "toncoin", "ZEC": "zcash|zec", "NEAR": "near protocol", "DOT": "polkadot",
         "UNI": "uniswap", "PEPE": "pepe", "SHIB": "shiba inu", "TAO": "bittensor", "ONDO": "ondo", "XMR": "monero", "BCH": "bitcoin cash", "ARB": "arbitrum"}
RX = {c: re.compile(r"\b(?:" + p + r")\b", re.I) for c, p in NAMES.items()}
MACRO = re.compile(r"\b(fed|fomc|powell|cpi|inflation|rate cuts?|tariffs?|trump|white house|crypto markets?|sec)\b", re.I)


# ce qui peut faire bouger les marchés (titres français, sans accents)
KEY = re.compile(r"\b(guerres?|frappes?|missiles?|bombard\w*|attaques?|attaquee?s?|raids?|invasion|offensive|treve|cessez|armee|nucleaire|petrole|gaz|opep|ormuz|"
                 r"sanctions?|douanes?|douaniers?|douanieres?|embargo|fed|bce|taux|inflation|recession|krach|bourses?|wall street|dette|faillite|banques?|"
                 r"election\w*|coup d.etat|assassin\w*|demission\w*|trump|poutine|xi jinping|taiwan|iran|cyberattaque|pirat\w*|bitcoin|crypto\w*|shutdown)\b")
STOP = set("dans avec pour plus apres avant contre entre leur leurs cette sont etre avoir fait faire selon mais tout tous toute deux trois ans direct video reportage "
           "quoi quel quelle quels comment pourquoi depuis sans sous vers chez aux des les une que qui par sur elle ils nous vous ses son est ont guerre pays monde "
           "decembre janvier fevrier mars avril juin juillet aout septembre octobre novembre president affirme annonce donald".split())


def _plain(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower().replace("’", "'")) if not unicodedata.combining(c))


def _words(title):
    return {w.rstrip("s")[:7] for w in re.findall(r"[a-z]{4,}", _plain(title)) if w not in STOP}


def _feed(sf):
    src, url = sf
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            root = ET.fromstring(r.read())
    except Exception:
        return []
    out = []
    for it in root.findall(".//item"):
        t, u = (it.findtext("title") or "").strip(), (it.findtext("link") or "").strip()
        try:
            ts = email.utils.parsedate_to_datetime(it.findtext("pubDate")).timestamp()
        except Exception:
            continue
        if t and u.startswith("http"):
            out.append({"t": min(ts, time.time()), "src": src, "title": html.unescape(t), "url": u})
    return out


def world():
    """Titres mondiaux des 8 derniers jours (les flux ne gardent que quelques heures : on les conserve ici)."""
    try:
        with open(WF, encoding="utf-8") as fh:
            old = json.load(fh)
    except Exception:
        old = []
    with ThreadPoolExecutor(8) as ex:
        fresh = [n for r in ex.map(_feed, FEEDS) for n in r]
    by = {n["url"]: n for n in old}
    for n in fresh:
        by.setdefault(n["url"], n)     # la première heure vue est gardée (les « direct » changent d'heure)
    items = sorted((n for n in by.values() if n["t"] > time.time() - 8 * 86400), key=lambda n: n["t"])
    if fresh:
        os.makedirs(os.path.dirname(WF), exist_ok=True)
        with open(WF + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(items, fh, ensure_ascii=False)
        os.replace(WF + ".tmp", WF)
    return items


def stories(items):
    """Regroupe les titres qui parlent du même sujet ; garde ceux repris par plusieurs rédactions."""
    out = []
    for n in items:
        w = _words(n["title"])
        best = max((s for s in out if n["t"] - s["t"] < 24 * H), key=lambda s: max(len(w & x) for x in s["w"]), default=None)
        if best and max(len(w & x) for x in best["w"]) >= 2:
            best["srcs"].add(n["src"])
            best["last"] = n["t"]
            best["txt"] += " " + n["title"]
            best["all"].append(n)
            if len(best["w"]) < 4:
                best["w"].append(w)
        else:
            out.append(dict(n, w=[w], srcs={n["src"]}, last=n["t"], txt=n["title"], all=[n]))
    def best_of(s):
        """Le titre le plus représentatif : celui qui partage le plus de mots avec les autres."""
        cnt = {}
        for n in s["all"]:
            for w in _words(n["title"]):
                cnt[w] = cnt.get(w, 0) + 1
        return max(s["all"], key=lambda n: sum(cnt[w] - 1 for w in _words(n["title"])) / (len(_words(n["title"])) + 3))
    for s in out:
        s.update({k: best_of(s)[k] for k in ("title", "url", "src")})
    return [{"t": s["t"], "last": s["last"], "src": s["src"], "title": s["title"], "url": s["url"], "nb": len(s["srcs"]), "monde": True}
            for s in out if len(s["srcs"]) >= REDACS and KEY.search(_plain(s["txt"]))]


def coins_of(title, monde=False):
    """Cryptos citées dans le titre ; une news générale (Fed, SEC, Trump…) ou mondiale concerne tout le marché."""
    t = re.sub(r"bitcoin cash", "BCHCOIN", title, flags=re.I)
    out = [c for c, r in RX.items() if c != "BCH" and r.search(t)]
    if "BCHCOIN" in t:
        out.append("BCH")
    return out[:3] or ([MONDE] if monde or MACRO.search(title) else [])


def load():
    """News et mouvements orientés (achat / vente) des 8 derniers jours."""
    cut, news = time.time() - 8 * 86400, []
    try:
        with open(baleines.LOG, encoding="utf-8") as fh:
            lines = fh.read().splitlines()[-9000:]
    except Exception:
        lines = []
    for l in lines:
        try:
            a = json.loads(l)
        except Exception:
            continue
        if a.get("emoji") == "📰" and a.get("t", 0) >= cut:
            src, _, title = a.get("title", "").partition(" : ")
            if title:
                news.append({"t": a["t"], "src": src, "title": title, "url": a.get("url", "")})
    moves = []
    for m in baleines.read_log(8)[0]:
        if m["side"] in ("buy", "sell") and m.get("usd") and m["coin"] not in baleines.STABLES:
            c = SAME.get(m["coin"], m["coin"])
            moves.append({"t": m["t"], "coin": c, "sens": 1 if m["side"] == "buy" else -1, "usd": m["usd"], "txt": f'{m["who"]} {m["verb"]} {c}'})
    try:
        with open(baleines.FLOWS, encoding="utf-8") as fh:
            flows = json.load(fh)
        px = baleines._price("BTC") or 0
        for d in flows.values():
            for x in d.get("big", []):
                if x.get("t", 0) >= cut and px:
                    s = -1 if x["dir"] == "in" else 1
                    moves.append({"t": x["t"], "coin": "BTC", "sens": s, "usd": x["btc"] * px,
                                  "txt": f'BTC {"déposés sur" if s < 0 else "retirés de"} {x["where"]}'})
    except Exception:
        pass
    return sorted(news, key=lambda n: n["t"]), sorted(moves, key=lambda m: m["t"])


def signal(coin, a, b, moves):
    """Argent net entre a et b, seulement s'il est gros ET inhabituel pour cette crypto (sinon None)."""
    ms = [m for m in moves if coin in (m["coin"], MONDE)]
    w = [m for m in ms if a <= m["t"] <= b]
    net = sum(m["sens"] * m["usd"] for m in w)
    if abs(net) < MIN:
        return None
    past = [m for m in ms if a - 7 * 86400 <= m["t"] < a]
    first = moves[0]["t"] if moves else a
    slots = max(1.0, (a - max(first, a - 7 * 86400)) / WIN)
    usual = sum(m["usd"] for m in past) / slots
    if sum(m["usd"] for m in w) < RATIO * usual:
        return None
    side = [m for m in w if (m["sens"] > 0) == (net > 0)]
    top = max(side, key=lambda m: m["usd"])
    return {"net": net, "t0": min(m["t"] for m in side), "n": len(side), "top": top["txt"], "topusd": top["usd"]}


def match(news, moves):
    """Une carte par crypto et par vague de news (6 h), avec le signal éventuel avant la première."""
    out, last = [], {}
    for n in news:
        for c in coins_of(n["title"], n.get("monde")):
            p = last.get(c)
            if p and n["t"] - p["t"] < 6 * H:
                p["more"] += 1
                continue
            e = dict(n, coin=c, more=0, sig=signal(c, n["t"] - WIN, n["t"] - MARGE, moves))
            last[c] = e
            out.append(e)
    return out


def silent(news, moves, now):
    """Argent inhabituel sur les 12 dernières heures, sans aucune news captée depuis sur cette crypto."""
    out = []
    for c in {m["coin"] for m in moves if m["t"] > now - WIN}:
        s = signal(c, now - WIN, now, moves)
        if s and not any(n["t"] >= s["t0"] and c in coins_of(n["title"], n.get("monde")) for n in news):
            out.append(dict(s, coin=c))
    return sorted(out, key=lambda s: -abs(s["net"]))[:4]


def price_at(coin, t):
    coin = "BTC" if coin == MONDE else coin     # le marché est mesuré sur le Bitcoin
    k = nexus.get(f"{nexus.BIN}/api/v3/klines?symbol={coin}USDT&interval=5m&startTime={int(t * 1000)}&limit=1")
    if not k or abs(k[0][0] / 1000 - t) > H:
        raise ValueError("pas de prix")
    return float(k[0][1])


def find(hist, e):
    """Le cas déjà enregistré pour cette crypto autour de cette heure."""
    return next((h for h in hist.values() if h["coin"] == e["coin"] and abs(h["t"] - e["t"]) < 6 * H), None)


def track(cards, now):
    """Garde chaque signal, puis note le prix 24 h après la news."""
    try:
        with open(F, encoding="utf-8") as fh:
            hist = json.load(fh)
    except Exception:
        hist = {}
    before = json.dumps(hist, sort_keys=True)
    for e in cards:
        if e["sig"] and not find(hist, e):
            hist.setdefault(f'{e["coin"]}|{e["url"]}', {"coin": e["coin"], "t": e["t"], "sens": 1 if e["sig"]["net"] > 0 else -1})
        h = find(hist, e) if e["sig"] else None
        if h and "title" not in h:     # de quoi relire le cas plus tard, quand le journal aura été vidé
            h.update(title=e["title"], url=e["url"], src=e["src"], net=round(e["sig"]["net"]), av=round(e["t"] - e["sig"]["t0"]))
    todo = [h for h in hist.values() if "ch" not in h and now - h["t"] > 24 * H + 600 and h.get("try", 0) < 5]
    for h in todo[:6]:
        try:
            h["ch"] = round((price_at(h["coin"], h["t"] + 24 * H) / price_at(h["coin"], h["t"]) - 1) * 100, 2)
        except Exception:
            h["try"] = h.get("try", 0) + 1
    if json.dumps(hist, sort_keys=True) != before:
        os.makedirs(os.path.dirname(F), exist_ok=True)
        with open(F + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(hist, fh)
        os.replace(F + ".tmp", F)
    return hist


def data():
    def f():
        now = time.time()
        news, moves = load()
        big = stories(world())
        for s in big:
            s["sig"] = signal(MONDE, s["t"] - WIN, s["t"] - MARGE, moves)
        news = sorted(news + big, key=lambda n: n["t"])
        cards = match(news, moves)
        return {"cards": cards, "silent": silent(news, moves, now), "hist": track(cards, now), "nn": len(news), "nm": len(moves),
                "big": sorted(big, key=lambda s: -s["last"])[:6]}
    return nexus.cached("avantnews", 600, f)["data"] or {"cards": [], "silent": [], "hist": {}, "nn": 0, "nm": 0, "big": []}


# ---------------- affichage ----------------
def _hm(t):
    return datetime.datetime.fromtimestamp(t).strftime("%Hh%M")


def _delay(s):
    return f"{int(s // H)} h" if s >= 2 * H else f"{int(s // 60)} min"


def _pct(x):
    return f"{x:+.1f} %".replace(".", ",")


def _sens(net):
    return ("🟢", "acheté", "up", "#2fd08a") if net > 0 else ("🔴", "vendu", "dn", "#ff5c6c")


def _after(e, hist):
    h = find(hist, e) or {}
    if "ch" not in h:
        return "⏳ Résultat 24 h après la news" if time.time() - e["t"] < 25 * H else "Prix 24 h après indisponible"
    ok = h["ch"] * h["sens"] > 0
    return f'{"✅" if ok else "❌"} 24 h après : <b>{_pct(h["ch"])}</b> · {"les baleines avaient vu juste" if ok else "les baleines se sont trompées"}'


def _ico(c, n):
    return "🌍" if c == MONDE else baleines.icon(c, n)


def _nom(c):
    return "Tout le marché" if c == MONDE else esc(c)


def monde_card(big):
    rows = ""
    for s in big:
        g = s["sig"]
        if g:
            dot, verb, cls, _ = _sens(g["net"])
            tag = f'{dot} <b class={cls}>{baleines.money(abs(g["net"]))}</b> {verb}s avant'
        else:
            tag = "😴 rien d’inhabituel avant"
        rows += (f'<div class=hot><div><a href="{esc(s["url"])}" target=_blank rel=noopener style="color:#e6edf3">{esc(s["title"])}</a>'
                 f'<div class=sub>{esc(baleines._when(s["t"]))} · {s["nb"]} rédactions</div><div style="font-size:14px">{tag}</div></div></div>')
    return ('<div class=card style="border-left:5px solid #4f9bd9"><div class=t>🌍 Les grandes infos mondiales</div>'
            + (rows or '<div class=line>⏳ Lecture des infos en cours.</div>') + '</div>')


def _signal_card(e, hist):
    s = e["sig"]
    dot, verb, cls, col = _sens(s["net"])
    more = f' <span class=sub>+ {e["more"]} autre(s) dans les 6 h</span>' if e["more"] else ""
    step = lambda ico, when, txt: (f'<div style="display:flex;gap:10px;margin:8px 0"><span style="font-size:20px">{ico}</span>'
                                   f'<div><div class=sub>{when}</div><div>{txt}</div></div></div>')
    return (f'<div class=card style="border-left:5px solid {col}"><div class=t>{_ico(e["coin"], 24)} {_nom(e["coin"])} · {dot} {verb} avant la news</div>'
            + step("🐋", f'{esc(baleines._when(s["t0"]))} · {_delay(e["t"] - s["t0"])} avant',
                   f'<b class={cls}>{baleines.money(abs(s["net"]))}</b> {verb}s en net<div class=sub>Le plus gros : {esc(s["top"])} ({baleines.money(s["topusd"])})</div>')
            + step("📰", f'{esc(baleines._when(e["t"]))} · {esc(e["src"])}',
                   f'<a href="{esc(e["url"])}" target=_blank rel=noopener style="color:#e6edf3">{esc(e["title"])}</a>{more}')
            + f'<div class=line>{_after(e, hist)}</div></div>')


def passe():
    """Fouille du passé faite une fois (30/12/2026) : cas retrouvés après coup, avec leur bilan honnête."""
    try:
        with open(PASSE, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def _hist_row(h):
    dot, verb, cls, _ = _sens(h["net"])
    d = datetime.datetime.fromtimestamp(h["t"]).strftime("%d/%m %Hh%M")
    lien = f'<a href="{esc(h["url"])}" target=_blank rel=noopener style="color:#e6edf3">{esc(h["title"])}</a>' if h.get("url") else f'<div>{esc(h["title"])}</div>'
    if "ch" in h:
        ok = h["ch"] * h["net"] > 0
        res = f'{"✅" if ok else "❌"} 24 h après : <b>{_pct(h["ch"])}</b>'
    else:
        res = "⏳ résultat 24 h après la news"
    return (f'<div class=hot><div style="width:100%"><div class=sub>{d} · {_nom(h["coin"])}</div>'
            f'{lien}<div style="font-size:14px">{dot} <b class={cls}>{baleines.money(abs(h["net"]))}</b> {verb}s, {_delay(h["av"])} avant</div>'
            f'<div style="font-size:14px">{res}</div></div></div>')


def historique(hist):
    """📜 Tout ce qui a été relevé, du plus récent au plus ancien : cas suivis par le site puis fouille du passé."""
    p = passe()
    mine = sorted((h for h in hist.values() if h.get("title")), key=lambda h: -h["t"])
    rows = "".join(_hist_row(h) for h in mine[:60])
    out = ('<div class=card style="border-left:5px solid #a78bfa"><div class=t>📜 Historique</div>'
           + (f'<details><summary><b>{len(mine)} cas relevé(s) par le site</b> <span class=more>Voir ▾</span></summary>{rows}</details>' if mine
              else '<div class=line>Le site garde chaque cas à partir de maintenant.</div>'))
    if p.get("cas"):
        out += (f'<div class=line style="margin-top:10px"><b>🔎 Fouille du passé</b> · {esc(p["periode"])}</div>'
                + "".join(f'<div class=line>{esc(x)}</div>' for x in p["bilan"])
                + f'<details><summary><b>{len(p["cas"])} cas retrouvés</b> <span class=more>Voir ▾</span></summary>'
                + "".join(_hist_row(h) for h in p["cas"]) + '</details>')
    return out + '</div>'


def score(hist):
    done = [h for h in hist.values() if "ch" in h]
    ok = sum(1 for h in done if h["ch"] * h["sens"] > 0)
    if len(done) < ASSEZ:
        return f'<div class=line>⏳ <b>Trop tôt pour le dire.</b> {len(done)} cas vérifié(s) sur les {ASSEZ} nécessaires.</div>'
    p = round(100 * ok / len(done))
    txt = "Mieux que le hasard pour l’instant." if p >= 65 else "Moins bien que le hasard." if p < 45 else "Pas mieux que pile ou face : ne t’y fie pas."
    return f'<div class=big>{p} %</div><div class=line>{ok} fois sur {len(done)}, le prix est allé dans le sens des baleines. <b>{txt}</b></div>'


def page():
    import qg2, qg
    d = data()
    now = time.time()
    week = [e for e in d["cards"] if e["t"] > now - 7 * 86400][::-1]
    sig, none = [e for e in week if e["sig"]], [e for e in week if not e["sig"]]
    if not d["nn"] or not d["nm"]:
        what = "news" if not d["nn"] else "mouvements de baleines"
        head = f'<div class=big style="font-size:22px">⏳ Pas encore de {what} à croiser</div>'
    else:
        head = (f'<div class=big>{len(sig)} sur {len(week)}</div><div class=line>Sur {len(week)} news de la semaine, '
                f'l’argent avait bougé avant <b>{len(sig)} fois</b>.</div>')
    guide = ('<div class=line style="margin-top:10px">🟢 Les baleines ont <b>acheté</b> avant la news</div>'
             '<div class=line>🔴 Les baleines ont <b>vendu</b> avant la news</div>'
             '<div class=line>👀 L’argent bouge, <b>pas encore de news</b></div>')
    top = f'<div class=card><div class=t>L’argent a-t-il bougé avant ?</div>{head}{guide}</div>'
    rows = ""
    for s in d["silent"]:
        dot, verb, cls, _ = _sens(s["net"])
        rows += (f'<div class=hot>{baleines.icon(s["coin"], 28)}<div><b>{esc(s["coin"])}</b> {dot} {verb}<div class=sub>depuis {_hm(s["t0"])} · {esc(s["top"])}</div></div>'
                 f'<div class=r><b class={cls}>{baleines.money(abs(s["net"]))}</b></div></div>')
    watch = ('<div class=card style="border-left:5px solid #e0a030"><div class=t>👀 En ce moment, sans news</div>'
             + (rows or '<div class=line>😌 Rien d’inhabituel ces 12 dernières heures.</div>') + '</div>')
    cards = "".join(_signal_card(e, d["hist"]) for e in sig[:12]) or '<div class=card>Aucun cas cette semaine.</div>'
    rest = ""
    if none:
        rest = (f'<details class=card><summary><b>😴 {len(none)} news sans mouvement avant</b> <span class=more>Voir ▾</span></summary>' + "".join(
            f'<div class=line style="font-size:14px"><b>{_nom(e["coin"])}</b> · <a href="{esc(e["url"])}" target=_blank rel=noopener>{esc(e["title"])}</a> '
            f'<span class=sub>{esc(baleines._when(e["t"]))}</span></div>' for e in none[:25]) + '</details>')
    method = ('<details class=card><summary><b>❓ Comment c’est calculé</b> <span class=more>Voir ▾</span></summary>'
              '<div class=line>Je regarde les 12 h avant chaque news. Je garde un cas s’il y a au moins 2 M$ nets et 2 fois plus d’argent que d’habitude sur cette crypto.</div>'
              '<div class=line>Baleines suivies : World Liberty (Trump), top traders Hyperliquid, gros dépôts et retraits de Bitcoin sur Binance et Bitfinex. Les autres sont invisibles ici.</div>'
              '<div class=line>Une info mondiale est gardée si au moins 3 rédactions en parlent (France 24, Le Monde, Franceinfo, RFI, Euronews, BFM, Le Figaro). Elle est comparée à toutes les baleines ensemble, et le résultat est mesuré sur le Bitcoin.</div>'
              '<div class=line>⚠️ Un mouvement juste avant une news peut être un hasard. Ce n’est pas une preuve que quelqu’un savait.</div></details>')
    lab = lambda t: f'<div class=day>{t}</div>'
    return qg2.D.shell('<h1>🕵️ Avant la news</h1>' + qg.tabs("avant") + baleines.CSS + top + watch + _suiveur() + monde_card(d["big"]) + lab("🎯 L’argent a bougé avant") + cards + rest + historique(d["hist"])
                       + f'<div class=card><div class=t>🧪 Est-ce que ça marche vraiment ?</div>{score(d["hist"])}</div>' + method, refresh=600)


def _suiveur():
    try:
        import suiveur
        return suiveur.card()
    except Exception:
        return ""


def button():
    """Gros bouton en haut du Radar."""
    try:
        d = data()
        n = sum(1 for e in d["cards"] if e["sig"] and e["t"] > time.time() - 86400)
        txt = f'{n} cas depuis 24 h' if n else f'{len(d["silent"])} crypto(s) à surveiller' if d["silent"] else 'rien de spécial aujourd’hui'
    except Exception:
        txt = "ouvrir"
    return f'<a class=histbtn href="/?t=avant">🕵️ Avant la news · {txt}</a>'
