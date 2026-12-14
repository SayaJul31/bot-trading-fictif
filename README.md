# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 14/12/2026 10:23 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : tendance_baissiere** {'vol_ratio': 0.73, 'tendance': -0.47, 'btc_15m': -0.19, 'btc_1h': -0.42, 'acheteurs_1h': 0.521, 'liquidations_x': 2.9}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 125 | -0.25 % | -0.38 % | 38 % | 0.62 |
| retour_moyenne | inactive (pas d'avantage) | 473 | -0.33 % | -0.40 % | 42 % | 0.51 |
| momentum_adaptatif | observation | 17 | -1.36 % | -2.06 % | 29 % | 0.28 |
| rebond_liquidations | inactive (pas d'avantage) | 51 | -0.24 % | -0.55 % | 45 % | 0.73 |
| funding_carry | observation - fictif | 4 | -0.39 % | -0.40 % | 0 % | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 133 | +0.24 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.24 % | -0.31 % | 32 % | 0.63 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 3 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
