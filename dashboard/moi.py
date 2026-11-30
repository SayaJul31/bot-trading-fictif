"""Onglet « Pour moi » de Market Nexus : la liste de suivi de Julien (registre radar), en direct.
Sources : Binance / OKX (crypto), Yahoo Finance (actions, ETF), RSS Yahoo / CoinDesk / Cointelegraph (actus)."""
import os, re, time, json, datetime, html as _h, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
import nexus
from nexus import get, cached, wrap, BIN, OKX

HERE = os.path.dirname(os.path.abspath(__file__))
THEMES = [("CMAJ", "₿ Grandes cryptos"), ("SEMI", "🧠 Semi-conducteurs & puces IA"), ("CLOUD", "☁️ Cloud, logiciels & IA"),
          ("ENER", "⚡ Énergie, nucléaire & électrification"), ("DEF", "🛡️ Défense, aéro & spatial"), ("SANTE", "💊 Santé"),
          ("AUTRE", "🎮 Autres actions"), ("CDEFI", "🏦 Crypto DeFi"), ("CIA", "🤖 Crypto IA & calcul"),
          ("CORA", "🔗 Crypto oracles & interop"), ("CL1", "⛓️ Crypto blockchains (L1/L2)")]


ALIAS = {"fr0011871110": "pust", "ie0002y8cx98": "wdef", "ie000i8krll9": "semi", "ie000j80jtl1": "grid", "ie000m7v94e1": "nucl",
         "ie000ndwfga5": "urnu", "ie000w1s2pt6": "euvl", "ie000yu9k6k2": "jedi", "ie00b3wjkg14": "iuit", "ie00b53szb19": "cndx",
         "ie00bd1f4n50": "iumo", "ie00bm67hk77": "xdwh", "ie00bwbxm948": "zpdt", "ie00byzk4552": "rbot", "lu1834986900": "lhtc",
         "lu1900066033": "chip", "lu2023678282": "unic", "lu3038520774": "defs", "lu3047998896": "guard"}


def load_wl():
    out = []
    for line in open(os.path.join(HERE, "wl.txt"), encoding="utf-8"):
        p = line.rstrip("\n").split("|")
        if len(p) < 12:
            continue
        cats = []
        for c in p[11].split(";"):
            m = re.match(r"(\d{2})/(\d{2})/(\d{4}):(.+)", c.strip())
            if m:
                cats.append({"d": f"{m[3]}-{m[2]}-{m[1]}", "t": m[4]})
        out.append(dict(id=p[0], label=p[1], name=p[2], theme=p[3], src=p[4], env=p[5], pocket=p[6], signal=p[7],
                        lo=float(p[8]) if p[8] else None, hi=float(p[9]) if p[9] else None, zone=p[10], cats=cats))
    try:
        import actions
        live = actions.live_radar()
    except Exception:
        live = None
    if isinstance(live, dict) and live.get("assets"):
        idx = {a["id"]: a for a in out}
        SIG = {"suivre": "s", "etudier": "e", "risque": "r"}
        for x in live["assets"]:
            k = re.sub(r"[^a-z0-9]", "", str(x.get("id") or x.get("ticker") or "").lower())
            k = ALIAS.get(k, k)
            if not k:
                continue
            a = idx.get(k)
            if a is None:
                env = x.get("envelope") or ""
                sec = (x.get("sector") or "").lower()
                if env == "Crypto":
                    th = "CDEFI" if re.search("defi|prêt|échange|dex|staking", sec) else "CIA" if re.search("ia|depin|gpu", sec) else "CORA" if re.search("oracle|interop", sec) else "CL1"
                    src = "b:" + str(x.get("ticker", "")).upper()
                else:
                    th = ("SEMI" if re.search("semi|puce|mémoire|photon|optique", sec) else "CLOUD" if re.search("cloud|logiciel|ia|data|cyber|fintech", sec)
                          else "ENER" if re.search("énergie|nucl|électr|uranium|réseau", sec) else "DEF" if re.search("défense|aéro|spatial", sec)
                          else "SANTE" if re.search("santé|pharma|biotech", sec) else "AUTRE")
                    src = "y:" + x["yahoo"] if x.get("yahoo") else "-"
                a = dict(id=k, label=x.get("ticker", k), name=x.get("name", k), theme=th, src=src, env=env or "-",
                         pocket="c" if x.get("pocket") == "coeur" else "s", signal="s", lo=None, hi=None, zone="", cats=[])
                out.append(a)
                idx[k] = a
            a["signal"] = SIG.get(x.get("signal"), a["signal"])
            ez = x.get("entryZone") or ""
            if ez and not re.match(r"^(n\.?d|n\.?a|aucune|pas )", ez.strip().lower()):
                a["zone"] = ez[:90]
            if isinstance(x.get("entry_lo"), (int, float)) and isinstance(x.get("entry_hi"), (int, float)):
                a["lo"], a["hi"] = float(x["entry_lo"]), float(x["entry_hi"])
            cats = [c for c in (x.get("catalysts") or []) if isinstance(c, dict) and re.match(r"\d{4}-\d{2}-\d{2}", str(c.get("date", "")))]
            if cats:
                a["cats"] = [{"d": c["date"][:10], "t": str(c.get("text", ""))[:80]} for c in cats]
    return out


def _yahoo(sym):
    j = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{nexus.urllib.parse.quote(sym)}?range=3mo&interval=1d")
    r = j["chart"]["result"][0]
    m = r["meta"]
    cl = [c for c in r["indicators"]["quote"][0]["close"] if c is not None]
    px = m.get("regularMarketPrice") or cl[-1]
    pct = lambda n: (px / cl[-n - 1] - 1) * 100 if len(cl) > n else None
    prev = cl[-2] if len(cl) >= 2 else None
    return {"p": px, "c1": (px / prev - 1) * 100 if prev else None, "c7": pct(5), "c30": pct(21),
            "hi": m.get("fiftyTwoWeekHigh"), "lo": m.get("fiftyTwoWeekLow"), "cur": m.get("currency", ""), "t": m.get("regularMarketTime")}


def _binance_hist(base):
    k = get(f"{BIN}/api/v3/klines?symbol={base}USDT&interval=1d&limit=365")
    cl = [float(x[4]) for x in k]
    return {"hi": max(float(x[2]) for x in k), "lo": min(float(x[3]) for x in k),
            "c7": (cl[-1] / cl[-8] - 1) * 100 if len(cl) > 8 else None, "c30": (cl[-1] / cl[-31] - 1) * 100 if len(cl) > 31 else None, "ref": cl[-1]}


def _okx(base):
    t = get(f"{OKX}/api/v5/market/ticker?instId={base}-USDT")["data"][0]
    k = get(f"{OKX}/api/v5/market/candles?instId={base}-USDT&bar=1D&limit=300")["data"]  # plus recent d'abord
    cl = [float(x[4]) for x in k]
    px = float(t["last"])
    return {"p": px, "c1": (px / float(t["open24h"]) - 1) * 100, "c7": (px / cl[7] - 1) * 100 if len(cl) > 7 else None,
            "c30": (px / cl[30] - 1) * 100 if len(cl) > 30 else None, "hi": max(float(x[2]) for x in k), "lo": min(float(x[3]) for x in k),
            "cur": "USD", "t": time.time()}


def quotes():
    wl = load_wl()
    out = {}
    t24 = {x["symbol"]: x for x in get(BIN + "/api/v3/ticker/24hr")}
    cg = {}
    ids = [a["src"][2:] for a in wl if a["src"].startswith("g:")]
    if ids:
        try:
            for x in get("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&ids=" + ",".join(ids) + "&price_change_percentage=24h,7d,30d"):
                cg[x["id"]] = {"p": x["current_price"], "c1": x.get("price_change_percentage_24h_in_currency"), "c7": x.get("price_change_percentage_7d_in_currency"),
                               "c30": x.get("price_change_percentage_30d_in_currency"), "hi": None, "lo": None, "cur": "USD", "t": time.time()}
        except Exception:
            pass

    def one(a):
        kind, _, sym = a["src"].partition(":")
        try:
            if kind == "b":
                x = t24.get(sym + "USDT")
                if not x:
                    return a["id"], None
                hcache = cached("hist:" + sym, 6 * 3600, lambda: _binance_hist(sym))
                h = hcache["data"] or {}
                px = float(x["lastPrice"])
                adj = px / h["ref"] if h.get("ref") else 1  # c7/c30 recales sur le prix actuel
                return a["id"], {"p": px, "c1": float(x["priceChangePercent"]),
                                 "c7": ((1 + h["c7"] / 100) * adj - 1) * 100 if h.get("c7") is not None else None,
                                 "c30": ((1 + h["c30"] / 100) * adj - 1) * 100 if h.get("c30") is not None else None,
                                 "hi": max(h.get("hi") or 0, px) or None, "lo": min(h.get("lo") or px, px), "cur": "USD", "t": x["closeTime"] / 1000}
            if kind == "o":
                return a["id"], _okx(sym)
            if kind == "g":
                return a["id"], cg.get(sym)
            if kind == "y":
                return a["id"], _yahoo(sym)
        except Exception:
            pass
        return a["id"], None
    with ThreadPoolExecutor(6) as ex:
        for k, v in ex.map(one, wl):
            out[k] = v
    return out


def dca_hint():
    g = cached("crypto", 300, nexus.crypto_global)["data"] or {}
    m = cached("markets", 120, nexus.markets)["data"] or []
    fg = (g.get("fng") or [{}])[0].get("v")
    vix = next((x.get("price") for x in m if x.get("sym") == "^VIX" and not x.get("err")), None)
    out = {"fng": fg, "vix": vix}
    if fg is None:
        out.update(col="mut", txt="Indice de peur crypto indisponible pour le moment.")
    elif fg <= 25:
        out.update(col="g", txt=f"🟢 Peur extrême sur la crypto ({fg}/100). C'est le type de moment où ta stratégie « acheter la peur » prévoit une tranche de DCA, fractionnée. Le prix peut encore baisser.")
    elif fg <= 45:
        out.update(col="o", txt=f"🟡 Le marché crypto a peur ({fg}/100). DCA normal, sans renfort particulier.")
    elif fg < 75:
        out.update(col="b", txt=f"⚪ Marché crypto neutre ({fg}/100). DCA normal.")
    else:
        out.update(col="r", txt=f"🔴 Euphorie ({fg}/100). Historiquement mauvais moment pour renforcer : garde ton DCA de base, pas plus.")
    if vix is not None:
        out["txt2"] = (f"Actions : VIX à {vix:.1f}, " + ("forte peur, ta règle prévoit de regarder tes meilleures actions pour renforcer." if vix > 25
                       else "nervosité modérée." if vix > 18 else "marché calme."))
    return out


def moi():
    wl = load_wl()
    c = cached("moi:quotes", 300, quotes)
    q = c["data"] or {}
    today = datetime.date.today()
    assets, watch, agenda = [], [], []
    for a in wl:
        x = q.get(a["id"])
        row = dict(a, q=x)
        if x and x.get("hi"):
            row["dd"] = (x["p"] / x["hi"] - 1) * 100
        assets.append(row)
        for ev in a["cats"]:
            d = datetime.date.fromisoformat(ev["d"])
            if 0 <= (d - today).days <= 45:
                agenda.append({"d": ev["d"], "t": ev["t"], "label": a["label"], "in": (d - today).days})
        if not x:
            continue
        p, why = x["p"], []
        crypto = a["env"] == "Crypto"
        etf = a["name"].startswith("ETF")
        if a["lo"] is not None and a["hi"] is not None:
            if p <= a["hi"] * 1.01 and p >= a["lo"] * 0.97:
                why.append(("g", f"🎯 Dans sa zone repérée ({a['zone']})"))
            elif p < a["lo"] * 0.97:
                why.append(("o", f"⬇️ Passé sous sa zone ({a['zone']}) : vérifier que la thèse tient"))
            elif p <= a["hi"] * 1.05:
                why.append(("b", f"👀 À {(p / a['hi'] - 1) * 100:.1f} % de sa zone ({a['zone']})"))
        lim = 8 if crypto else 3 if etf else 5
        if x.get("c1") is not None and abs(x["c1"]) >= lim:
            why.append(("g" if x["c1"] > 0 else "r", f"{'🚀' if x['c1'] > 0 else '🪂'} {x['c1']:+.1f} % sur la journée"))
        if x.get("lo") and p <= x["lo"] * 1.03:
            why.append(("r", "📉 Proche de son plus bas sur 1 an"))
        if a["signal"] == "e":
            why.append(("g", "📂 Dossier « étudier » dans ton radar"))
        for ev in a["cats"]:
            dd = (datetime.date.fromisoformat(ev["d"]) - today).days
            if 0 <= dd <= 3:
                why.append(("b", f"📅 {ev['t']} {'aujourd' + chr(39) + 'hui' if dd == 0 else 'dans ' + str(dd) + ' j'}"))
        if why:
            watch.append({"id": a["id"], "label": a["label"], "name": a["name"], "src": a["src"], "q": x, "why": why})
    try:
        for x in json.load(open(os.path.expanduser("~/veille-data/sorties.json"), encoding="utf-8")):
            dd = (datetime.date.fromisoformat(x["date"]) - today).days
            if 0 <= dd <= 60:
                agenda.append({"d": x["date"], "t": ("⌚ " if x["kind"] == "montre" else "👟 ") + x["title"], "label": x["kind"], "in": dd, "url": x["url"]})
    except Exception:
        pass
    rank = {"g": 0, "o": 1, "r": 2, "b": 3}
    watch.sort(key=lambda w: min(rank[c] for c, _ in w["why"]))
    agenda.sort(key=lambda e: e["d"])
    return {"assets": assets, "themes": THEMES, "watch": watch, "agenda": agenda, "dca": dca_hint(), "quotes_at": c["at"], "quotes_err": c["err"]}


def _rss(url):
    r = nexus.urllib.request.urlopen(nexus.urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=15)
    root = ET.fromstring(r.read())
    out = []
    for it in root.iter("item"):
        g = lambda k: (it.findtext(k) or "").strip()
        try:
            ts = datetime.datetime.strptime(g("pubDate")[:25], "%a, %d %b %Y %H:%M:%S").replace(tzinfo=datetime.timezone.utc).timestamp()
        except Exception:
            ts = 0
        out.append({"title": _h.unescape(g("title")), "url": g("link"), "t": ts})
    return out


def news():
    wl = load_wl()
    items, seen = [], set()
    stocks = [a for a in wl if a["src"].startswith("y:") and not a["name"].startswith("ETF")]
    for i in range(0, len(stocks), 12):
        batch = stocks[i:i + 12]
        try:
            res = _rss("https://feeds.finance.yahoo.com/rss/2.0/headline?s=" + ",".join(a["src"][2:] for a in batch) + "&region=US&lang=en-US")
        except Exception:
            continue
        for n in res:
            tl = n["title"].lower()
            tags = [a["label"] for a in stocks if re.search(r"\b" + re.escape(a["name"].split(" (")[0]) + r"\b", n["title"], re.I)
                    or (len(a["label"]) >= 2 and re.search(r"\b" + re.escape(a["label"]) + r"\b", n["title"]))]
            if not tags or n["url"] in seen:
                continue
            seen.add(n["url"])
            items.append(dict(n, tags=tags, src="Yahoo Finance"))
    cryptos = [a for a in wl if a["env"] == "Crypto"]
    for url, src in (("https://www.coindesk.com/arc/outboundfeeds/rss/", "CoinDesk"), ("https://cointelegraph.com/rss", "Cointelegraph")):
        try:
            res = _rss(url)
        except Exception:
            continue
        for n in res:
            tl = n["title"]
            tags = [a["label"] for a in cryptos if re.search(r"\b(" + re.escape(a["label"]) + r"|" + re.escape(a["name"].split(" (")[0]) + r")\b", tl, re.I)]
            if tags and n["url"] not in seen:
                seen.add(n["url"])
                items.append(dict(n, tags=tags, src=src))
    items = [n for n in items if n["t"] > time.time() - 3 * 86400]
    items.sort(key=lambda n: -n["t"])
    return items[:60]


def handle(name):
    if name == "moi":
        c = cached("moi", 60, moi)
        return wrap(c, "Binance, OKX, Yahoo Finance · liste = ton registre radar (29/11)", 300)
    if name == "moinews":
        c = cached("moinews", 1200, news)
        return wrap(c, "Yahoo Finance, CoinDesk, Cointelegraph (RSS)", 1200)
    return None
