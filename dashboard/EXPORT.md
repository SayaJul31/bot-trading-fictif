# Export vers Market Nexus (à suivre par les tâches planifiées)

Market Nexus (le tableau de bord du serveur de Julien) lit des fichiers JSON dans le dépôt GitHub
`SayaJul31/bot-trading-fictif`, branche `main`, dossier `dashboard/data/`.

## Comment écrire un fichier

1. Charge l'outil COMPOSIO_REMOTE_WORKBENCH avec ToolSearch (query "select:mcp__Composions__COMPOSIO_REMOTE_WORKBENCH").
2. Dans le workbench, en Python :

```python
import json, base64
def put(path, obj, msg):
    r, e = proxy_execute("GET", f"/repos/SayaJul31/bot-trading-fictif/contents/{path}", "github")
    d = r.get("data", r) if isinstance(r, dict) else {}
    body = {"message": msg, "content": base64.b64encode(json.dumps(obj, ensure_ascii=False, indent=1).encode()).decode()}
    if isinstance(d, dict) and d.get("sha"):
        body["sha"] = d["sha"]
    r, e = proxy_execute("PUT", f"/repos/SayaJul31/bot-trading-fictif/contents/{path}", "github", body=body)
    return e
```

3. En cas d'erreur 409 (conflit), relance une seule fois. N'écris RIEN d'autre dans le dépôt.
   Si l'écriture échoue, continue la tâche et signale-le en une ligne.

## Fichier d'actions (une tâche = un fichier, réécrit entièrement à chaque passage)

Chemin : `dashboard/data/actions/<nom>.json` (le nom est donné par la tâche).
Toujours réécrire le fichier, même s'il n'y a aucune action (liste vide) : les anciennes actions disparaissent ainsi.

```json
{"updated": "2026-11-30T21:00:00+01:00",
 "actions": [
  {"id": "dca-2026-11-30-btc", "type": "achat", "title": "Tranche DCA BTC à envisager (≈ 150 $)",
   "detail": "BTC −38 % du plus haut, peur extrême 19. Invalidation : clôture hebdo < 55 k$.",
   "due": "2026-12-03", "prio": "haute", "link": "https://..."}
 ]}
```

- `id` : unique et stable (même action = même id d'un passage à l'autre, pour que Julien puisse la cocher « fait »).
- `type` : `achat`, `admin`, `business`, `radar` ou `autre`.
- `due` : date limite AAAA-MM-JJ, ou null. Une action dont la date est passée depuis plus de 2 jours n'est plus affichée.
- `prio` : `haute` ou `normale`. `title` court (60 caractères max), `detail` une ou deux phrases. `link` optionnel.
- Seulement des actions concrètes que Julien doit faire lui-même. Jamais d'ordre d'achat présenté comme certain : écrire « à envisager ».


## Cryptos très attendues (tâche hebdomadaire « 🚀 Cryptos attendues »)

Chemin : `dashboard/data/attendus.json`, réécrit entièrement à chaque passage.

```json
{"updated": "2026-12-12T20:47:00+01:00",
 "items": [
  {"name": "Projet X", "sym": "XYZ", "when": "TGE prévue fin janvier 2027", "narratif": "IA",
   "raised": "45 M$", "investors": "a16z, Paradigm, Binance Labs",
   "why": "Une phrase : pourquoi il est attendu (testnet très utilisé, points/airdrop, gros partenaires).",
   "sharia": "", "sharia_why": ""}
 ]}
```

- 5 à 10 projets, du plus attendu au moins attendu. Seulement des projets soutenus par des fonds sérieux (levée ≥ 10 M$).
- `sharia` : `"x"` si le modèle repose sur le prêt à intérêt, le crédit, le jeu d'argent ; `"w"` si douteux (levier, paris, pur mème) ; sinon `""`. `sharia_why` : quelques mots.


## Pourquoi le marché bouge (tâche quotidienne « 📰 Pourquoi le marché bouge »)

Chemin : `dashboard/data/pourquoi.json`, réécrit chaque soir.

```json
{"updated": "2026-12-06T21:07:00+01:00",
 "text": "Une ou deux phrases très simples, sans jargon : la vraie raison principale du mouvement du jour (avec le chiffre clé), et si c'est une peur fondée ou exagérée.",
 "avenir": "Une ou deux phrases : les 1 ou 2 événements des 7 prochains jours qui peuvent faire bouger le marché (Fed, inflation, SEC, décision de Trump, procès, gros déblocage de tokens, ETF...), avec le jour et dans quel sens ça pourrait jouer."}
```
