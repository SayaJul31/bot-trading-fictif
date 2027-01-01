# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 01/01/2027 14:25 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : indecis** {'vol_ratio': 1.06, 'tendance': -0.04, 'btc_15m': -0.19, 'btc_1h': -0.43, 'acheteurs_1h': 0.498, 'liquidations_x': 3.6}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 228 | -0.35 % | -0.44 % | 32 % | 0.49 |
| retour_moyenne | inactive (pas d'avantage) | 500 | -0.22 % | -0.29 % | 48 % | 0.65 |
| momentum_adaptatif | observation | 25 | -0.95 % | -1.59 % | 40 % | 0.46 |
| rebond_liquidations | inactive (pas d'avantage) | 103 | -0.27 % | -0.43 % | 41 % | 0.61 |
| funding_carry | observation - fictif | 12 | -0.36 % | -0.38 % | 0 % | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 578 | +0.40 % | +0.37 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.41 % | -0.45 % | 27 % | 0.30 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 14 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
