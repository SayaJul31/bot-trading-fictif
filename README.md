# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 05/12/2026 10:40 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : panique** {'vol_ratio': 1.78, 'tendance': -0.71, 'btc_15m': 0.46, 'btc_1h': 0.72, 'acheteurs_1h': 0.488, 'liquidations_x': 10.0}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 53 | -0.35 % | -0.55 % | 34 % | 0.50 |
| retour_moyenne | inactive (pas d'avantage) | 162 | -0.55 % | -0.64 % | 31 % | 0.30 |
| momentum_adaptatif | observation | 6 | -2.22 % | -3.89 % | 17 % | 0.26 |
| rebond_liquidations | observation | 20 | -0.82 % | -1.50 % | 35 % | 0.51 |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 85 | +0.29 % | +0.25 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 269 | -0.40 % | -0.49 % | 26 % | 0.47 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 1 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
