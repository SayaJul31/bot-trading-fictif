"""MARKET NEXUS (version perso) : API serveur du terminal. Bibliotheque standard uniquement.
Chaque reponse porte sa source et son heure (src, at). Aucune donnee inventee : en cas d'echec -> erreur affichee."""
import os, json, time, re, csv, calendar as _cal, threading, urllib.request, urllib.parse, subprocess, statistics, sys
from concurrent.futures import ThreadPoolExecutor

H = os.path.expanduser("~")
LIVE = os.environ.get("QA_DATA", H + "/live-data")
FAST = H + "/fastbots"
ALOG = H + "/alertes-data/log.jsonl"
QA_CODE = H + "/bot-trading-fictif/quantum"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
BIN = "https://data-api.binance.vision"
FAPI = "https://fapi.binance.com"
OKX = "https://www.okx.com"
_cache, _lock = {}, threading.Lock()
STABLES = {"USDC", "FDUSD", "TUSD", "USDP", "DAI", "EUR", "USD1", "BUSD", "AEUR", "XUSD", "USDE", "PAXG", "RLUSD"}


def get(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"} if "yahoo.com" in url else UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def cached(key, ttl, fn):
    now = time.time()
    with _lock:
        c = _cache.get(key)
        if c and now - c["at"] < ttl:
            return c
    try:
        data = fn()
        c = {"at": time.time(), "data": data, "err": ""}
    except Exception as e:
        old = _cache.get(key)
        if old:  # on garde l'ancienne valeur mais on la marque comme ancienne
            return dict(old, err=f"mise a jour impossible ({type(e).__name__}), donnee du {time.strftime('%H:%M', time.localtime(old['at']))}")
        c = {"at": time.time(), "data": None, "err": f"source indisponible ({type(e).__name__})"}
    with _lock:
        _cache[key] = c
    return c


def wrap(c, src, ttl):
    return {"src": src, "at": c["at"], "ttl": ttl, "err": c.get("err", ""), "data": c["data"]}


# ---------------- Marches mondiaux (Yahoo) ----------------
YSYMS = [("^GSPC", "S&P 500", "indice"), ("^IXIC", "Nasdaq", "indice"), ("^DJI", "Dow Jones", "indice"), ("^FCHI", "CAC 40", "indice"),
         ("^GDAXI", "DAX", "indice"), ("^STOXX50E", "Euro Stoxx 50", "indice"), ("^N225", "Nikkei", "indice"), ("^HSI", "Hang Seng", "indice"),
         ("^VIX", "VIX (peur actions)", "vol"), ("^TNX", "Taux US 10 ans", "taux"), ("DX-Y.NYB", "Dollar index", "fx"),
         ("EURUSD=X", "EUR/USD", "fx"), ("GC=F", "Or", "mat"), ("SI=F", "Argent", "mat"), ("CL=F", "Pétrole WTI", "mat"),
         ("BZ=F", "Pétrole Brent", "mat"), ("NG=F", "Gaz naturel", "mat"), ("HG=F", "Cuivre", "mat")]


def yahoo_quote(sym):
    j = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=5d&interval=1d")
    r = j["chart"]["result"][0]
    m = r["meta"]
    closes = [c for c in r["indicators"]["quote"][0]["close"] if c is not None]
    price = m.get("regularMarketPrice") or closes[-1]
    prev = closes[-2] if len(closes) >= 2 else m.get("chartPreviousClose")
    return {"price": price, "chg": (price / prev - 1) * 100 if prev else None, "time": m.get("regularMarketTime"),
            "cur": m.get("currency", "")}


def markets():
    def one(t):
        s, n, k = t
        try:
            q = yahoo_quote(s)
            return dict(q, sym=s, name=n, kind=k)
        except Exception:
            return dict(sym=s, name=n, kind=k, err=True)
    with ThreadPoolExecutor(6) as ex:
        return list(ex.map(one, YSYMS))


# ---------------- Crypto ----------------
def crypto_global():
    out = {}
    try:
        g = get("https://api.coingecko.com/api/v3/global")["data"]
        out.update(mcap=g["total_market_cap"]["usd"], mcap_chg=g.get("market_cap_change_percentage_24h_usd"),
                   btc_dom=g["market_cap_percentage"].get("btc"), eth_dom=g["market_cap_percentage"].get("eth"),
                   stable_dom=sum(g["market_cap_percentage"].get(k, 0) for k in ("usdt", "usdc", "dai", "usde")),
                   vol=g["total_volume"]["usd"])
    except Exception:
        out["err_cg"] = True
    try:
        f = get("https://api.alternative.me/fng/?limit=8")["data"]
        out["fng"] = [{"v": int(x["value"]), "lbl": x["value_classification"], "t": int(x["timestamp"])} for x in f]
    except Exception:
        out["err_fng"] = True
    if out.get("err_cg") and out.get("err_fng"):
        raise RuntimeError("aucune source")
    return out


def heatmap():
    j = get("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=100&page=1"
            "&price_change_percentage=1h,24h,7d")
    return [{"s": x["symbol"].upper(), "n": x["name"], "p": x["current_price"], "mc": x["market_cap"] or 0,
             "c1": x.get("price_change_percentage_1h_in_currency"), "c24": x.get("price_change_percentage_24h_in_currency"),
             "c7": x.get("price_change_percentage_7d_in_currency"), "v": x.get("total_volume")}
            for x in j if x["symbol"].upper() not in STABLES and x["symbol"].upper() not in ("USDT", "STETH", "WSTETH", "WBTC", "WETH", "WEETH", "CBBTC")]


DERIV_SYMS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "BNBUSDT", "DOGEUSDT", "HYPEUSDT", "SUIUSDT", "TAOUSDT", "ADAUSDT"]


def derivatives():
    rows, src = [], "Binance Futures"
    try:
        prem = {x["symbol"]: x for x in get(FAPI + "/fapi/v1/premiumIndex")}

        def one(s):
            r = {"sym": s.replace("USDT", "")}
            p = prem.get(s)
            if not p:
                return None
            r["funding"] = float(p["lastFundingRate"]) * 100
            r["mark"] = float(p["markPrice"])
            try:
                oi = get(f"{FAPI}/fapi/v1/openInterest?symbol={s}")
                r["oi_usd"] = float(oi["openInterest"]) * r["mark"]
                h = get(f"{FAPI}/futures/data/openInterestHist?symbol={s}&period=1h&limit=25")
                if len(h) >= 25:
                    r["oi_chg24"] = (float(h[-1]["sumOpenInterestValue"]) / float(h[0]["sumOpenInterestValue"]) - 1) * 100
                ls = get(f"{FAPI}/futures/data/globalLongShortAccountRatio?symbol={s}&period=1h&limit=1")
                if ls:
                    r["long_pct"] = float(ls[-1]["longAccount"]) * 100
            except Exception:
                pass
            return r
        with ThreadPoolExecutor(5) as ex:
            rows = [r for r in ex.map(one, DERIV_SYMS) if r]
    except Exception:
        src = "OKX (Binance Futures indisponible)"
        for s in DERIV_SYMS[:8]:
            try:
                inst = s.replace("USDT", "") + "-USDT-SWAP"
                f = get(f"{OKX}/api/v5/public/funding-rate?instId={inst}")["data"][0]
                oi = get(f"{OKX}/api/v5/public/open-interest?instType=SWAP&instId={inst}")["data"][0]
                rows.append({"sym": s.replace("USDT", ""), "funding": float(f["fundingRate"]) * 100, "oi_usd": float(oi.get("oiUsd") or 0)})
            except Exception:
                pass
    if not rows:
        raise RuntimeError("vide")
    return {"rows": rows, "src": src}


def liquidations():
    """Liquidations reelles observees sur OKX (endpoint public), derniere heure et 24 h."""
    now = time.time() * 1000
    out = []
    for u in ("BTC-USDT", "ETH-USDT", "SOL-USDT", "XRP-USDT", "DOGE-USDT"):
        try:
            j = get(f"{OKX}/api/v5/public/liquidation-orders?instType=SWAP&uly={u}&state=filled&limit=100")
            ctv = {"BTC-USDT": 0.01, "ETH-USDT": 0.1, "SOL-USDT": 1, "XRP-USDT": 100, "DOGE-USDT": 1000}[u]
            L1 = S1 = L24 = S24 = 0.0
            oldest = now
            for d in j.get("data", []):
                for x in d.get("details", []):
                    t = float(x["ts"])
                    oldest = min(oldest, t)
                    usd = float(x["sz"]) * ctv * float(x["bkPx"])
                    long_liq = x.get("posSide") == "long" or (x.get("posSide") == "net" and x.get("side") == "sell")
                    if now - t < 3600e3:
                        if long_liq: L1 += usd
                        else: S1 += usd
                    if now - t < 86400e3:
                        if long_liq: L24 += usd
                        else: S24 += usd
            out.append({"sym": u.split("-")[0], "long1h": L1, "short1h": S1, "long24": L24, "short24": S24,
                        "window_h": round((now - oldest) / 3600e3, 1)})
        except Exception:
            out.append({"sym": u.split("-")[0], "err": True})
    return out


# ---------------- Graphiques ----------------
TF_BIN = {"5m": "5m", "15m": "15m", "1h": "1h", "4h": "4h", "1d": "1d", "1w": "1w"}
TF_Y = {"5m": ("5d", "5m"), "15m": ("1mo", "15m"), "1h": ("3mo", "60m"), "4h": ("6mo", "60m"), "1d": ("5y", "1d"), "1w": ("10y", "1wk")}


def klines(sym, tf):
    sym = sym.upper().strip()
    if re.fullmatch(r"[A-Z0-9]{2,15}", sym) and not sym.endswith("USDT"):
        bsym = sym + "USDT"
    else:
        bsym = sym
    if re.fullmatch(r"[A-Z0-9]{2,15}USDT", bsym):
        try:
            k = get(f"{BIN}/api/v3/klines?symbol={bsym}&interval={TF_BIN.get(tf, '1h')}&limit=1000")
            return {"sym": bsym, "src": "Binance", "c": [[int(x[0] / 1000), float(x[1]), float(x[2]), float(x[3]), float(x[4]), float(x[7])] for x in k]}
        except Exception:
            if sym.endswith("USDT"):
                raise
    rng, itv = TF_Y.get(tf, ("3mo", "60m"))
    j = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range={rng}&interval={itv}")
    r = j["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    c = [[t, o, h, l, cl, v or 0] for t, o, h, l, cl, v in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"], q["volume"])
         if None not in (o, h, l, cl)]
    if tf == "4h":
        agg = []
        for x in c:
            if agg and x[0] // 14400 == agg[-1][0] // 14400:
                a = agg[-1]; a[2] = max(a[2], x[2]); a[3] = min(a[3], x[3]); a[4] = x[4]; a[5] += x[5]
            else:
                agg.append(list(x))
        c = agg
    return {"sym": sym, "src": "Yahoo Finance (différé possible)", "c": c, "cur": r["meta"].get("currency", "")}


def bot_trades(sym):
    """Trades de tous les bots (fictifs) sur cette crypto, pour les dessiner sur le graphique."""
    base = re.sub(r"USDT$", "", sym.upper())
    out = []
    names = {"state.json": "Bot principal", "state_memes.json": "Memes", "state_memes_v2.json": "Memes V2", "state_memes_safe.json": "Memes sécurisé",
             "state_zl1h.json": "ZL 1h", "state_zl4h.json": "ZL 4h", "state_momentum.json": "Momentum", "state_narratifs.json": "Narratifs",
             "state_vol4h.json": "Volume 4h", "state_volume.json": "Volume", "state_cassure.json": "Cassure", "state_copy.json": "Copy",
             "state_flux20.json": "Flux 2.0", "state_flux25.json": "Flux 2.5", "state_majors.json": "Majors", "state_trois.json": "Trois"}
    for f, n in names.items():
        try:
            st = json.load(open(os.path.join(FAST, f), encoding="utf-8"))
        except Exception:
            continue
        for t in st.get("trades", [])[-400:]:
            s = re.sub(r"USDT$", "", str(t.get("sym", "")).upper())
            if s != base:
                continue
            try:
                ts = _cal.timegm(time.strptime(t["day"][:16], "%Y-%m-%d %H:%M"))
            except Exception:
                continue
            out.append({"t": ts, "side": t.get("side", ""), "bot": n, "pnl": t.get("pnl"), "why": t.get("why", "")})
    try:
        for r in csv.reader(open(LIVE + "/qa_journal.csv", encoding="utf-8")):
            if len(r) > 3 and r[1] not in ("REGIME", "action") and re.sub(r"USDT$", "", r[3].upper()) == base:
                ts = _cal.timegm(time.strptime(r[0][:19], "%Y-%m-%d %H:%M:%S"))
                out.append({"t": ts, "side": r[1], "bot": "Quantum Alpha (" + r[2].replace("_", " ") + ")", "pnl": r[4], "why": r[5][:80] if len(r) > 5 else ""})
    except Exception:
        pass
    return sorted(out, key=lambda x: x["t"])


# ---------------- Radar ----------------
def rsi(cl, n=14):
    if len(cl) <= n:
        return None
    g = l = 0.0
    for i in range(1, n + 1):
        d = cl[i] - cl[i - 1]; g += max(d, 0); l += max(-d, 0)
    g /= n; l /= n
    for i in range(n + 1, len(cl)):
        d = cl[i] - cl[i - 1]
        g = (g * (n - 1) + max(d, 0)) / n; l = (l * (n - 1) + max(-d, 0)) / n
    return 100 if l == 0 else 100 - 100 / (1 + g / l)


def radar():
    t24 = get(BIN + "/api/v3/ticker/24hr")
    usdt = [x for x in t24 if re.fullmatch(r"[A-Z0-9]{2,15}USDT", x["symbol"]) and x["symbol"][:-4] not in STABLES
            and float(x["quoteVolume"]) > 3e6]
    usdt.sort(key=lambda x: -float(x["quoteVolume"]))
    top = usdt[:120]

    def scan(x):
        s = x["symbol"]
        try:
            k = get(f"{BIN}/api/v3/klines?symbol={s}&interval=1h&limit=72")
        except Exception:
            return []
        k = k[:-1]  # bougies cloturees seulement
        if len(k) < 50:
            return []
        cl = [float(a[4]) for a in k]; vol = [float(a[7]) for a in k]; hi = [float(a[2]) for a in k]; lo = [float(a[3]) for a in k]
        med = statistics.median(vol[-25:-1]) or 1
        vx = vol[-1] / med
        ch1 = (cl[-1] / cl[-2] - 1) * 100
        r = rsi(cl)
        sigs = []
        base = s[:-4]
        if vx >= 3 and abs(ch1) >= 1:
            sigs.append(dict(sym=base, type="Volume anormal", emo="🔊", horizon="quelques heures",
                             why=f"volume de la dernière heure x{vx:.1f} la normale, prix {ch1:+.1f} %", score=min(vx / 6, 1),
                             risk="élevé", invalid="le volume retombe et le prix revient au point de départ"))
        if cl[-1] > max(hi[-49:-1]) and vx >= 1.5:
            sigs.append(dict(sym=base, type="Cassure du plus haut 48 h", emo="🚀", horizon="1 à 3 jours",
                             why=f"clôture au-dessus du plus haut de 48 h avec volume x{vx:.1f}", score=min(0.4 + vx / 10, 1),
                             risk="moyen", invalid=f"retour sous {max(hi[-49:-1]):.6g}"))
        if cl[-1] < min(lo[-49:-1]) and vx >= 1.5:
            sigs.append(dict(sym=base, type="Cassure du plus bas 48 h", emo="🪂", horizon="1 à 3 jours",
                             why=f"clôture sous le plus bas de 48 h avec volume x{vx:.1f}", score=min(0.4 + vx / 10, 1),
                             risk="élevé", invalid=f"retour au-dessus de {min(lo[-49:-1]):.6g}"))
        if r is not None and r < 22:
            sigs.append(dict(sym=base, type="Survente extrême (RSI 1h)", emo="🧊", horizon="quelques heures",
                             why=f"RSI 1h à {r:.0f} : rebond technique possible, tendance toujours baissière", score=(30 - r) / 30,
                             risk="élevé", invalid="nouveau plus bas sous la mèche actuelle"))
        if r is not None and r > 80:
            sigs.append(dict(sym=base, type="Surachat extrême (RSI 1h)", emo="🔥", horizon="quelques heures",
                             why=f"RSI 1h à {r:.0f} : essoufflement possible", score=(r - 70) / 30,
                             risk="élevé", invalid="le prix continue de faire de nouveaux plus hauts"))
        for g in sigs:
            g.update(price=cl[-1], chg24=float(x["priceChangePercent"]), qvol=float(x["quoteVolume"]), t=k[-1][6] / 1000)
        return sigs
    with ThreadPoolExecutor(6) as ex:
        res = [g for lst in ex.map(scan, top) for g in lst]
    res.sort(key=lambda g: -g["score"])
    movers = sorted(usdt[:200], key=lambda x: -float(x["priceChangePercent"]))
    fmt = lambda x: {"sym": x["symbol"][:-4], "chg": float(x["priceChangePercent"]), "p": float(x["lastPrice"]), "qvol": float(x["quoteVolume"])}
    return {"signals": res[:40], "up": [fmt(x) for x in movers[:10]], "down": [fmt(x) for x in movers[-10:][::-1]], "scanned": len(top)}


def radar_loop():
    while True:
        cached("radar", 0, radar)
        time.sleep(300)


def recent_alerts(n=40, pattern=None):
    out = []
    try:
        for l in open(ALOG, encoding="utf-8").read().splitlines()[::-1]:
            try:
                a = json.loads(l)
            except Exception:
                continue
            if pattern and not re.search(pattern, a.get("title", "") + " " + a.get("text", ""), re.I):
                continue
            out.append(a)
            if len(out) >= n:
                break
    except Exception:
        pass
    return out


# ---------------- Agenda ----------------
def calendar():
    out = []
    for u in ("https://nfs.faireconomy.media/ff_calendar_thisweek.json", "https://nfs.faireconomy.media/ff_calendar_nextweek.json"):
        try:
            for e in get(u):
                if e.get("country") in ("USD", "EUR", "GBP", "JPY", "CNY", "CHF") and e.get("impact") in ("High", "Medium"):
                    out.append({"title": e["title"], "c": e["country"], "date": e["date"], "imp": e["impact"],
                                "fc": e.get("forecast", ""), "prev": e.get("previous", ""), "act": e.get("actual", "")})
        except Exception:
            if not out and "thisweek" in u:
                raise
    return out


# ---------------- Quantum Alpha ----------------
def svc(n):
    try:
        return subprocess.run(["systemctl", "is-active", n], capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        return "?"


def qa():
    st = json.load(open(LIVE + "/qa_state.json", encoding="utf-8"))
    sys.path.insert(0, QA_CODE)
    strat = []
    try:
        from qa.brain import summary, status
        for n, lst in st.get("results", {}).items():
            s = summary(lst)
            strat.append(dict(name=n, status=status(s), **{k: v for k, v in s.items() if isinstance(v, (int, float, str))}))
    except Exception as e:
        strat.append(dict(name="(calcul indisponible)", status=type(e).__name__))
    jr = []
    try:
        rows = list(csv.reader(open(LIVE + "/qa_journal.csv", encoding="utf-8")))[1:]
        jr = rows[-80:][::-1]
    except Exception:
        pass
    eq = st.get("cash", 1000) + sum(p.get("notional", 0) for p in st.get("pos", {}).values())
    mtime = os.path.getmtime(LIVE + "/qa_state.json")
    return {"service": svc("quantum-alpha"), "equity": eq, "cash": st.get("cash"), "pos": st.get("pos", {}),
            "shadow": list(st.get("shadow", {}).values())[-30:], "strategies": strat, "journal": jr, "state_age": time.time() - mtime,
            "regime": next((r[4] for r in jr if len(r) > 4 and r[1] == "REGIME"), "?")}


def qa_control(action):
    if action not in ("stop", "start", "restart"):
        return False, "action inconnue"
    r = subprocess.run(["sudo", "-n", "systemctl", action, "quantum-alpha"], capture_output=True, text=True, timeout=30)
    return r.returncode == 0, (r.stderr or "ok").strip()[:200]


# ---------------- routeur ----------------
ROUTES = {
    "markets": (120, "Yahoo Finance (cours parfois différés de 15 min)", markets),
    "crypto": (300, "CoinGecko + alternative.me", crypto_global),
    "heatmap": (240, "CoinGecko", heatmap),
    "deriv": (120, "Binance Futures", derivatives),
    "liq": (120, "OKX (liquidations publiques observées)", liquidations),
    "calendar": (1800, "Forex Factory (calendrier)", calendar),
}


def handle(path, qs):
    name = path.split("/api/", 1)[1].split("?")[0].strip("/")
    if name in ("moi", "moinews"):
        import moi
        return moi.handle(name)
    if name == "actions":
        import actions
        return actions.handle(name)
    if name in ROUTES:
        ttl, src, fn = ROUTES[name]
        c = cached(name, ttl, fn)
        r = wrap(c, src, ttl)
        if name == "deriv" and c["data"]:
            r["src"] = c["data"]["src"]
        return r
    if name == "radar":
        c = _cache.get("radar") or cached("radar", 300, radar)
        r = wrap(c, "Binance (scan de 120 cryptos, bougies 1 h clôturées)", 600)
        r["alerts"] = recent_alerts(25)
        return r
    if name == "klines":
        sym, tf = qs.get("sym", ["BTCUSDT"])[0][:20], qs.get("tf", ["1h"])[0]
        c = cached(f"k:{sym}:{tf}", 20 if tf in ("5m", "15m") else 60, lambda: klines(sym, tf))
        r = wrap(c, (c["data"] or {}).get("src", "?"), 60)
        if c["data"]:
            r["trades"] = bot_trades(c["data"]["sym"])
        return r
    if name == "qa":
        c = cached("qa", 15, qa)
        return wrap(c, "Quantum Alpha (serveur)", 15)
    if name == "insiders":
        return {"src": "SEC EDGAR via tes alertes", "at": time.time(), "ttl": 300, "err": "",
                "data": recent_alerts(30, r"SEC|initi|insider|13F|Form 4|Buffett|Burry|Ackman")}
    return {"err": "inconnu", "data": None, "src": "", "at": time.time()}
