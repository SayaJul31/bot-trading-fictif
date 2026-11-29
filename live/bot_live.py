#!/usr/bin/env python3
"""Bot "flux acheteurs" TEMPS REEL - argent FICTIF uniquement, aucune cle API.
Donnees publiques Binance (websocket kline 1m) -> bougies 15m.
Achat : pic d'acheteurs agressifs (z>=2) + volume x2 + croisement MACD Zero Lag
        + RSI<70 + carnet d'ordres domine par les acheteurs.
Sortie (verifiee a chaque tick) : stop -3 %, moitie a +4 %, puis stop suiveur -3 %, 24 h max.
Risque : 10 %/position, 6 max, -3 %/jour = plus d'achat, -15 % depuis le plus haut = arret,
         50 % des gains en reserve, pas de retour 6 h sur une crypto perdante."""
import asyncio, json, time, os, csv, logging, statistics, subprocess, datetime
from collections import deque
import requests, websockets

REST = "https://data-api.binance.vision"
WS = "wss://data-stream.binance.vision/stream?streams="
DATA = os.path.expanduser(os.environ.get("LIVE_DATA", "~/live-data"))
os.makedirs(DATA, exist_ok=True)
STATE = os.path.join(DATA, "state_live.json")
JOURNAL = os.path.join(DATA, "journal_live.csv")
STATUS = os.path.join(DATA, "README.md")
CFG = dict(top=120, min_qv=5e6, hist=96, z=2.0, volx=2.0, rsi_max=70, ob_min=0.55,
           size=0.10, max_pos=6, fee=0.001, slip=0.0005, sl=0.03, tp1=0.04, trail=0.03,
           max_h=24 * 3600, day_loss=0.03, max_dd=0.15, reserve=0.5, cooldown=6 * 3600,
           refresh=6 * 3600, publish=30 * 60)
STABLE = {"USDC", "FDUSD", "TUSD", "USDP", "DAI", "BUSD", "EUR", "USD1", "RLUSD", "USDE",
          "XUSD", "PAXG", "AEUR", "EURI", "BFUSD", "USDS", "XAUT"}
TF = 900000
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.info

st = dict(cash=1000.0, reserve=0.0, pos={}, peak=1000.0, day="", day_eq=1000.0, halted=False,
          trades=0, wins=0, pnl=0.0, cool={}, signals=0, start=time.time())
bars, buck, last = {}, {}, {}
universe_now = []
hb = {"t": 0}


def load():
    if os.path.exists(STATE):
        try:
            st.update(json.load(open(STATE)))
        except Exception as e:
            log(f"etat illisible: {e}")


def save():
    tmp = STATE + ".tmp"
    json.dump(st, open(tmp, "w"), indent=1)
    os.replace(tmp, STATE)


def journal(row):
    new = not os.path.exists(JOURNAL)
    with open(JOURNAL, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date_utc", "action", "crypto", "prix", "montant", "pnl", "detail"])
        w.writerow([datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")] + row)


def ema(xs, n):
    k, e, out = 2 / (n + 1), None, []
    for x in xs:
        e = x if e is None else e + k * (x - e)
        out.append(e)
    return out


def zlema(xs, n):
    e1 = ema(xs, n)
    e2 = ema(e1, n)
    return [2 * a - b for a, b in zip(e1, e2)]


def zl_macd(c):
    m = [a - b for a, b in zip(zlema(c, 12), zlema(c, 26))]
    return m, zlema(m, 9)


def rsi(c, n=14):
    if len(c) < n + 1:
        return 50
    g = l = 0.0
    for i in range(1, n + 1):
        d = c[i] - c[i - 1]
        g += max(d, 0)
        l += max(-d, 0)
    g, l = g / n, l / n
    for i in range(n + 1, len(c)):
        d = c[i] - c[i - 1]
        g = (g * (n - 1) + max(d, 0)) / n
        l = (l * (n - 1) + max(-d, 0)) / n
    return 100.0 if l == 0 else 100 - 100 / (1 + g / l)


def get(path, **p):
    r = requests.get(REST + path, params=p, timeout=20)
    r.raise_for_status()
    return r.json()


def universe():
    out = []
    for x in get("/api/v3/ticker/24hr"):
        s = x["symbol"]
        if not s.endswith("USDT"):
            continue
        b = s[:-4]
        if b in STABLE or b.endswith(("UP", "DOWN", "BULL", "BEAR")) or (b.endswith("B") and b != "BNB"):
            continue
        qv = float(x["quoteVolume"])
        if qv >= CFG["min_qv"]:
            out.append((qv, s))
    out.sort(reverse=True)
    return [s for _, s in out[:CFG["top"]]]


def kl_to_bar(r):
    return (float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5]), float(r[9]), int(r[0]))


def backfill(sym):
    now = time.time() * 1000
    k = get("/api/v3/klines", symbol=sym, interval="15m", limit=CFG["hist"] + 40)
    d = deque(maxlen=CFG["hist"] + 60)
    for r in k:
        if r[6] < now:
            d.append(kl_to_bar(r))
    return d


def fetch_bar(sym, t0):
    try:
        for r in get("/api/v3/klines", symbol=sym, interval="15m", startTime=t0, limit=1):
            if int(r[0]) == t0:
                return kl_to_bar(r)
    except Exception as e:
        log(f"fetch_bar {sym}: {e}")
    return None


def book_imbalance(sym):
    try:
        d = get("/api/v3/depth", symbol=sym, limit=50)
        bids = [(float(p), float(q)) for p, q in d["bids"]]
        asks = [(float(p), float(q)) for p, q in d["asks"]]
        mid = (bids[0][0] + asks[0][0]) / 2
        b = sum(p * q for p, q in bids if p >= mid * 0.99)
        a = sum(p * q for p, q in asks if p <= mid * 1.01)
        return b / (a + b) if a + b > 0 else None
    except Exception as e:
        log(f"carnet {sym}: {e}")
        return None


def equity():
    return st["cash"] + st["reserve"] + sum(p["qty"] * last.get(s, p["entry"]) for s, p in st["pos"].items())


def risk_update():
    eq = equity()
    today = datetime.datetime.utcnow().strftime("%Y-%m-%d")
    if st["day"] != today:
        st["day"], st["day_eq"], st["signals"] = today, eq, 0
    st["peak"] = max(st["peak"], eq)
    if not st["halted"] and eq < st["peak"] * (1 - CFG["max_dd"]):
        st["halted"] = True
        journal(["ARRET", "", "", "", "", f"drawdown -{CFG['max_dd']:.0%} atteint, plus aucun achat"])
        log("ARRET : drawdown max atteint")
    return eq


def can_buy(sym):
    if st["halted"]:
        return "arret drawdown"
    if equity() < st["day_eq"] * (1 - CFG["day_loss"]):
        return "perte du jour"
    if len(st["pos"]) >= CFG["max_pos"]:
        return "6 positions"
    if st["cool"].get(sym, 0) > time.time():
        return "pause apres perte"
    return None


def buy(sym, price, detail):
    amount = min(st["cash"], equity() * CFG["size"])
    if amount < 20:
        return
    px = price * (1 + CFG["slip"])
    qty = amount * (1 - CFG["fee"]) / px
    st["cash"] -= amount
    st["pos"][sym] = dict(entry=px, qty=qty, cost=amount, peak=px, stop=px * (1 - CFG["sl"]),
                          tp1=False, t=time.time(), realized=0.0)
    journal(["ACHAT", sym, f"{px:.8g}", f"{amount:.2f}", "", detail])
    log(f"ACHAT {sym} {px:.8g} {amount:.2f} | {detail}")
    save()


def sell(sym, frac, reason, price):
    p = st["pos"][sym]
    q = p["qty"] * frac
    proceeds = q * price * (1 - CFG["slip"]) * (1 - CFG["fee"])
    cost = p["cost"] * frac
    gain = proceeds - cost
    if gain > 0:
        st["reserve"] += gain * CFG["reserve"]
        proceeds -= gain * CFG["reserve"]
    st["cash"] += proceeds
    p["qty"] -= q
    p["cost"] -= cost
    p["realized"] += gain
    journal(["VENTE", sym, f"{price:.8g}", f"{proceeds:.2f}", f"{gain:+.2f}", reason])
    log(f"VENTE {sym} {reason} {gain:+.2f}")
    if frac >= 0.999:
        st["trades"] += 1
        st["pnl"] += p["realized"]
        if p["realized"] > 0:
            st["wins"] += 1
        else:
            st["cool"][sym] = time.time() + CFG["cooldown"]
        del st["pos"][sym]
    save()


def check_exit(sym, px):
    p = st["pos"][sym]
    p["peak"] = max(p["peak"], px)
    if p["tp1"]:
        p["stop"] = max(p["stop"], p["peak"] * (1 - CFG["trail"]))
    if px <= p["stop"]:
        sell(sym, 1, "stop suiveur" if p["tp1"] else "stop -3 %", px)
        return
    if time.time() - p["t"] > CFG["max_h"]:
        sell(sym, 1, "24 h ecoulees", px)
        return
    if not p["tp1"] and px >= p["entry"] * (1 + CFG["tp1"]):
        sell(sym, 0.5, "moitie a +4 %", px)
        p["tp1"] = True
        p["stop"] = max(p["stop"], p["entry"] * 1.003)


async def evaluate(sym):
    B = list(bars[sym])
    H = CFG["hist"]
    if len(B) < H + 30 or sym in st["pos"]:
        return
    o, h, l, c, v, tbv, _ = B[-1]
    if v <= 0 or c <= o:
        return
    prev = B[-H - 1:-1]
    ratios = [x[5] / x[4] for x in prev if x[4] > 0]
    if len(ratios) < H * 0.8:
        return
    sd = statistics.pstdev(ratios) or 1e-9
    z = (tbv / v - statistics.mean(ratios)) / sd
    vm = statistics.mean(x[4] for x in prev) or 1e-9
    if z < CFG["z"] or v < CFG["volx"] * vm:
        return
    closes = [x[3] for x in B]
    m, s = zl_macd(closes)
    if not (m[-2] <= s[-2] and m[-1] > s[-1]):
        return
    r = rsi(closes)
    st["signals"] += 1
    detail = f"z={z:.1f} vol x{v / vm:.1f} rsi={r:.0f}"
    if r >= CFG["rsi_max"]:
        journal(["REFUS", sym, f"{c:.8g}", "", "", detail + " | RSI trop haut"])
        return
    imb = await asyncio.to_thread(book_imbalance, sym)
    detail += f" carnet={imb:.2f}" if imb is not None else " carnet=?"
    if imb is None or imb < CFG["ob_min"]:
        journal(["REFUS", sym, f"{c:.8g}", "", "", detail + " | carnet vendeur"])
        return
    why = can_buy(sym)
    if why:
        journal(["REFUS", sym, f"{c:.8g}", "", "", detail + f" | {why}"])
        return
    buy(sym, last.get(sym, c), detail)


async def on_kline(sym, k):
    px = float(k["c"])
    last[sym] = px
    hb["t"] = time.time()
    if sym in st["pos"]:
        check_exit(sym, px)
    if not k["x"]:
        return
    t0 = k["t"] // TF * TF
    b = buck.get(sym)
    if b is None or b["t0"] != t0:
        b = buck[sym] = dict(t0=t0, o=float(k["o"]), h=float(k["h"]), l=float(k["l"]), c=px, v=0.0, tbv=0.0, n=0)
    b["h"] = max(b["h"], float(k["h"]))
    b["l"] = min(b["l"], float(k["l"]))
    b["c"] = px
    b["v"] += float(k["v"])
    b["tbv"] += float(k["V"])
    b["n"] += 1
    if (k["t"] + 60000) % TF == 0:
        del buck[sym]
        bar = (b["o"], b["h"], b["l"], b["c"], b["v"], b["tbv"], t0) if b["n"] >= 15 else await asyncio.to_thread(fetch_bar, sym, t0)
        if bar and sym in bars and (not bars[sym] or bars[sym][-1][6] < t0):
            bars[sym].append(bar)
            await evaluate(sym)


def write_status():
    eq = equity()
    lines = ["# Bot temps reel - flux acheteurs (argent fictif)", "",
             f"Mis a jour : {datetime.datetime.utcnow():%d/%m/%Y %H:%M} UTC", "",
             f"- Capital : **{eq:.2f} EUR** ({(eq / 1000 - 1) * 100:+.1f} %)",
             f"- Liquidites : {st['cash']:.2f} | Reserve (gains mis de cote) : {st['reserve']:.2f}",
             f"- Trades termines : {st['trades']} | Gagnants : {st['wins']} | P&L realise : {st['pnl']:+.2f}",
             f"- Signaux aujourd'hui : {st['signals']} | Cryptos surveillees : {len(universe_now)}",
             f"- Etat : {'ARRETE (drawdown)' if st['halted'] else 'actif'} | Dernier tick : {datetime.datetime.utcfromtimestamp(hb['t']):%H:%M:%S} UTC",
             "", "| Position | Entree | Prix | Latent | Stop |", "|---|---|---|---|---|"]
    for s, p in st["pos"].items():
        px = last.get(s, p["entry"])
        lines.append(f"| {s} | {p['entry']:.6g} | {px:.6g} | {(px / p['entry'] - 1) * 100:+.1f} % | {p['stop']:.6g} |")
    open(STATUS, "w").write("\n".join(lines) + "\n")


def publish():
    write_status()
    if not os.path.isdir(os.path.join(DATA, ".git")):
        return
    env = dict(os.environ, GIT_SSH_COMMAND="ssh -i ~/.ssh/deploy_key -o StrictHostKeyChecking=accept-new")
    run = lambda *a: subprocess.run(["git", "-C", DATA, *a], env=env, capture_output=True, text=True, timeout=60)
    run("add", "-A")
    run("commit", "-q", "-m", f"live {datetime.datetime.utcnow():%Y-%m-%d %H:%M}")
    r = run("push", "-q", "origin", "live")
    if r.returncode:
        log(f"push impossible: {r.stderr.strip()[:200]}")


async def housekeeping():
    nxt = 0
    while True:
        await asyncio.sleep(60)
        try:
            risk_update()
            save()
            if time.time() >= nxt:
                await asyncio.to_thread(publish)
                nxt = time.time() + CFG["publish"]
        except Exception as e:
            log(f"housekeeping: {e}")


async def stream(syms, seconds):
    url = WS + "/".join(f"{s.lower()}@kline_1m" for s in syms)
    end = time.time() + seconds
    async with websockets.connect(url, ping_interval=20, ping_timeout=30, max_size=2 ** 22, open_timeout=30) as ws:
        log(f"flux ouvert sur {len(syms)} cryptos")
        async for msg in ws:
            d = json.loads(msg).get("data")
            if d and "k" in d:
                await on_kline(d["s"], d["k"])
            if time.time() > end:
                return


async def main(run_seconds=None):
    load()
    risk_update()
    asyncio.create_task(housekeeping())
    t_end = time.time() + run_seconds if run_seconds else None
    while True:
        try:
            syms = await asyncio.to_thread(universe)
            syms = list(dict.fromkeys(syms + list(st["pos"])))
            universe_now[:] = syms
            for s in syms:
                if s not in bars:
                    bars[s] = await asyncio.to_thread(backfill, s)
                    await asyncio.sleep(0.05)
            log(f"historique pret ({len(syms)} cryptos), capital {equity():.2f}")
            dur = CFG["refresh"] if not t_end else max(5, t_end - time.time())
            await stream(syms, dur)
            if t_end and time.time() >= t_end:
                save()
                write_status()
                return
        except Exception as e:
            log(f"erreur: {e!r} -> reconnexion dans 15 s")
            await asyncio.sleep(15)


if __name__ == "__main__":
    asyncio.run(main())
