import statistics

REGIMES = ["tendance_haussiere", "tendance_baissiere", "consolidation", "accumulation_potentielle",
           "distribution_potentielle", "panique", "volatilite_extreme", "indecis"]


def ema(xs, n):
    k, e = 2 / (n + 1), xs[0]
    for x in xs[1:]:
        e += k * (x - e)
    return e


def detect(btc, liq15, liq15_avg):
    """Regime du marche a partir du Bitcoin (sur 4 h de bougies 1 min) et des liquidations.
    Les seuils sont des hypotheses de depart : ils sont journalises pour etre verifies."""
    B = list(btc.bars)
    if len(B) < 240:
        return "chauffe", {}
    c = [b["c"] for b in B[-240:]]
    r = [c[i] / c[i - 1] - 1 for i in range(1, len(c))]
    vr = (statistics.pstdev(r[-60:]) or 1e-9) / (statistics.pstdev(r) or 1e-9)
    trend = (ema(c, 60) - ema(c, 240)) / c[-1]
    r15, r60 = c[-1] / c[-16] - 1, c[-1] / c[-61] - 1
    tv = sum(b["v"] for b in B[-60:])
    flow60 = sum(b["bv"] for b in B[-60:]) / tv if tv else 0.5
    liqx = liq15 / liq15_avg if liq15_avg else 0
    info = dict(vol_ratio=round(vr, 2), tendance=round(trend * 100, 2), btc_15m=round(r15 * 100, 2),
                btc_1h=round(r60 * 100, 2), acheteurs_1h=round(flow60, 3), liquidations_x=round(liqx, 1))
    if r15 < -0.025 or (vr > 2 and r15 < -0.01 and liqx > 3):
        return "panique", info
    if vr > 2.5:
        return "volatilite_extreme", info
    if trend > 0.003 and r60 > 0:
        return "tendance_haussiere", info
    if trend < -0.003 and r60 < 0:
        return "tendance_baissiere", info
    if abs(trend) < 0.0015 and vr < 1.2:
        if flow60 > 0.53:
            return "accumulation_potentielle", info
        if flow60 < 0.47:
            return "distribution_potentielle", info
        return "consolidation", info
    return "indecis", info
