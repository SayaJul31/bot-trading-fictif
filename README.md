# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 09/12/2026 09:36 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : tendance_haussiere** {'vol_ratio': 0.76, 'tendance': 0.48, 'btc_15m': -0.19, 'btc_1h': -0.36, 'acheteurs_1h': 0.512, 'liquidations_x': 3.1}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 97 | -0.17 % | -0.32 % | 39 % | 0.72 |
| retour_moyenne | inactive (pas d'avantage) | 309 | -0.47 % | -0.54 % | 35 % | 0.39 |
| momentum_adaptatif | observation | 8 | -1.46 % | -2.78 % | 38 % | 0.36 |
| rebond_liquidations | inactive (pas d'avantage) | 37 | -0.28 % | -0.69 % | 46 % | 0.75 |
| funding_carry | observation - fictif | 1 | - | - | - | - |
| arbitrage_plateformes | ACTIVE - fictif | 130 | +0.24 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 447 | -0.32 % | -0.40 % | 30 % | 0.56 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 3 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
