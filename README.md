# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 01/12/2026 08:29 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : accumulation_potentielle** {'vol_ratio': 0.97, 'tendance': 0.13, 'btc_15m': 0.06, 'btc_1h': 0.16, 'acheteurs_1h': 0.503, 'liquidations_x': 0}

Donnees : comptant OK | derives indisponibles | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | observation | 20 | -0.37 % | -0.89 % | 35 % | 0.63 |
| retour_moyenne | inactive (pas d'avantage) | 34 | -0.50 % | -0.70 % | 35 % | 0.34 |
| momentum_adaptatif | observation | 3 | -0.24 % | -3.16 % | 33 % | 0.87 |
| rebond_liquidations | observation / derives indisponibles | 0 | - | - | - | - |
| funding_carry | observation - fictif | 0 | - | - | - | - |
| arbitrage_plateformes | observation - fictif | 15 | +0.16 % | +0.12 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 76 | -0.24 % | -0.39 % | 29 % | 0.54 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 2 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
