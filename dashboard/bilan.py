"""📊 Bilan du dimanche : la semaine en un coup d'œil (patrimoine, muscu, calories, poids, DCA, Salwa, entretien),
calculé par le serveur et affiché sur le site seulement, sans crédit Claude (une phrase de l'IA gratuite si elle est branchée)."""
import os, json, time, datetime, html
import nexus

esc = lambda s: html.escape(str(s or ""))
DATA = os.path.expanduser("~/nexus-data")
FILE = os.path.join(DATA, "bilan.json")


def compute():
    import qg, qg2
    today = datetime.date.today()
    d7 = [(today - datetime.timedelta(days=i)).isoformat() for i in range(7)]
    prev7 = [(today - datetime.timedelta(days=i)).isoformat() for i in range(7, 14)]
    L = []      # (émoji, titre, texte, couleur)
    # patrimoine
    try:
        v = qg.pf_value()
        h = json.load(open(qg.PFH)) if os.path.exists(qg.PFH) else {}
        old = next((h[k] for k in sorted(h) if k >= (today - datetime.timedelta(days=7)).isoformat()), None)
        if old:
            ch = (v["total"] / old - 1) * 100
            L.append(("💶", "Patrimoine", f"{v['total']:,.0f} $ ({ch:+.1f} % sur la semaine)".replace(",", " ").replace(".", ","), "g" if ch >= 0 else "r"))
        else:
            L.append(("💶", "Patrimoine", f"{v['total']:,.0f} $ (la comparaison démarre la semaine prochaine)".replace(",", " "), "b"))
    except Exception:
        pass
    d = qg2.load()
    # muscu
    n = sum(1 for s in d.get("seances", []) if s in d7)
    crea = sum(1 for s in d.get("creatine", []) if s in d7)
    L.append(("🏋️", "Muscu", f"{n} séance{'s' if n > 1 else ''} sur 4 · créatine {crea}/7 jours" + ("" if n >= 4 else " · pense à cocher « Je l'ai faite » après chaque séance"),
              "g" if n >= 4 else "o" if n >= 2 else "r"))
    # poids
    pw = d.get("poids", [])
    a = [x["kg"] for x in pw if x["d"] in d7]
    b = [x["kg"] for x in pw if x["d"] in prev7]
    if a:
        txt = f"moyenne {sum(a) / len(a):.1f} kg".replace(".", ",")
        if b:
            diff = sum(a) / len(a) - sum(b) / len(b)
            txt += f" ({diff:+.1f} kg vs semaine d'avant)".replace(".", ",")
        L.append(("⚖️", "Poids", txt, "b"))
    # calories
    cal = d.get("cal", {})
    days = [cal[k] for k in d7 if cal.get(k)]
    if days:
        kc = [sum(x["k"] for x in day) for day in days]
        pr = [sum(x.get("p", 0) for x in day) for day in days]
        L.append(("🍽️", "Calories", f"{len(days)} jour{'s' if len(days) > 1 else ''} noté{'s' if len(days) > 1 else ''} · moyenne {sum(kc) / len(kc):.0f} kcal et {sum(pr) / len(pr):.0f} g de protéines (repères 1 530 kcal, 130 g)",
                  "g" if abs(sum(kc) / len(kc) - 1530) < 200 else "o"))
    else:
        L.append(("🍽️", "Calories", "aucun repas noté cette semaine", "o"))
    # DCA
    try:
        import plan
        sp7, spm = plan.spent(7), plan.spent()
        L.append(("₿", "DCA", f"{sp7:.0f} $ achetés cette semaine · {spm:.0f} $ sur {plan.MONTH} $ ce mois-ci", "g" if sp7 > 0 else "b"))
    except Exception:
        pass
    # Salwa
    try:
        s = d.get("salwa", [])
        done = sum(1 for x in s if x.get("done"))
        nxt = next((x["text"] for x in s if not x.get("done")), "")
        L.append(("🕌", "Salwa Paris", f"{done}/{len(s)} étapes faites" + (f" · prochaine : {nxt}" if nxt else ""), "b"))
    except Exception:
        pass
    # entretien
    try:
        ent = d.get("entretien", {})
        late = [lbl.split(" · ")[0] for k, lbl, lo, hi in qg2.ENTRETIEN if ent.get(k) and (today - datetime.date.fromisoformat(ent[k])).days >= hi]
        if late:
            L.append(("✂️", "Entretien à refaire", ", ".join(late), "o"))
    except Exception:
        pass
    # une phrase de l'IA gratuite
    tip = ""
    try:
        import ia
        if ia.ready():
            resume = "\n".join(f"{t} : {x}" for _, t, x, _ in L)
            a_, src = ia.ask("Voici le bilan de ma semaine :\n" + resume + "\nDonne-moi UNE seule phrase : la priorité n°1 pour la semaine qui vient, concrète et encourageante. Pas de liste.")
            if src:
                tip = a_.strip().split("\n")[0][:300]
    except Exception:
        pass
    return {"at": datetime.datetime.now().strftime("%d/%m/%Y %H:%M"), "week": f"{(today - datetime.timedelta(days=6)):%d/%m} au {today:%d/%m}", "lines": L, "tip": tip}


def send(b):
    title = f"📊 Bilan de ta semaine ({b['week']})"
    txt = " · ".join(f"{e} {t} : {x}" for e, t, x, _ in b["lines"])
    try:
        import actions
        actions.push(title, (b["tip"] + " — " if b["tip"] else "") + txt)
    except Exception:
        pass
    try:
        import plan
        col = {"g": "#1d7a4c", "r": "#a3261e", "o": "#b26a00", "b": "#1f5f8b"}
        cards = "".join(f'<div style="border-left:5px solid {col[c]};background:#16202b;border-radius:10px;padding:10px 12px;margin:8px 0">'
                        f'<b style="font-size:15px">{e} {esc(t)}</b><div style="margin-top:3px;font-size:14px">{esc(x)}</div></div>' for e, t, x, c in b["lines"])
        tip = f'<div style="background:#1d7a4c;color:#fff;border-radius:10px;padding:10px 12px;margin:8px 0">🎯 {esc(b["tip"])}</div>' if b["tip"] else ""
        plan._mail(f"📊 Bilan de la semaine — {b['at'][:10]}",
                   f'<div style="font-family:Arial;max-width:600px;background:#0f1720;color:#e8eef5;padding:18px;border-radius:12px">'
                   f'<h2 style="margin:0 0 4px;color:#5aa9ff">📊 Bilan de ta semaine</h2><div style="color:#8b9bab;font-size:13px">du {esc(b["week"])}</div>{tip}{cards}'
                   f'<p style="color:#8b9bab;font-size:12px;margin-top:14px">Mon QG · calculé par ton serveur, sans crédit Claude.</p></div>')
    except Exception:
        pass


def card():
    try:
        b = json.load(open(FILE))
    except Exception:
        return ""
    col = {"g": "#2fd08a", "r": "#ff5c6c", "o": "#e0a030", "b": "#5aa9ff"}
    out = (f'<div class=line style="background:rgba(47,208,138,.12);border-radius:10px;padding:8px 10px">🎯 {esc(b["tip"])}</div>' if b.get("tip") else "")
    out += "".join(f'<div class=kv><span>{e} <b>{esc(t)}</b><br><span class=sub>{esc(x)}</span></span><span style="color:{col[c]};font-size:18px">●</span></div>' for e, t, x, c in b["lines"])
    return out + f'<div class=sub style="margin-top:4px">Semaine du {esc(b["week"])} · calculé le {esc(b["at"])}</div>'


def run():
    b = compute()
    os.makedirs(DATA, exist_ok=True)
    json.dump(b, open(FILE, "w"), ensure_ascii=False)     # affiché sur le site seulement (pas de notification ni d'e-mail, à sa demande)
    try:
        __import__("fast").kick()
    except Exception:
        pass
    return b


def loop():
    """Chaque dimanche vers 19 h 30 (heure de Paris)."""
    time.sleep(180)
    while True:
        try:
            now = datetime.datetime.now()
            try:
                last = json.load(open(FILE)).get("at", "")
            except Exception:
                last = ""
            if now.weekday() == 6 and (now.hour, now.minute) >= (19, 30) and not last.startswith(now.strftime("%d/%m/%Y")):
                run()
        except Exception:
            pass
        time.sleep(600)
