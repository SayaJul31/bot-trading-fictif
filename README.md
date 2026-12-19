# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 19/12/2026 10:30 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : distribution_potentielle** {'vol_ratio': 0.72, 'tendance': -0.12, 'btc_15m': -0.17, 'btc_1h': -0.18, 'acheteurs_1h': 0.361, 'liquidations_x': 17.6}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 158 | -0.28 % | -0.40 % | 37 % | 0.58 |
| retour_moyenne | inactive (pas d'avantage) | 500 | -0.25 % | -0.32 % | 47 % | 0.60 |
| momentum_adaptatif | observation | 20 | -1.39 % | -2.15 % | 30 % | 0.35 |
| rebond_liquidations | inactive (pas d'avantage) | 69 | -0.19 % | -0.42 % | 48 % | 0.75 |
| funding_carry | observation - fictif | 4 | -0.39 % | -0.40 % | 0 % | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 134 | +0.24 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.09 % | -0.16 % | 32 % | 0.82 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 9 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
