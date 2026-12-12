# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 12/12/2026 07:57 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : distribution_potentielle** {'vol_ratio': 1.02, 'tendance': 0.03, 'btc_15m': -0.17, 'btc_1h': -0.15, 'acheteurs_1h': 0.487, 'liquidations_x': 0.4}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 116 | -0.17 % | -0.30 % | 40 % | 0.70 |
| retour_moyenne | inactive (pas d'avantage) | 396 | -0.37 % | -0.44 % | 38 % | 0.47 |
| momentum_adaptatif | observation | 16 | -1.42 % | -2.17 % | 31 % | 0.28 |
| rebond_liquidations | inactive (pas d'avantage) | 50 | -0.25 % | -0.56 % | 46 % | 0.73 |
| funding_carry | observation - fictif | 3 | -0.39 % | -0.40 % | 0 % | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 133 | +0.24 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.28 % | -0.36 % | 30 % | 0.60 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 4 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
