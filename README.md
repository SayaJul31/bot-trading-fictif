# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 27/12/2026 00:41 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : distribution_potentielle** {'vol_ratio': 0.83, 'tendance': 0.08, 'btc_15m': -0.07, 'btc_1h': 0.11, 'acheteurs_1h': 0.603, 'liquidations_x': 0.1}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 193 | -0.35 % | -0.45 % | 35 % | 0.50 |
| retour_moyenne | inactive (pas d'avantage) | 500 | -0.19 % | -0.26 % | 51 % | 0.68 |
| momentum_adaptatif | observation | 23 | -1.08 % | -1.78 % | 35 % | 0.43 |
| rebond_liquidations | inactive (pas d'avantage) | 89 | -0.21 % | -0.40 % | 45 % | 0.69 |
| funding_carry | observation - fictif | 12 | -0.36 % | -0.38 % | 0 % | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 141 | +0.23 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.35 % | -0.41 % | 29 % | 0.42 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 8 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
