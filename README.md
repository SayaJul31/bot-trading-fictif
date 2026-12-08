# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 08/12/2026 15:51 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : tendance_baissiere** {'vol_ratio': 1.12, 'tendance': -1.03, 'btc_15m': -0.06, 'btc_1h': -0.81, 'acheteurs_1h': 0.443, 'liquidations_x': 1.2}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 92 | -0.16 % | -0.32 % | 40 % | 0.73 |
| retour_moyenne | inactive (pas d'avantage) | 282 | -0.47 % | -0.54 % | 35 % | 0.37 |
| momentum_adaptatif | observation | 8 | -1.46 % | -2.78 % | 38 % | 0.36 |
| rebond_liquidations | inactive (pas d'avantage) | 35 | -0.29 % | -0.73 % | 46 % | 0.74 |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | ACTIVE - fictif | 130 | +0.24 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 411 | -0.32 % | -0.40 % | 29 % | 0.56 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 9 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
