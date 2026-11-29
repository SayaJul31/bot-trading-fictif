"""Strategies independantes. Chacune propose ; c'est le cerveau (brain) qui decide,
selon l'avantage MESURE de la strategie, et le gestionnaire de risque qui autorise."""
import random


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


class Strat:
    name, regimes, needs, desc, disabled = "", set(), set(), "", None
    def signal(self, s, f, regime, ctx):
        return None


class OrderFlow(Strat):
    name = "desequilibre_flux"
    desc = "Pic d'acheteurs agressifs + volume + carnet d'ordres acheteur"
    regimes = {"tendance_haussiere", "consolidation", "accumulation_potentielle", "indecis"}
    def signal(self, s, f, regime, ctx):
        if f["flowz"] >= 2.5 and f["volx"] >= 2 and (s.imb or 0) >= 0.6 and f["ret1"] > 0 and f["ret15"] < 0.03:
            d = clamp(2 * f["sig"] * 30 ** 0.5, 0.006, 0.03)
            return dict(stop=d, target=2 * d, hold=60, why=f"flux z={f['flowz']:.1f} vol x{f['volx']:.1f} carnet {s.imb:.2f}")


class MeanReversion(Strat):
    name = "retour_moyenne"
    desc = "Ecart extreme sous le prix moyen pondere (VWAP 1 h) en marche sans tendance"
    regimes = {"consolidation", "accumulation_potentielle", "distribution_potentielle", "indecis"}
    def signal(self, s, f, regime, ctx):
        gap = f["vwap"] / f["price"] - 1
        if f["pz"] <= -2.5 and f["ret1"] > 0 and gap >= 0.004:
            return dict(stop=clamp(1.5 * gap, 0.006, 0.03), target=gap, hold=90, why=f"ecart {f['pz']:.1f} sigma")


class AdaptiveMomentum(Strat):
    name = "momentum_adaptatif"
    desc = "Hausse forte par rapport a la volatilite propre, acheteurs majoritaires, open interest en hausse"
    regimes = {"tendance_haussiere"}
    def signal(self, s, f, regime, ctx):
        oi = s.oi_change()
        if f["ret60"] > 3 * f["sig"] * 60 ** 0.5 and f["flow60"] > 0.55 and f["price"] > f["vwap"] and (oi is None or oi >= 0):
            d = clamp(2.5 * f["sig"] * 60 ** 0.5, 0.01, 0.05)
            return dict(stop=d, target=3 * d, hold=240, why=f"+{f['ret60'] * 100:.1f} % en 1 h, OI {'?' if oi is None else f'{oi * 100:+.1f} %'}")


class LiquidationRebound(Strat):
    name = "rebond_liquidations"
    desc = "Rebond apres une cascade de liquidations de positions longues"
    regimes = {"panique", "volatilite_extreme", "tendance_baissiere", "indecis"}
    needs = {"futures"}
    def signal(self, s, f, regime, ctx):
        l5 = s.liq_usd(300)
        avg5 = s.liq_usd(6 * 3600) / 72
        if l5 > max(3 * avg5, 200000) and f["ret1"] > 0 and (s.imb or 0) >= 0.55:
            d = clamp(f["price"] / f["low30"] - 1 + 0.003, 0.006, 0.04)
            return dict(stop=d, target=1.5 * d, hold=60, why=f"liquidations 5 min {l5 / 1e3:.0f} k$")


class RandomReference(Strat):
    name = "reference_hasard"
    desc = "Reference : entrees au hasard, memes sorties. Ne trade jamais, sert de comparaison"
    regimes = None
    def signal(self, s, f, regime, ctx):
        d = clamp(2 * f["sig"] * 30 ** 0.5, 0.006, 0.03)
        return dict(stop=d, target=2 * d, hold=60, why="hasard")


class StatArb(Strat):
    name = "arbitrage_statistique"
    desc = "Paires d'actifs co-integres"
    disabled = "necessite la vente a decouvert (interdite sans levier) : non activable honnetement"


class MarketMaking(Strat):
    name = "market_making"
    desc = "Ordres limites des deux cotes du carnet"
    disabled = "impossible a simuler de facon fiable sans position dans la file d'attente : non validable"


DIRECTIONAL = [OrderFlow(), MeanReversion(), AdaptiveMomentum(), LiquidationRebound()]
REFERENCE = RandomReference()
DISABLED = [StatArb(), MarketMaking()]
SPECIAL = {"funding_carry": "Portage du taux de financement (achat comptant + vente perpetuel, sans levier net)",
           "arbitrage_plateformes": "Ecart de prix Binance / OKX apres tous les couts"}
