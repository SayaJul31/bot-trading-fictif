"""Le Suiveur : bot patient, argent fictif. Il dort, et n'achète que si les traces des gros s'alignent pendant que la foule a peur.
4 voyants, sur Bitcoin et Ethereum :
  peur      : indice de peur <= 25 (alternative.me)
  sorties   : bien plus de cryptos que d'habitude quittent les plateformes (Coin Metrics, 7 jours contre 180 jours)
  dollars   : la masse de stablecoins augmente sur 14 jours (DefiLlama)
  baleines  : achats nets >= 2 M$ sur 7 jours chez les baleines suivies par Mon QG
Achat si 3 voyants sur 4, dont au moins une trace des gros (sorties ou baleines). Vente si la foule devient avide (indice >= 75), au bout de 90 jours, ou dès qu'on est en gain et que les gros revendent :
beaucoup plus de cryptos que d'habitude arrivent sur les plateformes, ou ventes nettes >= 2 M$ sur 7 jours chez les baleines suivies.
Règles figées le 30/12/2026. Test sans les baleines : 2018-2022 +98 % ; 2023-2026 +8 % (7 ventes, 5 gagnantes).
Sans suivre les ventes des gros, c'était +112 % puis -13 %. Règle de vente choisie en voyant ces résultats : à confirmer en direct.
Le voyant baleines n'a pas d'historique : il se teste en direct ici."""
import os, json, time, html, statistics, datetime
import nexus

F = os.path.join(os.path.expanduser("~/nexus-data"), "suiveur.json")
COINS = {"BTC": "btc", "ETH": "eth"}
J, PART, COUT = 86400, 0.20, 0.002
NOMS = [("peur", "La foule a peur"), ("sorties", "Les cryptos quittent les plateformes"), ("dollars", "De l’argent frais arrive"), ("baleines", "Tes baleines achètent")]
esc = lambda x: html.escape(str(x if x is not None else ""))


def _peur():
    return float(nexus.get("https://api.alternative.me/fng/?limit=1", 30)["data"][0]["value"])


def _sorties(asset):
    d = datetime.date.today() - datetime.timedelta(days=215)
    j = nexus.get("https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=" + asset
                  + f"&metrics=FlowInExNtv,FlowOutExNtv&frequency=1d&page_size=1000&start_time={d}", 40)["data"]
    n = [float(x["FlowOutExNtv"]) - float(x["FlowInExNtv"]) for x in j if x.get("FlowOutExNtv") and x.get("FlowInExNtv")]
    last = datetime.date.fromisoformat(j[-1]["time"][:10])
    if len(n) < 187 or (datetime.date.today() - last).days > 4:
        raise ValueError("flux trop anciens")
    s = [sum(n[i - 7:i]) for i in range(7, len(n) + 1)][-180:]
    return (s[-1] - statistics.mean(s)) / statistics.stdev(s)


def _dollars():
    v = [float(x["totalCirculatingUSD"]["peggedUSD"]) for x in nexus.get("https://stablecoins.llama.fi/stablecoincharts/all", 40)[-15:]]
    return v[-1] / v[0] - 1


def _baleines():
    import avantnews
    cut, net, n = time.time() - 7 * J, {}, 0
    for m in avantnews.load()[1]:
        if m["t"] >= cut:
            n += 1
            net[m["coin"]] = net.get(m["coin"], 0) + m["sens"] * m["usd"]
    if not n:
        raise ValueError("journal des baleines vide")
    return net


def voyants():
    """{crypto: {voyant: (True / False / None si donnée absente, texte)}}"""
    def essai(cle, fn):
        return nexus.cached("suiveur:" + cle, 3 * 3600, fn)["data"]
    p, d, b = essai("peur", _peur), essai("dollars", _dollars), nexus.cached("suiveur:baleines", 900, _baleines)["data"]
    out, sells = {}, {}
    for c, a in COINS.items():
        z = essai("sorties:" + a, lambda a=a: _sorties(a))
        w = None if b is None else b.get(c, 0)
        out[c] = {"peur": (None if p is None else p <= 25, "" if p is None else f"{p:.0f}/100"),
                  "sorties": (None if z is None else z > 1, "" if z is None else "bien plus que d’habitude" if z > 1 else "un peu plus que d’habitude" if z > .3 else "normal" if z > -.3 else "moins que d’habitude"),
                  "dollars": (None if d is None else d > 0, "" if d is None else f"{d * 100:+.1f} % en 14 jours".replace(".", ",")),
                  "baleines": (None if w is None else w >= 2e6, "" if w is None else f"{w / 1e6:+.0f} M$ en 7 jours")}
        sells[c] = (["les cryptos arrivent sur les plateformes"] if z is not None and z < -1 else []) + (["tes baleines vendent"] if w is not None and w <= -2e6 else [])
    return out, p, sells


def load():
    try:
        with open(F, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {"cash": 1000.0, "pos": [], "trades": [], "last": {}, "px": {}}


def equity(st):
    return st["cash"] + sum(p["qty"] * st["px"].get(p["c"], p["entry"]) for p in st["pos"])


def achat(v):
    ok = [k for k, x in v.items() if x[0]]
    return len(ok) >= 3 and ("sorties" in ok or "baleines" in ok)


def tick():
    st, now = load(), time.time()
    for c in COINS:
        st["px"][c] = float(nexus.get(f"{nexus.BIN}/api/v3/ticker/price?symbol={c}USDT")["price"])
    v, p, sells = voyants()
    for q in list(st["pos"]):
        gain = st["px"][q["c"]] * (1 - COUT) * q["qty"] > q["cost"]
        why = "en gain, et " + " et ".join(sells[q["c"]]) if gain and sells[q["c"]] else "90 jours" if now - q["t"] >= 90 * J else "la foule devient avide" if p is not None and p >= 75 else None
        if why:
            out = q["qty"] * st["px"][q["c"]] * (1 - COUT)
            st["cash"] += out
            st["pos"].remove(q)
            st["trades"].append(dict(t=now, side="VENTE", c=q["c"], price=st["px"][q["c"]], pnl=round(out / q["cost"] - 1, 4), why=why))
    for c in COINS:
        eq = equity(st)
        a = min(eq * PART, st["cash"])
        if achat(v[c]) and now - st["last"].get(c, 0) >= 7 * J and a >= eq * PART * .5:
            st["cash"] -= a
            st["last"][c] = now
            why = ", ".join(k for k, x in v[c].items() if x[0])
            st["pos"].append(dict(c=c, qty=a * (1 - COUT) / st["px"][c], entry=st["px"][c], cost=a, t=now, why=why))
            st["trades"].append(dict(t=now, side="ACHAT", c=c, price=st["px"][c], amount=round(a, 2), why=why))
    st["v"], st["s"], st["at"] = v, sells, now
    os.makedirs(os.path.dirname(F), exist_ok=True)
    with open(F + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(st, fh, ensure_ascii=False)
    os.replace(F + ".tmp", F)
    return st


def loop():
    time.sleep(90)
    while True:
        try:
            tick()
        except Exception as e:
            print("suiveur", repr(e), flush=True)
        time.sleep(3600)


def card():
    st = load()
    if not st.get("v"):
        return '<div class=card><div class=t>Le Suiveur</div><div class=line>Premier passage dans quelques minutes.</div></div>'
    eq = equity(st)
    etat = "Il dort : les gros ne bougent pas assez." if not st["pos"] else f"Il a {len(st['pos'])} achat(s) en cours."
    rows = ""
    for c, v in st["v"].items():
        n = sum(1 for x in v.values() if x[0])
        rows += f'<div class=line style="margin-top:10px"><b>{c}</b> · {n} voyant{"s" if n > 1 else ""} sur 4{" · <b class=up>achat</b>" if achat(v) else ""}</div>' + "".join(
            f'<div class=line style="font-size:14px">{"🟢" if v[k][0] else "⚪"} {nom} <span class=sub>{esc(v[k][1]) if v[k][0] is not None else "donnée absente"}</span></div>' for k, nom in NOMS)
        S = (st.get("s") or {}).get(c)
        rows += f'<div class=line style="font-size:14px">{"🔴 Signal de vente : " + esc(" et ".join(S)) if S else "⚪ Les gros ne revendent pas"}</div>'
    hist = "".join(f'<div class=sub>{datetime.datetime.fromtimestamp(t["t"]):%d/%m} · {t["side"].lower()} {t["c"]} · '
                   + (f'{t["pnl"] * 100:+.1f} % ({esc(t["why"])})'.replace(".", ",") if "pnl" in t else esc(t["why"])) + '</div>' for t in st["trades"][-5:][::-1])
    return (f'<div class=card style="border-left:5px solid #2fd08a"><div class=t>Le Suiveur <span class=sub>argent fictif</span></div>'
            f'<div class=big>{eq:,.0f} €</div>'.replace(",", "\u00a0") + f'<div class=line><b>{etat}</b></div>{rows}{hist}'
            '<div class=sub style="margin-top:8px">Il achète à 3 voyants sur 4, dont une trace des gros. Il revend dès qu’il est en gain et que les gros vendent, si la foule devient avide, ou au bout de 90 jours. Fictif : ne le copie pas.</div></div>')
