#!/usr/bin/env python3
"""Alertes marches 24 h/24 -> e-mails Gmail (HTML colore).
Urgences envoyees tout de suite, le reste regroupe en un e-mail par heure, resume chaque matin a 8 h.
Identifiants lus dans ~/.alertes.env (GMAIL_USER, GMAIL_APP_PASSWORD, ETHERSCAN_KEY)."""
import os, time, json, smtplib, ssl, html, re, threading, datetime, logging
import xml.etree.ElementTree as ET
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from zoneinfo import ZoneInfo
import requests, websocket

ENV = os.path.expanduser("~/.alertes.env")
if os.path.exists(ENV):
    for line in open(ENV):
        if "=" in line:
            k, v = line.strip().split("=", 1)
            os.environ.setdefault(k, v)
GMAIL = os.environ.get("GMAIL_USER", "")
GPASS = os.environ.get("GMAIL_APP_PASSWORD", "").replace(" ", "")
ETHKEY = os.environ.get("ETHERSCAN_KEY", "")
TZ = ZoneInfo("Europe/Paris")
DATA = os.path.expanduser("~/alertes-data")
os.makedirs(DATA, exist_ok=True)
STATE = os.path.join(DATA, "state.json")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.info
H = {"User-Agent": f"alertes-perso {GMAIL}"}
BIN = "https://data-api.binance.vision"

MAJ3 = {"BTC", "ETH"}
MAJ5 = {"SOL", "XRP", "TAO", "HYPE", "BNB", "DOGE", "ADA", "AVAX", "LINK", "SUI", "TRX", "TON", "DOT", "LTC", "BCH",
        "NEAR", "AAVE", "XLM", "ASTER", "MORPHO", "PENDLE", "LDO", "PYTH", "ENA", "ONDO"}
STOCKS = {"AIR.PA": "Airbus", "AI.PA": "Air Liquide", "ASML.AS": "ASML", "NOVO-B.CO": "Novo Nordisk", "ESE.PA": "BNP S&P 500 (PEA)",
          "PUST.PA": "Amundi Nasdaq-100 (PEA)", "WPEA.PA": "iShares MSCI World (PEA)", "CRM": "Salesforce", "TSM": "TSMC",
          "VRT": "Vertiv", "VST": "Vistra", "AMAT": "Applied Materials", "HOOD": "Robinhood", "UNH": "UnitedHealth",
          "DECK": "Deckers", "NVDA": "Nvidia", "MU": "Micron", "GLW": "Corning", "MP": "MP Materials", "SMH": "VanEck Semis (US)",
          "GC=F": "Or", "SI=F": "Argent", "HG=F": "Cuivre"}
INSIDER = ["CRM", "TSM", "VRT", "VST", "AMAT", "HOOD", "UNH", "DECK", "NVDA", "MU", "GLW", "MP"]
FUNDS = {"0001067983": "Berkshire Hathaway (Buffett)", "0001649339": "Scion (Michael Burry)", "0001336528": "Pershing Square (Ackman)"}
WALLETS = {"0x5be9a4959308a0d0c7bc0870e319314d8d957dbb": "World Liberty Financial (Trump) - multisig"}
LABELS = {"0x28c6c06298d514db089934071355e5743bf21d60": "Binance", "0x71660c4005ba85c37ccec55d0c4493e66fe775d3": "Coinbase"}
TOKENS = {"0xdac17f958d2ee523a2206206994597c13d831ec7": ("USDT", 6), "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48": ("USDC", 6)}
NEWS = {"CoinDesk": "https://www.coindesk.com/arc/outboundfeeds/rss/", "Cointelegraph": "https://cointelegraph.com/rss"}
KEYWORDS = re.compile(r"\b(ETF|SEC|Fed|FOMC|Powell|rate cut|hack|hacked|exploit|stolen|BlackRock|listing|lists|delist|"
                      r"Trump|approval|approves|ban|bankrupt|insolven\w*|liquidat\w*|Saylor)\b", re.I)
STABLE = {"USDC", "FDUSD", "TUSD", "USDP", "DAI", "BUSD", "EUR", "USD1", "RLUSD", "USDE", "XUSD", "PAXG", "AEUR", "EURI",
          "BFUSD", "USDS", "XAUT", "WBTC", "WBETH", "RWUSD"}

st = dict(seen={}, cool={}, symbols=[], hl={}, news=[], digest=[], last_digest=time.time(), last_morning="", eth_block=0)
lock = threading.RLock()
liqs = []
stocks_cache = []


def load():
    if os.path.exists(STATE):
        try:
            st.update(json.load(open(STATE)))
        except Exception:
            pass


def save():
    with lock:
        json.dump(st, open(STATE + ".tmp", "w"))
        os.replace(STATE + ".tmp", STATE)


def get(url, **kw):
    r = requests.get(url, headers=H, timeout=25, **kw)
    r.raise_for_status()
    return r


COL = {"hausse": "#1d7a4c", "baisse": "#a3261e", "info": "#1f5f8b", "alerte": "#b26a00"}


def card(a):
    c = COL.get(a["kind"], "#1f5f8b")
    link = f'<div style="margin-top:4px"><a href="{html.escape(a["url"])}" style="color:{c}">Voir</a></div>' if a.get("url") else ""
    txt = f'<div style="color:#333;margin-top:3px">{html.escape(a["text"])}</div>' if a.get("text") else ""
    return (f'<div style="border-left:5px solid {c};background:#f7f7f7;padding:10px 12px;margin:8px 0;border-radius:6px">'
            f'<div style="font-weight:700;color:{c}">{a["emoji"]} {html.escape(a["title"])}</div>{txt}{link}</div>')


def send(subject, alerts, intro=""):
    now = datetime.datetime.now(TZ)
    subject = f"{subject} - {now:%d/%m/%Y %Hh%M}"
    if not (GPASS and GMAIL):
        log(f"(e-mail non configure) {subject}")
        return False
    body = (f'<div style="font-family:Arial,sans-serif;max-width:600px;margin:auto">'
            f'<h2 style="color:#1f5f8b;margin-bottom:4px">{html.escape(subject)}</h2>'
            f'<div style="color:#666;margin-bottom:8px">{html.escape(intro)}</div>' + "".join(card(a) for a in alerts) +
            '<div style="color:#999;font-size:12px;margin-top:14px">Envoye par ton serveur Oracle - alertes automatiques, pas un conseil financier.</div></div>')
    text = subject + "\n\n" + "\n".join(f"- {a['title']} : {a.get('text', '')} {a.get('url', '')}" for a in alerts)
    msg = MIMEMultipart("alternative")
    msg["Subject"], msg["From"], msg["To"] = subject, GMAIL, GMAIL
    msg.attach(MIMEText(text, "plain", "utf-8"))
    msg.attach(MIMEText(body, "html", "utf-8"))
    for _ in range(3):
        try:
            with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as s:
                s.starttls(context=ssl.create_default_context())
                s.login(GMAIL, GPASS)
                s.sendmail(GMAIL, [GMAIL], msg.as_string())
            log(f"e-mail envoye : {subject} ({len(alerts)})")
            return True
        except Exception as e:
            log(f"envoi rate ({e!r})")
            time.sleep(20)
    return False


def alert(key, kind, emoji, title, text, url="", urgent=False, cooldown=3 * 3600):
    now = time.time()
    with lock:
        if now - st["cool"].get(key, 0) < cooldown:
            return
        st["cool"][key] = now
    a = dict(kind=kind, emoji=emoji, title=title, text=text, url=url)
    try:
        with open(os.path.join(DATA, "log.jsonl"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(a, t=now, urgent=urgent), ensure_ascii=False) + "\n")
    except Exception:
        pass
    log(f"ALERTE {'URGENTE ' if urgent else ''}{title} | {text}")
    if urgent:   # plus d'e-mail (Julien ne les lit pas) : notification telephone + site seulement
        try:
            topic = open(os.path.expanduser("~/.ntfy_topic")).read().strip()
            body = {"topic": topic, "title": f"{emoji} {title}"[:120], "message": (text or "")[:400], "priority": 4, "tags": ["rotating_light"]}
            if url:
                body["click"] = url
            requests.post("https://ntfy.sh/", json=body, timeout=10)
        except Exception:
            pass
    else:
        with lock:
            st["digest"].append(a)


def crypto_moves():
    t24 = get(BIN + "/api/v3/ticker/24hr").json()
    usdt = [x for x in t24 if re.fullmatch(r"[A-Z0-9]{2,15}USDT", x["symbol"])]
    allnames = {x["symbol"] for x in usdt if float(x["quoteVolume"]) > 0}
    if st["symbols"]:
        for n in sorted(allnames - set(st["symbols"])):
            alert(f"list-{n}", "info", "🆕", f"Nouvelle cotation Binance : {n[:-4]}", "Nouvelle paire contre USDT detectee sur Binance.",
                  f"https://www.binance.com/fr/trade/{n[:-4]}_USDT", urgent=True, cooldown=10 ** 9)
    st["symbols"] = sorted(allnames | set(st["symbols"]))
    syms = [x for x in usdt if x["symbol"][:-4] not in STABLE and not (x["symbol"][:-4].endswith("B") and x["symbol"] != "BNBUSDT")]
    syms.sort(key=lambda x: -float(x["quoteVolume"]))
    top = syms[:300]
    vol24 = {x["symbol"]: float(x["quoteVolume"]) for x in top}
    names = [x["symbol"] for x in top]
    rows = []
    for i in range(0, len(names), 100):
        rows += get(BIN + "/api/v3/ticker", params={"symbols": json.dumps(names[i:i + 100], separators=(",", ":")), "windowSize": "1h"}).json()
    for r in rows:
        n, b = r["symbol"], r["symbol"][:-4]
        ch = float(r["priceChangePercent"])
        vx = float(r["quoteVolume"]) / (vol24[n] / 24) if vol24.get(n) else 0
        th = 3 if b in MAJ3 else 5 if b in MAJ5 else 10
        if abs(ch) < th or (th == 10 and vx < 3):
            continue
        up = ch > 0
        alert(f"mv-{b}-{'u' if up else 'd'}", "hausse" if up else "baisse", "🚀" if up else "📉", f"{b} {ch:+.1f} % en 1 h",
              f"Prix {float(r['lastPrice']):.6g} $ | volume de l'heure x{vx:.1f} la normale",
              f"https://www.binance.com/fr/trade/{b}_USDT", urgent=b in MAJ3 or (b in MAJ5 and abs(ch) >= 8))
    return top


def hype_move():
    now = int(time.time() * 1000)
    c = requests.post("https://api.hyperliquid.xyz/info", json={"type": "candleSnapshot", "req": {"coin": "HYPE", "interval": "1h",
                      "startTime": now - 3 * 3600 * 1000, "endTime": now}}, timeout=20).json()
    if len(c) >= 2:
        o, l = float(c[-2]["c"]), float(c[-1]["c"])
        ch = (l / o - 1) * 100
        if abs(ch) >= 5:
            alert(f"mv-HYPE-{'u' if ch > 0 else 'd'}", "hausse" if ch > 0 else "baisse", "🚀" if ch > 0 else "📉", f"HYPE {ch:+.1f} % en 1 h",
                  f"Prix {l:.4g} $ (Hyperliquid)", "https://app.hyperliquid.xyz/trade/HYPE", urgent=abs(ch) >= 8)


def liq_thread():
    def on_msg(ws, m):
        try:
            o = json.loads(m)["o"]
            liqs.append((time.time(), o["S"], float(o["ap"]) * float(o["z"])))
        except Exception:
            pass
    while True:
        try:
            websocket.WebSocketApp("wss://fstream.binance.com/ws/!forceOrder@arr", on_message=on_msg).run_forever(ping_interval=60)
        except Exception as e:
            log(f"liquidations: {e!r}")
        time.sleep(60)


def liq_check():
    now = time.time()
    liqs[:] = [x for x in liqs if x[0] > now - 3600]
    for side, code, kind in (("positions longues", "SELL", "baisse"), ("positions courtes", "BUY", "hausse")):
        v = sum(u for _, s, u in liqs if s == code)
        if v >= 25e6:
            alert(f"liq-{code}", kind, "💥", f"Cascade de liquidations : {v / 1e6:.0f} M$ de {side} en 1 h",
                  "Flux Binance Futures (sous-estime le total du marche). Souvent proche d'un point de retournement.",
                  "https://www.coinglass.com/LiquidationData", urgent=v >= 60e6, cooldown=2 * 3600)


# Adresses Bitcoin connues des plateformes (liste publique, partielle). On peut en ajouter une par ligne
# dans ~/alertes-data/btc_exchanges.txt sous la forme  adresse Plateforme
EXBTC = {"34xp4vRoCGJym3xR7yCVPFHoCNxv4Twseo": "Binance", "bc1qm34lsc65zpw79lxes69zkqmk6ee3ewf0j77s3h": "Binance",
         "3M219KR5vEneNb47ewrPfWyb5jQ2DjxRP6": "Binance", "39884E3j6KZj82FK4vcCrkUvWYL5MQaS3v": "Binance",
         "3LYJfcfHPXYJreMsASk2jkn69LWEYKzexb": "Binance",
         "bc1qgdjqv0av3q56jvd82tkdjpy7gdp9ut8tlqmgrpmv24sq90ecnvqqjwvw97": "Bitfinex", "3D2oetdNuZUqQHPJmcMDDHYoqkyNVsFk9r": "Bitfinex"}
FLOWS = os.path.join(DATA, "btc_flows.json")


def _exbtc():
    d = dict(EXBTC)
    try:
        for l in open(os.path.join(DATA, "btc_exchanges.txt")):
            p = l.split()
            if len(p) >= 2:
                d[p[0]] = " ".join(p[1:])
    except Exception:
        pass
    return d


def _flow(direction, btc, where, h):
    """Ajoute un mouvement identifie au resume du jour (pas d'e-mail, juste le site)."""
    try:
        with lock:
            try:
                f = json.load(open(FLOWS, encoding="utf-8"))
            except Exception:
                f = {}
            day = datetime.datetime.now(TZ).strftime("%Y-%m-%d")
            d = f.setdefault(day, {"in": 0.0, "out": 0.0, "n_in": 0, "n_out": 0, "big": []})
            if any(x.get("h") == h for x in d["big"]):
                return
            d[direction] += btc
            d["n_" + direction] += 1
            d["big"] = sorted(d["big"] + [{"h": h, "dir": direction, "btc": round(btc), "where": where, "t": time.time()}], key=lambda x: -x["btc"])[:8]
            keep = sorted(f)[-14:]
            json.dump({k: f[k] for k in keep}, open(FLOWS, "w", encoding="utf-8"), ensure_ascii=False)
    except Exception as e:
        log(f"btc flows: {e!r}")


def btc_whales():
    """Gros transferts Bitcoin : on ne garde que ceux qui entrent sur une plateforme connue ou en sortent.
    Les simples deplacements (sans direction connue) sont ignores. Aucun e-mail : resume du jour sur le site."""
    def on_msg(ws, m):
        try:
            x = json.loads(m)["x"]
            ex = _exbtc()
            ins = {(i.get("prev_out") or {}).get("addr") for i in x.get("inputs", [])}
            from_ex = next((ex[a] for a in ins if a in ex), None)
            to_ex_btc, to_ex, other_btc = 0.0, None, 0.0
            for o in x.get("out", []):
                v = o.get("value", 0) / 1e8
                if o.get("addr") in ex:
                    to_ex_btc += v
                    to_ex = to_ex or ex[o["addr"]]
                elif o.get("addr") not in ins:
                    other_btc += v
            if from_ex and not to_ex and other_btc >= 500:
                _flow("out", other_btc, from_ex, x["hash"])
            elif to_ex and not from_ex and to_ex_btc >= 500:
                _flow("in", to_ex_btc, to_ex, x["hash"])
        except Exception:
            pass
    while True:
        try:
            websocket.WebSocketApp("wss://ws.blockchain.info/inv", on_message=on_msg,
                                   on_open=lambda w: w.send(json.dumps({"op": "unconfirmed_sub"}))).run_forever(ping_interval=30)
        except Exception as e:
            log(f"btc whales: {e!r}")
        time.sleep(60)


def es(params):
    d = get("https://api.etherscan.io/v2/api", params=dict(params, chainid=1, apikey=ETHKEY)).json()
    return d.get("result")


def lbl(a):
    a = a.lower()
    return WALLETS.get(a) or LABELS.get(a) or a[:8] + "..."


def eth_watch():
    if not ETHKEY:
        return
    for addr, name in WALLETS.items():
        for action in ("txlist", "tokentx"):
            res = es(dict(module="account", action=action, address=addr, sort="desc", page=1, offset=10)) or []
            if not isinstance(res, list):
                continue
            for tx in res:
                h = tx["hash"] + action + tx.get("contractAddress", "")
                if h in st["seen"]:
                    continue
                st["seen"][h] = time.time()
                if time.time() - int(tx["timeStamp"]) > 6 * 3600:
                    continue
                amt = int(tx["value"]) / 10 ** int(tx.get("tokenDecimal") or 18)
                if amt <= 0:
                    continue
                sens = "RECOIT" if tx["to"].lower() == addr else "ENVOIE"
                alert(f"w-{h}", "alerte", "🇺🇸", f"{name} {sens} {amt:,.2f} {tx.get('tokenSymbol', 'ETH')}".replace(",", " "),
                      f"De {lbl(tx['from'])} vers {lbl(tx['to'])}", f"https://etherscan.io/tx/{tx['hash']}", urgent=True, cooldown=10 ** 9)
            time.sleep(0.5)
    head = es(dict(module="proxy", action="eth_blockNumber"))
    if not head or not str(head).startswith("0x"):
        return
    head = int(head, 16)
    frm = max(st["eth_block"] + 1, head - 150)
    for tok, (sym, dec) in TOKENS.items():
        logs = es(dict(module="logs", action="getLogs", address=tok, fromBlock=frm, toBlock=head,
                       topic0="0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef", page=1, offset=1000)) or []
        if not isinstance(logs, list):
            continue
        for lg in logs:
            v = int(lg["data"], 16) / 10 ** dec if lg.get("data", "0x") not in ("0x", "") else 0
            if v < 50e6:
                continue
            a, b = "0x" + lg["topics"][1][-40:], "0x" + lg["topics"][2][-40:]
            what = ("creation (mint)" if a.endswith("0" * 40) else "destruction (burn)") if (a.endswith("0" * 40) or b.endswith("0" * 40)) \
                else f"de {lbl(a)} vers {lbl(b)}"
            alert(f"tok-{lg['transactionHash']}", "alerte", "🐋", f"Transfert geant : {v / 1e6:,.0f} M {sym}".replace(",", " "), what,
                  f"https://etherscan.io/tx/{lg['transactionHash']}", cooldown=10 ** 9)
        time.sleep(0.5)
    st["eth_block"] = head


def hl_whales():
    lb = get("https://stats-data.hyperliquid.xyz/Mainnet/leaderboard").json().get("leaderboardRows", [])
    def alltime(r):
        for w, p in r.get("windowPerformances", []):
            if w == "allTime":
                return float(p["pnl"])
        return 0
    top = sorted([r for r in lb if float(r.get("accountValue", 0)) > 5e6], key=alltime, reverse=True)[:15]
    for r in top:
        a = r["ethAddress"]
        d = requests.post("https://api.hyperliquid.xyz/info", json={"type": "clearinghouseState", "user": a}, timeout=20).json()
        pos = {p["position"]["coin"]: (float(p["position"]["szi"]), float(p["position"]["positionValue"])) for p in d.get("assetPositions", [])}
        old = st["hl"].get(a)
        name = f"Top trader Hyperliquid {a[:6]} (gain total {alltime(r) / 1e6:.0f} M$)"
        url = f"https://app.hyperliquid.xyz/explorer/address/{a}"
        if old is not None:
            for coin, (sz, val) in pos.items():
                o = old.get(coin)
                if val >= 1e6 and (o is None or (o[0] > 0) != (sz > 0)):
                    alert(f"hl-{a}-{coin}-{'l' if sz > 0 else 's'}", "hausse" if sz > 0 else "baisse", "🐳",
                          f"{name} ouvre {'un ACHAT (long)' if sz > 0 else 'une VENTE (short)'} sur {coin}", f"Position {val / 1e6:.1f} M$", url, cooldown=12 * 3600)
            for coin, o in old.items():
                if coin not in pos and o[1] >= 1e6:
                    alert(f"hl-{a}-{coin}-x", "info", "🐳", f"{name} ferme sa position sur {coin}",
                          f"Etait {o[1] / 1e6:.1f} M$ en {'long' if o[0] > 0 else 'short'}", url, cooldown=12 * 3600)
        st["hl"][a] = pos
        time.sleep(0.3)


def news():
    for src, url in NEWS.items():
        try:
            root = ET.fromstring(get(url).content)
        except Exception as e:
            log(f"news {src}: {e!r}")
            continue
        first = not any(n[0] == src for n in st["news"])
        for it in root.iter("item"):
            t = (it.findtext("title") or "").strip()
            link = (it.findtext("link") or "").strip()
            if not t or link in st["seen"]:
                continue
            st["seen"][link] = time.time()
            st["news"] = (st["news"] + [[src, t, link]])[-60:]
            if KEYWORDS.search(t) and not first:
                urgent = bool(re.search(r"\b(hack|hacked|exploit|stolen|approves|bankrupt|insolven\w*)\b", t, re.I))
                alert(f"n-{link}", "info", "📰", f"{src} : {t}", "", link, urgent=urgent, cooldown=10 ** 9)


def stocks():
    out = []
    for tk, name in STOCKS.items():
        try:
            res = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{tk}", params={"range": "5d", "interval": "1d"}).json()["chart"]["result"][0]
            m = res["meta"]
            closes = [c for c in res["indicators"]["quote"][0].get("close", []) if c]
            px = m["regularMarketPrice"]
            prev = closes[-2] if len(closes) >= 2 else None
            ch = (px / prev - 1) * 100 if prev else 0
            fresh = time.time() - m.get("regularMarketTime", 0) < 20 * 3600
            out.append((name, tk, px, ch, m.get("currency", "")))
            if abs(ch) >= 4 and fresh:
                alert(f"s-{tk}-{datetime.date.today()}-{'u' if ch > 0 else 'd'}", "hausse" if ch > 0 else "baisse", "📈" if ch > 0 else "📉",
                      f"{name} {ch:+.1f} % aujourd'hui", f"Cours {px:.2f} {m.get('currency', '')}", f"https://finance.yahoo.com/quote/{tk}", cooldown=20 * 3600)
        except Exception as e:
            log(f"bourse {tk}: {e!r}")
        time.sleep(0.4)
    return out


def sec_feed(params):
    root = ET.fromstring(get("https://www.sec.gov/cgi-bin/browse-edgar", params=dict(params, output="atom", count=10)).content)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    return [(e.find("a:link", ns).get("href"), e.findtext("a:updated", "", ns)) for e in root.findall("a:entry", ns)]


def sec():
    today = datetime.date.today()
    for tk in INSIDER:
        try:
            for link, upd in sec_feed(dict(action="getcompany", CIK=tk, type="4", owner="include")):
                if link in st["seen"]:
                    continue
                st["seen"][link] = time.time()
                if upd[:10] >= (today - datetime.timedelta(days=3)).isoformat():
                    alert(f"sec-{link}", "info", "🕵️", f"Declaration d'initie chez {tk}",
                          "Un dirigeant ou gros actionnaire a declare un achat ou une vente (formulaire 4 SEC).", link, cooldown=10 ** 9)
        except Exception as e:
            log(f"sec {tk}: {e!r}")
        time.sleep(0.3)
    for cik, name in FUNDS.items():
        try:
            for link, upd in sec_feed(dict(action="getcompany", CIK=cik, type="13F-HR")):
                if link in st["seen"]:
                    continue
                st["seen"][link] = time.time()
                if upd[:10] >= (today - datetime.timedelta(days=7)).isoformat():
                    alert(f"13f-{link}", "info", "💼", f"Nouveau portefeuille publie : {name}",
                          "Declaration trimestrielle 13F (environ 45 jours de retard).", link, cooldown=10 ** 9)
        except Exception as e:
            log(f"13F {cik}: {e!r}")


def morning(top):
    now = datetime.datetime.now(TZ)
    if now.hour < 8 or st["last_morning"] == now.date().isoformat():
        return
    st["last_morning"] = now.date().isoformat()
    t = sorted(top, key=lambda x: float(x["priceChangePercent"]))
    A = [dict(kind="hausse", emoji="🚀", title=f"{x['symbol'][:-4]} {float(x['priceChangePercent']):+.1f} % sur 24 h", text=f"Prix {float(x['lastPrice']):.6g} $") for x in t[::-1][:5]]
    A += [dict(kind="baisse", emoji="📉", title=f"{x['symbol'][:-4]} {float(x['priceChangePercent']):+.1f} % sur 24 h", text=f"Prix {float(x['lastPrice']):.6g} $") for x in t[:5]]
    A += [dict(kind="hausse" if ch >= 0 else "baisse", emoji="📊", title=f"{n} {ch:+.1f} %", text=f"{px:.2f} {cur}") for n, tk, px, ch, cur in stocks_cache]
    A += [dict(kind="info", emoji="📰", title=f"{s} : {t_}", text="", url=l) for s, t_, l in st["news"][-8:][::-1]]
    send("☀️ Resume du matin", A, "Top 300 crypto (24 h), ta watchlist bourse et l'actualite.")


def loop():
    global stocks_cache
    load()
    threading.Thread(target=liq_thread, daemon=True).start()
    threading.Thread(target=btc_whales, daemon=True).start()
    nxt, top = {}, []
    jobs = [("crypto", 300, crypto_moves), ("hype", 300, hype_move), ("liq", 120, liq_check), ("eth", 300, eth_watch),
            ("hl", 600, hl_whales), ("news", 600, news), ("stocks", 1800, stocks), ("sec", 3600, sec)]
    while True:
        for name, every, fn in jobs:
            if time.time() < nxt.get(name, 0):
                continue
            nxt[name] = time.time() + every
            try:
                res = fn()
                if name == "crypto":
                    top = res
                elif name == "stocks":
                    stocks_cache = res
            except Exception as e:
                log(f"{name}: {e!r}")
        try:
            if top:
                morning(top)
            if st["digest"] and time.time() - st["last_digest"] >= 3600:
                with lock:
                    batch, st["digest"] = st["digest"], []
                st["last_digest"] = time.time()
                pass   # plus d'e-mail horaire : tout est deja sur le site (log.jsonl)
            lp = os.path.join(DATA, "log.jsonl")
            if os.path.exists(lp) and os.path.getsize(lp) > 6000000:   # environ 2 mois gardes, pour l'historique du site
                keep = open(lp, encoding="utf-8").read().splitlines()[-9000:]
                open(lp, "w", encoding="utf-8").write("\n".join(keep) + "\n")
            cut = time.time() - 14 * 86400
            with lock:
                st["seen"] = {k: v for k, v in st["seen"].items() if v > cut}
            save()
        except Exception as e:
            log(f"boucle: {e!r}")
        time.sleep(20)


if __name__ == "__main__":
    import sys
    if "--test" in sys.argv:
        ok = send("✅ Test de tes alertes", [dict(kind="hausse", emoji="✅", title="Le serveur peut t'envoyer des e-mails",
                  text="Urgences tout de suite, recapitulatif chaque heure, resume chaque matin a 8 h.")])
        print("TEST E-MAIL :", "OK, regarde ta boite Gmail" if ok else "ECHEC (verifie l'adresse et le mot de passe d'application)")
    else:
        loop()
