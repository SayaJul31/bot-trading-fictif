# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 30/12/2026 19:50 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : tendance_baissiere** {'vol_ratio': 0.83, 'tendance': -0.37, 'btc_15m': 0.19, 'btc_1h': -0.07, 'acheteurs_1h': 0.433, 'liquidations_x': 1.1}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 207 | -0.35 % | -0.44 % | 33 % | 0.49 |
| retour_moyenne | inactive (pas d'avantage) | 500 | -0.20 % | -0.26 % | 50 % | 0.67 |
| momentum_adaptatif | observation | 23 | -1.08 % | -1.78 % | 35 % | 0.43 |
| rebond_liquidations | inactive (pas d'avantage) | 96 | -0.23 % | -0.39 % | 44 % | 0.67 |
| funding_carry | observation - fictif | 12 | -0.36 % | -0.38 % | 0 % | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 227 | +0.17 % | +0.15 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.47 % | -0.51 % | 27 % | 0.24 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 10 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
