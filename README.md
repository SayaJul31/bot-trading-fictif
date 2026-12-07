# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 07/12/2026 21:43 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : distribution_potentielle** {'vol_ratio': 0.92, 'tendance': -0.03, 'btc_15m': -0.23, 'btc_1h': -0.55, 'acheteurs_1h': 0.333, 'liquidations_x': 0.4}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 90 | -0.17 % | -0.32 % | 40 % | 0.73 |
| retour_moyenne | inactive (pas d'avantage) | 243 | -0.46 % | -0.54 % | 34 % | 0.38 |
| momentum_adaptatif | observation | 7 | -1.90 % | -3.34 % | 29 % | 0.27 |
| rebond_liquidations | inactive (pas d'avantage) | 34 | -0.29 % | -0.74 % | 47 % | 0.75 |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | ACTIVE - fictif | 130 | +0.24 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 376 | -0.30 % | -0.38 % | 29 % | 0.59 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 6 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
