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
    if "2026-12-29" not in d["seances"]:
        d["seances"].append("2026-12-29")      # séance A faite, notée après coup à sa demande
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
    p.append(semaine_html(today))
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
MACRO_GOAL = {"p": 130, "l": 55, "g": 125}      # repères pour ~1 530 kcal et ~72 kg : protéines ~1,8 g/kg, lipides ~0,75 g/kg, le reste en glucides
CAL_PRESETS = [("Petit-déj combo", 490, 30, 16, 60), ("Sandwich thon", 420, 28, 12, 48), ("Sandwich poulet", 430, 30, 12, 48),
               ("Poisson + riz", 480, 35, 6, 70), ("Poulet + riz", 520, 46, 6, 70), ("3 œufs au plat", 270, 19, 21, 1), ("Fromage blanc 16 h", 180, 18, 3, 15)]
ENTRETIEN = [("torse", "Torse · tondeuse sabot 3-6 mm", 14, 21), ("aisselles", "Aisselles · sabot 3-6 mm", 14, 21),
             ("intime", "Zone intime · tondeuse corps", 14, 21), ("barbe", "Barbe · contours et longueur", 7, 10),
             ("crane", "Crâne · rasage court", 3, 5), ("esthe", "Dos, épaules, nuque · esthéticienne", 28, 35)]


PHOTOS = os.path.join(DATA, "photos")


def calphoto(b64, comment=""):
    """Photo d'un repas : l'IA écrit ce qu'elle voit, puis le calcul habituel prend le relais (écran de vérification)."""
    import base64 as _b, nutri, ia
    raw_ = _b.b64decode(b64)
    if len(raw_) > 4_000_000:
        return False, "Photo trop lourde."
    os.makedirs(PHOTOS, exist_ok=True)
    name = datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + ".jpg"
    open(os.path.join(PHOTOS, name), "wb").write(raw_)
    try:
        txt, src = ia.vision(b64, comment[:200])
    except Exception as e:
        try:
            open(os.path.join(DATA, "ia_vision_err.txt"), "w").write(str(e))
        except Exception:
            pass
        if not comment:
            return False, "L" + chr(39) + "IA n" + chr(39) + "a pas pu lire la photo. Ajoute un commentaire (ex. riz poulet sauce crème) et réessaie, ou écris ton repas."
        txt, src, comment = comment, "", ""      # repli : on calcule à partir du commentaire
    if txt.strip().upper().startswith("RIEN"):
        return False, "Je ne vois pas de nourriture sur cette photo."
    items, unk = nutri.parse(txt + ((", " + comment) if comment else ""))
    d = load()
    d["calpend"] = {"day": datetime.date.today().isoformat(), "text": txt[:200], "items": items, "unk": unk[:6], "photo": name, "src": src}
    save(d)
    return True, "ok"


def calories_card(d):
    import nutri
    today = datetime.date.today()
    cal = d.get("cal", {})
    L = cal.get(today.isoformat(), [])
    tot = sum(x["k"] for x in L)
    sm = {m: round(sum(x.get(m, 0) for x in L)) for m in ("p", "l", "g")}
    pct = min(100, tot / CAL_GOAL * 100)
    col = G if tot <= CAL_GOAL else O
    bars = "".join(f'<div class=kv style="padding:3px 6px"><span>{lbl}</span><span><b>{sm[m]}</b> / {MACRO_GOAL[m]} g</span></div>'
                   f'<div class=bar style="height:6px;margin:0 6px 4px"><i style="width:{min(100, sm[m] / MACRO_GOAL[m] * 100):.0f}%;background:{c}"></i></div>'
                   for m, lbl, c in (("p", "🥩 Protéines", "#5aa9ff"), ("l", "🥑 Lipides", "#e0a030"), ("g", "🍚 Glucides", "#8b6cff")))
    rows = "".join(f'<div class=kv><span>{(chr(60) + "img src=/photo/" + esc(x["ph"]) + " style=" + chr(34) + "width:34px;height:34px;object-fit:cover;border-radius:8px;vertical-align:middle;margin-right:6px" + chr(34) + ">") if x.get("ph") else ""}{esc(x["n"])} <span class=sub>{x["k"]} kcal · P {x.get("p", 0):g} · L {x.get("l", 0):g} · G {x.get("g", 0):g}</span></span>'
                   f'{form("caldel", {"i": str(i)}, "✕")}</div>' for i, x in enumerate(L))
    # aperçu en attente de confirmation
    pend = d.get("calpend")
    prev = ""
    if pend and pend.get("day") == today.isoformat():
        opts = (0.5, 1, 1.5, 2, 3)
        its = ""
        for i, (k, gr, lab) in enumerate(pend["items"]):
            kc = nutri.macros(k, gr)[0]
            sel = "".join(f'<option value={o}{" selected" if o == 1 else ""}>×{o:g}</option>' for o in opts)
            its += (f'<div class=kv><span><b>{esc(nutri.label(k)).capitalize()}</b> <span class=sub>{esc(lab)} · {kc} kcal</span></span>'
                    f'<select name=m{i} style="width:auto;padding:6px">{sel}</select></div>')
        unk = (f'<div class=sub style="color:#ffd78a">Pas reconnu : {esc(", ".join(pend["unk"]))}. Ajoute-le à la main en dessous si besoin.</div>' if pend.get("unk") else "")
        prev = ('<div style="background:rgba(90,169,255,.10);border-radius:12px;padding:8px 10px;margin:8px 0">'
                + (f'<img src="/photo/{esc(pend["photo"])}" style="width:100%;max-height:180px;object-fit:cover;border-radius:10px;margin-bottom:6px">' if pend.get("photo") else "")
                + f'<div class=sub>{"📷 L" + chr(39) + "IA voit" if pend.get("photo") else "J" + chr(39) + "ai compris"} « {esc(pend["text"])} » :</div>'
                + (f'<form method=post action="/qg"><input type=hidden name=act value=calok>{its}{unk}'
                   '<div style="display:flex;gap:6px;margin-top:6px"><button class=btn style="flex:1">✅ Ajouter</button></form>'
                   + form("calcancel", {}, "Annuler") + '</div>' if pend["items"] else
                   f'{unk}<div style="margin-top:6px">{form("calcancel", {}, "OK")}</div>') + '</div>')
    quick = "".join(f'<form method=post action="/qg" style="display:inline"><input type=hidden name=act value=caladd><input type=hidden name=n value="{esc(n)}">'
                    f'<input type=hidden name=k value={k}><input type=hidden name=p value={p}><input type=hidden name=l value={l}><input type=hidden name=g value={g_}>'
                    f'<button class=btn style="padding:6px 9px;font-size:12px;margin:3px 3px 0 0;background:#24384d">+ {esc(n)}</button></form>' for n, k, p, l, g_ in CAL_PRESETS)
    days = [sum(x["k"] for x in cal.get((today - datetime.timedelta(days=i)).isoformat(), [])) for i in range(1, 8)]
    days = [x for x in days if x]
    avg = f'Moyenne 7 jours : <b>{sum(days) / len(days):.0f} kcal</b>' if days else ""
    return qg.card("🍽️ Calories du jour",
                   '<form method=post action="/qg" style="display:flex;gap:6px;margin-bottom:6px"><input type=hidden name=act value=calparse>'
                   '<input name=t placeholder="Qu' + chr(39) + 'as-tu mangé ? ex. 1 crêpe banane beurre de cacahuète" required autocomplete=off><button class=btn>Calculer</button></form>'
                   + '<div style="display:flex;gap:6px;align-items:center;margin-bottom:6px"><label class=btn style="flex:0 0 auto;padding:8px 12px;background:#24384d">📷 Photo'
                   '<input type=file accept="image/*" id=calph style="display:none"></label><input id=calcm placeholder="Commentaire (facultatif) : grande portion, avec huile…" style="flex:1"></div>'
                   '<div id=calst class=sub></div>'
                   '<script>(function(){var i=document.getElementById("calph");if(!i)return;i.onchange=function(){var f=i.files[0];if(!f)return;'
                   'var st=document.getElementById("calst");st.textContent="⏳ Analyse de la photo…";var im=new Image();im.onload=function(){'
                   'var s=Math.min(1,900/Math.max(im.width,im.height)),c=document.createElement("canvas");c.width=Math.round(im.width*s);c.height=Math.round(im.height*s);'
                   'c.getContext("2d").drawImage(im,0,0,c.width,c.height);var b=c.toDataURL("image/jpeg",0.8).split(",")[1];'
                   'fetch("/api/calphoto",{method:"POST",headers:{"Content-Type":"application/json","X-QG":"1"},body:JSON.stringify({img:b,c:document.getElementById("calcm").value})})'
                   '.then(function(r){return r.json()}).then(function(j){if(j.ok){location.href="/?t=sante&r="+Date.now()}else{st.textContent="❌ "+(j.msg||"Erreur")}})'
                   '.catch(function(){st.textContent="❌ Pas de réponse du serveur"})};im.onerror=function(){st.textContent="❌ Photo illisible"};im.src=URL.createObjectURL(f)}})()</script>'
                   + prev +
                   f'<div class=big>{tot} <span class=sub style="font-size:16px">/ {CAL_GOAL} kcal</span></div>'
                   f'<div class=bar style="margin:4px 0 8px"><i style="width:{pct:.0f}%;background:{col}"></i></div>{bars}'
                   + (f'<div class=sub style="margin:4px 0">{avg}</div>' if avg else "") + rows +
                   f'<details style="margin-top:8px"><summary class=sub>⚡ Repas habituels en un toucher · saisie à la main</summary><div style="margin-top:6px">{quick}</div>'
                   '<form method=post action="/qg" style="margin-top:8px"><input type=hidden name=act value=caladd>'
                   '<div class=f2><input name=n placeholder="Aliment" required><input name=k inputmode=numeric placeholder="kcal" required></div>'
                   '<div class=f2><input name=p inputmode=decimal placeholder="Protéines (g)"><input name=l inputmode=decimal placeholder="Lipides (g)"></div>'
                   '<div class=f2><input name=g inputmode=decimal placeholder="Glucides (g)"><button class=btn>Ajouter</button></div></form></details>'
                   '<div class=sub style="margin-top:6px">Valeurs moyennes estimées pour des portions courantes : ajuste avec ×½, ×2… Repères : ~1 530 kcal, 130 g de protéines, 55 g de lipides, 125 g de glucides.</div>')



WARDROBE = {
    "tee": [("t-shirt écru", "ecru"), ("t-shirt noir", "noir"), ("t-shirt anthracite", "anthracite"), ("t-shirt marine (Fincut)", "marine"),
            ("t-shirt blanc", "blanc"), ("t-shirt kaki", "olive"), ("t-shirt gris", "gris")],
    "chic": [("polo en maille marine", "marine"), ("chemise blanc cassé", "ecru")],
    "couche": [("surchemise olive", "olive"), ("sweat anthracite", "anthracite"), ("blouson noir", "noir")],
    "bas": [("jean brut droit", "brut"), ("jean noir droit", "noir"), ("pantalon toile beige", "beige"), ("pantalon toile olive", "olive")],
    "pieds": [("sneakers blanches", "blanc"), ("New Balance grises", "gris")],
}
CLASH = {("olive", "olive"), ("beige", "beige"), ("brut", "marine"), ("anthracite", "noir")}


def outfits(n=3):
    """Tenues du jour tirées de ta garde-robe, selon la météo et le jour (cran 1 semaine, 3 le vendredi, 2-3 le week-end)."""
    import random
    today = datetime.date.today()
    rnd = random.Random(today.toordinal())
    try:
        w = qg.meteo() or {}
        t = w.get("max", w.get("t", 15))
    except Exception:
        w, t = {}, 15
    wd = today.weekday()
    cran = 3 if wd == 4 else (2 if wd >= 5 else 1)
    out, seen = [], set()
    for _ in range(40):
        top = rnd.choice(WARDROBE["chic"] if cran == 3 else WARDROBE["tee"] + (WARDROBE["chic"] if cran == 2 else []))
        bas = rnd.choice(WARDROBE["bas"])
        if (top[1], bas[1]) in CLASH or top[1] == bas[1]:
            continue
        lay = []
        if t < 9:
            lay = [rnd.choice([c for c in WARDROBE["couche"] if c[0] != "surchemise olive"])] + [WARDROBE["couche"][2]]
            lay = list(dict.fromkeys(lay))
        elif t < 16 or cran == 2:
            c = rnd.choice(WARDROBE["couche"])
            if c[1] != bas[1] and c[1] != top[1]:
                lay = [c]
        pieds = rnd.choice(WARDROBE["pieds"])
        key = (top[0], bas[0], tuple(x[0] for x in lay))
        if key in seen:
            continue
        seen.add(key)
        out.append(" + ".join([top[0]] + [x[0] for x in lay] + [bas[0], pieds[0], "ta montre"]))
        if len(out) >= n:
            break
    why = (f"{t:.0f} °C au plus chaud · " if w else "") + {1: "cran 1 : simple et propre", 2: "cran 2 : une pièce en plus", 3: "cran 3 : vendredi, plus habillé"}[cran]
    return out, why


def outfit_html():
    L, why = outfits()
    if not L:
        return ""
    import json as _j
    return (f'<div class=line id=ootd style="font-size:15px">👕 {esc(L[0])}</div><div class=sub>{esc(why)}</div>'
            f'<button type=button class=btn style="padding:6px 10px;font-size:13px;margin-top:6px" onclick="var L={esc(_j.dumps(L, ensure_ascii=False))},e=document.getElementById(\'ootd\');'
            'this.i=((this.i||0)+1)%L.length;e.textContent=\'👕 \'+L[this.i]">🔄 Autre idée</button>')


def peau_sante_html():
    age = (datetime.date.today() - datetime.date(1991, 8, 24)).days // 365
    return (f'<div class=sub style="margin-bottom:4px">À {age} ans, ce qui compte le plus pour bien vieillir, par ordre d' + chr(39) + 'impact :</div>'
            '<div class=line>☀️ <b>Le solaire tous les jours</b>, même l' + chr(39) + 'hiver et sous les nuages : c' + chr(39) + 'est le premier anti-rides et anti-taches. Crâne et oreilles compris.</div>'
            '<div class=line>🌙 <b>Un rétinoïde le soir</b>, plus tard : quand la peau ne rougit plus depuis 2-3 mois, 2 soirs par semaine pour commencer (rétinal ou rétinol doux).</div>'
            '<div class=line>🍊 <b>Vitamine C le matin</b> sous le solaire, facultatif : éclat et protection en plus.</div>'
            '<div class=line>😴 <b>7 à 8 h de sommeil</b>, de l' + chr(39) + 'eau, assez de protéines, peu de sucre et d' + chr(39) + 'ultra-transformé : ça se voit sur la peau en quelques semaines.</div>'
            '<div class=line>🚭 Le tabac et les écrans tard le soir accélèrent le vieillissement de la peau et du sommeil.</div>'
            '<div class=line>🏃 <b>Muscu + marche</b> (8 000 à 10 000 pas) : cœur, os, testostérone et tour de taille.</div>'
            '<div class=line>🩺 <b>Bilan une fois par an</b> : prise de sang (glycémie, cholestérol, vitamine D, ferritine), tension, dentiste ; '
            'un contrôle des grains de beauté chez le dermato tous les 1 à 2 ans avec le soleil du Sud-Ouest.</div>'
            '<div class=sub>Conseils généraux, pas un avis médical.</div>')


PRESENCE = [
    ("🧍", "Posture ouverte", "épaules en arrière, buste droit, gestes amples : en speed dating, les postures ouvertes obtiennent plus de « oui » (études d'observation, Vacharkulksemsuk 2016)."),
    ("🙂", "Sourire sincère et regard", "un vrai sourire (qui plisse les yeux) et un contact visuel tenu quelques secondes rendent plus sympathique et plus digne de confiance dès la première impression."),
    ("🗣️", "Voix posée", "parler un peu plus lentement, sans monter en fin de phrase : une voix calme et naturellement grave est jugée plus assurée. Ne force pas la voix, ça s'entend."),
    ("😴", "Sommeil", "après une nuit courte, les visages sont jugés moins attirants et plus fatigués (essai contrôlé, Axelsson 2010, BMJ). Le sommeil est le soin le moins cher."),
    ("🥦", "Odeur et alimentation", "une hygiène nette, un parfum léger (2 pulvérisations) et une alimentation riche en fruits et légumes rendent l'odeur corporelle plus agréable (Zuniga 2017, petit échantillon)."),
    ("🏋️", "Silhouette", "le rapport épaules-taille compte beaucoup : ta muscu (épaules, dos) et la perte de ventre jouent directement dessus."),
    ("👔", "Style ajusté", "des vêtements à ta taille, propres et simples font plus d'effet qu'une marque ; une tenue soignée améliore la première impression de compétence."),
    ("😄", "Humour et gentillesse", "dans les grandes enquêtes, la gentillesse et l'humour (savoir faire rire et rire aux blagues de l'autre) arrivent parmi les qualités les plus recherchées."),
]


def presence_html():
    rows = "".join(f'<div class=line>{e} <b>{esc(t)}</b> · {esc(x)}</div>' for e, t, x in PRESENCE)
    try:
        st = (actions.raw_json("presence.json") or {}).get("studies", [])[:6]
    except Exception:
        st = []
    srows = "".join(
        f'<div class=line>🔬 <b>{esc(s.get("title", ""))}</b> <span class=sub>({esc(s.get("date", ""))})</span><br>{esc(s.get("finding", ""))}'
        f'<div class=sub>{esc(s.get("level", ""))}</div>'
        + (f'<div>👉 {esc(s["tip"])}</div>' if s.get("tip") else "")
        + (f'<a href="{esc(s["url"])}" target=_blank>Lire l' + chr(39) + 'étude</a>' if s.get("url") else "") + '</div>' for s in st)
    return (rows + '<div class=t style="margin-top:12px">Dernières études</div>'
            + (srows or '<div class=sub>Les nouvelles études arrivent ici chaque dimanche.</div>')
            + '<div class=sub style="margin-top:6px">Ce sont des tendances moyennes, souvent mesurées sur de petits groupes : pas des règles.</div>')


def protocole_card(d):
    today = datetime.date.today()
    ent = d.get("entretien", {})
    soins = d.get("soins", {}).get(today.isoformat(), [])
    def chk(k, lbl):
        return f'<span>✅ {lbl}</span>' if k in soins else form("soin", {"k": k}, lbl)
    s1 = (f'<div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px">{chk("matin", "Matin fait")}{chk("soir", "Soir fait")}</div>'
          '<div class=line><b>Matin</b> · gel nettoyant zinc-concombre, <b>sérum acide hyaluronique</b> sur peau humide, une <b>fine</b> couche de crème collagène, <b>baume solaire SPF 50</b> en dernier (visage, crâne, oreilles, nuque), brossage barbe.</div>'
          '<div class=line><b>Après la douche</b> · tamponner, hydratant corps, <b>huile</b> barbe jusqu' + chr(39) + 'à la peau (3-5 gouttes), puis <b>baume</b> sur les longueurs.</div>'
          '<div class=line><b>Soir</b> · gel nettoyant, sérum acide hyaluronique, un peu de crème collagène, nettoyer la peau sous la barbe, bien sécher. Baume lèvres coco.</div>'
          '<div class=sub>Produits actuels (Aroma-Zone) : gel nettoyant doux zinc & concombre, sérum acide hyaluronique 3,5 %, crème riche collagène, baume solaire minéral SPF 50, baume lèvres coco, crème mains vanille. '
          'En test depuis le 10/12 : si des boutons reviennent, réduis d' + chr(39) + 'abord la crème riche et le baume solaire (textures grasses).</div>')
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
    try:
        s3 = outfit_html() + '<div style="height:8px"></div>' + s3
    except Exception:
        pass
    return qg.card("✨ Le Protocole", fold("🧴 Soins du jour", s1, " open") + fold("👕 Tenue du jour", s3, " open")
                   + fold(f"✂️ Entretien{' · ' + str(late) + ' à refaire' if late else ''}", s2) + fold("🌿 Belle peau et santé dans le temps", peau_sante_html())
                   + fold("🧠 Mindset et présence", presence_html()), "#8b6cff")



PROGRAMME = {   # jour de la semaine (0 = lundi) : (nom, exercices « séries (reps) »)
    0: ("Upper A · pecs et dos, lourd", ["DC machine prise serrée — 4 (5-8)", "Tractions — 3 (6-10)", "Dips penché — 3 (6-10)", "Bûcheron — 3 (8-12)",
                                         "Tirage vertical large — 3 (8-12)", "Élévations latérales — 3 (12-20)", "Curl incliné — 2 (8-12)", "Triceps poulie — 2 (8-12)"]),
    1: ("Lower A · jambes, lourd", ["Hack squat — 4 (5-8)", "Hyperextension — 3 (8-12)", "Hip thrust — 3 (6-10)", "Fentes marchées — 3 (8-12 par jambe)",
                                    "Leg extension — 3 (10-15)", "Mollets — 3 (8-15)"]),
    3: ("Upper B · hypertrophie", ["Développé incliné machine — 3 (8-12)", "Tirage vertical neutre — 3 (8-12)", "Chest press ou dips — 3 (8-12)", "Rowing — 3 (8-12)",
                                   "Pec machine unilatérale — 3 (10-15)", "Élévations latérales — 3 (12-20)", "Face pull — 3 (15-20)", "Curl marteau — 2 (8-12)", "Triceps corde — 2 (10-15)"]),
    4: ("Lower B · hypertrophie", ["Presse à cuisses — 3 (10-15)", "Hip thrust — 3 (8-12)", "Split squat bulgare — 3 (8-12)", "Leg extension — 3 (10-15)",
                                   "Leg curl — 3 (10-15)", "Mollets — 3 (10-15)"]),
}
# Semaine spéciale, par date : remplace le programme normal du lundi 28/12 au dimanche 03/01, puis il reprend tout seul.
_ISO_B = ("Isolation B · haut des pecs, épaules, fessiers", [
    "Pec deck incliné, fesses avancées — 5 (12-15), repos 75 s", "Oiseau pec deck inversé — 3 (15-20), repos 60 s",
    "Superset : élévations latérales — 3 (15-20) + mollets debout — 3 (15-20), repos 60 s", "Abduction hanche — 3 (15-20), repos 60 s",
    "Hyperextension — 3 (12-15), léger, jamais à l’échec, repos 75 s", "Superset : leg curl — 3 (12-15) + leg extension — 3 (12-15), repos 60 s",
    "Superset : curl marteau — 3 (12-15) + extension nuque à la corde — 3 (12-15), repos 60 s"])
_ISO_A = ("Isolation A · pecs, dos, quadris, fessiers", [
    "Pec deck, dos bien calé — 5 (12-15), repos 75 s", "Pull-over poulie, bras tendus — 3 (12-15), repos 75 s",
    "Superset : leg extension — 3 (12-15) + leg curl — 3 (12-15), repos 60 s", "Abduction hanche — 3 (15-20), repos 60 s",
    "Superset : élévations latérales haltères — 3 (15-20) + mollets assis — 3 (15-20), repos 60 s",
    "Superset : curl incliné haltères — 3 (10-15) + extension triceps à la corde — 3 (12-15), repos 60 s"])
SPECIAL_DEBUT, SPECIAL_FIN = datetime.date(2026, 12, 28), datetime.date(2027, 1, 3)
SPECIAL = {datetime.date(2026, 12, 29): _ISO_A, datetime.date(2026, 12, 30): _ISO_B, datetime.date(2026, 12, 31): _ISO_A, datetime.date(2027, 1, 1): _ISO_B}


def semaine_speciale(d):
    return SPECIAL_DEBUT <= d <= SPECIAL_FIN


def seance_du(d):
    """(nom, exercices) de cette date, ou None si repos."""
    return SPECIAL.get(d) if semaine_speciale(d) else PROGRAMME.get(d.weekday())


def prochaine_seance(d):
    """(date, nom) de la première séance après cette date."""
    for i in range(1, 15):
        n = d + datetime.timedelta(days=i)
        if seance_du(n):
            return n, seance_du(n)[0]


def consigne(d):
    if semaine_speciale(d):
        return "1 à 2 reps en réserve, dernière série de chaque exo à l’échec, descente en 2 à 3 s. Superset : enchaîne les deux, puis repos."
    if SPECIAL_FIN < d <= SPECIAL_FIN + datetime.timedelta(days=7):
        return "Semaine de reprise : charges habituelles −5 à 10 %. RIR 1-2, 2-3 min de repos sur les gros mouvements."
    return "RIR 1-2, 2-3 min de repos sur les gros mouvements."


def semaine_html(d):
    """Les séances de la semaine, à déplier."""
    lundi = d - datetime.timedelta(days=d.weekday())
    out, faites = "", load()["seances"]
    for i in range(7):
        j = lundi + datetime.timedelta(days=i)
        s = seance_du(j)
        if s:
            out += (f'<details{" open" if j == d else ""} style="margin:6px 0"><summary style="cursor:pointer"><b>{"✅ " if j.isoformat() in faites else ""}{JOURS_FR[i]} {j:%d/%m} · {esc(s[0])}</b></summary>'
                    + "".join(f'<div class=line style="font-size:14px">{k + 1}. {esc(e)}</div>' for k, e in enumerate(s[1])) + '</details>')
    fin = f'<div class=sub>Semaine isolation. Ton upper/lower reprend lundi {SPECIAL_FIN + datetime.timedelta(days=1):%d/%m}.</div>' if semaine_speciale(d) else ""
    return qg.card("Mes séances de la semaine", out + f'<div class=sub style="margin-top:6px">{esc(consigne(d))}</div>' + fin)


JOURS_FR = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]


def coup_doeil():
    """Bande « Aujourd'hui » de l'accueil : séance du jour (avec ses exercices), calories et protéines, pesée le dimanche."""
    d = load()
    today = datetime.date.today()
    wd = today.weekday()
    pill = lambda inner, col: (f'<div style="flex:1 1 150px;min-width:0;background:color-mix(in srgb,{col} 14%,#141c27);border:1px solid color-mix(in srgb,{col} 40%,transparent);'
                               f'border-radius:14px;padding:9px 11px">{inner}</div>')
    out = []
    # séance
    if seance_du(today):
        nom, ex = seance_du(today)
        done = today.isoformat() in d.get("seances", [])
        st = "✅ faite" if done else form("seance", {"back": "today"}, "Je l" + chr(39) + "ai faite")
        out.append(pill(f'<details><summary style="list-style:none;cursor:pointer"><b>🏋️ {JOURS_FR[wd]} · {esc(nom)}</b> <span class=sub>▾ exercices</span></summary>'
                        + "".join(f'<div class=sub style="margin:3px 0">{i + 1}. {esc(e)}</div>' for i, e in enumerate(ex))
                        + f'<div class=sub style="margin-top:4px">{esc(consigne(today))}</div></details>'
                        f'<div style="margin-top:6px">{st}</div>', "#2fd08a" if done else "#e0a030"))
    else:
        nd, nn = prochaine_seance(today)
        out.append(pill(f'<b>😴 {JOURS_FR[wd]} · repos</b><div class=sub>Prochaine séance : {JOURS_FR[nd.weekday()].lower()} ({esc(nn)})</div>', "#5aa9ff"))
    # calories
    L = d.get("cal", {}).get(today.isoformat(), [])
    kc, pr = sum(x["k"] for x in L), round(sum(x.get("p", 0) for x in L))
    out.append(pill(f'<a href="/?t=sante" style="color:inherit;text-decoration:none"><b>🍽️ {kc} / {CAL_GOAL} kcal</b>'
                    f'<div class=bar style="height:6px;margin:5px 0"><i style="width:{min(100, kc / CAL_GOAL * 100):.0f}%;background:{G if kc <= CAL_GOAL else O}"></i></div>'
                    f'<div class=sub>Protéines {pr} / {MACRO_GOAL["p"]} g · {"ajoute un repas ›" if not L else "détail ›"}</div></a>', "#8b6cff"))
    # pesée du dimanche
    if wd == 6 and not any(x["d"] == today.isoformat() for x in d.get("poids", [])):
        out.append(pill('<b>⚖️ Pesée du dimanche</b><form method=post action="/qg" style="display:flex;gap:6px;margin-top:6px"><input type=hidden name=act value=poids>'
                        '<input type=hidden name=back value=today><input name=kg inputmode=decimal placeholder="kg à jeun" required style="padding:7px"><button class=btn style="padding:6px 10px">OK</button></form>', "#5aa9ff"))
    return '<div style="display:flex;flex-wrap:wrap;gap:8px;margin:4px 0 12px">' + "".join(out) + "</div>"


READY = re.compile(r"([^·—\n]*?[A-Za-zÀ-ÿ'][^·—\n]*?)\s*[—–:·,-]?\s*(\d+)\s*kcal\s*[·,;-]?\s*P\s*(\d+(?:[.,]\d+)?)\s*[·,;-]?\s*L\s*(\d+(?:[.,]\d+)?)\s*[·,;-]?\s*G\s*(\d+(?:[.,]\d+)?)", re.I)


def _ready_lines(text):
    """Lignes prêtes à copier : « Nom · 500 kcal · P 19 · L 13 · G 76 » (une ou plusieurs, collées d'un coup)."""
    f = lambda s: round(float(s.replace(",", ".")), 1)
    out = []
    for m in READY.finditer(text or ""):
        name = m.group(1).strip(" ,;·—-\t")
        if name:
            out.append((name, int(m.group(2)), f(m.group(3)), f(m.group(4)), f(m.group(5))))
    return out


def post(form):
    g = lambda k: (form.get(k, [""])[0] or "").strip()
    if g("act") == "iaask":
        import ia
        return ia.post(form)
    if g("act") in ("todotick", "todoadd", "tododel"):
        import todo
        return todo.post(form)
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
        num = lambda k_: float(g(k_).replace(",", ".")) if g(k_) else 0
        k = int(num("k"))
        d.setdefault("cal", {}).setdefault(today, []).append({"n": g("n")[:60], "k": k, "p": round(num("p"), 1), "l": round(num("l"), 1), "g": round(num("g"), 1)})
        d["cal"] = dict(sorted(d["cal"].items())[-60:])
        back, msg = "sante", f"{g('n')[:40]} ajouté ({k} kcal)."
    elif act == "calparse" and _ready_lines(g("t")):
        meals = _ready_lines(g("t"))
        for n_, k_, p_, l_, g_ in meals:
            d.setdefault("cal", {}).setdefault(today, []).append({"n": n_[:60], "k": k_, "p": p_, "l": l_, "g": g_})
        d["cal"] = dict(sorted(d["cal"].items())[-60:])
        d.pop("calpend", None)
        back, msg = "sante", f"{len(meals)} repas ajouté(s) ({sum(m[1] for m in meals)} kcal)."
    elif act == "calparse":
        import nutri
        items, unk = nutri.parse(g("t")[:200])
        d["calpend"] = {"day": today, "text": g("t")[:200], "items": items, "unk": unk[:6]}
        back, msg = "sante", ("Vérifie les quantités puis ajoute." if items else "Je n" + chr(39) + "ai rien reconnu, essaie avec d" + chr(39) + "autres mots ou saisis à la main.")
    elif act == "calok":
        import nutri
        pend = d.get("calpend") or {}
        tk = tp = tl = tg = 0
        names = []
        for i, (k_, gr, lab) in enumerate(pend.get("items", [])):
            try:
                m_ = float(g(f"m{i}") or 1)
            except Exception:
                m_ = 1
            kc, p_, l_, g_ = nutri.macros(k_, gr * m_)
            tk, tp, tl, tg = tk + kc, tp + p_, tl + l_, tg + g_
            names.append(nutri.label(k_) + ("" if m_ == 1 else f" ×{m_:g}"))
        if names:
            d.setdefault("cal", {}).setdefault(today, []).append({"ph": pend.get("photo", ""), "n": (pend.get("text") or ", ".join(names))[:80], "k": round(tk), "p": round(tp, 1), "l": round(tl, 1), "g": round(tg, 1)})
            d["cal"] = dict(sorted(d["cal"].items())[-60:])
        d.pop("calpend", None)
        back, msg = "sante", f"Ajouté : {round(tk)} kcal ✅"
    elif act == "calcancel":
        d.pop("calpend", None)
        back, msg = "sante", "Annulé."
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
    if g("back") == "today":
        return qg.today_page()
    return {"biz": biz_page, "sante": sante_page, "perso": perso_page}.get(back, biz_page)(msg)


TABS2 = [("today", "☀️ Aujourd'hui"), ("pf", "💼 Portefeuille"), ("biz", "🕌 Business"), ("sante", "💪 Santé"), ("perso", "🏡 Perso"), ("pepites", "💎 Pépites"), ("trading", "📈 Trading")]


def tabs(cur):
    return qg.tabs(cur)
