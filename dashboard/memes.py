"""🐸 Memes : suivi des memecoins qui font le buzz, avec un feu 🟢🟡🔴 pour savoir si on arrive au bon moment.
Information, pas un conseil : les memecoins sont la catégorie la plus risquée de la crypto."""
import os, json, time, html, urllib.parse
import nexus

esc = lambda s: html.escape(str(s or ""))
W = os.path.expanduser("~/nexus-data/memes_watch.json")
SENT = os.path.expanduser("~/nexus-data/memes_alerts.json")
CG = "https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&price_change_percentage=1h,24h,7d,30d&sparkline=true"


def watch():
    try:
        return json.load(open(W))
    except Exception:
        return ["MUBARAK"]


def save_watch(w):
    os.makedirs(os.path.dirname(W), exist_ok=True)
    json.dump(sorted(set(w)), open(W, "w"))


def _norm(x):
    sp = ((x.get("sparkline_in_7d") or {}).get("price") or [])[::6]
    return {"id": x["id"], "s": (x.get("symbol") or "").upper(), "n": x.get("name"), "img": x.get("image"), "p": x.get("current_price"),
            "mc": x.get("market_cap") or 0, "v": x.get("total_volume") or 0, "r": x.get("market_cap_rank"),
            "c1h": x.get("price_change_percentage_1h_in_currency"), "c24": x.get("price_change_percentage_24h_in_currency"),
            "c7": x.get("price_change_percentage_7d_in_currency"), "c30": x.get("price_change_percentage_30d_in_currency"),
            "athc": x.get("ath_change_percentage"), "spark": sp}


def _oi():
    """Positions à levier ouvertes (OKX, perpétuels USDT), en dollars, par symbole."""
    j = nexus.get("https://www.okx.com/api/v5/public/open-interest?instType=SWAP", timeout=20)
    return {x["instId"][:-10]: float(x.get("oiUsd") or 0) for x in j.get("data", []) if x.get("instId", "").endswith("-USDT-SWAP")}


def _get(url):
    """CoinGecko refuse parfois (trop de demandes) : on réessaie une fois après une pause."""
    try:
        return nexus.get(url, timeout=25)
    except Exception:
        time.sleep(8)
        return nexus.get(url, timeout=25)


def data():
    disk = os.path.expanduser("~/nexus-data/memes_last.json")
    def f():
        top = _get(CG + "&category=meme-token&order=volume_desc&per_page=40&page=1")
        rows = [_norm(x) for x in top if (x.get("market_cap") or 0) >= 10e6][:15]
        have = {r["s"] for r in rows}
        miss = [s for s in watch() if s not in have]
        if miss:
            try:
                extra = _get(CG + "&symbols=" + urllib.parse.quote(",".join(s.lower() for s in miss)))
            except Exception:
                extra = []
            for x in extra:
                r = _norm(x)
                if r["s"] in miss and r["s"] not in have:
                    rows.append(r)
                    have.add(r["s"])
        try:
            oi = nexus.cached("okxoi", 600, _oi)["data"] or {}
        except Exception:
            oi = {}
        for r in rows:
            r["oi"] = oi.get(r["s"])
            r.update(zip(("light", "why"), light(r)))
        try:
            os.makedirs(os.path.dirname(disk), exist_ok=True)
            json.dump(rows, open(disk, "w"))
        except Exception:
            pass
        return rows
    d = nexus.cached("memes", 300, f)["data"]
    if not d:
        try:
            d = json.load(open(disk))
        except Exception:
            d = []
    return d or []


def light(r):
    c24, c7, c30, ath = r["c24"] or 0, r["c7"] or 0, r["c30"] or 0, r["athc"] or 0
    if c24 >= 25 or c7 >= 40:
        return "r", f"Déjà pompé ({c24:+.0f} % en 24 h, {c7:+.0f} % en 7 j) : risque d'acheter en haut".replace(".", ",")
    if c24 <= -8 or c7 <= -20:
        return "o", f"Chute en cours ({c24:+.0f} % en 24 h, {c7:+.0f} % en 7 j) : attendre qu'il se stabilise".replace(".", ",")
    if c30 <= -25 and -3 < c24 <= 10 and -20 < c7 <= 10:
        return "g", f"Grosse baisse ({c30:+.0f} % sur 30 j) qui se stabilise cette semaine".replace(".", ",")
    if c30 <= -25 and c24 > 10:
        return "y", f"Rebond rapide après une grosse baisse ({c24:+.0f} % en 24 h) : attendre un repli plutôt que courir après".replace(".", ",")
    return "y", "Neutre : pas de signal particulier"


def _pc(x):
    if x is None:
        return '<span class=sub>-</span>'
    return f'<span class="chip {"up" if x >= 0 else "dn"}" style="font-size:11px">{x:+.0f} %</span>'


def _px(p):
    if not p:
        return "-"
    return f"{p:,.2f} $".replace(",", " ") if p >= 1 else f"{p:.4g} $"


def _m(x):
    return f"{x / 1e9:.1f} Md$".replace(".", ",") if x >= 1e9 else f"{x / 1e6:.0f} M$"


COL = {"g": "#2fd08a", "y": "#e0c341", "o": "#e0a030", "r": "#ff5c6c"}
DOT = {"g": "🟢", "y": "🟡", "o": "🟠", "r": "🔴"}


def row(r, w):
    import qg, movers
    sp = qg.spark(r["spark"], 110, 34) if len(r["spark"]) > 3 else ""
    vol = r["v"] / r["mc"] * 100 if r["mc"] else 0
    lev = r["oi"] / r["mc"] * 100 if r.get("oi") and r["mc"] else None
    sig = []
    if vol >= 50:
        sig.append(f"📢 volume {vol:.0f} % de sa taille")
    if lev is not None and lev >= 25:
        sig.append(f"🎰 levier élevé ({lev:.0f} % de sa taille)")
    star = "★" if r["s"] in w else "☆"
    act = "memedel" if r["s"] in w else "memeadd"
    return (f'<div class=card style="border-left:5px solid {COL[r["light"]]};padding:10px 12px">'
            f'<div style="display:flex;align-items:center;gap:8px">'
            f'<img src="{esc(r["img"])}" width=26 height=26 style="border-radius:50%" loading=lazy onerror="this.remove()">'
            f'<div style="flex:1">{movers.tv(r["s"])}{movers._sh(r["s"])} <span class=sub>{esc(r["n"])} · #{r["r"] or "?"}</span>'
            f'<div><b>{_px(r["p"])}</b> <span class=sub>· capi {_m(r["mc"])}</span></div></div>{sp}'
            f'<form method=post action="/qg" style="margin:0"><input type=hidden name=act value={act}><input type=hidden name=sym value="{esc(r["s"])}">'
            f'<button class=btn style="padding:4px 9px;font-size:16px;background:rgba(255,255,255,.06)">{star}</button></form></div>'
            f'<div style="margin-top:6px">1 h {_pc(r["c1h"])} 24 h {_pc(r["c24"])} 7 j {_pc(r["c7"])} 30 j {_pc(r["c30"])} '
            f'<span class=sub>· sommet {(r["athc"] or 0):+.0f} %</span></div>'
            f'<div class=line style="margin-top:4px">{DOT[r["light"]]} {esc(r["why"])}</div>'
            + (f'<div class=sub>{esc(" · ".join(sig))}</div>' if sig else "") + "</div>")


def page(msg=""):
    import qg2
    d, w = data(), watch()
    head = ('<div class=card style="border-left:5px solid #e0574c"><div class=t>⚠️ À lire</div><div class=line>Les memecoins n' + chr(39) + 'ont pas de produit : '
            'ils montent et chutent sur le buzz. Petites sommes uniquement (ta règle : 3 % maximum de tes liquidités par idée), un seuil de vente fixé à l' + chr(39) + 'avance, '
            'et toujours le vrai token (attention aux faux au nom proche). ⚠️ Charia : spéculation pure, avis partagés.</div></div>')
    leg = ('<div class=sub style="margin:0 4px 8px">🟢 zone de chute qui se stabilise · 🟡 neutre · 🟠 chute en cours, attendre · 🔴 déjà pompé · '
           '☆ = suivre (alerte sur ton téléphone) · touche un nom pour son graphique 📈</div>')
    if msg:
        head = f'<div class=banner style="background:rgba(47,208,138,.18)">{esc(msg)}</div>' + head
    mine = [r for r in d if r["s"] in w]
    rest = [r for r in d if r["s"] not in w]
    order = {"g": 0, "o": 1, "y": 2, "r": 3}
    body = ""
    if mine:
        body += '<h2 style="margin:14px 4px 6px">★ Mes memes suivis</h2>' + "".join(row(r, w) for r in mine)
    body += '<h2 style="margin:14px 4px 6px">🔥 Les memes du moment</h2>' + "".join(row(r, w) for r in sorted(rest, key=lambda r: (order[r["light"]], -r["v"])))
    if not d:
        body = '<div class=card><div class=sub>Données en cours de chargement (CoinGecko), réessaie dans une minute.</div></div>'
    add = ('<div class=card><div class=t>➕ Suivre un autre meme</div><form method=post action="/qg"><input type=hidden name=act value=memeadd>'
           '<div class=f2><input name=sym placeholder="Symbole : BONK, WIF, POPCAT…" autocapitalize=characters required><button class=btn>Suivre</button></div></form></div>')
    return qg2.D.shell('<h1>🐸 Memes</h1>' + qg2.tabs("memes") + head + leg + body + add
                       + '<div class=sub style="text-align:center;margin:14px">CoinGecko (mis à jour toutes les 5 min) et OKX pour le levier. Information, pas un conseil.</div>', refresh=300)


def post(form):
    g = lambda k: (form.get(k, [""])[0] or "").strip().upper()
    w = watch()
    s = "".join(c for c in g("sym") if c.isalnum())[:15]
    if not s:
        return page("Symbole vide.")
    if (form.get("act", [""])[0]) == "memeadd":
        w.append(s)
        save_watch(w)
        nexus._cache.pop("memes", None)
        return page(f"{s} ajouté à tes memes suivis ★")
    save_watch([x for x in w if x != s])
    return page(f"{s} retiré de tes memes suivis.")


def check_once():
    """Alerte (téléphone + e-mail, une fois par jour et par meme) quand un meme suivi chute fort ou passe en zone verte."""
    import datetime, plan
    try:
        sent = set(json.load(open(SENT)))
    except Exception:
        sent = set()
    day = datetime.date.today().isoformat()
    w = watch()
    for r in data():
        if r["s"] not in w:
            continue
        if (r["c24"] or 0) <= -15:
            plan._alert(f"{day}:meme:{r['s']}:drop", f"🐸 {r['s']} chute fortement",
                        [f"{r['s']} à {_px(r['p'])} : {(r['c24'] or 0):+.0f} % en 24 h, {(r['c7'] or 0):+.0f} % en 7 jours.".replace(".", ","), r["why"]], sent)
        if r["light"] == "g":
            plan._alert(f"{day}:meme:{r['s']}:green", f"🟢 {r['s']} en zone de chute qui se stabilise", [r["why"], "Petite somme seulement, seuil de vente fixé à l'avance."], sent)
    os.makedirs(os.path.dirname(SENT), exist_ok=True)
    json.dump(sorted(sent)[-500:], open(SENT, "w"))


def loop():
    time.sleep(150)
    while True:
        try:
            check_once()
        except Exception:
            pass
        time.sleep(900)
