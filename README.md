# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 06/12/2026 21:58 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : indecis** {'vol_ratio': 0.67, 'tendance': 0.24, 'btc_15m': -0.27, 'btc_1h': -0.47, 'acheteurs_1h': 0.349, 'liquidations_x': 0.7}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 76 | -0.14 % | -0.32 % | 42 % | 0.77 |
| retour_moyenne | inactive (pas d'avantage) | 192 | -0.40 % | -0.49 % | 38 % | 0.44 |
| momentum_adaptatif | observation | 7 | -1.90 % | -3.34 % | 29 % | 0.27 |
| rebond_liquidations | observation | 26 | -0.45 % | -1.02 % | 42 % | 0.68 |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 100 | +0.26 % | +0.22 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 336 | -0.33 % | -0.42 % | 29 % | 0.55 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 9 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
