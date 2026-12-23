# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 23/12/2026 13:56 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : accumulation_potentielle** {'vol_ratio': 1.49, 'tendance': -0.26, 'btc_15m': -0.36, 'btc_1h': -0.9, 'acheteurs_1h': 0.318, 'liquidations_x': 4.7}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 175 | -0.35 % | -0.46 % | 35 % | 0.51 |
| retour_moyenne | inactive (pas d'avantage) | 500 | -0.23 % | -0.30 % | 47 % | 0.64 |
| momentum_adaptatif | observation | 21 | -1.39 % | -2.11 % | 29 % | 0.34 |
| rebond_liquidations | inactive (pas d'avantage) | 79 | -0.22 % | -0.42 % | 44 % | 0.70 |
| funding_carry | observation - fictif | 11 | -0.37 % | -0.39 % | 0 % | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 141 | +0.23 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.22 % | -0.29 % | 31 % | 0.63 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 10 | Portages en cours : 1

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
