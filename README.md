# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 04/12/2026 05:16 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : tendance_baissiere** {'vol_ratio': 0.74, 'tendance': -0.8, 'btc_15m': -0.39, 'btc_1h': -0.66, 'acheteurs_1h': 0.529, 'liquidations_x': 0}

Donnees : comptant OK | derives indisponibles | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 46 | -0.41 % | -0.64 % | 33 % | 0.46 |
| retour_moyenne | inactive (pas d'avantage) | 156 | -0.63 % | -0.71 % | 28 % | 0.24 |
| momentum_adaptatif | observation | 6 | -2.22 % | -3.89 % | 17 % | 0.26 |
| rebond_liquidations | observation / derives indisponibles | 0 | - | - | - | - |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | ACTIVE - fictif | 62 | +0.35 % | +0.29 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 210 | -0.33 % | -0.44 % | 24 % | 0.51 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 2 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
