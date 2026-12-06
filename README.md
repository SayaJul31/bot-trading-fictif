# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 06/12/2026 08:42 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : accumulation_potentielle** {'vol_ratio': 1.02, 'tendance': 0.07, 'btc_15m': -0.02, 'btc_1h': 0.18, 'acheteurs_1h': 0.557, 'liquidations_x': 1.8}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 68 | -0.19 % | -0.39 % | 40 % | 0.70 |
| retour_moyenne | inactive (pas d'avantage) | 181 | -0.49 % | -0.57 % | 34 % | 0.35 |
| momentum_adaptatif | observation | 6 | -2.22 % | -3.89 % | 17 % | 0.26 |
| rebond_liquidations | observation | 25 | -0.51 % | -1.10 % | 40 % | 0.65 |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 99 | +0.26 % | +0.22 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 311 | -0.35 % | -0.45 % | 27 % | 0.53 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 3 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
