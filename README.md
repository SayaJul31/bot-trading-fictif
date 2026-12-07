# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 07/12/2026 03:29 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : tendance_haussiere** {'vol_ratio': 0.9, 'tendance': 0.62, 'btc_15m': -0.16, 'btc_1h': -0.28, 'acheteurs_1h': 0.443, 'liquidations_x': 2.1}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 82 | -0.14 % | -0.31 % | 41 % | 0.77 |
| retour_moyenne | inactive (pas d'avantage) | 218 | -0.44 % | -0.52 % | 36 % | 0.41 |
| momentum_adaptatif | observation | 7 | -1.90 % | -3.34 % | 29 % | 0.27 |
| rebond_liquidations | observation | 29 | -0.38 % | -0.90 % | 45 % | 0.70 |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 100 | +0.26 % | +0.22 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 347 | -0.33 % | -0.41 % | 29 % | 0.55 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 2 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
