"""Cerveau : mesure l'avantage reel de chaque strategie a partir de TOUS ses signaux
(suivis en fantome), active / coupe les strategies et calcule la taille des positions."""
import math, statistics, random
from .config import CFG


def summary(r):
    n = len(r)
    out = dict(n=n, ev=None, lcb=None, win=None, pf=None, avg_win=None, avg_loss=None, shift=False)
    if n < 2:
        return out
    m, sd = statistics.mean(r), statistics.stdev(r) or 1e-9
    w = [x for x in r if x > 0]
    l = [x for x in r if x <= 0]
    out.update(ev=m, sd=sd, lcb=m - CFG["z_conf"] * sd / math.sqrt(n), win=len(w) / n,
               avg_win=statistics.mean(w) if w else 0, avg_loss=statistics.mean(l) if l else 0,
               pf=(sum(w) / -sum(l)) if l and sum(l) < 0 else None)
    if n >= 60:
        a, b = r[:-30], r[-30:]
        se = math.sqrt(statistics.variance(a) / len(a) + statistics.variance(b) / len(b)) or 1e-9
        out["shift"] = (statistics.mean(b) - statistics.mean(a)) / se < -2
    return out


def status(st):
    if st["n"] < CFG["min_n"]:
        return "observation"
    if st["shift"]:
        return "coupee (comportement change)"
    if st["lcb"] - CFG["ev_margin"] > 0:
        return "ACTIVE"
    return "inactive (pas d'avantage)"


def size_frac(st):
    if status(st) != "ACTIVE":
        return 0
    return max(0, min(CFG["max_pos_frac"], CFG["kelly_mult"] * st["ev"] / (st["sd"] ** 2)))


def monte_carlo(r, frac=0.10, n_trades=300, sims=1000, seed=1):
    if len(r) < CFG["min_n"]:
        return None
    rnd = random.Random(seed)
    ruins, dds = 0, []
    for _ in range(sims):
        eq = peak = 1.0
        mdd = 0
        for _ in range(n_trades):
            eq *= 1 + frac * rnd.choice(r)
            peak = max(peak, eq)
            mdd = max(mdd, 1 - eq / peak)
            if eq < 0.5:
                ruins += 1
                break
        dds.append(mdd)
    dds.sort()
    return dict(ruine=ruins / sims, dd_median=dds[len(dds) // 2], dd_p95=dds[int(len(dds) * 0.95)])
