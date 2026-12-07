"""Mon QG, étape 2 : onglets Business, Santé et Perso. Données modifiables stockées sur le serveur."""
import os, json, time, datetime, html, re
import __main__ as D
import nexus, actions, qg

DATA = os.path.expanduser("~/nexus-data")
F = os.path.join(DATA, "qg_data.json")
esc = qg.esc
G, R, O, B = qg.G, qg.R, qg.O, qg.B
SEED = {
    "salwa": ["Recevoir et valider l'échantillon de pré-production (Runtu / Nerissa)", "Lancer la commande de 200 tapis (après validation)",
              "Envoyer le formulaire CFE 1447-C avant le 01/01/2027", "Activer l'espace pro impots.gouv (code postal)",
              "Activer les paiements Shopify", "Créer la fiche produit NUIT et AURORE", "Créer le compte Instagram Salwa Paris",
              "Déposer la marque à l'INPI (plus tard, ≈ 230 €)"],
    "dzair": ["Préparer les fichiers vectoriels des logos", "Choisir le fabricant full package au Portugal",
              "Valider les échantillons du drop 01 (t-shirts noir et beige)", "Mettre en ligne dzairheritage.fr",
              "Déposer le logo en marque figurative (plus tard)"],
    "protocole": ["Déclarer l'activité secondaire (code APE 9319Z) sur le guichet unique", "Corriger le questionnaire Tally (e-mail, sexe, consentement photos, coquilles)",
                  "Relier Stripe au questionnaire (paiement puis formulaire pré-rempli)", "Créer le lien de paiement Stripe (prix de lancement 19-29 €)",
                  "Publier les CGV (exception L221-28 3°, RGPD, pas de garantie de résultat)", "Finaliser le logo « Le Protocole »",
                  "Faire un premier programme test (toi ou un proche) pour récolter un avis", "Publier le premier contenu (TikTok / Instagram)"],
    "maison": ["Poncer les portes intérieures (6 ou 7)", "Peindre les portes en blanc cassé", "Vernir les encadrements en pin"],
    "voyage": [],
}
RAMADAN = datetime.date(2027, 2, 8)   # date prévisionnelle, à confirmer selon l'observation
AID = datetime.date(2027, 3, 10)
INDEP = datetime.date(2027, 7, 5)
PROG_START = datetime.date(2026, 10, 17)  # ≈ 2 semaines avant le 31/10
PROG_END = PROG_START + datetime.timedelta(days=182)


def load():
    try:
        d = json.load(open(F, encoding="utf-8"))
    except Exception:
        d = {}
    for k, items in SEED.items():
        if k not in d:
            d[k] = [{"id": f"{k}{i}", "text": t, "done": False} for i, t in enumerate(items)]
    d.setdefault("poids", [])
    d.setdefault("seances", [])
    d.setdefault("perfs", [])
    d.setdefault("creatine", [])
    return d


def save(d):
    os.makedirs(DATA, exist_ok=True)
    json.dump(d, open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def form(act, fields, button, extra=""):
    hid = "".join(f'<input type=hidden name={k} value="{esc(v)}">' for k, v in fields.items())
    return f'<form method=post action="/qg" style="display:inline">{hid}<input type=hidden name=act value={act}>{extra}<button class=btn style="padding:6px 10px;font-size:13px">{button}</button></form>'


def checklist(key, back):
    d = load()
    items = d[key]
    todo = [x for x in items if not x["done"]]
    done = [x for x in items if x["done"]]
    rows = ""
    for x in todo + done:
        st = "text-decoration:line-through;color:#6c7a88" if x["done"] else ""
        rows += (f'<div class=kv><span style="{st}">{"✅" if x["done"] else "⬜"} {esc(x["text"])}</span><span style="white-space:nowrap">'
                 + form("toggle", {"list": key, "id": x["id"], "back": back}, "↺" if x["done"] else "Fait")
                 + " " + form("del", {"list": key, "id": x["id"], "back": back}, "×").replace("background:#4f9bd9", "") + "</span></div>")
    pct = int(len(done) / len(items) * 100) if items else 0
    bar = f'<div class=bar style="margin:6px 0 10px"><i style="width:{pct}%;background:{G}"></i></div><div class=sub>{len(done)}/{len(items)} fait</div>' if items else ""
    add = (f'<form method=post action="/qg" style="margin-top:10px;display:flex;gap:6px"><input type=hidden name=act value=add><input type=hidden name=list value={key}>'
           f'<input type=hidden name=back value={back}><input name=text placeholder="Ajouter une tâche…" required><button class=btn>+</button></form>')
    return bar + (rows or '<div class=sub>Rien pour l' + chr(39) + 'instant.</div>') + add


def countdown(day, label):
    n = (day - datetime.date.today()).days
    if n < 0:
        return ""
    return f'<div class=kv><span>{label}</span><b>J-{n}</b></div>'


# ---------------- Business ----------------
def biz_page(msg=""):
    p = ['<h1>🕌 Business</h1>', tabs("biz")]
    if msg:
        p.append(f'<div class=banner style="background:{B}">{esc(msg)}</div>')
    nxt = ""
    try:
        a = actions.raw_json("actions/salwa.json") or {}
        top = [x for x in a.get("actions", []) if x.get("prio") == "haute"][:1]
        if top:
            nxt = f'<div class=card style="border-left:5px solid {G}"><div class=t>🎯 Action Salwa de la semaine</div><div class=line><b>{esc(top[0]["title"])}</b></div><div class=sub>{esc(top[0].get("detail", ""))}</div></div>'
    except Exception:
        pass
    p.append(nxt)
    today = datetime.date.today()
    order_by = RAMADAN - datetime.timedelta(days=60)
    p.append(qg.card("🕌 Salwa Paris", '<div class=sub>Tapis de prière de poche NUIT et AURORE · 24,90 € · fournisseur Runtu (Nerissa), plan B Ai-Mich</div>'
                     + countdown(RAMADAN, "🌙 Début du ramadan 2027 (≈ 8 février, à confirmer)")
                     + countdown(order_by, "📦 Commande idéalement lancée avant (≈ 2 mois de production et transport)")
                     + countdown(AID, "🎉 Aïd el-Fitr 2027 (≈ 10 mars, à confirmer)")
                     + (f'<div class=line style="color:{R}">⚠️ Le calendrier devient serré pour le ramadan.</div>' if (order_by - today).days < 21 else "")
                     + '<div class=t style="margin-top:12px">📋 À faire</div>' + checklist("salwa", "biz")))
    p.append(qg.card("🇩🇿 Dzair Héritage", '<div class=sub>Drop 01 : t-shirts oversize coton épais, noir et beige · fabricant au Portugal · marque déposée INPI</div>'
                     + countdown(RAMADAN, "🌙 Ramadan 2027")
                     + countdown(INDEP, "🇩🇿 5 juillet, fête de l'indépendance")
                     + '<div class=t style="margin-top:12px">📋 À faire</div>' + checklist("dzair", "biz")))
    p.append(qg.card("💪 Le Protocole", '<div class=sub>Programmes de musculation personnalisés · questionnaire Tally · paiement Stripe · activité secondaire de ta micro-entreprise</div>'
                     + '<div class=line style="margin-top:6px">⏸️ En pause depuis fin août : coche ce qui est déjà fait, la liste te dira où reprendre.</div>'
                     + '<div class=t style="margin-top:12px">📋 À faire</div>' + checklist("protocole", "biz")))
    try:
        p.append(posts_card())
    except Exception:
        pass
    try:
        import vie
        p.append(vie.papiers_card())
    except Exception:
        pass
    p.append('<div class=sub style="text-align:center;margin:14px">Les dates religieuses dépendent de l' + chr(39) + 'observation de la lune : à confirmer.</div>')
    return D.shell("".join(p), refresh=600)


def posts_card():
    """Posts Salwa Paris de la semaine, préparés par la tâche « Posts Salwa » (visuels Alexya + légendes à copier)."""
    try:
        d = actions.raw_json("salwa_posts.json") or {}
    except Exception:
        d = {}
    posts = d.get("posts", [])
    if not posts:
        return qg.card("📱 Posts Salwa de la semaine", '<div class=sub>Ta tâche du dimanche soir prépare ici tes posts de la semaine : visuel, légende et hashtags prêts à copier.</div>', "#8b6cff")
    rows = ""
    for i, x in enumerate(posts):
        img = (f'<a href="{esc(x["image_url"])}" target=_blank><img src="{esc(x["image_url"])}" style="width:100%;border-radius:14px;margin:6px 0" loading=lazy></a>'
               if x.get("image_url") else "")
        txt = (x.get("caption") or "") + ("\n\n" + x["hashtags"] if x.get("hashtags") else "")
        rows += (f'<div style="border-top:1px solid rgba(255,255,255,.08);padding:10px 0"><b>{esc(x.get("day"))} · {esc(x.get("time"))}</b> '
                 f'<span class=sub>{esc(x.get("network"))} · {esc(x.get("type"))}</span>{img}'
                 + (f'<div class=line style="background:rgba(139,108,255,.12);border-radius:10px;padding:8px 10px">📸 À prendre toi-même : {esc(x["shoot"])}</div>' if x.get("shoot") else "")
                 + f'<div class=line style="white-space:pre-wrap">{esc(x.get("caption"))}</div><div class=sub>{esc(x.get("hashtags"))}</div>'
                 f'<textarea id=cap{i} style="position:absolute;left:-9999px">{esc(txt)}</textarea>'
                 f'<button class=btn style="padding:6px 11px;font-size:13px;margin-top:6px" onclick="var t=document.getElementById(\'cap{i}\');'
                 f'(navigator.clipboard?navigator.clipboard.writeText(t.value):Promise.reject()).then(function(){{this.textContent=\'✅ Copié\'}}.bind(this)).catch(function(){{t.style.position=\'static\';t.select()}})">📋 Copier le texte</button></div>')
    tip = f'<div class=sub>{esc(d.get("note"))}</div>' if d.get("note") else ""
    return qg.card(f'📱 Posts Salwa de la semaine <span class=sub>{esc(d.get("week", ""))}</span>', tip + rows, "#8b6cff")


# ---------------- Santé ----------------
def spark(vals, w=320, h=70):
    if len(vals) < 2:
        return ""
    lo, hi = min(vals), max(vals)
    rng = (hi - lo) or 1
    pts = " ".join(f"{i * w / (len(vals) - 1):.1f},{h - 6 - (v - lo) / rng * (h - 12):.1f}" for i, v in enumerate(vals))
    return f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:{h}px"><polyline points="{pts}" fill="none" stroke="{B}" stroke-width="3" stroke-linejoin="round"/></svg>'


def sante_page(msg=""):
    d = load()
    today = datetime.date.today()
    p = ['<h1>💪 Santé</h1>', tabs("sante")]
    if msg:
        p.append(f'<div class=banner style="background:{B}">{esc(msg)}</div>')
    # programme
    tot = (PROG_END - PROG_START).days
    done_days = max(0, min(tot, (today - PROG_START).days))
    week = done_days // 7 + 1
    monday = today - datetime.timedelta(days=today.weekday())
    this_week = [s for s in d["seances"] if s >= monday.isoformat()]
    did_today = today.isoformat() in d["seances"]
    crea = today.isoformat() in d["creatine"]
    p.append(qg.card("🏋️ Mon programme (6 mois)",
                     f'<div class=line>Semaine <b>{week}</b> sur 26 · split 4 jours (pecs, dos, quadriceps, fessiers 2 fois par semaine)</div>'
                     f'<div class=bar style="margin:6px 0"><i style="width:{done_days / tot * 100:.0f}%;background:{G}"></i></div>'
                     f'<div class=kv><span>Séances cette semaine</span><b style="color:{G if len(this_week) >= 4 else O}">{len(this_week)} / 4</b></div>'
                     f'<div class=kv><span>Séance d' + chr(39) + f'aujourd' + chr(39) + f'hui</span><span>{"✅ faite" if did_today else form("seance", {}, "Je l" + chr(39) + "ai faite")}</span></div>'
                     f'<div class=kv><span>💊 Créatine 3 g</span><span>{"✅ prise" if crea else form("crea", {}, "Prise")}</span></div>'
                     f'<div class=sub style="margin-top:6px">Priorités : pectoraux, épaules, taille fine, fessiers, bras, quadriceps.</div>'))
    # poids
    pw = d["poids"][-60:]
    vals = [x["kg"] for x in pw]
    last = pw[-1] if pw else None
    avg7 = sum(vals[-7:]) / len(vals[-7:]) if vals else None
    p.append(qg.card("⚖️ Mon poids",
                     (f'<div class=big>{last["kg"]:.1f} kg</div><div class=sub>le {last["d"][8:10]}/{last["d"][5:7]} · moyenne des 7 dernières pesées {avg7:.1f} kg</div>'.replace(".", ",") if last else '<div class=sub>Aucune pesée notée.</div>')
                     + spark(vals)
                     + '<form method=post action="/qg" style="display:flex;gap:6px;margin-top:8px"><input type=hidden name=act value=poids><input name=kg inputmode=decimal placeholder="Poids du matin (kg)" required><button class=btn>Noter</button></form>'
                     + '<div class=sub style="margin-top:6px">Ton poids varie de 71 à 75 kg selon l' + chr(39) + 'eau : regarde la moyenne, pas une pesée isolée.</div>'))
    # perfs
    rows = "".join(f'<div class=kv><span>{esc(x["ex"])}</span><span>{esc(x["kg"])} kg × {esc(x["reps"])} <span class=sub>{x["d"][8:10]}/{x["d"][5:7]}</span></span></div>' for x in reversed(d["perfs"][-12:]))
    best = {}
    for x in d["perfs"]:
        try:
            v = float(str(x["kg"]).replace(",", "."))
            if v > best.get(x["ex"].lower(), (0, ""))[0]:
                best[x["ex"].lower()] = (v, x["ex"])
        except Exception:
            pass
    rec = "".join(f'<span class=tag style="display:inline-block;background:#1f2b38;border-radius:8px;padding:3px 8px;margin:2px">🏆 {esc(n)} {v:g} kg</span>' for v, n in sorted(best.values(), reverse=True)[:6])
    p.append(qg.card("📈 Mes charges", (f'<div style="margin-bottom:6px">{rec}</div>' if rec else "") + (rows or '<div class=sub>Note ta meilleure série de chaque exercice : la page garde tes records.</div>')
                     + '''<form method=post action="/qg" style="margin-top:8px"><input type=hidden name=act value=perf>
<div class=f2><input name=ex placeholder="Exercice (ex. Développé couché)" required><input name=kg inputmode=decimal placeholder="Charge kg" required></div>
<div class=f2><input name=reps inputmode=numeric placeholder="Répétitions" required><button class=btn>Noter</button></div></form>'''))
    p.append(calories_card(d))
    p.append(qg.card("🍽️ Repères alimentation", '<div class=line>Semaine : petit-déj fromage blanc, flocons d' + chr(39) + 'avoine, beurre de cacahuète, banane · midi sandwich thon ou poulet · soir poisson ou poulet avec riz.</div>'
                     '<div class=sub>Week-end : 3 œufs le matin, un repas le soir, fromage blanc possible à 16 h.</div>'))
    p.append(protocole_card(d))
    p.append('<div class=sub style="text-align:center;margin:14px">Information générale, pas un avis médical.</div>')
    return D.shell("".join(p), refresh=900)


# ---------------- Perso ----------------
def meteo5():
    def f():
        j = nexus.get("https://api.open-meteo.com/v1/forecast?latitude=43.60&longitude=1.44&daily=temperature_2m_max,temperature_2m_min,"
                      "precipitation_probability_max,weather_code&timezone=Europe%2FParis&forecast_days=6")["daily"]
        return [dict(d=j["time"][i], mx=j["temperature_2m_max"][i], mn=j["temperature_2m_min"][i], r=j["precipitation_probability_max"][i], c=j["weather_code"][i]) for i in range(len(j["time"]))]
    return nexus.cached("meteo5", 3600, f)["data"]


def perso_page(msg=""):
    p = ['<h1>🏡 Perso</h1>', tabs("perso")]
    if msg:
        p.append(f'<div class=banner style="background:{B}">{esc(msg)}</div>')
    try:
        days = meteo5() or []
        rows = "".join(f'<div class=kv><span>{"Aujourd" + chr(39) + "hui" if i == 0 else qg.JOURS[datetime.date.fromisoformat(x["d"]).weekday()].capitalize()}</span>'
                       f'<span>{qg.WMO.get(x["c"], "🌡️").split(" ")[0]} {x["mn"]:.0f}° / <b>{x["mx"]:.0f}°</b> <span class=sub>💧{x["r"]} %</span></span></div>' for i, x in enumerate(days))
        p.append(qg.card("🌡️ Météo à Toulouse", rows + '<div class=sub style="margin-top:4px">Source : Open-Meteo</div>'))
    except Exception:
        pass
    try:
        import vie
        p.append(vie.tri_card())
        p.append(vie.subs_card())
    except Exception:
        pass
    p.append(qg.card("🔨 Maison : les portes", '<div class=sub>Portes en blanc cassé, encadrements en pin massif vernis</div>' + checklist("maison", "perso")))
    # vols repérés par la veille
    vols = []
    try:
        for l in open(os.path.expanduser("~/alertes-data/log.jsonl"), encoding="utf-8").read().splitlines()[::-1]:
            a = json.loads(l)
            if a.get("emoji") == "✈️":
                vols.append(a)
            if len(vols) >= 6:
                break
    except Exception:
        pass
    vr = "".join(f'<div class=kv><span>{esc(a.get("text", ""))[:90]}</span><a href="{esc(a.get("url", ""))}" target=_blank class=btn style="padding:4px 8px;font-size:12px">Voir</a></div>' for a in vols)
    p.append(qg.card("✈️ Vols repérés au départ de Toulouse", vr or '<div class=sub>Aucune affaire repérée pour l' + chr(39) + 'instant. Ta veille surveille en continu.</div>'))
    p.append(qg.card("🧳 Mes envies de voyage", checklist("voyage", "perso")))
    return D.shell("".join(p), refresh=900)


# ---------------- formulaires ----------------

# ---------------- Calories et Le Protocole (onglet Santé) ----------------
CAL_GOAL = 1530          # apport visé en semaine (repère donné par Julien)
CAL_PRESETS = [("Petit-déj combo", 490, 30), ("Sandwich thon", 420, 28), ("Sandwich poulet", 430, 30),
               ("Poisson + riz", 480, 35), ("Poulet + riz", 520, 42), ("3 œufs au plat", 270, 19), ("Fromage blanc 16 h", 180, 18)]
ENTRETIEN = [("torse", "Torse · tondeuse sabot 3-6 mm", 14, 21), ("aisselles", "Aisselles · sabot 3-6 mm", 14, 21),
             ("intime", "Zone intime · tondeuse corps", 14, 21), ("barbe", "Barbe · contours et longueur", 7, 10),
             ("crane", "Crâne · rasage court", 3, 5), ("esthe", "Dos, épaules, nuque · esthéticienne", 28, 35)]


def calories_card(d):
    today = datetime.date.today()
    cal = d.get("cal", {})
    L = cal.get(today.isoformat(), [])
    tot, prot = sum(x["k"] for x in L), sum(x.get("p", 0) for x in L)
    pct = min(100, tot / CAL_GOAL * 100)
    col = G if tot <= CAL_GOAL else O
    rows = "".join(f'<div class=kv><span>{esc(x["n"])} <span class=sub>{x["k"]} kcal · {x.get("p", 0)} g prot.</span></span>'
                   f'{form("caldel", {"i": str(i)}, "✕")}</div>' for i, x in enumerate(L))
    quick = "".join(f'<form method=post action="/qg" style="display:inline"><input type=hidden name=act value=caladd><input type=hidden name=n value="{esc(n)}">'
                    f'<input type=hidden name=k value={k}><input type=hidden name=p value={p}>'
                    f'<button class=btn style="padding:6px 9px;font-size:12px;margin:3px 3px 0 0;background:#24384d">+ {esc(n)}</button></form>' for n, k, p in CAL_PRESETS)
    days = [sum(x["k"] for x in cal.get((today - datetime.timedelta(days=i)).isoformat(), [])) for i in range(1, 8)]
    days = [x for x in days if x]
    avg = f'Moyenne des 7 derniers jours notés : <b>{sum(days) / len(days):.0f} kcal</b>' if days else "Note tes repas quelques jours pour voir ta moyenne."
    return qg.card("🍽️ Calories du jour",
                   f'<div class=big>{tot} <span class=sub style="font-size:16px">/ {CAL_GOAL} kcal</span></div>'
                   f'<div class=bar style="margin:4px 0 6px"><i style="width:{pct:.0f}%;background:{col}"></i></div>'
                   f'<div class=sub>Protéines : <b>{prot} g</b> · {avg}</div>{rows}'
                   f'<div style="margin-top:8px">{quick}</div>'
                   '<form method=post action="/qg" style="margin-top:8px"><input type=hidden name=act value=caladd>'
                   '<div class=f2><input name=n placeholder="Autre aliment" required><input name=k inputmode=numeric placeholder="kcal" required></div>'
                   '<div class=f2><input name=p inputmode=numeric placeholder="Protéines (g), facultatif"><button class=btn>Ajouter</button></div></form>'
                   '<div class=sub style="margin-top:6px">Valeurs des boutons estimées pour tes portions habituelles. Repère : environ 1 530 kcal en semaine.</div>')


def protocole_card(d):
    today = datetime.date.today()
    ent = d.get("entretien", {})
    soins = d.get("soins", {}).get(today.isoformat(), [])
    def chk(k, lbl):
        return f'<span>✅ {lbl}</span>' if k in soins else form("soin", {"k": k}, lbl)
    s1 = (f'<div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px">{chk("matin", "Matin fait")}{chk("soir", "Soir fait")}</div>'
          '<div class=line><b>Matin</b> · nettoyant doux, hydratant fluide sur peau humide, <b>SPF 50</b> en dernier (visage, crâne, oreilles, nuque), brossage barbe.</div>'
          '<div class=line><b>Après la douche</b> · tamponner, hydratant corps, <b>huile</b> barbe jusqu' + chr(39) + 'à la peau (3-5 gouttes), puis <b>baume</b> sur les longueurs.</div>'
          '<div class=line><b>Soir</b> · nettoyant, hydratant, nettoyer la peau sous la barbe, bien sécher.</div>'
          '<div class=sub>Produits actuels : La Roche-Posay Toleriane (nettoyant), Avène Cleanance Hydra, Anthelios UVMune 400 SPF 50+ sans parfum. '
          'Un seul produit nouveau à la fois. Nouvelle skincare bientôt : dis-moi les produits et je mets à jour.</div>')
    rows = ""
    for k, lbl, lo, hi in ENTRETIEN:
        last = ent.get(k)
        if last:
            n = (today - datetime.date.fromisoformat(last)).days
            st = (f'<b style="color:{R}">à refaire</b>' if n >= hi else f'<b style="color:{O}">bientôt</b>' if n >= lo else f'<span class=sub>dans {lo - n} j</span>')
            when = f'<span class=sub>fait il y a {n} j · </span>{st}'
        else:
            when = '<span class=sub>jamais noté</span>'
        rows += f'<div class=kv><span>{esc(lbl)}<br>{when}</span>{form("entr", {"k": k}, "Fait")}</div>'
    s2 = rows + '<div class=sub style="margin-top:6px">Tondre plutôt que raser (moins d' + chr(39) + 'irritation) ; estomper les bordures avec un sabot plus long. Nuque : piste du laser Nd:YAG.</div>'
    s3 = ('<div class=line>Déjà là : t-shirts Fincut marine et noir, polo marine, t-shirts blanc, kaki et gris.</div>'
          '<div class=line><b>Règle</b> : un seul élément voyant à la fois. Pas de logo.</div>'
          '<div class=line><b>3 crans</b> : 1 t-shirt du quotidien · 2 + surchemise ou blouson · 3 polo en maille, sans casquette, un seul accessoire en plus de la montre.</div>')
    fold = lambda t, b, o="": f'<details{o} style="margin:6px 0"><summary class=t style="font-size:16px;margin:0">{t} <span class=sub style="float:right">▾</span></summary><div style="margin-top:6px">{b}</div></details>'
    late = sum(1 for k, _, lo, hi in ENTRETIEN if ent.get(k) and (today - datetime.date.fromisoformat(ent[k])).days >= hi)
    return qg.card("✨ Le Protocole", fold("🧴 Soins du jour", s1, " open") + fold(f"✂️ Entretien{' · ' + str(late) + ' à refaire' if late else ''}", s2) + fold("👕 Garde-robe", s3), "#8b6cff")


def post(form):
    g = lambda k: (form.get(k, [""])[0] or "").strip()
    if g("act") == "dcabuy":
        import plan
        return qg.pf_page(plan.buy(form))
    if g("act") in ("pxadd", "pxdel"):
        import alertes_prix
        return alertes_prix.post(form)
    if g("act") in ("memeadd", "memedel"):
        import memes
        return memes.post(form)
    if g("act") in ("trioff", "trion", "subadd", "subhide"):
        import vie
        return perso_page(vie.post(form))
    d = load()
    act, key = g("act"), g("list")
    today = datetime.date.today().isoformat()
    back = g("back") or "biz"
    if act == "add" and key in d:
        d[key].append({"id": f"{key}{int(time.time() * 1000)}", "text": g("text")[:140], "done": False})
        msg = "Ajouté."
    elif act == "toggle" and key in d:
        for x in d[key]:
            if x["id"] == g("id"):
                x["done"] = not x["done"]
        msg = "Mis à jour."
    elif act == "del" and key in d:
        d[key] = [x for x in d[key] if x["id"] != g("id")]
        msg = "Supprimé."
    elif act == "seance":
        if today not in d["seances"]:
            d["seances"].append(today)
        back, msg = "sante", "Séance notée 💪"
    elif act == "crea":
        if today not in d["creatine"]:
            d["creatine"].append(today)
        d["creatine"] = d["creatine"][-120:]
        back, msg = "sante", "Créatine notée."
    elif act == "poids":
        kg = float(g("kg").replace(",", "."))
        d["poids"] = [x for x in d["poids"] if x["d"] != today] + [{"d": today, "kg": kg}]
        back, msg = "sante", f"{kg:g} kg noté."
    elif act == "caladd":
        k = int(float(g("k").replace(",", ".") or 0))
        p_ = int(float(g("p").replace(",", ".") or 0)) if g("p") else 0
        d.setdefault("cal", {}).setdefault(today, []).append({"n": g("n")[:40], "k": k, "p": p_})
        d["cal"] = dict(sorted(d["cal"].items())[-60:])
        back, msg = "sante", f"{g('n')[:40]} ajouté ({k} kcal)."
    elif act == "caldel":
        L = d.setdefault("cal", {}).get(today, [])
        i = int(g("i") or -1)
        if 0 <= i < len(L):
            L.pop(i)
        back, msg = "sante", "Retiré."
    elif act == "soin":
        d.setdefault("soins", {}).setdefault(today, [])
        if g("k") not in d["soins"][today]:
            d["soins"][today].append(g("k"))
        d["soins"] = dict(sorted(d["soins"].items())[-30:])
        back, msg = "sante", "Soins notés ✨"
    elif act == "entr":
        d.setdefault("entretien", {})[g("k")[:20]] = today
        back, msg = "sante", "Noté ✂️"
    elif act == "perf":
        d["perfs"].append({"d": today, "ex": g("ex")[:60], "kg": g("kg").replace(",", "."), "reps": g("reps")})
        d["perfs"] = d["perfs"][-500:]
        back, msg = "sante", "Série notée."
    else:
        msg = "Action inconnue."
    save(d)
    return {"biz": biz_page, "sante": sante_page, "perso": perso_page}.get(back, biz_page)(msg)


TABS2 = [("today", "☀️ Aujourd'hui"), ("pf", "💼 Portefeuille"), ("biz", "🕌 Business"), ("sante", "💪 Santé"), ("perso", "🏡 Perso"), ("pepites", "💎 Pépites"), ("trading", "📈 Trading")]


def tabs(cur):
    return qg.tabs(cur)
