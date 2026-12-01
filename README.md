# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 01/12/2026 14:59 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : tendance_baissiere** {'vol_ratio': 1.68, 'tendance': -0.3, 'btc_15m': 0.89, 'btc_1h': 0.79, 'acheteurs_1h': 0.529, 'liquidations_x': 0}

Donnees : comptant OK | derives indisponibles | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | observation | 23 | -0.37 % | -0.82 % | 35 % | 0.61 |
| retour_moyenne | inactive (pas d'avantage) | 48 | -0.72 % | -0.89 % | 29 % | 0.21 |
| momentum_adaptatif | observation | 5 | -2.31 % | -4.34 % | 20 % | 0.29 |
| rebond_liquidations | observation / derives indisponibles | 0 | - | - | - | - |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | observation - fictif | 15 | +0.16 % | +0.12 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 88 | -0.23 % | -0.37 % | 30 % | 0.55 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 3 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
