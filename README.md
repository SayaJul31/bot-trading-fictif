# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 06/12/2026 23:28 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : distribution_potentielle** {'vol_ratio': 1.23, 'tendance': -0.27, 'btc_15m': 0.09, 'btc_1h': 0.55, 'acheteurs_1h': 0.476, 'liquidations_x': 0.7}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 78 | -0.17 % | -0.35 % | 41 % | 0.73 |
| retour_moyenne | inactive (pas d'avantage) | 209 | -0.45 % | -0.54 % | 35 % | 0.40 |
| momentum_adaptatif | observation | 7 | -1.90 % | -3.34 % | 29 % | 0.27 |
| rebond_liquidations | observation | 27 | -0.47 % | -1.02 % | 41 % | 0.66 |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 100 | +0.26 % | +0.22 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 339 | -0.34 % | -0.43 % | 28 % | 0.54 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 5 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
