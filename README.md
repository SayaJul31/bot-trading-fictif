# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 11/12/2026 18:55 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : tendance_haussiere** {'vol_ratio': 0.49, 'tendance': 0.42, 'btc_15m': -0.02, 'btc_1h': -0.56, 'acheteurs_1h': 0.502, 'liquidations_x': 0.1}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 111 | -0.17 % | -0.31 % | 39 % | 0.71 |
| retour_moyenne | inactive (pas d'avantage) | 387 | -0.38 % | -0.45 % | 37 % | 0.46 |
| momentum_adaptatif | observation | 16 | -1.42 % | -2.17 % | 31 % | 0.28 |
| rebond_liquidations | inactive (pas d'avantage) | 50 | -0.25 % | -0.56 % | 46 % | 0.73 |
| funding_carry | observation - fictif | 2 | -0.40 % | -0.40 % | 0 % | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 133 | +0.24 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.30 % | -0.37 % | 29 % | 0.58 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 5 | Portages en cours : 1

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
