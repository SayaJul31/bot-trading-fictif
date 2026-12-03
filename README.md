# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 03/12/2026 09:08 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : tendance_baissiere** {'vol_ratio': 0.77, 'tendance': -1.23, 'btc_15m': -0.54, 'btc_1h': -0.78, 'acheteurs_1h': 0.536, 'liquidations_x': 0}

Donnees : comptant OK | derives indisponibles | OKX indisponible | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 38 | -0.30 % | -0.57 % | 37 % | 0.58 |
| retour_moyenne | inactive (pas d'avantage) | 136 | -0.57 % | -0.66 % | 29 % | 0.25 |
| momentum_adaptatif | observation | 6 | -2.22 % | -3.89 % | 17 % | 0.26 |
| rebond_liquidations | observation / derives indisponibles | 0 | - | - | - | - |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | observation - fictif | 25 | +0.16 % | +0.13 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 170 | -0.35 % | -0.45 % | 23 % | 0.42 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 2 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
