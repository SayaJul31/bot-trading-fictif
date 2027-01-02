# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 02/01/2027 06:27 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : tendance_baissiere** {'vol_ratio': 1.32, 'tendance': -0.24, 'btc_15m': -0.16, 'btc_1h': 0.08, 'acheteurs_1h': 0.459, 'liquidations_x': 0.1}

Donnees : comptant OK | derives indisponibles | OKX indisponible | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 233 | -0.35 % | -0.44 % | 32 % | 0.48 |
| retour_moyenne | coupee (comportement change) | 500 | -0.24 % | -0.31 % | 47 % | 0.63 |
| momentum_adaptatif | observation | 25 | -0.95 % | -1.59 % | 40 % | 0.46 |
| rebond_liquidations | inactive (pas d'avantage) / derives indisponibles | 111 | -0.31 % | -0.46 % | 40 % | 0.57 |
| funding_carry | observation - fictif | 12 | -0.36 % | -0.38 % | 0 % | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 586 | +0.40 % | +0.37 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.42 % | -0.46 % | 27 % | 0.31 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 11 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
