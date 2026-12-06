# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 06/12/2026 15:51 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : tendance_haussiere** {'vol_ratio': 0.78, 'tendance': 0.72, 'btc_15m': -0.53, 'btc_1h': 0.92, 'acheteurs_1h': 0.532, 'liquidations_x': 24.0}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 71 | -0.19 % | -0.37 % | 41 % | 0.71 |
| retour_moyenne | inactive (pas d'avantage) | 186 | -0.47 % | -0.55 % | 36 % | 0.36 |
| momentum_adaptatif | observation | 6 | -2.22 % | -3.89 % | 17 % | 0.26 |
| rebond_liquidations | observation | 26 | -0.45 % | -1.02 % | 42 % | 0.68 |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 99 | +0.26 % | +0.22 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 326 | -0.32 % | -0.41 % | 28 % | 0.56 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 4 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
