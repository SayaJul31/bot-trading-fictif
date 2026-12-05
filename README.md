# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 05/12/2026 16:10 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : indecis** {'vol_ratio': 0.73, 'tendance': -0.23, 'btc_15m': 0.21, 'btc_1h': -0.99, 'acheteurs_1h': 0.514, 'liquidations_x': 0.3}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 54 | -0.36 % | -0.56 % | 33 % | 0.49 |
| retour_moyenne | inactive (pas d'avantage) | 162 | -0.55 % | -0.64 % | 31 % | 0.30 |
| momentum_adaptatif | observation | 6 | -2.22 % | -3.89 % | 17 % | 0.26 |
| rebond_liquidations | observation | 24 | -0.56 % | -1.18 % | 38 % | 0.63 |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 96 | +0.26 % | +0.23 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 278 | -0.40 % | -0.50 % | 26 % | 0.47 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 3 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
