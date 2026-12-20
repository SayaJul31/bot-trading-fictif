# Quantum Alpha - bot adaptatif (argent fictif)

Mis a jour : 20/12/2026 13:18 UTC

**Capital : 1000.00 EUR (+0.00 %)** | liquidites 1000.00 | plus haut 1000.00 | actif

**Regime du marche : accumulation_potentielle** {'vol_ratio': 1.88, 'tendance': 0.34, 'btc_15m': 1.18, 'btc_1h': 1.32, 'acheteurs_1h': 0.609, 'liquidations_x': 12.4}

Donnees : comptant OK | derives OK (OKX, secours) | OKX OK | donnees aberrantes rejetees : 0

## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)

Une strategie ne trade que si : au moins 30 resultats ET borne basse de l'esperance > 0.05 %.

| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |
|---|---|---|---|---|---|---|
| desequilibre_flux | inactive (pas d'avantage) | 163 | -0.32 % | -0.44 % | 36 % | 0.54 |
| retour_moyenne | inactive (pas d'avantage) | 500 | -0.23 % | -0.30 % | 47 % | 0.64 |
| momentum_adaptatif | observation | 20 | -1.39 % | -2.15 % | 30 % | 0.35 |
| rebond_liquidations | inactive (pas d'avantage) | 69 | -0.19 % | -0.42 % | 48 % | 0.75 |
| funding_carry | observation - fictif | 7 | -0.39 % | -0.39 % | 0 % | - |
| arbitrage_plateformes | coupee (comportement change) - fictif | 134 | +0.24 % | +0.20 % | 100 % | - |
| reference_hasard | reference (ne trade pas) | 500 | -0.15 % | -0.21 % | 30 % | 0.72 |
| arbitrage_statistique | desactivee : necessite la vente a decouvert (interdite sans levier) : non activable honnetement | - | - | - | - | - |
| market_making | desactivee : impossible a simuler de facon fiable sans position dans la file d'attente : non validable | - | - | - | - | - |

## Positions reelles (fictives)

| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |
|---|---|---|---|---|---|

Signaux suivis en fantome en cours : 6 | Portages en cours : 0

## Risque

Refus du gestionnaire de risque : aucun
Monte-Carlo (trades reels) : pas assez de trades reels (min 30)
