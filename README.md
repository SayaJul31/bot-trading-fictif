# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 16/12/2026 15:44 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : tendance_baissiere** {'vol_ratio': 1.18, 'tendance': -0.99, 'btc_15m': -0.53, 'btc_1h': -1.35, 'acheteurs_1h': 0.449, 'liquidations_x': 10.7}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 140 | -0.31 % | -0.44 % | 36 % | 0.56 |
| retour_moyenne | inactive (pas d'avantage) | 500 | -0.31 % | -0.37 % | 44 % | 0.54 |
| momentum_adaptatif | observation | 18 | -1.58 % | -2.28 % | 28 % | 0.24 |
| rebond_liquidations | inactive (pas d'avantage) | 62 | -0.20 % | -0.46 % | 47 % | 0.76 |
| funding_carry | observation - fictif | 4 | -0.39 % | -0.40 % | 0 % | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 134 | +0.24 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.15 % | -0.22 % | 31 % | 0.73 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 7 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
