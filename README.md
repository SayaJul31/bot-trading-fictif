# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 11/12/2026 05:54 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : indecis** {'vol_ratio': 0.84, 'tendance': -0.24, 'btc_15m': -0.05, 'btc_1h': -0.13, 'acheteurs_1h': 0.466, 'liquidations_x': 0.3}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 103 | -0.18 % | -0.32 % | 38 % | 0.70 |
| retour_moyenne | inactive (pas d'avantage) | 361 | -0.44 % | -0.51 % | 35 % | 0.41 |
| momentum_adaptatif | observation | 16 | -1.42 % | -2.17 % | 31 % | 0.28 |
| rebond_liquidations | inactive (pas d'avantage) | 50 | -0.25 % | -0.56 % | 46 % | 0.73 |
| funding_carry | observation - fictif | 2 | -0.40 % | -0.40 % | 0 % | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 132 | +0.24 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.31 % | -0.38 % | 29 % | 0.58 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 3 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
