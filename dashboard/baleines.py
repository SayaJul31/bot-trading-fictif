"""🐋 Baleines : bandeau défilant + synthèse de la semaine sur Mon QG.
Lit les alertes déjà produites par alertes.py et veille.py (~/alertes-data/log.jsonl) sans rien y changer,
et ajoute les cryptos tendance de CryptoRank (seule fonction de la formule gratuite) (clé CRYPTORANK_KEY dans ~/.alertes.env)."""
import os, re, json, time, datetime, html, threading, urllib.request, urllib.parse
import nexus

LOG = os.path.expanduser("~/alertes-data/log.jsonl")
FLOWS = os.path.expanduser("~/alertes-data/btc_flows.json")
DATA = os.path.expanduser("~/nexus-data")
CRF = os.path.join(DATA, "cryptorank.json")
STABLES = {"USDT", "USDC", "DAI", "FDUSD", "USDE", "USD1", "PYUSD", "TUSD", "RLUSD"}
JOURS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
esc = lambda x: html.escape(str(x if x is not None else ""))
ICON = "https://cdn.jsdelivr.net/gh/spothq/cryptocurrency-icons@master/32/color/{}.png"


def _num(s):
    s = str(s).replace(" ", "").replace("\xa0", "").replace(" ", "")
    if s.count(",") == 1 and "." not in s:
        s = s.replace(",", ".")
    return float(s.replace(",", ""))


def _price(sym):
    if sym in STABLES:
        return 1.0
    def f():
        j = nexus.get(f"{nexus.BIN}/api/v3/ticker/price?symbol={sym}USDT")
        return float(j["price"])
    return nexus.cached("px:" + sym, 900, f)["data"]


def _who(name):
    name = name.split(" - ")[0]
    return name.replace("World Liberty Financial", "World Liberty")


def parse_line(a):
    """Transforme une alerte du journal en mouvement {coin, side, qty, usd, who, t, url} ou None."""
    emo, title, text = a.get("emoji"), a.get("title", ""), a.get("text", "")
    t, url = a.get("t", 0), a.get("url", "")
    if emo == "🇺🇸":
        m = re.match(r"^(.*?) (RECOIT|ENVOIE) ([\d\s.,]+) (\S+)$", title)
        if m:
            coin, qty = m.group(4).upper(), _num(m.group(3))
            return dict(coin=coin, side="buy" if m.group(2) == "RECOIT" else "sell", qty=qty, usd=None, who=_who(m.group(1)), t=t, url=url,
                        verb="reçoit" if m.group(2) == "RECOIT" else "envoie")
    if emo == "🐋":
        if "Baleine Bitcoin" in title:
            return None   # simples déplacements sans direction : ignorés (voir btc_flows)
        m = re.search(r"Transfert geant : ([\d\s.,]+) M (\w+)", title)
        if m:
            coin, usd = m.group(2).upper(), _num(m.group(1)) * 1e6
            low = text.lower()
            side, verb = ("buy", "créés") if "mint" in low else ("sell", "détruits") if "burn" in low else ("move", "transférés")
            if re.search(r"vers (binance|coinbase)", low):
                verb = "envoyés sur " + ("Binance" if "binance" in low else "Coinbase")
            return dict(coin=coin, side=side, qty=usd, usd=usd, who="Stablecoins", t=t, url=url, verb=verb)
    if emo == "🐳":
        m = re.search(r"Hyperliquid (0x\w+).*?(ouvre|ferme).*? sur (\S+)$", title)
        if m:
            mv = re.search(r"([\d.,]+) M\$", text)
            usd = _num(mv.group(1)) * 1e6 if mv else None
            if m.group(2) == "ouvre":
                long = "ACHAT" in title
                return dict(coin=m.group(3).upper(), side="buy" if long else "sell", qty=None, usd=usd, who=f"Top trader {m.group(1)[:6]}",
                            t=t, url=url, verb="parie à la hausse" if long else "parie à la baisse")
            return dict(coin=m.group(3).upper(), side="close", qty=None, usd=usd, who=f"Top trader {m.group(1)[:6]}", t=t, url=url, verb="ferme")
    return None


def read_log(days=7):
    cut = time.time() - days * 86400
    moves, lst = [], []
    try:
        lines = open(LOG, encoding="utf-8").read().splitlines()[-6000:]
    except Exception:
        lines = []
    for l in lines:
        try:
            a = json.loads(l)
        except Exception:
            continue
        if a.get("t", 0) < cut:
            continue
        if a.get("emoji") == "🆕":
            lst.append(a)
            continue
        try:
            m = parse_line(a)
        except Exception:
            m = None
        if m:
            if m["usd"] is None and m["qty"]:
                try:
                    m["usd"] = m["qty"] * _price(m["coin"])
                except Exception:
                    pass
            moves.append(m)
    return moves, lst


# ---------------- CryptoRank (formule gratuite) ----------------
def _cr_key():
    try:
        for line in open(os.path.expanduser("~/.alertes.env")):
            if line.startswith("CRYPTORANK_KEY="):
                return line.strip().split("=", 1)[1]
    except Exception:
        pass
    return ""


def _cr(path, **q):
    url = "https://api.cryptorank.io/v3/" + path + ("?" + urllib.parse.urlencode(q) if q else "")
    req = urllib.request.Request(url, headers={"X-Api-Key": _cr_key(), "User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())


def _items(j):
    if isinstance(j, list):
        return j
    if isinstance(j, dict):
        for k in ("data", "items", "result", "list"):
            if isinstance(j.get(k), list):
                return j[k]
            if isinstance(j.get(k), dict):
                return _items(j[k])
    return []


def cr_refresh():
    out = {"at": time.time(), "trending": [], "news": [], "err": ""}
    if not _cr_key():
        out["err"] = "clé CryptoRank absente"
    else:
        try:
            for x in _items(_cr("currencies/trending"))[:15]:
                sym = (x.get("symbol") or x.get("ticker") or "").upper()
                if sym:
                    out["trending"].append({"sym": sym, "name": x.get("name", sym)})
        except Exception as e:
            out["err"] += f"tendances : {type(e).__name__} "
    os.makedirs(DATA, exist_ok=True)
    json.dump(out, open(CRF, "w", encoding="utf-8"), ensure_ascii=False)


def cr_data():
    try:
        return json.load(open(CRF, encoding="utf-8"))
    except Exception:
        return {"trending": [], "news": [], "err": "première lecture en cours"}


def loop():
    time.sleep(30)
    while True:
        try:
            import plus
            plus.snapshot()
        except Exception:
            pass
        try:
            cr_refresh()   # ≈ 2 appels toutes les 2 h : très loin des 400/jour gratuits
        except Exception:
            pass
        time.sleep(7200)


# ---------------- synthèse ----------------
def _tickers(text):
    found = re.findall(r"\(([A-Z0-9]{2,10})\)", text)
    if not found:
        found = [w for w in re.findall(r"\b[A-Z][A-Z0-9]{1,9}\b", text) if w not in {"USDT", "USDC", "OKX", "BTC", "NEW", "THE", "AND", "API", "USD", "FDUSD", "TRY", "EUR"}]
    return list(dict.fromkeys(found))[:3]


def synthese(days=7):
    moves, lst = read_log(days)
    agg = {}
    for m in moves:
        if m["coin"] in STABLES or not m.get("usd"):
            continue
        g = agg.setdefault(m["coin"], {"buy": 0.0, "sell": 0.0, "move": 0.0, "n": 0})
        g[m["side"] if m["side"] in ("buy", "sell") else "move"] += m["usd"]
        g["n"] += 1
    hot = sorted(((c, g["buy"] - g["sell"], g) for c, g in agg.items() if g["buy"] > g["sell"]), key=lambda x: -x[1])
    cold = sorted(((c, g["sell"] - g["buy"], g) for c, g in agg.items() if g["sell"] > g["buy"]), key=lambda x: -x[1])
    mint = sum(m["usd"] for m in moves if m["coin"] in STABLES and m["side"] == "buy" and m.get("usd"))
    listed = []
    for a in lst:
        for tk in _tickers(a.get("text", "")):
            listed.append({"sym": tk, "where": a.get("title", "").split(" :")[0], "t": a.get("t", 0), "url": a.get("url", ""), "text": a.get("text", "")})
    cr = cr_data()
    trend = {x["sym"] for x in cr.get("trending", [])}
    cmc = cmc_data()
    trend |= {x.get("sym", "").upper() for x in cmc.get("trending", [])}
    return {"moves": sorted(moves, key=lambda m: -m["t"]), "hot": hot, "cold": cold, "mint": mint, "listed": listed, "cr": cr, "trend": trend, "cmc": cmc}


def cmc_data():
    """Événements à venir exportés chaque soir par la tâche Radar (outils CoinMarketCap)."""
    try:
        import actions
        d = actions.raw_json("cmc_events.json") or {}
    except Exception:
        d = {}
    today = datetime.date.today().isoformat()
    ev = [e for e in d.get("events", []) if str(e.get("date", ""))[:10] >= today]
    ev.sort(key=lambda e: e.get("date", ""))
    cut = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
    raises = sorted([r for r in d.get("raises", []) if str(r.get("date", ""))[:10] >= cut], key=lambda r: -(r.get("amount_musd") or 0))
    return {"events": ev, "trending": d.get("trending", []), "raises": raises, "updated": d.get("updated")}


def btc_flows_html():
    """Résumé : BTC entrés sur les plateformes (🔴 vente possible) et sortis (🟢 mise de côté)."""
    try:
        f = json.load(open(FLOWS, encoding="utf-8"))
    except Exception:
        f = {}
    today = datetime.date.today().isoformat()
    d = f.get(today, {})
    wk = [f[k] for k in sorted(f)[-7:]]
    win, wout = sum(x.get("in", 0) for x in wk), sum(x.get("out", 0) for x in wk)
    def n(v):
        return f"{v:,.0f}".replace(",", "\u00a0")
    def net(i, o):
        if not i and not o:
            return '<span class=sub>rien de capté</span>'
        v = o - i
        if v > 0:
            return f'<b class=up>{n(v)} BTC sortis en net</b> · plutôt de l’accumulation'
        return f'<b class=dn>{n(-v)} BTC entrés en net</b> · pression vendeuse possible'
    big = "".join(f'<div class=sub>{"🔴" if x["dir"] == "in" else "🟢"} {n(x["btc"])} BTC {"vers" if x["dir"] == "in" else "depuis"} {esc(x["where"])} · '
                  f'<a href="https://mempool.space/tx/{esc(x["h"])}" target=_blank>voir</a></div>' for x in d.get("big", [])[:3])
    return ('<div class=t>₿ Bitcoin sur les plateformes</div>'
            f'<div class=line>Aujourd’hui : 🔴 {n(d.get("in", 0))} entrés · 🟢 {n(d.get("out", 0))} sortis → {net(d.get("in", 0), d.get("out", 0))}</div>'
            f'<div class=line>7 jours : 🔴 {n(win)} entrés · 🟢 {n(wout)} sortis → {net(win, wout)}</div>' + big
            + '<div class=sub style="margin:4px 0 12px">Seuls les transferts ≥ 500 BTC vers ou depuis une plateforme connue (Binance, Bitfinex…) sont comptés. Les simples déplacements sont ignorés.</div>')


def flames(usd):
    return "🔥🔥🔥" if usd >= 50e6 else "🔥🔥" if usd >= 10e6 else "🔥" if usd >= 2e6 else ""


def money(usd):
    if usd is None:
        return "?"
    if usd >= 1e9:
        return f"{usd / 1e9:.1f} Md$".replace(".", ",")
    if usd >= 1e6:
        return f"{usd / 1e6:.1f} M$".replace(".", ",")
    return f"{usd / 1e3:.0f} k$"


def icon(sym, size=22):
    s = esc(sym.lower())
    return (f'<span class=ci style="width:{size}px;height:{size}px"><img src="{ICON.format(s)}" width={size} height={size} loading=lazy '
            f'onerror="this.remove()"><b>{esc(sym[:1])}</b></span>')


CSS = """<style>.ci{position:relative;display:inline-flex;align-items:center;justify-content:center;border-radius:50%;background:#2c3a48;flex:0 0 auto;vertical-align:middle}
.ci img{position:absolute;inset:0;border-radius:50%;background:#18222d}.ci b{font-size:11px;color:#9aa8b5}
.tape{overflow:hidden;background:linear-gradient(90deg,rgba(90,169,255,.10),rgba(139,108,255,.10));border:1px solid rgba(255,255,255,.08);border-radius:14px;margin:0 0 14px;white-space:nowrap;box-shadow:0 6px 20px rgba(0,0,0,.25)}
.tape .tr{display:inline-flex;gap:26px;padding:10px 0;animation:tape var(--d,60s) linear infinite}.tape:active .tr{animation-play-state:paused}
.tape a{display:inline-flex;align-items:center;gap:7px;color:#e6edf3;text-decoration:none;font-size:14px}
@keyframes tape{from{transform:translateX(0)}to{transform:translateX(-50%)}}
.hot{display:flex;align-items:center;gap:10px;padding:9px 0;border-bottom:1px solid rgba(255,255,255,.07)}.hot .r{margin-left:auto;text-align:right}</style>"""


def _live(sym):
    """Prix actuel et variation 24 h, pour voir si la crypto a déjà monté."""
    try:
        def f():
            return nexus.get(f"{nexus.BIN}/api/v3/ticker/24hr?symbol={sym}USDT")
        t = nexus.cached("t24:" + sym, 600, f)["data"]
        p, ch = float(t["lastPrice"]), float(t["priceChangePercent"])
        ps = f"{p:,.2f}".replace(",", " ").replace(".", ",") if p >= 1 else f"{p:.4f}".replace(".", ",")
        return (f'<div class=sub>Prix {ps} $ · <span class="chip {"up" if ch >= 0 else "dn"}" style="font-size:11px">'
                + ("+" if ch >= 0 else "") + f'{ch:.1f}'.replace(".", ",") + ' % 24 h</span></div>')
    except Exception:
        return ""


def _when(t):
    d = datetime.datetime.fromtimestamp(t)
    return f"{JOURS[d.weekday()]} {d:%d/%m %H:%M}"


def _d(iso):
    try:
        d = datetime.date.fromisoformat(str(iso)[:10])
        return f"{JOURS[d.weekday()]} {d:%d/%m}"
    except Exception:
        return str(iso)


KIND = {"listing": "🆕", "unlock": "🔓", "mainnet": "🚀", "upgrade": "⚙️", "airdrop": "🎁", "burn": "🔥"}


def tape(s=None):
    s = s or synthese(7)
    items = []
    for m in s["moves"][:30]:
        dot = {"buy": "🟢", "sell": "🔴", "close": "⚪"}.get(m["side"], "🔵")
        qty = f'{m["qty"]:,.0f} {m["coin"]} · '.replace(",", " ") if m.get("qty") and m["coin"] not in STABLES else ""
        items.append(f'<a href="{esc(m["url"])}" target=_blank>{icon(m["coin"])}{dot} <b>{esc(m["who"])}</b> {esc(m["verb"])} '
                     f'{qty}<b>{money(m.get("usd"))}</b> {flames(m.get("usd") or 0)} <span class=sub>{_when(m["t"])}</span></a>')
    for x in s["listed"][:8]:
        items.append(f'<a href="{esc(x["url"])}" target=_blank>{icon(x["sym"])}🆕 <b>{esc(x["sym"])}</b> annoncée sur {esc(x["where"])} '
                     f'<span class=sub>{_when(x["t"])}</span></a>')
    hot = {c for c, _, _ in s["hot"]}
    for e in [e for e in s["cmc"]["events"] if e.get("kind") == "listing"][:6]:
        items.append(f'<a href="{esc(e.get("url", ""))}" target=_blank>{icon(e.get("sym", "?"))}📅 <b>{esc(e.get("sym"))}</b> {esc(e.get("title", ""))[:60]} '
                     f'{"🔥" if e.get("sym") in hot else ""}<span class=sub>le {esc(_d(e.get("date")))}</span></a>')
    for r in s["cmc"].get("raises", [])[:4]:
        items.append(f'<a href="{esc(r.get("url", ""))}" target=_blank>{icon(r["sym"]) if r.get("sym") else "💰"}💰 <b>{esc(r.get("name"))}</b> lève '
                     f'<b>{r.get("amount_musd") or "?"} M$</b> ({esc(r.get("lead") or "?")}) <span class=sub>{esc(_d(r.get("date")))}</span></a>')
    if not items:
        return CSS + '<div class=tape><div class=tr style="animation:none;padding:10px 12px"><span class=sub>🐋 Aucun gros mouvement capté ces 7 derniers jours.</span></div></div>'
    row = "".join(items)
    dur = max(30, len(items) * 7)
    return CSS + f'<div class=tape><div class=tr style="--d:{dur}s">{row}{row}</div></div>'


def card(s=None):
    s = s or synthese(7)
    rows = ""
    for c, net, g in s["hot"][:6]:
        tag = " 📈 tendance CryptoRank" if c in s["trend"] else ""
        lst = " 🆕 cotation annoncée" if c in {x["sym"] for x in s["listed"]} else ""
        rows += (f'<div class=hot>{icon(c, 28)}<div><b>{esc(c)}</b> {flames(net)}<div class=sub>{g["n"]} mouvement(s){tag}{lst}</div>{_live(c)}</div>'
                 f'<div class=r><b class=up>+{money(net)}</b><div class=sub>achats nets</div></div></div>')
    for c, net, g in s["cold"][:3]:
        rows += (f'<div class=hot>{icon(c, 28)}<div><b>{esc(c)}</b> 🧊<div class=sub>{g["n"]} mouvement(s)</div></div>'
                 f'<div class=r><b class=dn>−{money(net)}</b><div class=sub>ventes nettes</div></div></div>')
    if not rows:
        rows = '<div class=sub>Pas encore assez de mouvements cette semaine pour un classement.</div>'
    mint = f'<div class=line style="margin-top:8px">💵 Stablecoins créés cette semaine : <b>{money(s["mint"])}</b> (de l' + chr(39) + 'argent frais prêt à acheter)</div>' if s["mint"] else ""
    # cotations
    seen, lrows = set(), ""
    for x in s["listed"]:
        if x["sym"] in seen:
            continue
        seen.add(x["sym"])
        whale = " 🐋 + achats de baleines" if x["sym"] in {c for c, _, _ in s["hot"]} else ""
        lrows += f'<div class=hot>{icon(x["sym"], 24)}<div><b>{esc(x["sym"])}</b> · {esc(x["where"])}{whale}<div class=sub>{esc(x["text"][:90])}</div></div></div>'
        if len(seen) >= 6:
            break
    hot = {c for c, _, _ in s["hot"]}
    erows = ""
    for e in s["cmc"]["events"][:8]:
        erows += (f'<div class=hot>{icon(e.get("sym", "?"), 24)}<div><b>{esc(e.get("sym"))}</b> {KIND.get(e.get("kind"), "📅")} {esc(e.get("title", ""))[:80]}'
                  f'{" 🐋🔥 achetée par les baleines" if e.get("sym") in hot else ""}<div class=sub>{esc(_d(e.get("date")))} · {esc(e.get("source") or "CoinMarketCap")}</div></div></div>')
    rrows = ""
    for r in s["cmc"].get("raises", [])[:6]:
        tok = f' · token <b>{esc(r["sym"])}</b>' if r.get("sym") else " · pas encore de token"
        rrows += (f'<div class=hot>{icon(r["sym"], 24) if r.get("sym") else "<span>💰</span>"}<div><a href="{esc(r.get("url", ""))}" target=_blank style="color:#e6edf3">'
                  f'<b>{esc(r.get("name"))}</b></a> lève <b class=up>{r.get("amount_musd") or "?"} M$</b>{tok}'
                  f'<div class=sub>{esc(r.get("round") or "")} · mené par {esc(r.get("lead") or "?")} · {esc(r.get("narrative") or "")} · {esc(_d(r.get("date")))}</div></div></div>')
    for n in s["cr"].get("news", [])[:4]:
        lrows += f'<div class=hot><span>📰</span><div><a href="{esc(n["url"])}" target=_blank style="color:#e6edf3">{esc(n["title"][:110])}</a><div class=sub>Actu CryptoRank</div></div></div>'
    trend = (s["cr"].get("trending", [])[:8] + [{"sym": x.get("sym", "").upper()} for x in s["cmc"].get("trending", [])])
    trend = list({x["sym"]: x for x in trend if x.get("sym")}.values())[:12]
    trow = ('<div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:6px">' + "".join(
        f'<span style="display:inline-flex;align-items:center;gap:5px;background:#18222d;border-radius:10px;padding:4px 8px">{icon(x["sym"], 18)}{esc(x["sym"])}'
        f'{" 🔥" if x["sym"] in {c for c, _, _ in s["hot"]} else ""}</span>' for x in trend) + '</div>') if trend else ""
    return ('<div class=card style="border-left:5px solid #e0a030">' + btc_flows_html() + '<div class=t>🐋 Les baleines cette semaine</div>' + rows + mint
            + (f'<div class=t style="margin-top:14px">🆕 Cotations annoncées</div>{lrows}' if lrows else "")
            + (f'<div class=t style="margin-top:14px">📅 À venir (CoinMarketCap, 14 jours)</div>{erows}' if erows else "")
            + (f'<div class=t style="margin-top:14px">💰 Grosses levées de fonds (7 jours, ≥ 10 M$)</div>{rrows}' if rrows else "")
            + (f'<div class=t style="margin-top:14px">📈 Tendance sur CryptoRank et CoinMarketCap</div>{trow}' if trow else "")
            + _bilan()
            + '<div class=sub style="margin-top:8px">🔥 = achats nets ≥ 2 M$, 🔥🔥 ≥ 10 M$, 🔥🔥🔥 ≥ 50 M$. Les baleines suivies : World Liberty (Trump), '
              'Bitcoin entrant ou sortant des plateformes, top traders Hyperliquid et stablecoins. Quand l' + chr(39) + 'alerte arrive, le prix a souvent déjà bougé : '
              'c' + chr(39) + 'est un indice, pas un signal d' + chr(39) + 'achat.</div></div>')


def _bilan():
    try:
        import plus
        return plus.bilan_html()
    except Exception:
        return ""


def block():
    try:
        s = synthese(7)
        return tape(s), card(s)
    except Exception:
        return "", ""
