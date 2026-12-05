# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 05/12/2026 14:10 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : tendance_baissiere** {'vol_ratio': 0.71, 'tendance': -1.53, 'btc_15m': 2.11, 'btc_1h': 4.64, 'acheteurs_1h': 0.513, 'liquidations_x': 0.4}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 53 | -0.35 % | -0.55 % | 34 % | 0.50 |
| retour_moyenne | inactive (pas d'avantage) | 162 | -0.55 % | -0.64 % | 31 % | 0.30 |
| momentum_adaptatif | observation | 6 | -2.22 % | -3.89 % | 17 % | 0.26 |
| rebond_liquidations | observation | 22 | -0.66 % | -1.32 % | 36 % | 0.59 |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 91 | +0.27 % | +0.24 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 274 | -0.43 % | -0.52 % | 25 % | 0.44 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 3 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
