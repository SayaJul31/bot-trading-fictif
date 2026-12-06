# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 06/12/2026 07:12 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : accumulation_potentielle** {'vol_ratio': 0.83, 'tendance': -0.47, 'btc_15m': -0.37, 'btc_1h': -1.15, 'acheteurs_1h': 0.498, 'liquidations_x': 7.1}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 67 | -0.18 % | -0.38 % | 40 % | 0.72 |
| retour_moyenne | inactive (pas d'avantage) | 181 | -0.49 % | -0.57 % | 34 % | 0.35 |
| momentum_adaptatif | observation | 6 | -2.22 % | -3.89 % | 17 % | 0.26 |
| rebond_liquidations | observation | 25 | -0.51 % | -1.10 % | 40 % | 0.65 |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 98 | +0.26 % | +0.22 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 308 | -0.37 % | -0.47 % | 27 % | 0.50 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 3 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
