# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 07/12/2026 01:59 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : indecis** {'vol_ratio': 0.99, 'tendance': -0.11, 'btc_15m': 0.82, 'btc_1h': 0.82, 'acheteurs_1h': 0.46, 'liquidations_x': 0.0}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 79 | -0.18 % | -0.35 % | 41 % | 0.72 |
| retour_moyenne | inactive (pas d'avantage) | 217 | -0.44 % | -0.52 % | 36 % | 0.40 |
| momentum_adaptatif | observation | 7 | -1.90 % | -3.34 % | 29 % | 0.27 |
| rebond_liquidations | observation | 29 | -0.38 % | -0.90 % | 45 % | 0.70 |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 100 | +0.26 % | +0.22 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 344 | -0.33 % | -0.42 % | 29 % | 0.55 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 4 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
