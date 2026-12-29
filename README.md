# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 29/12/2026 19:19 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : distribution_potentielle** {'vol_ratio': 0.71, 'tendance': -0.25, 'btc_15m': -0.04, 'btc_1h': -0.08, 'acheteurs_1h': 0.488, 'liquidations_x': 0.4}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 201 | -0.35 % | -0.45 % | 34 % | 0.50 |
| retour_moyenne | inactive (pas d'avantage) | 500 | -0.23 % | -0.29 % | 50 % | 0.62 |
| momentum_adaptatif | observation | 23 | -1.08 % | -1.78 % | 35 % | 0.43 |
| rebond_liquidations | inactive (pas d'avantage) | 94 | -0.21 % | -0.38 % | 45 % | 0.68 |
| funding_carry | observation - fictif | 12 | -0.36 % | -0.38 % | 0 % | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 142 | +0.23 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.47 % | -0.52 % | 26 % | 0.24 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 7 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
