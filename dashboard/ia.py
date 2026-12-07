"""🤖 Assistant IA de Mon QG, sans crédits Claude : Groq (gratuit, n'entraîne pas sur tes données) en principal,
Gemini (gratuit) en secours, seulement avec les données de marché. Le serveur ajoute à chaque question tes données en direct.
Clés rangées sur le serveur dans ~/nexus-data/ia.env (GROQ_API_KEY=..., GEMINI_API_KEY=...), jamais dans le code."""
import os, json, time, datetime, html, re, threading, urllib.request
import nexus

esc = lambda s: html.escape(str(s or ""))
DATA = os.path.expanduser("~/nexus-data")
ENV = os.path.join(DATA, "ia.env")
HIST = os.path.join(DATA, "ia_hist.json")
BRIEF = os.path.join(DATA, "ia_brief.json")
GROQ_MODELS = ["openai/gpt-oss-120b", "llama-3.3-70b-versatile", "llama-3.1-8b-instant"]
_lock = threading.Lock()

SYSTEM = ("Tu es l'assistant marché de Julien (France, 35 ans), dans son tableau de bord Mon QG. Réponds en français simple, "
          "sans jargon, en 2 à 5 phrases courtes, chiffres en dollars avec virgule décimale. Appuie-toi d'abord sur les DONNÉES fournies "
          "(elles sont à jour) ; si l'info manque, dis-le simplement au lieu d'inventer. Sa stratégie : DCA long terme (BTC 50 %, ETH 30 %, "
          "SOL 20 %, tranches de 50 $, budget 550 $ par mois) et renfort quand le marché a peur. Il évite ce qui est haram (prêt à intérêt, jeux d'argent) : "
          "signale-le si une crypto est marquée ⛔ ou ⚠️. Tu informes, tu ne donnes jamais d'ordre d'achat certain ni de promesse de hausse : "
          "parle de scénarios et de risques, et termine si utile par ce que tu ferais vérifier.")


def keys():
    k = {"GROQ_API_KEY": os.environ.get("GROQ_API_KEY", ""), "GEMINI_API_KEY": os.environ.get("GEMINI_API_KEY", "")}
    try:
        for line in open(ENV):
            if "=" in line:
                a, b = line.strip().split("=", 1)
                if b:
                    k[a.strip()] = b.strip()
    except Exception:
        pass
    return k


def ready():
    k = keys()
    return bool(k["GROQ_API_KEY"] or k["GEMINI_API_KEY"])


def _post(url, body, headers, timeout=40):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=dict({"Content-Type": "application/json"}, **headers))
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def _groq(msgs, key):
    last = None
    for m in GROQ_MODELS:
        try:
            j = _post("https://api.groq.com/openai/v1/chat/completions", {"model": m, "messages": msgs, "temperature": 0.3, "max_tokens": 600},
                      {"Authorization": "Bearer " + key})
            return j["choices"][0]["message"]["content"].strip(), "Groq · " + m.split("/")[-1]
        except Exception as e:
            last = e
    raise last


_gem_model = {}


def _gemini(msgs, key):
    if "m" not in _gem_model:
        j = json.loads(urllib.request.urlopen("https://generativelanguage.googleapis.com/v1beta/models?key=" + key, timeout=20).read().decode())
        ok = [x["name"] for x in j.get("models", []) if "generateContent" in x.get("supportedGenerationMethods", []) and "flash" in x["name"]
              and not any(w in x["name"] for w in ("image", "tts", "audio", "live", "embedding", "exp"))]
        _gem_model["m"] = sorted(ok, reverse=True)[0] if ok else "models/gemini-flash-latest"
    sys_ = "\n".join(m["content"] for m in msgs if m["role"] == "system")
    user = "\n\n".join(m["content"] for m in msgs if m["role"] == "user")
    j = _post(f"https://generativelanguage.googleapis.com/v1beta/{_gem_model['m']}:generateContent?key={key}",
              {"systemInstruction": {"parts": [{"text": sys_}]}, "contents": [{"role": "user", "parts": [{"text": user}]}],
               "generationConfig": {"temperature": 0.3, "maxOutputTokens": 600}}, {})
    return j["candidates"][0]["content"]["parts"][0]["text"].strip(), "Gemini · " + _gem_model["m"].split("/")[-1]


def _fmt(p):
    try:
        import movers
        return movers._px(p)
    except Exception:
        return str(p)


def context(q="", private=True):
    """Données en direct ajoutées à la question (texte compact)."""
    L = [f"Date : {datetime.datetime.now():%A %d/%m/%Y %H:%M} (heure de Paris)."]
    try:
        import movers
        d = movers.data()
        by = {}
        for x in d:
            by.setdefault(x["s"], x)
        for s in ("BTC", "ETH", "SOL"):
            x = by.get(s)
            if x:
                L.append(f"{s} : {_fmt(x['p'])}, 24 h {x.get('c24') or 0:+.1f} %, 7 j {x.get('c7') or 0:+.1f} %, 30 j {x.get('c30') or 0:+.0f} %, depuis le record {x.get('athc') or 0:+.0f} %.")
        f = movers.fng()
        if f is not None:
            L.append(f"Indice peur et avidité crypto : {f}/100.")
        wide = [x for x in d if x.get("c24") is not None and x["mc"] >= 100e6]
        up = sorted(wide, key=lambda x: -x["c24"])[:5]
        dn = sorted(wide, key=lambda x: x["c24"])[:5]
        L.append("Plus fortes hausses 24 h : " + ", ".join(f"{x['s']} {x['c24']:+.0f} %" for x in up) + ".")
        L.append("Plus fortes baisses 24 h : " + ", ".join(f"{x['s']} {x['c24']:+.0f} %" for x in dn) + ".")
        # actifs cités dans la question
        words = set(re.findall(r"[A-Za-z0-9]{2,12}", q.upper()))
        stocks = {x["s"].upper(): x for x in movers.stocks()} if words else {}
        try:
            import sharia
        except Exception:
            sharia = None
        for w in list(words)[:12]:
            x = None if w in stocks else by.get(w)
            if x:
                sh = sharia.note(w) if sharia else ""
                L.append(f"{w} ({x.get('n')}) : {_fmt(x['p'])}, rang {x.get('r')}, capitalisation {x['mc'] / 1e6:.0f} M$, volume 24 h {x['v'] / 1e6:.0f} M$, "
                         f"1 h {x.get('c1h') or 0:+.1f} %, 24 h {x.get('c24') or 0:+.1f} %, 7 j {x.get('c7') or 0:+.1f} %, 30 j {x.get('c30') or 0:+.0f} %, "
                         f"depuis le record {x.get('athc') or 0:+.0f} %. {sh}")
            elif w in stocks:
                x = stocks[w]
                L.append(f"Action {w} ({x.get('n')}, {x.get('sub')}) : {_fmt(x['p'])}, 1 jour {x['c24']:+.1f} %, 5 jours {x.get('c7') or 0:+.1f} %.")
    except Exception:
        pass
    try:
        import cycle
        x = cycle.data()
        import movers as _mv
        k = cycle.phase(x, _mv.fng())
        _, _, title, txt = next(p for p in cycle.PHASES if p[0] == k)
        L.append(f"Cycle du marché (indicateurs de long terme) : {title}. {txt}")
    except Exception:
        pass
    try:
        import pourquoi
        e = pourquoi.explication() or {}
        if e.get("text"):
            L.append("Pourquoi ça bouge (analyse du soir) : " + e["text"])
        if e.get("avenir"):
            L.append("À venir : " + e["avenir"])
    except Exception:
        pass
    if private:
        try:
            import plan
            p = plan.plan()
            L.append(f"Plan DCA du jour : {p['title']} — {p['txt']} Montant proposé {p['amount']} $ ; dépensé ce mois {p['spent']:.0f} $ sur 550 $."
                     + (f" Opportunité repérée : {p['opp'][2]}." if p.get("opp") else ""))
        except Exception:
            pass
        try:
            import qg
            v = qg.pf_value()
            L.append(f"Portefeuille : total {v['total']:.0f} $, liquidités {v['cash']:.0f} $, gain ou perte {v['pnl']:+.0f} $.")
            L.append("Positions : " + "; ".join(f"{r.get('sym')} {r.get('qty'):g} acheté {r.get('price'):g}, vaut {r.get('val') or 0:.0f} $" for r in v.get("rows", [])[:12]) + ".")
        except Exception:
            pass
    return "\n".join(L)


def ask(q, private=True):
    """Pose la question à l'IA avec les données en direct. Renvoie (réponse, source)."""
    k = keys()
    ctx = context(q, private)
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": f"DONNÉES EN DIRECT :\n{ctx}\n\nQUESTION : {q}"}]
    errs = []
    if k["GROQ_API_KEY"]:
        try:
            return _groq(msgs, k["GROQ_API_KEY"])
        except Exception as e:
            errs.append(f"Groq {type(e).__name__}")
    if k["GEMINI_API_KEY"]:
        try:
            # Gemini gratuit peut réutiliser les données : on ne lui envoie que le marché
            ctx2 = context(q, private=False)
            return _gemini([{"role": "system", "content": SYSTEM}, {"role": "user", "content": f"DONNÉES EN DIRECT :\n{ctx2}\n\nQUESTION : {q}"}], k["GEMINI_API_KEY"])
        except Exception as e:
            errs.append(f"Gemini {type(e).__name__}")
    if not errs:
        return "L'assistant n'est pas encore branché : il faut ajouter la clé gratuite Groq sur le serveur.", ""
    return "L'IA ne répond pas pour l'instant (" + ", ".join(errs) + "). Réessaie dans une minute.", ""


VISION_PROMPT = ("Tu regardes la photo d'un repas pour un compteur de calories. Liste UNIQUEMENT les aliments et boissons visibles, "
                 "avec une quantité estimée réaliste, en français, sur une seule ligne séparée par des virgules, sans phrase autour. "
                 "Utilise des mots simples (riz, pâtes, poulet, steak haché, frites, salade, pain, fromage, sauce, huile…) et des grammes "
                 "quand c'est possible, sinon des unités (1 crêpe, 2 œufs, 1 c. à soupe de beurre de cacahuète). "
                 "Exemple : 250 g de riz, 150 g de poulet, 1 c. à soupe d'huile, salade. Si ce n'est pas de la nourriture, réponds seulement : RIEN.")
_vis = {}


def _groq_vision_models(key):
    if "m" not in _vis:
        req = urllib.request.Request("https://api.groq.com/openai/v1/models", headers={"Authorization": "Bearer " + key})
        ids = [x["id"] for x in json.loads(urllib.request.urlopen(req, timeout=20).read().decode()).get("data", [])]
        pick = [i for i in ids if any(w in i.lower() for w in ("scout", "maverick", "vision", "-vl", "llama-4"))
                and not any(w in i.lower() for w in ("guard", "whisper", "tts", "embed"))]
        _vis["m"] = sorted(pick, key=lambda i: ("maverick" not in i, "scout" not in i))
    return _vis["m"]


def _err(e):
    try:
        return f"{getattr(e, 'code', '')} {e.read().decode()[:160]}"
    except Exception:
        return type(e).__name__


def vision(b64, comment=""):
    """Décrit une photo de repas en une ligne « 250 g de riz, 150 g de poulet… ». Renvoie (texte, source)."""
    k = keys()
    prompt = VISION_PROMPT + (f" Précision de Julien : {comment}" if comment else "")
    errs = []
    if k["GROQ_API_KEY"]:
        try:
            ms = _groq_vision_models(k["GROQ_API_KEY"])
        except Exception as e:
            ms, _ = [], errs.append("Groq liste " + _err(e))
        for m in ms[:3]:
            try:
                j = _post("https://api.groq.com/openai/v1/chat/completions",
                          {"model": m, "temperature": 0.2, "max_completion_tokens": 300, "messages": [{"role": "user", "content": [
                              {"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b64}}]}]},
                          {"Authorization": "Bearer " + k["GROQ_API_KEY"]}, timeout=60)
                return j["choices"][0]["message"]["content"].strip(), "Groq · " + m.split("/")[-1]
            except Exception as e:
                errs.append(f"Groq {m.split('/')[-1]} {_err(e)}")
        if not ms:
            errs.append("Groq : aucun modèle photo disponible")
    if k["GEMINI_API_KEY"]:
        try:
            _gemini([{"role": "user", "content": "ok"}], k["GEMINI_API_KEY"]) if "m" not in _gem_model else None
            j = _post(f"https://generativelanguage.googleapis.com/v1beta/{_gem_model['m']}:generateContent?key={k['GEMINI_API_KEY']}",
                      {"contents": [{"role": "user", "parts": [{"text": prompt}, {"inlineData": {"mimeType": "image/jpeg", "data": b64}}]}],
                       "generationConfig": {"temperature": 0.2, "maxOutputTokens": 300}}, {}, timeout=60)
            return j["candidates"][0]["content"]["parts"][0]["text"].strip(), "Gemini · " + _gem_model["m"].split("/")[-1]
        except Exception as e:
            errs.append(f"Gemini {_err(e)}")
    raise RuntimeError(" | ".join(errs) or "aucune clé IA")


def hist():
    try:
        return json.load(open(HIST))
    except Exception:
        return []


def post(form):
    g = lambda k_: (form.get(k_, [""])[0] or "").strip()
    q = g("q")[:400]
    if q:
        a, src = ask(q)
        with _lock:
            H = [{"q": q, "a": a, "src": src, "t": time.time()}] + hist()
            os.makedirs(DATA, exist_ok=True)
            json.dump(H[:15], open(HIST, "w"), ensure_ascii=False)
    back = g("back") or "marche"
    import qg
    return {"today": qg.today_page, "pf": qg.pf_page}.get(back, qg.marche_page)()


def _para(t):
    t = esc(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return "".join(f'<div class=line>{l}</div>' for l in t.split("\n") if l.strip())


def card(back="marche", n=1):
    """Case « Pose ta question » + dernières réponses."""
    if not ready():
        return ('<div class=sub>Pour l' + chr(39) + 'activer : crée une clé gratuite sur console.groq.com, puis colle-la sur ton serveur avec la commande '
                'donnée dans le chat. Elle ne passe jamais par le site.</div>')
    H = hist()[:n]
    out = (f'<form method=post action="/qg" onsubmit="this.querySelector(\'button\').textContent=\'⏳\'" style="display:flex;gap:6px">'
           f'<input type=hidden name=act value=iaask><input type=hidden name=back value="{esc(back)}">'
           '<input name=q placeholder="Pose ta question : pourquoi SOL baisse ? je fais ma tranche ?" required autocomplete=off>'
           '<button class=btn>Demander</button></form>')
    for h in H:
        out += (f'<div style="margin-top:8px;background:rgba(139,108,255,.10);border-radius:12px;padding:8px 10px">'
                f'<div class=sub>❓ {esc(h["q"])}</div>{_para(h["a"])}'
                f'<div class=sub style="margin-top:4px">{esc(h.get("src") or "")} · {datetime.datetime.fromtimestamp(h["t"]):%d/%m %H:%M} · information, pas un conseil</div></div>')
    if len(hist()) > n:
        out += '<details style="margin-top:6px"><summary class=sub>Questions précédentes</summary>' + "".join(
            f'<div style="margin-top:6px"><div class=sub>❓ {esc(h["q"])}</div>{_para(h["a"])}</div>' for h in hist()[n:8]) + "</details>"
    return out


def brief():
    try:
        return json.load(open(BRIEF))
    except Exception:
        return {}


def brief_card():
    b = brief()
    if not b.get("text"):
        return ""
    return _para(b["text"]) + f'<div class=sub style="margin-top:4px">Écrit par l' + chr(39) + f'IA à {b.get("at", "")} · {esc(b.get("src", ""))} · information, pas un conseil</div>'


def make_brief():
    q = ("Écris le brief du marché pour Julien en 3 lignes maximum, chacune commençant par un émoji : 1) ce qui s'est passé et pourquoi, "
         "2) ce que ça veut dire pour son DCA aujourd'hui, 3) le point à surveiller. Pas de titre.")
    a, src = ask(q)
    if src:
        os.makedirs(DATA, exist_ok=True)
        json.dump({"text": a, "src": src, "at": datetime.datetime.now().strftime("%d/%m %H:%M")}, open(BRIEF, "w"), ensure_ascii=False)
        try:
            __import__("fast").kick("today")
        except Exception:
            pass


def loop():
    """Brief automatique 2 fois par jour (vers 7 h 45 et 18 h 45), sans crédits Claude."""
    time.sleep(120)
    done = set()
    while True:
        try:
            now = datetime.datetime.now()
            for h, m in ((7, 45), (18, 45)):
                key = f"{now:%Y-%m-%d}-{h}"
                if key not in done and (now.hour, now.minute) >= (h, m) and now.hour < h + 3 and ready():
                    make_brief()
                    done.add(key)
            if ready() and not brief():
                make_brief()
        except Exception:
            pass
        time.sleep(300)
