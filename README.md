# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 17/12/2026 00:46 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : accumulation_potentielle** {'vol_ratio': 1.28, 'tendance': 0.32, 'btc_15m': 0.64, 'btc_1h': 1.15, 'acheteurs_1h': 0.628, 'liquidations_x': 0.3}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 142 | -0.32 % | -0.45 % | 36 % | 0.55 |
| retour_moyenne | inactive (pas d'avantage) | 500 | -0.30 % | -0.36 % | 45 % | 0.55 |
| momentum_adaptatif | observation | 18 | -1.58 % | -2.28 % | 28 % | 0.24 |
| rebond_liquidations | inactive (pas d'avantage) | 63 | -0.21 % | -0.46 % | 46 % | 0.75 |
| funding_carry | observation - fictif | 4 | -0.39 % | -0.40 % | 0 % | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 134 | +0.24 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.12 % | -0.20 % | 32 % | 0.78 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 8 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
