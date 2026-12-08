# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 08/12/2026 18:22 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : indecis** {'vol_ratio': 1.12, 'tendance': 0.43, 'btc_15m': -0.19, 'btc_1h': 2.01, 'acheteurs_1h': 0.55, 'liquidations_x': 3.0}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 92 | -0.16 % | -0.32 % | 40 % | 0.73 |
| retour_moyenne | inactive (pas d'avantage) | 287 | -0.48 % | -0.55 % | 35 % | 0.36 |
| momentum_adaptatif | observation | 8 | -1.46 % | -2.78 % | 38 % | 0.36 |
| rebond_liquidations | inactive (pas d'avantage) | 36 | -0.30 % | -0.72 % | 44 % | 0.74 |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | ACTIVE - fictif | 130 | +0.24 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 416 | -0.31 % | -0.39 % | 30 % | 0.56 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 6 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
