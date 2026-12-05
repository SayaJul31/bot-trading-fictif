# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 05/12/2026 18:41 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : tendance_haussiere** {'vol_ratio': 0.77, 'tendance': 1.05, 'btc_15m': -1.08, 'btc_1h': -2.06, 'acheteurs_1h': 0.528, 'liquidations_x': 2.0}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 56 | -0.20 % | -0.43 % | 36 % | 0.70 |
| retour_moyenne | inactive (pas d'avantage) | 163 | -0.54 % | -0.63 % | 31 % | 0.31 |
| momentum_adaptatif | observation | 6 | -2.22 % | -3.89 % | 17 % | 0.26 |
| rebond_liquidations | observation | 24 | -0.56 % | -1.18 % | 38 % | 0.63 |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 96 | +0.26 % | +0.23 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 284 | -0.38 % | -0.48 % | 26 % | 0.50 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 1 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
