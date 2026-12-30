"""🎯 La conclusion en haut de chaque onglet : une phrase qui résume, une phrase qui dit quoi faire.
Trois couleurs seulement : vert (rien à craindre), orange (à regarder), rouge (attention).
Tout est calculé par le serveur avec les données et les règles déjà présentes sur le site. Information, pas un conseil."""
import datetime, html, json, time
import nexus

esc = lambda x: html.escape(str(x if x is not None else ""))
COL = {"g": "#2fd08a", "o": "#e0a030", "r": "#ff5c6c", "?": "#8b9bab"}
MAX_IDEE = "3 % maximum de tes liquidités"


def _n(x, d=0):
    return f"{x:+.{d}f}".replace(".", ",") + "\u00a0%"


def _jours(n):
    return f"en retard de {-n} jour{'s' if n < -1 else ''}" if n < 0 else "pour aujourd’hui" if n == 0 else "pour demain" if n == 1 else f"dans {n} jours"


def _s(n, mot):
    return f"{n} {mot}{'s' if n > 1 else ''}"


def _quand(iso):
    return (datetime.date.fromisoformat(str(iso)[:10]) - datetime.date.today()).days


def _papier():
    """Le papier administratif non coché le plus urgent (dans les 7 jours, ou en retard)."""
    import vie, actions
    done = actions.done_ids()
    L = [p for p in vie.papiers(datetime.date.today()) if p["id"] not in done and -31 <= _quand(p["due"]) <= 7]
    return L


def _dca():
    """Ta règle DCA du jour, ou None si le prix du Bitcoin manque."""
    import plan
    p = plan.plan()
    return p if (p["by"].get("BTC") or {}).get("c24") is not None else None


# ---------------- une fonction par onglet : (couleur, conclusion, quoi faire) ou None ----------------
def today():
    L, p = _papier(), _dca()
    achat = f"ta règle prévoit {p['amount']}\u00a0$ d’achats crypto" if p and p["amount"] else ""
    if L:
        n = _quand(L[0]["due"])
        plus = f" (et {_s(len(L) - 1, 'autre papier')})" if len(L) > 1 else ""
        return ("r" if n <= 1 else "o", f"Le plus urgent : un papier à faire {_jours(n)}.", L[0]["title"] + plus + (f". Ensuite, {achat}." if achat else "."))
    if achat:
        return "o", "Aucun papier urgent.", achat[0].upper() + achat[1:] + "."
    if not p:
        return None
    return "g", "Rien d’urgent aujourd’hui.", "Tu n’as rien à faire."


def marche():
    import cycle, movers
    p = _dca()
    if not p:
        return None
    b = p["by"]["BTC"]
    c24, c7, f = b["c24"], b.get("c7") or 0, p["f"]
    if c24 <= -5 or c7 <= -12:
        lv, txt = "r", f"Le Bitcoin chute : {_n(c24)} en 24 h, {_n(c7)} en 7 jours."
    elif c24 >= 5 or c7 >= 12:
        lv, txt = "o", f"Le Bitcoin monte vite : {_n(c24)} en 24 h, {_n(c7)} en 7 jours."
    else:
        lv, txt = "g", f"Le Bitcoin est calme : {_n(c24, 1)} en 24 h, {_n(c7, 1)} en 7 jours."
    if f is not None and f <= 25:
        txt += " Le marché a très peur."
    x = cycle.data()
    if x and cycle.phase(x, f) == "euph":
        return "r", txt + " Des signaux de sommet s’allument.", "Pas d’achat en plus. Pense à sécuriser une partie de tes gains."
    if p["amount"]:
        return ("o" if lv == "g" else lv), txt, f"Ta règle prévoit {p['amount']}\u00a0$ d’achats aujourd’hui, pas plus. Ça peut encore baisser."
    if c24 >= 5 or c7 >= 12:
        return lv, txt, "Ne cours pas après la hausse. Garde ta tranche habituelle."
    return lv, txt, "Rien à acheter aujourd’hui, rien à vendre dans la panique."


def pf():
    import qg
    v = qg.pf_value()
    if not v:
        return None
    if not v["total"]:
        return "?", "Ton portefeuille est vide sur le site.", "Ajoute tes achats plus bas pour avoir une vraie conclusion."
    manque = [r for r in v["rows"] if r["val"] is None]
    if manque:
        return "?", f"Il manque le prix de {_s(len(manque), 'position')} : le total est incomplet.", "Attends quelques minutes avant de t’y fier."
    cr = sum(r["val"] for r in v["rows"] if r["env"] == "Crypto") / v["total"] * 100
    etat = f"Tu {'gagnes' if v['pnl'] >= 0 else 'perds'} {abs(v['pnl']):,.0f}\u00a0$ sur tes placements.".replace(",", "\u00a0") if v["invested"] else "Tout est en liquidités."
    val = {}
    for r in v["rows"]:
        val[r["label"] or r["sym"]] = val.get(r["label"] or r["sym"], 0) + r["val"]
    top = max(val.items(), key=lambda x: x[1]) if val else ("", 0)
    part = top[1] / v["total"] * 100
    if cr >= 70:
        return "o", f"{etat} La crypto pèse {cr:.0f}\u00a0% de ton argent, c’est beaucoup.", "Tiens-toi à ta tranche prévue, rien de plus en crypto."
    if part >= 40:
        return "o", f"{etat} {top[0]} pèse {part:.0f}\u00a0% à lui seul.", "Mets tes prochains achats ailleurs."
    return "g", f"{etat} Ta répartition est équilibrée ({cr:.0f}\u00a0% en crypto).", "Tu n’as rien à changer."


def memes():
    import memes as m
    d, w = m.data(), m.watch()
    if not d:
        return None
    ok = sorted((r for r in d if r["light"] == "g"), key=lambda r: (r["s"] not in w, -r["v"]))
    haut = [r["s"] for r in d if r["light"] == "r"]
    if ok:
        return "o", f"{_s(len(ok), 'meme')} à regarder : {', '.join(r['s'] for r in ok[:3])}. Grosse baisse, puis prix stabilisé.", f"Si tu y vas : {MAX_IDEE}, avec un prix de vente fixé avant."
    if haut:
        return "r", f"{', '.join(haut[:3])} {'ont' if len(haut) > 1 else 'a'} déjà trop monté. Rien d’autre d’intéressant.", "N’achète pas : c’est souvent là que les autres revendent."
    return "g", "Aucun meme intéressant en ce moment.", "N’achète rien ici aujourd’hui."


def pepites():
    import pepites as p
    d = p.load()
    if not d.get("at"):
        return None
    top = [x for x in d.get("top", []) if x.get("score", 0) >= 70]
    bilan = ""
    try:
        res, _ = p.bilan()
        if res and len(res) >= 10:
            moy = sum(r["r"] for r in res) / len(res)
            bilan = f" Les pépites passées ont fait {_n(moy)} en moyenne."
    except Exception:
        pass
    if top:
        return "o", f"{'Une petite crypto a' if len(top) == 1 else str(len(top)) + ' petites cryptos ont'} une bonne note. La meilleure : {top[0]['sym']} ({top[0]['score']}/100).{bilan}", f"À étudier, pas à acheter les yeux fermés. {MAX_IDEE}."
    return "g", f"Aucune petite crypto ne sort vraiment du lot.{bilan}", "N’achète rien ici aujourd’hui."


def avant():
    import avantnews as a, baleines
    d = a.data()
    if not d["nm"]:
        return "?", "Pas encore assez de mouvements de baleines pour conclure.", "Reviens plus tard."
    if d["silent"]:
        s = d["silent"][0]
        up = s["net"] > 0
        return ("o" if up else "r", f"Les baleines {'achètent' if up else 'vendent'} {s['coin']} ({baleines.money(abs(s['net']))}), et aucune news ne l’explique.",
                "À surveiller. Ne cours pas après, ça peut être un hasard." if up else f"Attends un peu avant d’acheter {s['coin']}. Ça peut aussi être un hasard.")
    rec = [e for e in d["cards"] if e["sig"] and e["t"] > time.time() - 86400]
    if rec:
        e = rec[-1]
        nom = "tout le marché" if e["coin"] == a.MONDE else e["coin"]
        return "o", f"Sur {nom}, les baleines avaient {'acheté' if e['sig']['net'] > 0 else 'vendu'} avant la dernière news.", "La news est sortie : c’est trop tard pour la suivre. Regarde seulement."
    return "g", "Les baleines ne font rien d’inhabituel.", "Tu n’as rien à faire."


def biz():
    import actions
    L = _papier()
    done = actions.done_ids()
    a = [x for x in (actions.raw_json("actions/salwa.json") or {}).get("actions", []) if x.get("id") not in done and (not x.get("due") or _quand(x["due"]) >= -14)]
    a.sort(key=lambda x: (x.get("prio") != "haute", x.get("due") or "9999"))
    suite = f" Ensuite, pour Salwa : {a[0]['title']}." if a else ""
    if L:
        n = _quand(L[0]["due"])
        return ("r" if n <= 1 else "o"), f"{_s(len(L), 'papier')} à faire, le premier {_jours(n)}.", L[0]["title"] + "." + suite
    if a:
        n = _quand(a[0]["due"]) if a[0].get("due") else None
        return ("r" if n is not None and n < 0 else "o"), "Priorité Salwa Paris" + (f", {_jours(n)}." if n is not None else "."), a[0]["title"] + "."
    return "g", "Aucun papier urgent, aucune action Salwa en attente.", "Tu n’as rien à faire."


def sante():
    import qg2
    d, t = qg2.load(), datetime.date.today()
    lundi = (t - datetime.timedelta(days=t.weekday())).isoformat()
    n = len({s for s in d["seances"] if s >= lundi})
    txt = f"{_s(n, 'séance')} notée{'s' if n > 1 else ''} sur 4 cette semaine." if n else "Aucune séance notée cette semaine."
    if t.isoformat() in d["seances"]:
        return "g", txt, "Séance du jour faite. Repose-toi."
    if t.weekday() in qg2.PROGRAMME:
        return "o", txt, f"Séance du jour : {qg2.PROGRAMME[t.weekday()][0]}."
    k = next(i for i in range(1, 8) if (t.weekday() + i) % 7 in qg2.PROGRAMME)
    j = (t.weekday() + k) % 7
    return "g", txt, f"Repos aujourd’hui. Prochaine séance : {qg2.JOURS_FR[j].lower()}, {qg2.PROGRAMME[j][0]}."


def perso():
    import vie, qg2
    L = sorted((x for x in vie.all_subs()[0] if 0 <= _quand(x["next"]) <= 5), key=lambda x: x["next"])
    m = qg2.meteo5() or []
    met = ""
    if m:
        r = m[0]["r"] or 0
        met = f" {'Pluie probable' if r >= 60 else 'Pluie possible' if r >= 30 else 'Pas de pluie prévue'} aujourd’hui, {m[0]['mx']:.0f}° au plus haut."
    if L:
        x = L[0]
        nom = x.get("name") or x.get("label") or x.get("key") or "un abonnement"
        return "o", f"Abonnement {nom} : prélèvement {_jours(_quand(x['next'])).replace('pour ', '')}.{met}", "Résilie-le maintenant si tu ne t’en sers plus."
    return "g", f"Aucun prélèvement d’abonnement repéré dans les 5 jours.{met}", "Tu n’as rien à faire."


def trading():
    import __main__ as D
    down = [n for s, n in (("quantum-alpha", "Quantum Alpha"), ("alertes", "les alertes"), ("fastbots", "les bots rapides")) if D.svc(s) != "active"]
    if down:
        return "r", f"À l’arrêt : {', '.join(down)}.", "Relance la mise à jour dans Termius."
    r, _ = D.bots()
    if not r:
        return None
    win = [x for x in r if x[1] > 1000]
    best = r[0]
    txt = f"{len(win)} bot{'s' if len(win) > 1 else ''} sur {len(r)} {'gagnent' if len(win) > 1 else 'gagne'} de l’argent fictif."
    if win:
        txt += f" Le meilleur : {best[0].replace(' ⚡', '')} ({_n((best[1] / 1000 - 1) * 100, 1)})."
    bon = len(win) > len(r) / 2
    return ("g" if bon else "o"), txt, "Continue de les laisser tourner en fictif." if bon else "Ne mets pas d’argent réel dessus."


def bp():
    import bonsplans as b
    try:
        with open(b.FILE, encoding="utf-8") as fh:
            h = json.load(fh)
    except Exception:
        return None
    now = time.time()
    new = [x for x in h.values() if now - x.get("first", 0) < 86400] + [x for x in b._mail() if x["_must"] and now - x["first"] < 86400]
    if not new:
        return "g", "Rien de nouveau depuis hier.", "Tu n’as rien à regarder."
    top = [x for x in new if x.get("best") or x.get("_must")]
    x = max(top or new, key=lambda x: x.get("first", 0))
    prix = f" ({x['price']})" if x.get("price") else ""
    return ("o" if top else "g"), f"{_s(len(new), 'offre')} depuis hier, dont {len(top)} qui {'sortent' if len(top) > 1 else 'sort'} du lot." if top else f"{_s(len(new), 'offre')} depuis hier, rien d’exceptionnel.", f"{'À voir en premier' if top else 'La dernière'} : {str(x.get('title'))[:80]}{prix}."


def todo():
    import todo as m
    R = m.reste()
    if not R:
        return "g", "Tout est fait.", "Profite, ou ajoute une tâche plus bas."
    tot = [x for x in R if x["g"] == "tot"]
    txt = f"{_s(len(tot), 'chose')} à finir pour le 31 décembre, {len(R)} en tout." if tot else f"{_s(len(R), 'chose')} à faire, rien d’urgent."
    return ("r" if tot else "o"), txt, f"{R[0]['t']}, en premier."


NOMS = {"biz": "Business", "sante": "Santé", "perso": "Perso", "trading": "Trading", "bp": "Bons plans", "avant": "Avant la news"}


def plus():
    r = {k: get(k) for k in NOMS}
    for c, txt in (("r", "À ouvrir en premier"), ("o", "À regarder")):
        L = [k for k in NOMS if r[k] and r[k][0] == c]
        if L:
            return c, f"{txt} : {', '.join(NOMS[k] for k in L)}.", f"{NOMS[L[0]]} : {r[L[0]][2]}"
    return "g", "Rien d’urgent dans ces onglets.", "Tu n’as rien à faire."


FN = {"today": today, "marche": marche, "pf": pf, "memes": memes, "pepites": pepites, "avant": avant, "biz": biz, "sante": sante,
      "perso": perso, "trading": trading, "bp": bp, "plus": plus, "todo": todo}


def get(tab):
    try:
        return FN[tab]()
    except Exception as e:
        print("conclusion", tab, repr(e), flush=True)
        return None


def card(tab):
    if tab not in FN:
        return ""
    c, txt, todo = get(tab) or ("?", "Je n’ai pas encore toutes les données pour conclure.", "Reviens dans quelques minutes.")
    return (f'<div class=card style="border:1px solid {COL[c]};border-left:7px solid {COL[c]};background:color-mix(in srgb,{COL[c]} 13%,#141c27)">'
            f'<div style="font-size:18px;font-weight:800;line-height:1.35">{esc(txt)}</div>'
            f'<div style="margin-top:8px;font-size:16px"><b style="color:{COL[c]}">À faire :</b> {esc(todo)}</div></div>')
