"""🧭 Où en est le cycle : plusieurs indicateurs de traders combinés en UN feu de couleur et une phrase.
Information, pas un conseil."""
import html
import nexus, movers

esc = lambda s: html.escape(str(s or ""))
BIN = "https://data-api.binance.vision/api/v3/klines"


def _closes(sym, tf, n):
    return [float(k[4]) for k in nexus.get(f"{BIN}?symbol={sym}&interval={tf}&limit={n}", timeout=20)]


def _ma(xs, n):
    return sum(xs[-n:]) / n if len(xs) >= n else None


def data():
    def f():
        d = _closes("BTCUSDT", "1d", 1000)
        w = _closes("BTCUSDT", "1w", 260)
        eb = _closes("ETHBTC", "1d", 120)
        g = nexus.get("https://api.coingecko.com/api/v3/global")["data"]
        mk = nexus.get("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=80&page=1"
                       "&price_change_percentage=30d", timeout=20)
        p = d[-1]
        ma200d, ma111, ma350 = _ma(d, 200), _ma(d, 111), _ma(d, 350)
        wma200 = _ma(w, 200) or _ma(w, len(w))
        btc30 = next((x.get("price_change_percentage_30d_in_currency") for x in mk if x["symbol"] == "btc"), 0) or 0
        alts = [x for x in mk if x["symbol"].upper() not in nexus.STABLES and x["symbol"] not in ("btc", "usdt", "steth", "wbtc", "wsteth", "weth", "weeth", "cbbtc")
                and "usd" not in x["symbol"] and x.get("price_change_percentage_30d_in_currency") is not None][:50]
        alt = round(sum(1 for x in alts if x["price_change_percentage_30d_in_currency"] > btc30) / len(alts) * 100) if alts else None
        alt_med = sorted(x["price_change_percentage_30d_in_currency"] for x in alts)[len(alts) // 2] if alts else 0
        return {"btc30": btc30, "alt_med": alt_med, "p": p, "mayer": p / ma200d, "wma": wma200, "vs_wma": p / wma200, "pi": ma111 / (2 * ma350),
                "dom": g["market_cap_percentage"].get("btc"), "ethbtc30": (eb[-1] / eb[-31] - 1) * 100, "alt": alt}
    return nexus.cached("cycle", 3600, f)["data"]


PHASES = [  # (cle, couleur, titre, phrase)
    ("euph", "#e0574c", "🔴 Euphorie : prudence", "Les signaux de sommet s'allument. Stoppe les renforts et pense à sécuriser une partie des gains."),
    ("alt", "#a26bff", "🟣 Saison des altcoins", "L'argent sort du Bitcoin vers les altcoins. C'est la phase où ta poche d'opportunités travaille, mais aussi celle qui précède souvent le sommet."),
    ("altstart", "#a26bff", "🟣 Début d'altseason possible", "Ethereum reprend sur le Bitcoin et les altcoins commencent à faire mieux. À surveiller, pas encore confirmé."),
    ("buy", "#2fd08a", "🟢 Zone d'achat (accumulation)", "Le Bitcoin est bas par rapport à son histoire et le marché a peur. C'est la zone où ton DCA et tes renforts sont les plus utiles. Ça peut encore baisser avant de remonter."),
    ("bull", "#e0a030", "🟡 Tendance haussière, saison du Bitcoin", "Le marché monte, porté surtout par le Bitcoin. DCA normal, pas de renfort, pas encore d'euphorie."),
    ("neutral", "#8b9bab", "⚪ Neutre / baissier", "Pas de signal fort. Garde ton DCA normal et attends la peur pour renforcer."),
]


def phase(x, f):
    if x["mayer"] >= 2.4 or x["pi"] >= 1 or (f is not None and f >= 85):
        return "euph"
    if x["vs_wma"] <= 1.25 or x["mayer"] <= 0.8 or (f is not None and f <= 20):
        return "buy"
    rising = x["mayer"] >= 1 and x.get("alt_med", 0) > 0     # une vraie altseason se fait en marche haussier
    if rising and x["alt"] is not None and x["alt"] >= 75:
        return "alt"
    if rising and x["alt"] is not None and x["alt"] >= 50 and x["ethbtc30"] >= 15 and (x["dom"] or 100) < 55:
        return "altstart"
    if x["mayer"] >= 1:
        return "bull"
    return "neutral"


def _dot(level):
    return {"g": "🟢", "o": "🟡", "r": "🔴", "v": "🟣", "n": "⚪"}[level]


def card():
    x = data()
    if not x:
        return "", None
    f = movers.fng()
    k = phase(x, f)
    _, col, title, txt = next(p for p in PHASES if p[0] == k)
    # frise du cycle : position estimee de 0 (creux) a 100 (sommet)
    pos = max(0, min(100, (x["mayer"] - 0.6) / (2.4 - 0.6) * 100))
    steps = [("Creux", "#2fd08a"), ("Reprise", "#7fd08a"), ("Hausse", "#e0a030"), ("Altseason", "#a26bff"), ("Sommet", "#e0574c")]
    bar = ('<div style="position:relative;margin:12px 0 4px"><div style="display:flex;height:10px;border-radius:6px;overflow:hidden">'
           + "".join(f'<i style="flex:1;background:{c};opacity:.75"></i>' for _, c in steps) + '</div>'
           f'<div style="position:absolute;top:-5px;left:calc({pos:.0f}% - 9px);font-size:16px">📍</div></div>'
           '<div style="display:flex;justify-content:space-between" class=sub>' + "".join(f"<span>{n}</span>" for n, _ in steps) + "</div>")
    rows = [
        (("g" if f <= 25 else "r" if f >= 75 else "o") if f is not None else "n", "Peur et avidité", f"{f}/100" if f is not None else "-",
         "peur = moment d'acheter" if (f or 50) <= 25 else "avidité = prudence" if (f or 50) >= 75 else "neutre"),
        ("g" if x["vs_wma"] <= 1.25 else "r" if x["vs_wma"] >= 3 else "o", "Bitcoin vs moyenne 200 semaines", f'{x["vs_wma"]:.2f}×',
         "proche du plancher historique" if x["vs_wma"] <= 1.25 else "très loin au-dessus" if x["vs_wma"] >= 3 else "zone normale"),
        ("g" if x["mayer"] <= 0.8 else "r" if x["mayer"] >= 2.4 else "o", "Multiple de Mayer", f'{x["mayer"]:.2f}',
         "Bitcoin bradé" if x["mayer"] <= 0.8 else "surchauffe" if x["mayer"] >= 2.4 else "prix normal"),
        ("r" if x["pi"] >= 1 else "o" if x["pi"] >= 0.9 else "g", "Pi Cycle (signal de sommet)", f'{x["pi"] * 100:.0f} %',
         "SOMMET signalé" if x["pi"] >= 1 else "se rapproche" if x["pi"] >= 0.9 else "loin du sommet"),
        ("v" if (x["dom"] or 100) < 50 else "o", "Dominance du Bitcoin", f'{x["dom"]:.1f} %'.replace(".", ","),
         "les altcoins prennent le relais" if (x["dom"] or 100) < 50 else "le Bitcoin domine"),
        ("v" if x["ethbtc30"] >= 15 else "o" if x["ethbtc30"] >= 0 else "n", "Ethereum vs Bitcoin (30 j)", f'{x["ethbtc30"]:+.1f} %'.replace(".", ","),
         "Ethereum reprend la main" if x["ethbtc30"] >= 15 else "léger mieux" if x["ethbtc30"] >= 0 else "le Bitcoin fait mieux"),
        (("n" if x.get("alt_med", 0) <= 0 else "v" if x["alt"] >= 75 else "o" if x["alt"] >= 50 else "n") if x["alt"] is not None else "n", "Indice altseason (30 j)", f'{x["alt"]}/100' if x["alt"] is not None else "-",
         ("les altcoins baissent moins que le Bitcoin, pas une vraie altseason" if x.get("alt_med", 0) <= 0 and (x["alt"] or 0) >= 50
          else "altseason" if (x["alt"] or 0) >= 75 else "les altcoins font mieux" if (x["alt"] or 0) >= 50 else "saison du Bitcoin")),
    ]
    det = "".join(f'<div class=kv><span>{_dot(l)} {esc(n)}</span><span><b>{esc(v)}</b> <span class=sub>{esc(c)}</span></span></div>' for l, n, v, c in rows)
    body = (f'<div class=line style="font-size:18px"><b>{title}</b></div><div class=line>{esc(txt)}</div>{bar}'
            f'<details style="margin-top:8px"><summary class=sub>Voir le détail des 7 indicateurs</summary>{det}'
            '<div class=sub style="margin-top:6px">Le feu combine tous ces indicateurs : tu n' + chr(39) + 'as pas besoin de les lire un par un. '
            'Ils ont bien marché sur les cycles passés, sans garantie pour celui-ci. Information, pas un conseil.</div></details>')
    return body, col
