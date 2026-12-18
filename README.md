# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 18/12/2026 20:53 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : indecis** {'vol_ratio': 0.81, 'tendance': -0.1, 'btc_15m': -0.21, 'btc_1h': -0.06, 'acheteurs_1h': 0.462, 'liquidations_x': 0.8}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 153 | -0.30 % | -0.42 % | 37 % | 0.57 |
| retour_moyenne | inactive (pas d'avantage) | 500 | -0.30 % | -0.36 % | 46 % | 0.56 |
| momentum_adaptatif | observation | 19 | -1.77 % | -2.47 % | 26 % | 0.21 |
| rebond_liquidations | inactive (pas d'avantage) | 69 | -0.19 % | -0.42 % | 48 % | 0.75 |
| funding_carry | observation - fictif | 4 | -0.39 % | -0.40 % | 0 % | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 134 | +0.24 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.11 % | -0.19 % | 32 % | 0.79 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 13 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
