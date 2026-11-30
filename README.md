# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 30/11/2026 08:29 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : tendance_baissiere** {'vol_ratio': 1.24, 'tendance': -0.45, 'btc_15m': -0.33, 'btc_1h': -0.73, 'acheteurs_1h': 0.569, 'liquidations_x': 0}

Donnees : comptant OK | derives indisponibles | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | observation | 9 | -1.17 % | -1.54 % | 11 % | 0.03 |
| retour_moyenne | observation | 12 | -0.34 % | -0.67 % | 58 % | 0.46 |
| momentum_adaptatif | observation | 0 | - | - | - | - |
| rebond_liquidations | observation / derives indisponibles | 0 | - | - | - | - |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | observation - fictif | 14 | +0.13 % | +0.10 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 32 | -0.23 % | -0.41 % | 34 % | 0.53 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 10 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
