"""Simplifier la vie : rappels de papiers, tri automatique de Gmail, abonnements détectés, résumé vocal.
Gmail : seules les pubs et newsletters sont rangées (libellé « QG-Promos », retirées de la boîte de réception).
Rien n'est jamais supprimé ; tout se retrouve dans le libellé QG-Promos."""
import os, re, json, time, datetime, imaplib, email, html, calendar, urllib.parse, statistics
import nexus, actions
from actions import _creds, _dec, IMPORTANT, BILL, URGENT_W

DATA = os.path.expanduser("~/nexus-data")
TRI = os.path.join(DATA, "tri.json")
TRI_OFF = os.path.join(DATA, "tri_off")
SUBS = os.path.join(DATA, "subs_manual.json")
SUBS_AUTO = os.path.join(DATA, "subs_auto.json")
LABEL = "QG-Promos"
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
esc = lambda x: html.escape(str(x if x is not None else ""))

# ---------------- 4. papiers ----------------
def _last_day(y, m):
    return datetime.date(y, m, calendar.monthrange(y, m)[1])


def papiers(today=None):
    """Toutes les échéances administratives connues, avec leur prochaine date."""
    today = today or datetime.date.today()
    out = []
    # URSSAF : déclaration mensuelle du CA, au plus tard le dernier jour du mois suivant (même à 0 €)
    for k in range(-2, 2):
        y, m = today.year, today.month + k
        while m < 1:
            y, m = y - 1, m + 12
        while m > 12:
            y, m = y + 1, m - 12
        if (y, m) < (2026, 11):
            continue
        ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
        due = _last_day(ny, nm)
        out.append({"id": f"pap-urssaf-{y}-{m:02d}", "type": "admin", "win": 12, "title": f"Déclarer ton CA de {MOIS[m - 1]} à l'URSSAF",
                    "detail": "Sur autoentrepreneur.urssaf.fr, même à 0 € (sinon pénalité).", "due": due.isoformat(),
                    "link": "https://www.autoentrepreneur.urssaf.fr"})
    out.append({"id": "pap-1447c", "type": "admin", "win": 31, "title": "Renvoyer le formulaire CFE 1447-C (Salwa Paris)",
                "detail": "Déclaration initiale de CFE, à envoyer au service des impôts des entreprises.", "due": "2026-12-31", "link": ""})
    for y in (today.year, today.year + 1):
        if y >= 2027:
            out.append({"id": f"pap-cfe-{y}", "type": "admin", "win": 21, "title": f"Payer la CFE {y} (Salwa Paris)",
                        "detail": "Avis dans ton espace professionnel impots.gouv ; exonérée seulement l'année de création.",
                        "due": f"{y}-12-15", "link": "https://www.impots.gouv.fr"})
        out.append({"id": f"pap-ir-{y}", "type": "admin", "win": 30, "title": f"Déclaration de revenus {y}",
                    "detail": "Date limite pour la Haute-Garonne à confirmer chaque année. Pense au CA de Salwa Paris (micro-BIC) et au versement libératoire.",
                    "due": f"{y}-05-28", "link": "https://www.impots.gouv.fr"})
        out.append({"id": f"pap-tf-{y}", "type": "admin", "win": 21, "title": f"Taxe foncière {y} (si tu es propriétaire)",
                    "detail": "Paiement en ligne ou mensualisation sur impots.gouv.", "due": f"{y}-10-15", "link": "https://www.impots.gouv.fr"})
    return sorted(out, key=lambda a: a["due"])


def papiers_actions():
    today = datetime.date.today()
    res = []
    for a in papiers(today):
        dd = (datetime.date.fromisoformat(a["due"]) - today).days
        if -2 <= dd <= a["win"]:
            res.append(dict(a, prio="haute" if dd <= 5 else "normale"))
    return res


def papiers_card():
    today = datetime.date.today()
    done = actions.done_ids()
    rows, seen = "", set()
    for a in papiers(today):
        dd = (datetime.date.fromisoformat(a["due"]) - today).days
        kind = a["id"].rsplit("-", 2)[0] if "urssaf" in a["id"] else a["id"].rsplit("-", 1)[0]
        if dd < -2 or a["id"] in done or kind in seen:
            continue
        seen.add(kind)
        d = datetime.date.fromisoformat(a["due"])
        col = "#e0574c" if dd <= 5 else "#e0a030" if dd <= 15 else "#9aa8b5"
        rows += (f'<div class=kv><span>{esc(a["title"])}</span><b style="color:{col};white-space:nowrap">{d.day} {MOIS[d.month - 1][:4]}. · '
                 f'{"auj." if dd == 0 else "J-" + str(dd) if dd > 0 else "en retard"}</b></div>')
    return ('<div class=card style="border-left:5px solid #4f9bd9"><div class=t>📅 Mes papiers</div>' + rows +
            '<div class=sub style="margin-top:6px">Chaque échéance arrive dans tes actions à faire quelques jours avant, avec une notification sur ton téléphone.</div></div>')


# ---------------- 2. tri Gmail ----------------
KEEP = re.compile(r"commande|order|livraison|livr[ée]|colis|exp[ée]di|shipped|tracking|suivi|r[ée]servation|booking|billet|e-?ticket|embarquement|"
                  r"rendez-vous|rdv|code|v[ée]rification|verify|s[ée]curit|security|mot de passe|password|connexion|login|compte|account|"
                  r"facture|invoice|re[çc]u|receipt|paiement|payment|pr[ée]l[èe]vement|remboursement|refund|contrat|r[ée]siliation|"
                  r"mosqu|airbus|amundi|bourse ?direct|interactive ?brokers|ibkr|alibaba|runtu|shopify|ovh|stripe|tally|qonto|banque|bank", re.I)


def _tri_load():
    try:
        return json.load(open(TRI, encoding="utf-8"))
    except Exception:
        return {"senders": {}, "seen": [], "moved": [], "runs": 0}


def _tri_save(d):
    os.makedirs(DATA, exist_ok=True)
    d["seen"] = d["seen"][-4000:]
    d["moved"] = d["moved"][-300:]
    json.dump(d, open(TRI, "w", encoding="utf-8"), ensure_ascii=False)


def _unsub(v):
    v = v or ""
    https = re.findall(r"<(https?://[^>]+)>", v)
    mailto = re.findall(r"<(mailto:[^>]+)>", v)
    return (https or mailto or [""])[0]


def tri_once():
    u, p = _creds()
    if not (u and p):
        return "e-mail non configuré"
    d = _tri_load()
    seen = set(d["seen"])
    M = imaplib.IMAP4_SSL("imap.gmail.com", timeout=60)
    moved = 0
    try:
        M.login(u, p)
        M.select("INBOX")
        since = (datetime.date.today() - datetime.timedelta(days=3)).strftime("%d-%b-%Y")
        typ, data = M.uid("SEARCH", None, "SINCE", since)
        uids = (data[0] or b"").split()[-300:]
        if not uids:
            return "ok"
        typ, hd = M.uid("FETCH", b",".join(uids), "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE MESSAGE-ID LIST-UNSUBSCRIBE LIST-ID PRECEDENCE)])")
        to_move = []
        for item in hd or []:
            if not isinstance(item, tuple):
                continue
            mu = re.search(rb"UID (\d+)", item[0])
            if not mu:
                continue
            h = email.message_from_bytes(item[1])
            frm, subj = _dec(h.get("From")), _dec(h.get("Subject"))
            addr = (re.findall(r"[\w.+-]+@[\w.-]+", frm) or [frm])[0].lower()
            if addr == u.lower():
                continue
            bulk = bool(h.get("List-Unsubscribe") or h.get("List-Id")) or (h.get("Precedence") or "").lower() in ("bulk", "list", "junk")
            if not bulk:
                continue
            mid = (h.get("Message-ID") or mu.group(1).decode()).strip()
            name = re.sub(r"\s*<.*>", "", frm).strip('" ') or addr
            if mid not in seen:
                seen.add(mid)
                d["seen"].append(mid)
                s = d["senders"].setdefault(addr, {"name": name, "n": 0, "days": []})
                s["n"] += 1
                s["name"] = name[:60]
                s["days"] = (s.get("days", []) + [datetime.date.today().isoformat()])[-60:]
                s["unsub"] = _unsub(h.get("List-Unsubscribe")) or s.get("unsub", "")
            both = frm + " " + subj
            if IMPORTANT.search(both) or URGENT_W.search(both) or BILL.search(subj) or KEEP.search(both):
                continue
            if os.path.exists(TRI_OFF) or d["senders"].get(addr, {}).get("keep"):
                continue
            to_move.append((mu.group(1), name, subj))
        if to_move:
            uidset = b",".join(x[0] for x in to_move)
            M.uid("STORE", uidset, "+X-GM-LABELS", "(" + LABEL + ")")
            M.uid("STORE", uidset, "-X-GM-LABELS", "(\\Inbox)")
            moved = len(to_move)
            now = time.time()
            d["moved"] += [{"t": now, "from": n[:60], "subj": s[:100]} for _, n, s in to_move]
    finally:
        try:
            M.logout()
        except Exception:
            pass
        d["runs"] = d.get("runs", 0) + 1
        d["last"] = time.time()
        _tri_save(d)
    return f"ok, {moved} rangé(s)"


def tri_loop():
    time.sleep(90)
    while True:
        try:
            r = tri_once()
            d = _tri_load()
            d["status"] = r
            _tri_save(d)
        except Exception as e:
            try:
                d = _tri_load()
                d["status"] = f"erreur ({type(e).__name__})"
                _tri_save(d)
            except Exception:
                pass
        try:
            refresh_subs()
        except Exception:
            pass
        time.sleep(1800)


def tri_card():
    d = _tri_load()
    off = os.path.exists(TRI_OFF)
    day = time.time() - 86400
    week = time.time() - 7 * 86400
    n1 = sum(1 for x in d["moved"] if x["t"] > day)
    n7 = sum(1 for x in d["moved"] if x["t"] > week)
    cut = (datetime.date.today() - datetime.timedelta(days=30)).isoformat()
    top = sorted(((sum(1 for x in s.get("days", []) if x >= cut), a, s) for a, s in d["senders"].items()), key=lambda x: -x[0])
    top = [t for t in top if t[0] >= 2][:10]
    rows = ""
    for n, a, s in top:
        link = s.get("unsub")
        btn = (f'<a href="{esc(link)}" target=_blank class=btn style="padding:4px 8px;font-size:12px;background:#e0574c">Se désabonner</a>' if link
               else '<span class=sub>lien absent</span>')
        rows += f'<div class=kv><span>{esc(s.get("name") or a)} <span class=sub>· {n} en 30 j</span></span>{btn}</div>'
    last = d.get("last")
    st = f'Dernier passage {datetime.datetime.fromtimestamp(last):%H:%M} · {esc(d.get("status", ""))}' if last else "Premier passage dans quelques minutes."
    tog = ('<form method=post action="/qg" style="display:inline"><input type=hidden name=act value=' + ("trion" if off else "trioff") +
           f'><button class=btn style="padding:6px 10px;font-size:13px;background:{"#2ea36b" if off else "#6c7a88"}">'
           + ("▶️ Réactiver le tri" if off else "⏸️ Mettre le tri en pause") + '</button></form>')
    return ('<div class=card style="border-left:5px solid #4f9bd9"><div class=t>📬 Ma boîte Gmail</div>'
            + (f'<div class=line>⏸️ Tri en pause.</div>' if off else
               f'<div class=line>🧹 <b>{n1}</b> pub(s) rangée(s) aujourd' + chr(39) + f'hui, <b>{n7}</b> cette semaine, dans le libellé <b>{LABEL}</b>.</div>')
            + '<div class=sub>Les factures, commandes, codes, banques, impôts, fournisseurs et la Mosquée de Paris restent toujours dans ta boîte. Rien n' + chr(39) + 'est supprimé.</div>'
            + (f'<div class=t style="margin-top:12px">📣 Ceux qui t' + chr(39) + f'écrivent le plus</div>{rows}' if rows else "")
            + f'<div style="margin-top:10px">{tog} <a class=btn style="padding:6px 10px;font-size:13px" target=_blank href="https://mail.google.com/mail/u/0/#label/{LABEL}">Voir les pubs rangées</a></div>'
            + f'<div class=sub style="margin-top:6px">{st}</div></div>')


# ---------------- 3. abonnements ----------------
AMT = re.compile(r"(?:(?:€|EUR)\s?(\d{1,4}(?:[.,]\d{2})))|(?:(\d{1,4}(?:[.,]\d{2}))\s?(?:€|EUR))")


def _body_text(msg):
    parts = []
    for part in msg.walk():
        ct = part.get_content_type()
        if ct in ("text/plain", "text/html"):
            try:
                t = part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", errors="ignore")
            except Exception:
                continue
            if ct == "text/html":
                t = re.sub(r"<style.*?</style>|<script.*?</script>", " ", t, flags=re.S | re.I)
                t = html.unescape(re.sub(r"<[^>]+>", " ", t))
            parts.append(re.sub(r"\s+", " ", t))
    return " ".join(parts)[:60000]


def _amount(text):
    for kw in (r"total", r"montant", r"amount", r"pr[ée]lev", r"tarif", r"prix"):
        for m in re.finditer(kw, text, re.I):
            mm = AMT.search(text[m.start(): m.start() + 160])
            if mm:
                return float((mm.group(1) or mm.group(2)).replace(",", "."))
    mm = AMT.search(text)
    return float((mm.group(1) or mm.group(2)).replace(",", ".")) if mm else None


def _add_months(dt, k):
    m = dt.month - 1 + k
    y, m = dt.year + m // 12, m % 12 + 1
    return datetime.date(y, m, min(dt.day, calendar.monthrange(y, m)[1]))


def detect_subs():
    u, p = _creds()
    if not (u and p):
        raise RuntimeError("e-mail non configuré")
    M = imaplib.IMAP4_SSL("imap.gmail.com", timeout=90)
    groups = {}
    try:
        M.login(u, p)
        allbox = None
        typ, lst = M.list()
        for l in lst or []:
            s = l.decode(errors="ignore")
            if "\\All" in s:
                allbox = s.split(' "/" ')[-1].strip()
        M.select(allbox or "INBOX", readonly=True)
        q = '"newer_than:14m -from:me subject:(facture OR invoice OR receipt OR recu OR abonnement OR subscription OR renouvellement OR prelevement OR echeance OR \\"votre paiement\\" OR membership)"'
        typ, data = M.uid("SEARCH", None, "X-GM-RAW", q)
        uids = (data[0] or b"").split()[-600:]
        for i in range(0, len(uids), 150):
            typ, hd = M.uid("FETCH", b",".join(uids[i:i + 150]), "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
            for item in hd or []:
                if not isinstance(item, tuple):
                    continue
                mu = re.search(rb"UID (\d+)", item[0])
                h = email.message_from_bytes(item[1])
                frm, subj = _dec(h.get("From")), _dec(h.get("Subject"))
                addr = (re.findall(r"[\w.+-]+@[\w.-]+", frm) or [frm])[0].lower()
                dom = addr.split("@")[-1]
                dom = ".".join(dom.split(".")[-2:])
                try:
                    dt = email.utils.parsedate_to_datetime(h.get("Date")).date()
                except Exception:
                    continue
                if re.search(r"commande|order|exp[ée]di|shipped|livraison", subj, re.I) and not re.search(r"abonnement|subscription|renouvel|membership", subj, re.I):
                    continue
                g = groups.setdefault(dom, {"name": re.sub(r"\s*<.*>", "", frm).strip('" ') or dom, "dates": [], "uids": [], "subj": subj})
                g["dates"].append(dt)
                g["uids"].append(mu.group(1) if mu else None)
        found = []
        for dom, g in groups.items():
            ds = sorted(set(g["dates"]))
            # un seul envoi par période : regroupe les mails à moins de 5 jours d'écart
            uniq = []
            for x in ds:
                if not uniq or (x - uniq[-1]).days > 5:
                    uniq.append(x)
            gaps = [(b - a).days for a, b in zip(uniq, uniq[1:])]
            period = None
            if len(uniq) >= 3:
                med = statistics.median(gaps)
                ok = sum(1 for x in gaps if abs(x - med) <= 7) / len(gaps)
                if 25 <= med <= 36 and ok >= 0.6:
                    period = "mois"
                elif 80 <= med <= 100 and ok >= 0.6:
                    period = "trimestre"
            if not period and len(uniq) >= 2 and any(330 <= x <= 400 for x in gaps):
                period = "an"
            if not period and len(uniq) >= 1 and re.search(r"renouvel|renewal|annuel|annual|yearly", g["subj"], re.I):
                period = "an?"
            if not period:
                continue
            last = uniq[-1]
            k = {"mois": 1, "trimestre": 3}.get(period, 12)
            nxt = _add_months(last, k)
            while nxt < datetime.date.today() - datetime.timedelta(days=3):
                nxt = _add_months(nxt, k)
            amt = None
            try:
                lu = [x for x in g["uids"] if x][-1]
                typ, body = M.uid("FETCH", lu, "(BODY.PEEK[])")
                amt = _amount(_body_text(email.message_from_bytes(body[0][1])))
            except Exception:
                pass
            if (datetime.date.today() - last).days > {"mois": 70, "trimestre": 130}.get(period, 420):
                continue  # plus d'envoi récent : probablement résilié
            found.append({"key": dom, "name": g["name"][:40], "period": period.rstrip("?"), "sure": not period.endswith("?"),
                          "amount": amt, "last": last.isoformat(), "next": nxt.isoformat(), "n": len(uniq)})
    finally:
        try:
            M.logout()
        except Exception:
            pass
    return sorted(found, key=lambda x: x["next"])


def manual_subs():
    try:
        return json.load(open(SUBS, encoding="utf-8"))
    except Exception:
        return []


def refresh_subs(force=False):
    try:
        old = json.load(open(SUBS_AUTO, encoding="utf-8"))
    except Exception:
        old = {}
    if not force and time.time() - old.get("at", 0) < 86400:
        return
    try:
        old = {"at": time.time(), "subs": detect_subs(), "err": ""}
    except Exception as e:
        old = {"at": time.time() - 86400 + 3600, "subs": old.get("subs", []), "err": f"lecture impossible ({type(e).__name__})"}
    os.makedirs(DATA, exist_ok=True)
    json.dump(old, open(SUBS_AUTO, "w", encoding="utf-8"), ensure_ascii=False)


def all_subs():
    try:
        c = json.load(open(SUBS_AUTO, encoding="utf-8"))
    except Exception:
        c = {"subs": [], "err": "première analyse en cours (quelques minutes)"}
    auto = c.get("subs") or []
    hidden = {x["key"] for x in manual_subs() if x.get("hide")}
    out = [dict(x, src="gmail") for x in auto if x["key"] not in hidden]
    today = datetime.date.today()
    for x in manual_subs():
        if x.get("hide"):
            continue
        k = {"mois": 1, "an": 12, "trimestre": 3}.get(x["period"], 1)
        nxt = datetime.date.fromisoformat(x["start"])
        while nxt < today:
            nxt = _add_months(nxt, k)
        out.append(dict(x, next=nxt.isoformat(), src="toi", sure=True))
    return sorted(out, key=lambda x: x["next"]), c.get("err")


def _per_year(x):
    if x.get("amount") is None:
        return 0
    return x["amount"] * {"mois": 12, "trimestre": 4, "an": 1}.get(x["period"], 12)


def subs_actions():
    today = datetime.date.today()
    out = []
    try:
        subs, _ = all_subs()
    except Exception:
        return out
    for x in subs:
        dd = (datetime.date.fromisoformat(x["next"]) - today).days
        win = 7 if x["period"] == "an" else 3
        if 0 <= dd <= win:
            amt = f'{x["amount"]:.2f} €'.replace(".", ",") if x.get("amount") else "montant inconnu"
            out.append({"id": f"sub-{x['key']}-{x['next']}", "type": "facture", "title": f"Renouvellement {x['name']} dans {dd} j"[:70],
                        "detail": f"{amt} par {x['period']}. Toujours utile ? Sinon, résilie avant la date.", "due": x["next"],
                        "prio": "haute" if x["period"] == "an" else "normale"})
    return out


def subs_card():
    try:
        subs, err = all_subs()
    except Exception as e:
        subs, err = [], str(e)
    today = datetime.date.today()
    tot = sum(_per_year(x) for x in subs)
    rows = ""
    for x in subs:
        d = datetime.date.fromisoformat(x["next"])
        dd = (d - today).days
        amt = f'{x["amount"]:.2f} €'.replace(".", ",") if x.get("amount") is not None else "? €"
        hide = ('<form method=post action="/qg" style="display:inline"><input type=hidden name=act value=subhide>'
                f'<input type=hidden name=key value="{esc(x["key"])}"><button class=btn style="padding:2px 7px;font-size:12px;background:#3a4756">✕</button></form>')
        rows += (f'<div class=kv><span>{esc(x["name"])} <span class=sub>· {amt}/{x["period"]}{"" if x.get("sure") else " (à vérifier)"}</span></span>'
                 f'<span style="white-space:nowrap"><b style="color:{"#e0574c" if dd <= 3 else "#9aa8b5"}">{d.day} {MOIS[d.month - 1][:4]}.</b> {hide}</span></div>')
    add = ('<form method=post action="/qg" style="margin-top:10px"><input type=hidden name=act value=subadd>'
           '<div class=f2><input name=name placeholder="Nom (ex. Basic-Fit)" required><input name=amount placeholder="Prix en €" inputmode=decimal></div>'
           '<div class=f2><select name=period><option value=mois>Chaque mois</option><option value=an>Chaque année</option><option value=trimestre>Chaque trimestre</option></select>'
           '<input name=start type=date required></div><button class=btn>➕ Ajouter un abonnement</button></form>')
    head = (f'<div class=line>≈ <b>{tot / 12:.0f} €/mois</b>, soit <b>{tot:.0f} €/an</b> (montants trouvés)</div>' if tot else "")
    note = ('<div class=sub style="margin-top:6px">Trouvés en lisant tes factures Gmail (une fois par jour). Tu reçois une alerte 3 jours avant un renouvellement mensuel, '
            '7 jours avant un annuel. Pense au CE Airbus : certains abonnements y sont moins chers en annuel. ✕ = ce n' + chr(39) + 'est pas un abonnement.</div>')
    if err and not subs:
        rows = f'<div class=sub>Analyse en cours ou impossible pour l' + chr(39) + f'instant ({esc(err)[:80]}).</div>'
    return ('<div class=card style="border-left:5px solid #e0a030"><div class=t>💳 Mes abonnements</div>' + head + (rows or '<div class=sub>Aucun abonnement trouvé pour l' + chr(39) + 'instant.</div>')
            + note + add + '</div>')


def post(form):
    g = lambda k: (form.get(k, [""])[0] or "").strip()
    act = g("act")
    os.makedirs(DATA, exist_ok=True)
    if act == "trioff":
        open(TRI_OFF, "w").write("1")
        return "Tri Gmail en pause."
    if act == "trion":
        try:
            os.remove(TRI_OFF)
        except Exception:
            pass
        return "Tri Gmail réactivé."
    L = manual_subs()
    if act == "subadd":
        try:
            amt = float(g("amount").replace(",", ".")) if g("amount") else None
        except Exception:
            amt = None
        L.append({"key": "m" + str(int(time.time())), "name": g("name")[:40], "amount": amt, "period": g("period") or "mois", "start": g("start")[:10]})
        msg = "Abonnement ajouté."
    elif act == "subhide":
        key = g("key")
        if key.startswith("m"):
            L = [x for x in L if x["key"] != key]
        else:
            L.append({"key": key, "hide": True})
        msg = "Retiré de la liste."
    else:
        return "Action inconnue."
    json.dump(L, open(SUBS, "w", encoding="utf-8"), ensure_ascii=False)
    nexus._cache.pop("actions", None)
    return msg


def extra_actions():
    out = []
    for f in (papiers_actions, subs_actions):
        try:
            out += f()
        except Exception:
            pass
    return out


# ---------------- 1. résumé vocal ----------------
def resume_text():
    import qg, moi
    now = datetime.datetime.now()
    s = [f"Bonjour Julien. Nous sommes {qg.JOURS[now.weekday()]} {now.day} {MOIS[now.month - 1]}."]
    try:
        w = qg.meteo()
        s.append(f"À Toulouse, il fait {w['t']:.0f} degrés, {qg.WMO.get(w['code'], '').split(' ', 1)[-1].lower()}, "
                 f"entre {w['min']:.0f} et {w['max']:.0f} degrés aujourd'hui" + (f", avec {w['rain']} pour cent de risque de pluie." if w["rain"] >= 30 else "."))
    except Exception:
        pass
    try:
        btc = nexus.cached("btc1", 120, lambda: nexus.get(nexus.BIN + "/api/v3/ticker/24hr?symbol=BTCUSDT"))["data"]
        ch = float(btc["priceChangePercent"])
        s.append(f"Le bitcoin est à {float(btc['lastPrice']):,.0f} dollars".replace(",", " ") + f", {'en hausse' if ch >= 0 else 'en baisse'} de {abs(ch):.1f} pour cent sur 24 heures.".replace(".", ",", 1))
    except Exception:
        pass
    try:
        s.append(moi.dca_hint().get("txt", ""))
    except Exception:
        pass
    try:
        a = nexus.cached("actions", 120, actions.actions)["data"]["actions"]
        if a:
            urg = [x for x in a if x.get("prio") == "haute" or (x.get("in") is not None and x["in"] <= 3)]
            s.append(f"Tu as {len(a)} chose{'s' if len(a) > 1 else ''} à faire" + (f", dont {len(urg)} urgente{'s' if len(urg) > 1 else ''}." if urg else "."))
            for x in (urg or a)[:3]:
                t = x.get("title", "")
                if x.get("in") is not None and " dans " not in t:
                    t += " : aujourd'hui" if x["in"] == 0 else " : demain" if x["in"] == 1 else f", dans {x['in']} jours"
                s.append(t + ".")
        else:
            s.append("Tu n'as rien d'urgent à faire aujourd'hui.")
    except Exception:
        pass
    try:
        d = _tri_load()
        n = sum(1 for x in d["moved"] if x["t"] > time.time() - 86400)
        if n:
            s.append(f"J'ai rangé {n} pub{'s' if n > 1 else ''} de ta boîte mail.")
    except Exception:
        pass
    try:
        import plus
        s += plus.resume_extra()
    except Exception:
        pass
    s.append("Bonne journée !")
    txt = " ".join(x for x in s if x)
    txt = re.sub(r"(\d+) j\b", r"\1 jours", txt).replace("≈ ", "environ ").replace("≈", "environ ").replace(" → ", " vers ")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s.,;:!?«»'’()%/€$-]", "", txt)).strip()


def resume_block():
    try:
        txt = resume_text()
    except Exception:
        return ""
    js = json.dumps(txt)
    return ('<button class=btn id=say style="width:100%;margin:0 0 12px;font-size:17px;padding:13px" onclick="parle()">🔊 Écouter mon résumé du jour</button>'
            '<script>var T=' + js + ';function parle(){var s=window.speechSynthesis;if(!s){alert(T);return}var b=document.getElementById("say");'
            'if(s.speaking){s.cancel();b.textContent="🔊 Écouter mon résumé du jour";return}var u=new SpeechSynthesisUtterance(T);u.lang="fr-FR";u.rate=1.02;'
            'var v=s.getVoices().filter(function(x){return x.lang&&x.lang.indexOf("fr")==0});if(v.length)u.voice=v.find(function(x){return /Thomas|Amélie|Audrey|Google/.test(x.name)})||v[0];'
            'u.onend=function(){b.textContent="🔊 Écouter mon résumé du jour"};b.textContent="⏹️ Arrêter";s.speak(u)}</script>')
