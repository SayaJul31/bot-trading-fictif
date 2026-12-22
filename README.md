# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 22/12/2026 04:52 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : tendance_haussiere** {'vol_ratio': 0.73, 'tendance': 0.48, 'btc_15m': -0.03, 'btc_1h': -0.39, 'acheteurs_1h': 0.48, 'liquidations_x': 1.7}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 171 | -0.33 % | -0.44 % | 36 % | 0.53 |
| retour_moyenne | coupee (comportement change) | 500 | -0.24 % | -0.31 % | 47 % | 0.62 |
| momentum_adaptatif | observation | 20 | -1.39 % | -2.15 % | 30 % | 0.35 |
| rebond_liquidations | inactive (pas d'avantage) | 75 | -0.19 % | -0.40 % | 47 % | 0.74 |
| funding_carry | observation - fictif | 10 | -0.37 % | -0.39 % | 0 % | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 141 | +0.23 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.19 % | -0.26 % | 30 % | 0.67 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 7 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
