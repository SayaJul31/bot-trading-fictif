# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 03/12/2026 18:41 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : tendance_baissiere** {'vol_ratio': 1.07, 'tendance': -1.65, 'btc_15m': -0.28, 'btc_1h': -2.38, 'acheteurs_1h': 0.512, 'liquidations_x': 0}

Donnees : comptant OK | derives indisponibles | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 42 | -0.39 % | -0.64 % | 33 % | 0.49 |
| retour_moyenne | inactive (pas d'avantage) | 141 | -0.58 % | -0.67 % | 30 % | 0.26 |
| momentum_adaptatif | observation | 6 | -2.22 % | -3.89 % | 17 % | 0.26 |
| rebond_liquidations | observation / derives indisponibles | 0 | - | - | - | - |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | ACTIVE - fictif | 62 | +0.35 % | +0.29 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 190 | -0.38 % | -0.49 % | 22 % | 0.43 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 9 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
