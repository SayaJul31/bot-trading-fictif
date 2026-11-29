"""Gestionnaire de risque INDEPENDANT : il a le dernier mot sur chaque ordre."""
import os, time
from .config import CFG, DATA


class Risk:
    def __init__(self, pf):
        self.pf = pf
        self.health = dict(bad_data=0, ws_errors=0)

    def emergency(self):
        return os.path.exists(os.path.join(DATA, "STOP"))

    def check(self, strat, s, notional):
        pf, st = self.pf, self.pf.st
        eq = pf.equity()
        if self.emergency():
            return "arret d'urgence (fichier STOP)"
        if st["halted"]:
            return "arret : drawdown max atteint"
        if eq < st["day_eq"] * (1 - CFG["day_loss"]):
            return "limite de perte du jour"
        if not s.fresh(CFG["stale"]):
            return "donnees trop vieilles ou suspectes"
        sp = s.spread()
        if sp is None or sp > CFG["max_spread"]:
            return "spread trop large (slippage)"
        if len(st["pos"]) >= CFG["max_pos"]:
            return "nombre max de positions"
        if any(p["sym"] == s.name for p in st["pos"].values()):
            return "deja en position sur cette crypto"
        if pf.exposure() + notional > eq * CFG["max_expo"]:
            return "exposition globale max"
        if pf.exposure(strat) + notional > eq * CFG["max_strat"]:
            return "limite de la strategie"
        alts = sum(p["notional"] for p in st["pos"].values() if p["sym"] not in ("BTCUSDT", "ETHUSDT"))
        if s.name not in ("BTCUSDT", "ETHUSDT") and alts + notional > eq * 0.4:
            return "risque de correlation (trop d'altcoins)"
        if notional > st["cash"]:
            return "liquidites insuffisantes"
        return None

    def update(self):
        st, eq = self.pf.st, self.pf.equity()
        today = time.strftime("%Y-%m-%d", time.gmtime())
        if st["day"] != today:
            st["day"], st["day_eq"] = today, eq
        st["peak"] = max(st["peak"], eq)
        if not st["halted"] and eq < st["peak"] * (1 - CFG["max_dd"]):
            st["halted"] = True
            self.pf.log("ARRET", "", "", "", "drawdown max atteint, plus aucun achat")
