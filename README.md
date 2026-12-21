# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 21/12/2026 17:51 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : accumulation_potentielle** {'vol_ratio': 1.03, 'tendance': -0.08, 'btc_15m': -0.02, 'btc_1h': -0.81, 'acheteurs_1h': 0.51, 'liquidations_x': 0.0}

Donnees : comptant OK | derives indisponibles | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 167 | -0.31 % | -0.42 % | 37 % | 0.56 |
| retour_moyenne | inactive (pas d'avantage) | 500 | -0.24 % | -0.31 % | 47 % | 0.62 |
| momentum_adaptatif | observation | 20 | -1.39 % | -2.15 % | 30 % | 0.35 |
| rebond_liquidations | inactive (pas d'avantage) / derives indisponibles | 74 | -0.19 % | -0.40 % | 47 % | 0.75 |
| funding_carry | observation - fictif | 8 | -0.39 % | -0.40 % | 0 % | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 138 | +0.23 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.18 % | -0.25 % | 30 % | 0.68 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 7 | Portages en cours : 1

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
