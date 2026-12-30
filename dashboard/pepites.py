"""💎 Détecteur de pépites : petites cryptos (rang ≈ 250 à 1 500) qui cochent plusieurs signaux en même temps.
Sources gratuites : CoinGecko (marchés, recherches tendance, catégories tendance), DexScreener (liquidité sur les DEX),
et ce que Mon QG sait déjà (baleines, cotations annoncées, événements CoinMarketCap). Rafraîchi toutes les 2 h par le serveur."""
import os, re, json, time, datetime, html, urllib.request, urllib.parse
import nexus

DATA = os.path.expanduser("~/nexus-data")
F = os.path.join(DATA, "pepites.json")
HIST = os.path.join(DATA, "pepites_hist.json")
CG = "https://api.coingecko.com/api/v3/"
esc = lambda x: html.escape(str(x if x is not None else ""))
BAD = re.compile(r"wrapped|bridged|staked|liquid stak|restak|\bpeg|usd|eur\b|gold|tokenized|securities|xstock|\(.*\)|backed|xaut|paxg|\bweth\b|\bwbtc\b|\bst[a-z]+eth\b", re.I)


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def _cg(path, pause=7):
    for i in range(3):
        try:
            d = _get(CG + path)
            time.sleep(pause)   # reste sous la limite gratuite de CoinGecko
            return d
        except Exception as e:
            if "429" in str(e):
                time.sleep(60)
                continue
            raise
    return None


def _dex(sym):
    try:
        d = _get("https://api.dexscreener.com/latest/dex/search?q=" + urllib.parse.quote(sym))
        pairs = [p for p in d.get("pairs") or [] if (p.get("baseToken") or {}).get("symbol", "").upper() == sym.upper()]
        if not pairs:
            return None
        p = max(pairs, key=lambda p: (p.get("liquidity") or {}).get("usd") or 0)
        return {"liq": (p.get("liquidity") or {}).get("usd") or 0, "chain": p.get("chainId"), "url": p.get("url"),
                "age_d": (time.time() - p["pairCreatedAt"] / 1000) / 86400 if p.get("pairCreatedAt") else None}
    except Exception:
        return None


def _context():
    """Signaux déjà connus de Mon QG : baleines, cotations annoncées, déblocages, narratifs CoinMarketCap."""
    ctx = {"hot": {}, "listing": {}, "unlock": {}, "cmc_trend": set()}
    try:
        import baleines
        s = baleines.synthese(7)
        ctx["hot"] = {c: net for c, net, g in s["hot"]}
        for x in s["listed"]:
            ctx["listing"].setdefault(x["sym"], f'annoncée sur {x["where"]}')
        for e in s["cmc"]["events"]:
            if e.get("kind") == "listing":
                ctx["listing"].setdefault(e["sym"], e.get("title", "cotation annoncée"))
            if e.get("kind") == "unlock":
                ctx["unlock"][e["sym"]] = f'{e.get("title", "déblocage")} le {e.get("date", "")}'
        ctx["cmc_trend"] = {x.get("sym", "").upper() for x in s["cmc"].get("trending", [])}
    except Exception:
        pass
    return ctx


def scan():
    coins = []
    for page in (2, 3, 4, 5, 6):   # rangs ≈ 251 à 1 500
        d = _cg(f"coins/markets?vs_currency=usd&order=market_cap_desc&per_page=250&page={page}&price_change_percentage=24h,7d")
        coins += d or []
    tr = _cg("search/trending") or {}
    trend = {c["item"]["id"] for c in tr.get("coins", [])}
    cats = [(c.get("slug"), c.get("name")) for c in tr.get("categories", []) if c.get("slug")][:4]
    narr = {}
    for slug, name in cats:
        for x in _cg(f"coins/markets?vs_currency=usd&category={slug}&order=market_cap_desc&per_page=250&page=1") or []:
            narr.setdefault(x["id"], name)
    ctx = _context()
    out = []
    for c in coins:
        mc, vol = c.get("market_cap") or 0, c.get("total_volume") or 0
        sym, name = (c.get("symbol") or "").upper(), c.get("name") or ""
        if not (3e6 <= mc <= 200e6) or vol < 3e5 or BAD.search(name) or BAD.search(sym):
            continue
        if c.get("current_price") and 0.97 <= c["current_price"] <= 1.03 and "usd" in (name + sym).lower():
            continue
        score, why, risk = 0, [], []
        if 10e6 <= mc <= 80e6:
            score += 20; why.append(f"💎 Petite capitalisation ({mc / 1e6:.0f} M$)")
        else:
            score += 12; why.append(f"💎 Capitalisation {mc / 1e6:.0f} M$")
        turn = vol / mc
        if turn >= 0.5:
            score += 20; why.append(f"🔊 Volume énorme : {turn * 100:.0f} % de sa capitalisation échangés en 24 h")
        elif turn >= 0.2:
            score += 12; why.append(f"🔊 Volume fort : {turn * 100:.0f} % de sa capitalisation en 24 h")
        elif turn >= 0.1:
            score += 6
        c7 = c.get("price_change_percentage_7d_in_currency") or 0
        c24 = c.get("price_change_percentage_24h") or 0
        if 10 <= c7 <= 150:
            score += 10; why.append(f"📈 En hausse de {c7:.0f} % sur 7 jours")
        elif c7 > 300:
            score -= 15; risk.append(f"🎢 Déjà +{c7:.0f} % sur 7 jours : risque d" + chr(39) + "arriver trop tard")
        elif c7 > 150:
            score -= 5; risk.append(f"🎢 Déjà +{c7:.0f} % sur 7 jours")
        if c24 >= 8:
            score += 5
        if c["id"] in trend:
            score += 15; why.append("🔍 Parmi les plus recherchées sur CoinGecko")
        if c["id"] in narr:
            score += 10; why.append(f"🧭 Narratif tendance : {narr[c['id']]}")
        elif sym in ctx["cmc_trend"]:
            score += 10; why.append("🧭 Narratif tendance sur CoinMarketCap")
        if sym in ctx["listing"]:
            score += 20; why.append(f"🆕 Cotation : {ctx['listing'][sym]}")
        if sym in ctx["hot"]:
            score += 15; why.append(f"🐋 Achats des baleines : {ctx['hot'][sym] / 1e6:.1f} M$")
        fdv = c.get("fully_diluted_valuation") or 0
        if fdv and fdv / mc > 3:
            score -= 10; risk.append(f"🔓 Seulement {mc / fdv * 100:.0f} % des tokens en circulation : beaucoup restent à débloquer")
        if sym in ctx["unlock"]:
            score -= 15; risk.append(f"🔓 {ctx['unlock'][sym]}")
        ath = c.get("ath_change_percentage")
        if ath is not None and ath < -95:
            score -= 10; risk.append(f"🪦 À {ath:.0f} % de son plus haut historique : souvent un projet en déclin")
        if turn > 3:
            score -= 10; risk.append("⚠️ Volume anormalement élevé : possible manipulation")
        out.append({"id": c["id"], "sym": sym, "name": name, "img": c.get("image"), "rank": c.get("market_cap_rank"), "price": c.get("current_price"),
                    "mc": mc, "vol": vol, "c24": c24, "c7": c7, "score": max(0, min(100, score)), "why": why, "risk": risk})
    out.sort(key=lambda x: -x["score"])
    top = [x for x in out if x["score"] >= 40][:20]
    for x in top[:15]:
        x["dex"] = _dex(x["sym"])
        if x["dex"] and x["dex"]["liq"] > x["mc"]:
            x["dex"] = None   # autre jeton avec le même symbole : on ignore
        if x["dex"] and x["dex"]["liq"] < 100e3:
            x["risk"].append(f"💧 Peu de liquidité sur les DEX ({x['dex']['liq'] / 1e3:.0f} k$)")
        time.sleep(0.5)
    return {"at": time.time(), "n": len(coins), "kept": len(out), "trend_cats": [n for _, n in cats], "top": top}


def refresh():
    try:
        d = scan()
        d["err"] = ""
    except Exception as e:
        d = load()
        d["err"] = f"lecture impossible ({type(e).__name__})"
        d["at"] = d.get("at", 0)
    os.makedirs(DATA, exist_ok=True)
    json.dump(d, open(F, "w", encoding="utf-8"), ensure_ascii=False)
    snapshot(d)


def load():
    try:
        return json.load(open(F, encoding="utf-8"))
    except Exception:
        return {"top": [], "err": "", "at": 0}


def loop():
    time.sleep(120)
    while True:
        refresh()
        time.sleep(7200)


# ---------------- bilan : les pépites ont-elles monté ? ----------------
def snapshot(d):
    try:
        h = json.load(open(HIST, encoding="utf-8"))
    except Exception:
        h = []
    today = datetime.date.today().isoformat()
    if any(x["d"] == today for x in h) or not d.get("top"):
        return
    h.append({"d": today, "coins": [{"id": x["id"], "sym": x["sym"], "px": x["price"], "score": x["score"]} for x in d["top"][:10] if x.get("price")]})
    json.dump(h[-90:], open(HIST, "w", encoding="utf-8"))


def bilan():
    try:
        h = json.load(open(HIST, encoding="utf-8"))
    except Exception:
        return None, 0
    today = datetime.date.today()
    old = [x for x in h if (today - datetime.date.fromisoformat(x["d"])).days >= 7]
    if not old:
        return None, len(h)
    ids = sorted({c["id"] for x in old for c in x["coins"]} | {"bitcoin"})
    def f():
        return _get(CG + "simple/price?vs_currencies=usd&ids=" + ",".join(ids[:240]))
    px = nexus.cached("pep:px:" + str(len(ids)), 1800, f)["data"] or {}
    res = []
    for x in old[-4:]:
        for c in x["coins"]:
            p = (px.get(c["id"]) or {}).get("usd")
            if p and c["px"]:
                res.append({"d": x["d"], "sym": c["sym"], "r": (p / c["px"] - 1) * 100})
    return res, len(h)


# ---------------- page ----------------
def money(x):
    return f"{x / 1e6:.1f} M$".replace(".", ",") if x >= 1e6 else f"{x / 1e3:.0f} k$"


def page():
    d = load()
    top = d.get("top", [])
    at = d.get("at")
    head = ('<div class=card style="border-left:5px solid #e0574c"><div class=t>⚠️ À lire avant tout</div>'
            '<div class=line>Ce sont de petites cryptos très risquées : la plupart finissent par s' + chr(39) + 'effondrer. Une note élevée veut dire que plusieurs signaux '
            'se croisent, pas qu' + chr(39) + 'elle va monter. Uniquement pour ta poche spéculative, avec de petits montants que tu acceptes de perdre, '
            'et toujours en vérifiant le projet toi-même (site, équipe, contrat, qui détient les tokens).</div></div>')
    info = (f'<div class=sub style="margin:0 4px 10px">Analyse de {d.get("n", 0)} cryptos (rangs ≈ 250 à 1 500), dernière mise à jour '
            f'{datetime.datetime.fromtimestamp(at):%d/%m à %H:%M}' if at else '<div class=sub style="margin:0 4px 10px">Première analyse en cours (environ 2 minutes après le redémarrage).')
    info += (f' · Narratifs tendance : {esc(", ".join(d.get("trend_cats", [])))}' if d.get("trend_cats") else "") + (f' · ⚠️ {esc(d["err"])}' if d.get("err") else "") + '</div>'
    cards = ""
    for x in top:
        sc = x["score"]
        col = "#2ea36b" if sc >= 70 else "#e0a030" if sc >= 55 else "#4f9bd9"
        flames = "🔥🔥🔥" if sc >= 80 else "🔥🔥" if sc >= 65 else "🔥" if sc >= 50 else ""
        dex = x.get("dex") or {}
        dexl = f' · <a href="{esc(dex.get("url"))}" target=_blank>DexScreener</a> ({money(dex["liq"])} de liquidité)' if dex.get("url") else ""
        why = "".join(f'<div class=line>{esc(w)}</div>' for w in x["why"])
        risk = "".join(f'<div class=line style="color:#e0a030">{esc(r)}</div>' for r in x["risk"])
        price = x.get("price") or 0
        pfmt = f"{price:.4f}" if price < 1 else f"{price:.2f}"
        cards += (f'<div class=card style="border-left:5px solid {col}"><div style="display:flex;align-items:center;gap:10px">'
                  f'<img src="{esc(x.get("img"))}" width=34 height=34 style="border-radius:50%;background:#18222d" onerror="this.remove()">'
                  f'<div style="flex:1"><b style="font-size:17px">{esc(x["sym"])}</b> {flames}{_sh(x["sym"])}<div class=sub>{esc(x["name"])} · rang {x.get("rank") or "?"}</div></div>'
                  f'<div style="text-align:right"><b style="font-size:20px;color:{col}">{sc}</b><span class=sub>/100</span></div></div>'
                  f'<div class=bar style="margin:8px 0"><i style="width:{sc}%;background:{col}"></i></div>'
                  f'<div class=kv><span>Prix {pfmt.replace(".", ",")} $</span><span>{_pc(x["c24"])} 24 h · {_pc(x["c7"])} 7 j</span></div>'
                  f'<div class=kv><span>Capitalisation {money(x["mc"])}</span><span>Volume 24 h {money(x["vol"])}</span></div>'
                  f'<div style="margin-top:6px">{why}</div>{risk}'
                  f'<div class=sub style="margin-top:6px"><a href="https://www.coingecko.com/fr/pi%C3%A8ces/{esc(x["id"])}" target=_blank>CoinGecko</a>{dexl}</div></div>')
    if not cards:
        cards = '<div class=card><div class=sub>Aucune crypto ne coche assez de signaux pour l' + chr(39) + 'instant (note minimum 40/100). C' + chr(39) + 'est plutôt bon signe : pas de pépite forcée.</div></div>'
    res, n = bilan()
    if res:
        win = sum(1 for r in res if r["r"] > 0)
        avg = sum(r["r"] for r in res) / len(res)
        best = sorted(res, key=lambda r: -r["r"])[:3]
        worst = sorted(res, key=lambda r: r["r"])[:2]
        bl = (f'<div class=line>Sur {len(res)} pépites notées il y a 7 jours ou plus : <b>{win}</b> en hausse, moyenne <b>{avg:+.1f} %</b>.</div>'
              + '<div class=sub>Meilleures : ' + ", ".join(f'{esc(r["sym"])} {r["r"]:+.0f} %' for r in best)
              + ' · Pires : ' + ", ".join(f'{esc(r["sym"])} {r["r"]:+.0f} %' for r in worst) + '</div>').replace(".", ",", 1)
    else:
        bl = f'<div class=sub>Chaque jour, le serveur note le top 10 et son prix. Premier bilan 7 jours après la première note ({n} jour(s) noté(s)).</div>'
    method = ('<div class=card><div class=t>🧮 Comment la note est calculée</div><div class=sub>'
              '+20 petite capitalisation (10 à 80 M$) · +20 volume ≥ 50 % de la capitalisation · +10 hausse de 10 à 150 % sur 7 jours · '
              '+15 très recherchée sur CoinGecko · +10 narratif tendance · +20 cotation annoncée · +15 achats des baleines. '
              'Pénalités : beaucoup de tokens à débloquer (−10), déblocage proche (−15), déjà trop monté (−5 à −15), à −95 % de son plus haut (−10), volume suspect (−10). '
              'Non vérifiable gratuitement : la concentration des détenteurs, à regarder toi-même avant tout achat.</div></div>')
    import qg2
    try:
        import narratifs
        narr = narratifs.card()
    except Exception:
        narr = ""
    try:
        import qg as _qg
        extra = _qg.radar_extra()
    except Exception:
        extra = ""
    return qg2.D.shell('<h1>🐋 Radar</h1>' + qg2.tabs("pepites") + _avant() + narr + head + info + cards + extra
                       + f'<div class=card><div class=t>🧪 Les pépites ont-elles vraiment monté ?</div>{bl}</div>' + method, refresh=900)


def _avant():
    try:
        import avantnews
        return avantnews.button()
    except Exception:
        return ""


def _sh(sym):
    try:
        import sharia
        return sharia.badge(sym)
    except Exception:
        return ""


def _pc(x):
    x = x or 0
    return f'<span class={"up" if x >= 0 else "dn"}>{x:+.1f} %</span>'.replace(".", ",")
