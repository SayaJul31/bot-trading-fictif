# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 29/11/2026 22:04 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : tendance_baissiere** {'vol_ratio': 0.96, 'tendance': -0.65, 'btc_15m': 0.19, 'btc_1h': -0.68, 'acheteurs_1h': 0.536, 'liquidations_x': 0}

Donnees : comptant OK | derives indisponibles | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | observation | 5 | -0.81 % | -1.32 % | 20 % | 0.07 |
| retour_moyenne | observation | 6 | -0.66 % | -0.98 % | 33 % | 0.15 |
| momentum_adaptatif | observation | 0 | - | - | - | - |
| rebond_liquidations | observation / derives indisponibles | 0 | - | - | - | - |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | observation - fictif | 0 | - | - | - | - |
| reference_hasard | reference (ne trade pas) | 12 | -0.45 % | -0.72 % | 25 % | 0.28 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 3 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
