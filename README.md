# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 17/12/2026 15:19 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : indecis** {'vol_ratio': 1.68, 'tendance': 0.08, 'btc_15m': -0.96, 'btc_1h': 0.6, 'acheteurs_1h': 0.513, 'liquidations_x': 3.6}

Donnees : comptant OK | derives indisponibles | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 147 | -0.30 % | -0.42 % | 37 % | 0.57 |
| retour_moyenne | inactive (pas d'avantage) | 500 | -0.29 % | -0.35 % | 46 % | 0.56 |
| momentum_adaptatif | observation | 18 | -1.58 % | -2.28 % | 28 % | 0.24 |
| rebond_liquidations | inactive (pas d'avantage) / derives indisponibles | 64 | -0.19 % | -0.44 % | 47 % | 0.76 |
| funding_carry | observation - fictif | 4 | -0.39 % | -0.40 % | 0 % | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 134 | +0.24 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.14 % | -0.21 % | 31 % | 0.74 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 9 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
