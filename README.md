# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 30/11/2026 16:10 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : tendance_baissiere** {'vol_ratio': 0.87, 'tendance': -0.31, 'btc_15m': 0.3, 'btc_1h': 0.28, 'acheteurs_1h': 0.445, 'liquidations_x': 0}

Donnees : comptant OK | derives indisponibles | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | observation | 10 | -1.08 % | -1.42 % | 10 % | 0.03 |
| retour_moyenne | observation | 28 | -0.48 % | -0.67 % | 36 % | 0.30 |
| momentum_adaptatif | observation | 0 | - | - | - | - |
| rebond_liquidations | observation / derives indisponibles | 0 | - | - | - | - |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | observation - fictif | 15 | +0.16 % | +0.12 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 43 | -0.33 % | -0.49 % | 33 % | 0.40 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 3 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
