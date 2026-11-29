import time, statistics
from collections import deque


class Sym:
    """Etat temps reel d'une crypto + garde-fous sur les donnees."""
    def __init__(s, name):
        s.name = name
        s.bars = deque(maxlen=400)
        s.price = s.bid = s.ask = s.imb = None
        s.t = s.book_t = s.suspect_until = 0
        s.funding = s.next_funding = None
        s.oi = deque(maxlen=60)
        s.liq = deque(maxlen=3000)
        s.new_bar = False
        s.okx_bid = s.okx_ask = None
        s.okx_t = 0

    def on_kline(s, k):
        now = time.time()
        c = float(k["c"])
        if s.price and abs(c / s.price - 1) > 0.25:
            s.suspect_until = now + 600
            return False
        s.price, s.t = c, now
        if k["x"]:
            b = dict(t=k["t"], o=float(k["o"]), h=float(k["h"]), l=float(k["l"]), c=c,
                     v=float(k["v"]), bv=float(k["V"]), q=float(k["q"]))
            if not s.bars or s.bars[-1]["t"] < b["t"]:
                s.bars.append(b)
                s.new_bar = True
        return True

    def on_depth(s, d):
        bids = [(float(p), float(q)) for p, q in d.get("bids", [])]
        asks = [(float(p), float(q)) for p, q in d.get("asks", [])]
        if not bids or not asks or bids[0][0] >= asks[0][0]:
            return
        s.bid, s.ask = bids[0][0], asks[0][0]
        bv = sum(p * q for p, q in bids)
        av = sum(p * q for p, q in asks)
        s.imb = bv / (bv + av)
        s.book_t = time.time()

    def spread(s):
        return s.ask / s.bid - 1 if s.bid and s.ask else None

    def fresh(s, stale):
        now = time.time()
        return now - s.t < stale and now - s.book_t < stale and now > s.suspect_until

    def liq_usd(s, secs):
        cut = time.time() - secs
        return sum(u for t, u in s.liq if t >= cut)

    def oi_change(s, secs=3600):
        if len(s.oi) < 2:
            return None
        now = time.time()
        old = [v for t, v in s.oi if t <= now - secs * 0.8]
        return s.oi[-1][1] / old[-1] - 1 if old else None


def backfill_bar(r):
    return dict(t=int(r[0]), o=float(r[1]), h=float(r[2]), l=float(r[3]), c=float(r[4]),
                v=float(r[5]), q=float(r[7]), bv=float(r[9]))


def features(s):
    B = list(s.bars)
    if len(B) < 130:
        return None
    c = [b["c"] for b in B]
    rets = [c[i] / c[i - 1] - 1 for i in range(1, len(c))]
    sig = statistics.pstdev(rets[-120:]) or 1e-9
    v = [b["v"] for b in B]
    vm = statistics.mean(v[-61:-1]) or 1e-9

    def flow(a, b):
        tv = sum(x["v"] for x in B[a:b])
        return sum(x["bv"] for x in B[a:b]) / tv if tv > 0 else 0.5
    n = len(B)
    fl = flow(n - 5, n)
    hist = [flow(i - 5, i) for i in range(n - 120, n - 5)]
    fz = (fl - statistics.mean(hist)) / (statistics.pstdev(hist) or 1e-9)
    w = B[-60:]
    tv = sum(b["v"] for b in w)
    vw = sum(b["q"] for b in w) / tv if tv > 0 else c[-1]
    sd = statistics.pstdev([b["c"] - vw for b in w]) or 1e-9
    return dict(price=c[-1], sig=sig, ret1=rets[-1], ret15=c[-1] / c[-16] - 1, ret60=c[-1] / c[-61] - 1,
                volx=v[-1] / vm, flow=fl, flowz=fz, flow60=flow(n - 60, n), vwap=vw, pz=(c[-1] - vw) / sd,
                low30=min(b["l"] for b in B[-30:]))
