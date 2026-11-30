"""« Mes actions à faire » : actions écrites par les tâches planifiées (GitHub dashboard/data/actions/*.json),
e-mails sans réponse (lecture IMAP seule) et actions de base. Coche « fait » stockée sur le serveur."""
import os, re, json, time, datetime, imaplib, email, urllib.parse
from email.header import decode_header, make_header
import nexus
from nexus import cached, wrap

RAW = "https://raw.githubusercontent.com/SayaJul31/bot-trading-fictif/main/dashboard/data/"
TASKS = ["dca", "admin", "salwa", "radar"]
DATA = os.path.expanduser("~/nexus-data")
DONE = os.path.join(DATA, "done.json")
SEED = [
    {"id": "base-pea", "type": "admin", "title": "Finir l'ouverture du PEA (Bourse Direct)",
     "detail": "Ouvert avant le 31/12, son délai fiscal de 5 ans démarre dès cette année.", "due": "2026-12-31", "prio": "haute"},
    {"id": "base-plan-dca", "type": "autre", "title": "Écrire ton plan DCA (montant mensuel, actifs)",
     "detail": "Un montant fixe et une liste courte évitent d'acheter au hasard des alertes.", "due": None, "prio": "normale"},
]
SKIP_FROM = re.compile(r"no.?reply|notification|newsletter|mailer-daemon|marketing|news@|info@|alert|bounce|noreply|donotreply|support@|hello@|team@|digest", re.I)


def raw_json(name):
    def f():
        req = nexus.urllib.request.Request(RAW + name + "?t=" + str(int(time.time() // 300)), headers={"User-Agent": "Mozilla/5.0"})
        with nexus.urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read().decode())
    c = cached("raw:" + name, 600, f)
    return c["data"]


def done_ids():
    try:
        return set(json.load(open(DONE)))
    except Exception:
        return set()


def mark_done(aid, undo=False):
    os.makedirs(DATA, exist_ok=True)
    d = done_ids()
    (d.discard if undo else d.add)(str(aid)[:200])
    json.dump(sorted(d)[-2000:], open(DONE, "w"))
    nexus._cache.pop("actions", None)
    return True


def _creds():
    d = {}
    try:
        for line in open(os.path.expanduser("~/.alertes.env")):
            if "=" in line:
                k, v = line.strip().split("=", 1)
                d[k] = v
    except Exception:
        pass
    return d.get("GMAIL_USER"), (d.get("GMAIL_APP_PASSWORD") or "").replace(" ", "")


def _dec(s):
    try:
        return str(make_header(decode_header(s or "")))
    except Exception:
        return s or ""


def unanswered():
    """E-mails de vraies personnes, reçus depuis 14 jours, sans réponse de Julien dans le fil. Lecture seule."""
    u, p = _creds()
    if not (u and p):
        raise RuntimeError("e-mail non configuré")
    M = imaplib.IMAP4_SSL("imap.gmail.com", timeout=40)
    out = []
    try:
        M.login(u, p)
        allbox = None
        typ, lst = M.list()
        for l in lst or []:
            s = l.decode(errors="ignore")
            if "\\All" in s:
                allbox = s.split(' "/" ')[-1].strip()
        M.select("INBOX", readonly=True)
        since = (datetime.date.today() - datetime.timedelta(days=14)).strftime("%d-%b-%Y")
        typ, data = M.search(None, "SINCE", since, "NOT", "FROM", u)
        ids = data[0].split()[-80:]
        cands = []
        if ids:
            typ, hd = M.fetch(b",".join(ids), "(X-GM-THRID BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE MESSAGE-ID LIST-UNSUBSCRIBE LIST-ID PRECEDENCE AUTO-SUBMITTED)])")
            for item in hd:
                if not isinstance(item, tuple):
                    continue
                m = re.search(rb"X-GM-THRID (\d+)", item[0])
                h = email.message_from_bytes(item[1])
                frm = _dec(h.get("From"))
                if h.get("List-Unsubscribe") or h.get("List-Id") or (h.get("Precedence") or "").lower() in ("bulk", "list", "junk") \
                        or (h.get("Auto-Submitted") or "no").lower() != "no" or SKIP_FROM.search(frm):
                    continue
                try:
                    ts = email.utils.parsedate_to_datetime(h.get("Date")).timestamp()
                except Exception:
                    ts = time.time()
                cands.append({"thr": m.group(1).decode() if m else None, "from": frm, "subj": _dec(h.get("Subject")) or "(sans objet)",
                              "t": ts, "mid": (h.get("Message-ID") or "").strip()})
        latest = {}
        for c in cands:
            k = c["thr"] or c["mid"]
            if k not in latest or c["t"] > latest[k]["t"]:
                latest[k] = c
        if allbox:
            M.select(allbox, readonly=True)
        for c in sorted(latest.values(), key=lambda x: -x["t"])[:25]:
            replied = False
            if allbox and c["thr"]:
                typ, r = M.search(None, "X-GM-THRID", c["thr"], "FROM", u)
                for sid in (r[0].split() if r and r[0] else []):
                    typ, dh = M.fetch(sid, "(BODY.PEEK[HEADER.FIELDS (DATE)])")
                    try:
                        if email.utils.parsedate_to_datetime(email.message_from_bytes(dh[0][1]).get("Date")).timestamp() > c["t"]:
                            replied = True
                            break
                    except Exception:
                        pass
            if not replied:
                name = re.sub(r"\s*<.*>", "", c["from"]).strip('" ') or c["from"]
                out.append({"id": "mail-" + (c["thr"] or c["mid"])[-40:], "type": "mail", "title": f"Répondre à {name}"[:70],
                            "detail": c["subj"][:140], "due": None, "prio": "normale", "t": c["t"],
                            "link": "https://mail.google.com/mail/u/0/#search/" + urllib.parse.quote("rfc822msgid:" + c["mid"].strip("<>"))})
    finally:
        try:
            M.logout()
        except Exception:
            pass
    return out[:15]


def actions():
    today = datetime.date.today()
    done = done_ids()
    out, sources = [], []
    for name in TASKS:
        d = raw_json(f"actions/{name}.json")
        if not d:
            continue
        sources.append({"name": name, "updated": d.get("updated")})
        for a in d.get("actions", []):
            a = dict(a, src=name)
            out.append(a)
    out += [dict(a, src="base") for a in SEED]
    mc = cached("mails-unanswered", 900, unanswered)
    mails = mc["data"] or []
    out += [dict(a, src="mail") for a in mails]
    res = []
    for a in out:
        if str(a.get("id")) in done:
            continue
        due = a.get("due")
        if due:
            try:
                dd = (datetime.date.fromisoformat(due[:10]) - today).days
                if dd < -2:
                    continue
                a["in"] = dd
            except Exception:
                pass
        res.append(a)
    rank = lambda a: (0 if a.get("prio") == "haute" else 1, a.get("in", 999), -a.get("t", 0))
    res.sort(key=rank)
    return {"actions": res, "sources": sources, "mail_err": mc["err"], "done_count": len(done)}


def live_radar():
    """Liste de suivi exportée chaque soir par la tâche Radar (ou None)."""
    return raw_json("radar.json")


def handle(name):
    if name == "actions":
        c = cached("actions", 120, actions)
        return wrap(c, "tes tâches planifiées (GitHub) + Gmail (lecture seule)", 600)
    return None
