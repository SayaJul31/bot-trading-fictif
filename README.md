# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 31/12/2026 15:52 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : tendance_baissiere** {'vol_ratio': 1.36, 'tendance': -0.68, 'btc_15m': -0.44, 'btc_1h': -1.06, 'acheteurs_1h': 0.49, 'liquidations_x': 2.2}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 221 | -0.33 % | -0.42 % | 33 % | 0.50 |
| retour_moyenne | inactive (pas d'avantage) | 500 | -0.22 % | -0.29 % | 48 % | 0.65 |
| momentum_adaptatif | observation | 25 | -0.95 % | -1.59 % | 40 % | 0.46 |
| rebond_liquidations | inactive (pas d'avantage) | 97 | -0.23 % | -0.40 % | 43 % | 0.66 |
| funding_carry | observation - fictif | 12 | -0.36 % | -0.38 % | 0 % | - |
| arbitrage_plateformes | ACTIVE - fictif | 273 | +0.23 % | +0.21 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.43 % | -0.47 % | 27 % | 0.29 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 13 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
