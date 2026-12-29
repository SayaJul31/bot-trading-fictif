# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 29/12/2026 07:17 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : distribution_potentielle** {'vol_ratio': 1.06, 'tendance': -0.17, 'btc_15m': -0.09, 'btc_1h': -0.25, 'acheteurs_1h': 0.292, 'liquidations_x': 13.7}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 200 | -0.35 % | -0.45 % | 34 % | 0.50 |
| retour_moyenne | inactive (pas d'avantage) | 500 | -0.24 % | -0.30 % | 50 % | 0.61 |
| momentum_adaptatif | observation | 23 | -1.08 % | -1.78 % | 35 % | 0.43 |
| rebond_liquidations | inactive (pas d'avantage) | 92 | -0.21 % | -0.38 % | 45 % | 0.69 |
| funding_carry | observation - fictif | 12 | -0.36 % | -0.38 % | 0 % | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 141 | +0.23 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.44 % | -0.48 % | 27 % | 0.28 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 8 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
