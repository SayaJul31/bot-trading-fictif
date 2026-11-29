"""Portefeuille fictif + positions fantomes (chaque signal est suivi pour mesurer l'avantage)."""
import os, json, csv, time, itertools
from .config import CFG, DATA

STATE = os.path.join(DATA, "qa_state.json")
JOURNAL = os.path.join(DATA, "qa_journal.csv")


class Portfolio:
    def __init__(self):
        os.makedirs(DATA, exist_ok=True)
        self.st = dict(cash=CFG["start"], pos={}, shadow={}, peak=CFG["start"], day="", day_eq=CFG["start"],
                       halted=False, results={}, real={}, carry={}, start=time.time(), refused={})
        self.ids = itertools.count(int(time.time()))
        self.prices = {}
        if os.path.exists(STATE):
            try:
                self.st.update(json.load(open(STATE)))
            except Exception:
                pass

    def save(self):
        tmp = STATE + ".tmp"
        json.dump(self.st, open(tmp, "w"))
        os.replace(tmp, STATE)

    def log(self, action, strat, sym, value, detail):
        new = not os.path.exists(JOURNAL)
        with open(JOURNAL, "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["date_utc", "action", "strategie", "crypto", "valeur", "detail"])
            w.writerow([time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()), action, strat, sym, value, detail])

    def equity(self):
        return self.st["cash"] + sum(p["notional"] * self.prices.get(p["sym"], p["entry"]) / p["entry"]
                                     for p in self.st["pos"].values()) + sum(c["notional"] + c["earned"] for c in self.st["carry"].values() if c.get("real"))

    def exposure(self, strat=None):
        return sum(p["notional"] for p in self.st["pos"].values() if strat in (None, p["strat"]))

    def open(self, strat, s, sig, notional=0.0):
        ask = s.ask or s.price
        entry = ask * (1 + CFG["slip"])
        p = dict(strat=strat, sym=s.name, entry=entry, stop=entry * (1 - sig["stop"]), target=entry * (1 + sig["target"]),
                 until=time.time() + sig["hold"] * 60, t=time.time(), notional=notional, why=sig["why"])
        key = str(next(self.ids))
        if notional > 0:
            self.st["cash"] -= notional
            self.st["pos"][key] = p
            self.log("ACHAT", strat, s.name, f"{notional:.2f}", f"{entry:.6g} | {sig['why']}")
        else:
            self.st["shadow"][key] = p

    def check_exits(self, s):
        px = s.price
        self.prices[s.name] = px
        for book, real in (("shadow", False), ("pos", True)):
            for k, p in list(self.st[book].items()):
                if p["sym"] != s.name:
                    continue
                why = None
                if px <= p["stop"]:
                    why, fill = "stop", min(px, p["stop"])
                elif px >= p["target"]:
                    why, fill = "objectif", px
                elif time.time() > p["until"]:
                    why, fill = "duree max", px
                if not why:
                    continue
                fill *= 1 - CFG["slip"]
                ret = fill * (1 - CFG["fee"]) / (p["entry"] * (1 + CFG["fee"])) - 1
                if not real:   # l'avantage se mesure sur les signaux fantomes (pas de double comptage)
                    self.st["results"].setdefault(p["strat"], []).append(round(ret, 6))
                    self.st["results"][p["strat"]] = self.st["results"][p["strat"]][-500:]
                else:
                    self.st["cash"] += p["notional"] * (1 + ret)
                    self.st["real"].setdefault(p["strat"], []).append(round(ret, 6))
                    self.log("VENTE", p["strat"], p["sym"], f"{p['notional'] * ret:+.2f}", f"{why} {ret * 100:+.2f} %")
                del self.st[book][k]

    def reconcile(self):
        bad = [k for k, p in self.st["pos"].items() if p["notional"] <= 0 or p["entry"] <= 0]
        for k in bad:
            del self.st["pos"][k]
        if self.st["cash"] < -0.01:
            self.log("ALERTE", "", "", f"{self.st['cash']:.2f}", "liquidites negatives : reconciliation")
        return not bad
