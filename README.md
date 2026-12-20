# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 20/12/2026 02:32 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : distribution_potentielle** {'vol_ratio': 1.08, 'tendance': -0.29, 'btc_15m': -0.11, 'btc_1h': -0.65, 'acheteurs_1h': 0.412, 'liquidations_x': 10.1}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 161 | -0.31 % | -0.42 % | 37 % | 0.56 |
| retour_moyenne | inactive (pas d'avantage) | 500 | -0.24 % | -0.30 % | 47 % | 0.63 |
| momentum_adaptatif | observation | 20 | -1.39 % | -2.15 % | 30 % | 0.35 |
| rebond_liquidations | inactive (pas d'avantage) | 69 | -0.19 % | -0.42 % | 48 % | 0.75 |
| funding_carry | observation - fictif | 5 | -0.39 % | -0.40 % | 0 % | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 134 | +0.24 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.10 % | -0.17 % | 31 % | 0.80 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 11 | Portages en cours : 1

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
