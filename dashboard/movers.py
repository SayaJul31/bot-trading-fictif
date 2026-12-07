"""Mouvements du jour : top hausses / baisses crypto, tes cryptos suivies et alerte DCA, d'un coup d'oeil."""
import html, time, datetime
import nexus

WATCH = ["BTC", "ETH", "SOL", "HYPE"]
SKIP = {"USDT", "STETH", "WSTETH", "WBTC", "WETH", "WEETH", "CBBTC", "BSC-USD", "USDS", "SUSDS", "BUIDL", "SUSDE", "JITOSOL", "MSOL", "RETH", "LBTC", "SOLVBTC", "CLBTC", "BNSOL",
        "FIGR_HELOC", "USYC", "U", "USTB", "JAAA", "OUSG", "USDY", "SYRUPUSDC", "SYRUPUSDT", "USCC", "XAUT", "PAXG", "BFUSD"}
esc = lambda s: html.escape(str(s or ""))


def data():
    def f():
        out = []
        for page in (1, 2, 3, 4):
            j = nexus.get("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=250"
                          f"&page={page}&price_change_percentage=1h,24h,7d", timeout=20)
            for x in j:
                s = (x.get("symbol") or "").upper()
                n = x.get("name") or ""
                if s in nexus.STABLES or s in SKIP or "usd" in s.lower() or any(k in n.lower() for k in ("wrapped", "staked", "bridged", "tokenized", "xstock", "(", "ondo ")):
                    continue
                out.append({"s": s, "n": n, "p": x.get("current_price"), "mc": x.get("market_cap") or 0, "v": x.get("total_volume") or 0,
                            "r": x.get("market_cap_rank"), "c24": x.get("price_change_percentage_24h_in_currency"), "c1h": x.get("price_change_percentage_1h_in_currency"),
                            "c7": x.get("price_change_percentage_7d_in_currency"), "img": x.get("image"),
                            "ath": x.get("ath"), "athd": x.get("ath_date"), "athc": x.get("ath_change_percentage"),
                            "atl": x.get("atl"), "atld": x.get("atl_date"), "atlc": x.get("atl_change_percentage")})
        return out
    return nexus.cached("movers", 180, f)["data"] or []


def trending_full():
    """Cryptos les plus recherchees sur CoinGecko (tout le marche) dans les dernieres 24 h."""
    try:
        j = nexus.cached("cgtrend", 600, lambda: nexus.get("https://api.coingecko.com/api/v3/search/trending"))["data"] or {}
        out = []
        for c in j.get("coins", []):
            it = c["item"]
            dd = it.get("data") or {}
            out.append({"s": it["symbol"].upper(), "n": it.get("name"), "r": it.get("market_cap_rank"),
                        "p": dd.get("price"), "c24": (dd.get("price_change_percentage_24h") or {}).get("usd")})
        return out
    except Exception:
        return []


def trending():
    return [x["s"] for x in trending_full()]


def hot(d):
    """Chaudes en ce moment : beaucoup de volume par rapport a leur taille + mouvement sur 1 h + tres recherchees."""
    tr = set(trending())
    out = []
    for x in d:
        if x["mc"] < 50e6 or x["v"] < 10e6 or x.get("c1h") is None:
            continue
        if abs(x["c24"] or 0) < 1 and abs(x["c1h"]) < 0.3:      # rien ne bouge (stablecoins, jetons de rendement)
            continue
        turn = x["v"] / x["mc"]
        s = min(turn, 2) * 30 + min(abs(x["c1h"]), 10) * 4 + min(abs(x["c24"] or 0), 40) * 0.5 + (25 if x["s"] in tr else 0)
        out.append((s, x, x["s"] in tr, turn))
    out.sort(key=lambda t: -t[0])
    return out[:6]


def fng():
    try:
        return int(nexus.cached("fng1", 900, lambda: nexus.get("https://api.alternative.me/fng/?limit=1"))["data"]["data"][0]["value"])
    except Exception:
        return None


def _pc(x):
    if x is None:
        return '<span class=sub>-</span>'
    return f'<span class="chip {"up" if x >= 0 else "dn"}">{"+" if x >= 0 else ""}{x:.1f} %</span>'.replace(".", ",", 1)


def _px(p):
    if p is None:
        return "-"
    return f"{p:,.0f} $".replace(",", " ") if p >= 100 else f"{p:.2f} $" if p >= 1 else f"{p:.4g} $"


def _sh(sym):
    try:
        import sharia
        return sharia.badge(sym)
    except Exception:
        return ""


def _vol(v):
    return (f"{v / 1e9:.1f} Md$" if v >= 1e9 else f"{v / 1e6:.0f} M$").replace(".", ",")


def tv(sym):
    """Nom cliquable : ouvre le graphique TradingView (l'appli s'ouvre sur téléphone)."""
    s = esc(sym)
    return (f'<a href="https://www.tradingview.com/chart/?symbol={s}USDT" target=_blank '
            f'style="color:inherit;text-decoration:none;border-bottom:1px dotted rgba(255,255,255,.35)"><b>{s}</b> <span style="font-size:11px">📈</span></a>')


def _row(x, k="c24"):
    img = f'<img src="{esc(x["img"])}" width=18 height=18 style="border-radius:50%;vertical-align:middle;margin-right:6px" loading=lazy>' if x.get("img") else ""
    return (f'<div class=kv><span>{img}{tv(x["s"])}{_sh(x["s"])} <span class=sub>#{x["r"] or "?"} · {_px(x["p"])}</span></span>'
            f'<span>{_pc(x.get(k))}</span></div>')


def _recent(iso, hours=48):
    try:
        t = datetime.datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()
        return time.time() - t < hours * 3600
    except Exception:
        return False


def near_records(d):
    """Cryptos proches de leur plus haut (ATH) ou plus bas (ATL) historique : toujours rempli, avec l'écart."""
    d = [x for x in d if x["mc"] >= 30e6 and x["v"] >= 2e6 and abs(x.get("c7") or 0) >= 1.5]
    hi = sorted([x for x in d if x.get("athc") is not None and x["athc"] > -20], key=lambda x: -x["athc"])[:8]
    lo = sorted([x for x in d if x.get("atlc") is not None and x["atlc"] < 25], key=lambda x: x["atlc"])[:8]
    return hi, lo


def records(d):
    d = [x for x in d if x["v"] >= 2e6 and abs(x.get("c7") or 0) >= 3]   # ecarte les jetons de rendement / quasi-stables
    """Nouveaux plus hauts (ATH) et plus bas (ATL) historiques des 48 dernieres heures, ou a moins de 3 % du record."""
    ath = [x for x in d if x["mc"] >= 50e6 and (_recent(x.get("athd")) or (x.get("athc") is not None and x["athc"] > -3))]
    atl = [x for x in d if x["mc"] >= 50e6 and (_recent(x.get("atld")) or (x.get("atlc") is not None and x["atlc"] < 3))]
    return sorted(ath, key=lambda x: x["r"] or 9999)[:6], sorted(atl, key=lambda x: x["r"] or 9999)[:6]


def watchlist():
    try:
        import qg
        syms = [p["sym"] for p in qg.pf_load().get("pos", []) if p.get("env") == "Crypto"]
    except Exception:
        syms = []
    return list(dict.fromkeys(WATCH + syms))


def card():
    d = data()
    if not d:
        return ""
    by = {}
    for x in d:
        by.setdefault(x["s"], x)
    liquid = [x for x in d if x["c24"] is not None and x["mc"] >= 100e6 and x["v"] >= 5e6]
    wide = [x for x in d if x["c24"] is not None and x["mc"] >= 20e6 and x["v"] >= 2e6]      # tout le marché liquide (top 1 000)
    up = sorted(wide, key=lambda x: -x["c24"])[:8]
    dn = sorted(wide, key=lambda x: x["c24"])[:8]
    dn7 = sorted([x for x in liquid if x["c7"] is not None and (x["r"] or 999) <= 100], key=lambda x: x["c7"])[:5]
    w = [by[s] for s in watchlist() if s in by]
    # alertes
    al = []
    f = fng()
    if f is not None and f <= 20:
        al.append(f'🛒 <b>Zone de renfort DCA</b> : peur extrême ({f}/100). C\'est le moment prévu par ta règle (tranche normale + renfort).')
    elif f is not None and f <= 30:
        al.append(f'🟡 Peur ({f}/100) : tranche normale, pas encore de renfort.')
    for x in w:
        if (x["c24"] or 0) <= -8 or (x["c7"] or 0) <= -20:
            al.append(f'🚨 <b>{esc(x["s"])}</b> {_px(x["p"])} : {(x["c24"] or 0):+.1f} % en 24 h, {(x["c7"] or 0):+.1f} % en 7 j'.replace(".", ","))
    hi, lo = records(d)
    breadth = sum(1 for x in liquid if x["c24"] > 0) / len(liquid) * 100 if liquid else 0
    html_ = ""
    if al:
        html_ += '<div class=banner style="background:rgba(47,208,138,.14);margin:0 0 8px">' + "<br>".join(al) + "</div>"
    hh = hot(d)
    nhi, nlo = near_records(d)
    rec = lambda x, k: (f'<div class=kv><span>{tv(x["s"])}{_sh(x["s"])}{" 🆕" if _recent(x.get(k + "d")) else ""} <span class=sub>#{x["r"] or "?"} · {_px(x["p"])}</span></span>'
                        f'<span><span class=sub>{"à " + f"{x[k + chr(99)]:+.0f} %".replace(".", ",") + " du record"}</span> {_pc(x["c24"])}</span></div>')
    vol = sorted([x for x in liquid if not (abs(x["c24"] or 0) < 1 and (x["p"] or 0) > 0.97 and (x["p"] or 0) < 1.03)], key=lambda x: -x["v"])[:8]
    volx = lambda x: (f'<div class=kv><span>{tv(x["s"])}{_sh(x["s"])} <span class=sub>#{x["r"] or "?"} · {_px(x["p"])}</span></span>'
                      f'<span><span class=sub>{_vol(x["v"])}</span> {_pc(x["c24"])}</span></div>')
    hotrow = lambda t: (f'<div class=kv><span>{tv(t[1]["s"])}{_sh(t[1]["s"])} <span class=sub>#{t[1]["r"] or "?"} · {_px(t[1]["p"])}{" · 🔎" if t[2] else ""} · vol. {t[3] * 100:.0f} %</span></span>'
                        f'<span>{_pc(t[1].get("c1h"))} {_pc(t[1]["c24"])}</span></div>')
    tabs = [("🔥 Chaudes", "".join(hotrow(t) for t in hh) or "<div class=sub>Rien de spécial.</div>", "1 h · 24 h · 🔎 = très recherchée · vol. = volume / taille"),
            ("🔎 Recherches", "".join(
                f'<div class=kv><span>{i + 1}. {tv(x["s"])}{_sh(x["s"])} <span class=sub>{esc(x["n"])} · #{x["r"] or "?"}'
                + (f' · {_px(x["p"])}' if isinstance(x["p"], (int, float)) else "") + f'</span></span><span>{_pc(x["c24"])}</span></div>'
                for i, x in enumerate(trending_full()[:10])) or "<div class=sub>Indisponible.</div>", "les plus recherchées sur CoinGecko, tout le marché, 24 h"),
            ("🚀 Hausses", "".join(_row(x) for x in up), "24 h · tout le marché (capitalisation > 20 M$)"),
            ("🩸 Baisses", "".join(_row(x) for x in dn), "24 h · tout le marché (capitalisation > 20 M$)"),
            ("📊 Volume", "".join(volx(x) for x in vol), "les plus échangées sur 24 h"),
            ("📉 Chutes 7 j", "".join(_row(x, "c7") for x in dn7), "top 100, sur 7 jours"),
            ("🏔️ Près ATH", "".join(rec(x, "ath") for x in nhi) or '<div class=sub>Aucune crypto à moins de 20 % de son plus haut historique : normal en marché baissier.</div>',
             "les plus proches de leur plus haut historique (ATH) · 🆕 = record battu ces 48 h"),
            ("🕳️ Près ATL", "".join(rec(x, "atl") for x in nlo) or '<div class=sub>Aucune.</div>',
             "les plus proches de leur plus bas historique (ATL) · 🆕 = nouveau plus bas ces 48 h")]
    css = ("<style>.mvt input{display:none}.mvt .tl{display:flex;gap:4px;overflow-x:auto;margin:6px 0;scrollbar-width:none}"
           ".mvt .tl label{flex:0 0 auto;padding:5px 9px;border-radius:999px;background:rgba(255,255,255,.06);font-size:12px;cursor:pointer;white-space:nowrap}"
           ".mvt .tp{display:none}" + "".join(f"#mv{i}:checked~.tl label[for=mv{i}]{{background:#2fd08a;color:#08140e;font-weight:700}}#mv{i}:checked~.tp{i}{{display:block}}" for i in range(len(tabs)))
           + "</style>")
    html_ += css + '<div class=mvt>' + "".join(f'<input type=radio name=mvt id=mv{i}{" checked" if i == 0 else ""}>' for i in range(len(tabs)))
    html_ += '<div class=tl>' + "".join(f'<label for=mv{i}>{n}</label>' for i, (n, _, _) in enumerate(tabs)) + "</div>"
    html_ += "".join(f'<div class="tp tp{i}">' + (f'<div class=sub style="margin-bottom:2px">{s}</div>' if s else "") + f'{body}</div>' for i, (_, body, s) in enumerate(tabs)) + "</div>"
    html_ += '<div class=sub style="margin:10px 0 4px">⭐ Tes cryptos (24 h · 7 j)</div>'
    html_ += "".join(f'<div class=kv><span>{tv(x["s"])}{_sh(x["s"])} <span class=sub>{_px(x["p"])}</span></span><span>{_pc(x["c24"])} {_pc(x["c7"])}</span></div>' for x in w)
    html_ += f'<div class=sub style="margin-top:8px">{breadth:.0f} % des cryptos liquides montent aujourd\'hui · capitalisation &gt; 100 M$, volume &gt; 5 M$ · touche un nom pour ouvrir son graphique 📈 · CoinGecko, mis à jour toutes les 3 min. ⛔/⚠️ = avis charia indicatif, pas une fatwa. Information, pas un conseil.</div>'
    return html_
