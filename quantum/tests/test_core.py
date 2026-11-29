"""Tests unitaires : python3 tests/test_core.py"""
import os, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["QA_DATA"] = tempfile.mkdtemp()
from qa.brain import summary, status, size_frac, monte_carlo
from qa.market import Sym, features
from qa.regime import detect
from qa.portfolio import Portfolio
from qa.risk import Risk


def bars(sym, n, drift=0.0, flow=0.5):
    p = 100.0
    for i in range(n):
        o = p; p *= 1 + drift + (0.001 if i % 2 else -0.001)
        sym.bars.append(dict(t=i * 60000, o=o, h=max(o, p) * 1.0005, l=min(o, p) * 0.9995, c=p, v=10.0, bv=10.0 * flow, q=10.0 * p))
    sym.price = p


def test_brain():
    assert status(summary([0.01] * 10)) == "observation"
    good = summary([0.01, -0.005] * 30)
    assert status(good) == "ACTIVE" and 0 < size_frac(good) <= 0.10
    bad = summary([-0.01, 0.005] * 30)
    assert status(bad).startswith("inactive") and size_frac(bad) == 0
    shift = summary([0.01, 0.0] * 40 + [-0.02] * 30)
    assert shift["shift"]
    assert monte_carlo([0.01, -0.005] * 30)["ruine"] == 0


def test_features_regime():
    s = Sym("BTCUSDT"); bars(s, 300, drift=0.0004, flow=0.6)
    f = features(s); assert f and f["flow"] > 0.55
    reg, info = detect(s, 0, 0); assert reg == "tendance_haussiere", (reg, info)
    s2 = Sym("BTCUSDT"); bars(s2, 300, drift=0.0, flow=0.5)
    assert detect(s2, 0, 0)[0] in ("consolidation", "indecis")


def test_data_guard():
    s = Sym("X"); s.price = 100
    assert s.on_kline(dict(c="300", x=False)) is False and s.suspect_until > time.time()


def test_portfolio_risk():
    pf = Portfolio(); rk = Risk(pf)
    s = Sym("ETHUSDT"); s.price, s.bid, s.ask, s.t, s.book_t = 100, 99.99, 100.01, time.time(), time.time()
    assert rk.check("x", s, 50) is None
    pf.open("x", s, dict(stop=0.02, target=0.04, hold=60, why="t"), 100)
    assert abs(pf.equity() - 1000) < 1
    assert rk.check("x", s, 50) == "deja en position sur cette crypto"
    s.price = 105; pf.check_exits(s)
    assert not pf.st["pos"] and pf.st["cash"] > 1000
    s2 = Sym("SOLUSDT"); s2.price, s2.bid, s2.ask, s2.t, s2.book_t = 10, 9.9, 10.1, time.time(), time.time()
    assert rk.check("x", s2, 50) == "spread trop large (slippage)"
    s2.ask = 10.001; s2.bid = 9.999
    assert rk.check("x", s2, 700) == "exposition globale max"
    assert rk.check("x", s2, 400) == "limite de la strategie"


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("OK", n)
