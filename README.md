# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 05/12/2026 21:11 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : indecis** {'vol_ratio': 0.62, 'tendance': -0.24, 'btc_15m': 0.45, 'btc_1h': -0.12, 'acheteurs_1h': 0.558, 'liquidations_x': 0.1}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 58 | -0.18 % | -0.40 % | 38 % | 0.72 |
| retour_moyenne | inactive (pas d'avantage) | 163 | -0.54 % | -0.63 % | 31 % | 0.31 |
| momentum_adaptatif | observation | 6 | -2.22 % | -3.89 % | 17 % | 0.26 |
| rebond_liquidations | observation | 25 | -0.51 % | -1.10 % | 40 % | 0.65 |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 96 | +0.26 % | +0.23 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 288 | -0.38 % | -0.48 % | 26 % | 0.50 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 5 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
