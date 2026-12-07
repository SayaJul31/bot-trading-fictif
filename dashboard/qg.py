"""Mon QG : onglets Aujourd'hui et Portefeuille (le Trading reste la page historique de dash.py)."""
import os, json, time, datetime, re, html
import __main__ as D
import nexus, actions, moi

DATA = os.path.expanduser("~/nexus-data")
PF = os.path.join(DATA, "portfolio.json")
TABS = [("today", "☀️ Aujourd'hui"), ("pf", "💼 Portefeuille"), ("biz", "🕌 Business"), ("sante", "💪 Santé"), ("perso", "🏡 Perso"), ("pepites", "💎 Pépites"), ("memes", "🐸 Memes"), ("trading", "📈 Trading")]
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
esc = lambda x: html.escape(str(x if x is not None else ""))
G, R, O, B = "#2ea36b", "#e0574c", "#e0a030", "#4f9bd9"
CSS = """<style>.tabs{display:flex;gap:8px;overflow-x:auto;margin:6px 0 14px;padding:2px 2px 6px;scrollbar-width:none}.tabs::-webkit-scrollbar{display:none}
.tabs a{position:relative;flex:0 0 auto;padding:10px 14px;border-radius:14px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.07);color:#a9b8c8;text-decoration:none;font-weight:700;font-size:14px}
.tabs a.on{background:linear-gradient(135deg,#5aa9ff,#8b6cff);color:#fff;border-color:transparent;box-shadow:0 6px 18px rgba(110,120,255,.4)}
.tabs .dot{position:absolute;top:-6px;right:-5px;min-width:18px;height:18px;padding:0 5px;border-radius:9px;background:#ff4d5e;color:#fff;font-size:11px;font-weight:800;line-height:18px;text-align:center;box-shadow:0 0 0 2px #0a0f16,0 0 12px rgba(255,77,94,.7);animation:pulse 2s infinite}
@keyframes pulse{0%,100%{transform:scale(1)}50%{transform:scale(1.12)}}
.kv{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:8px 6px;border-bottom:1px solid rgba(255,255,255,.07);border-radius:8px}
.btn{display:inline-block;background:linear-gradient(135deg,#5aa9ff,#8b6cff);color:#fff;border:0;border-radius:12px;padding:10px 15px;font-weight:800;font-size:15px;text-decoration:none;box-shadow:0 6px 16px rgba(110,120,255,.35)}
input,select{background:rgba(0,0,0,.25);color:#fff;border:1px solid rgba(255,255,255,.12);border-radius:10px;padding:10px;font-size:15px;width:100%;box-sizing:border-box}
.f2{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:6px 0}.bar{height:10px;border-radius:6px;background:rgba(255,255,255,.08);overflow:hidden;display:flex}.bar i{height:100%;border-radius:6px}
.up{color:#2fd08a}.dn{color:#ff5c6c}
.chip{display:inline-block;padding:2px 8px;border-radius:999px;font-size:13px;font-weight:800}.chip.up{background:rgba(47,208,138,.14)}.chip.dn{background:rgba(255,92,108,.14)}
.mk{display:grid;grid-template-columns:1fr auto auto;align-items:center;gap:10px;padding:9px 6px;border-bottom:1px solid rgba(255,255,255,.07);border-radius:8px}
.mk b{font-size:16px}.gauge{display:flex;justify-content:center;margin:2px 0 6px}</style>"""


def badges():
    """Pastilles rouges des onglets : calculées à partir de données déjà en mémoire (aucune attente)."""
    def f():
        b = {}
        try:
            a = (nexus._cache.get("actions") or {}).get("data") or {}
            n = sum(1 for x in a.get("actions", []) if x.get("prio") == "haute" or (x.get("in") is not None and x["in"] <= 2))
            if n:
                b["today"] = n
        except Exception:
            pass
        try:
            import vie
            today = datetime.date.today()
            done = actions.done_ids()
            n = sum(1 for p in vie.papiers(today) if p["id"] not in done and 0 <= (datetime.date.fromisoformat(p["due"]) - today).days <= 7)
            if n:
                b["biz"] = n
            subs, _ = vie.all_subs()
            n = sum(1 for x in subs if 0 <= (datetime.date.fromisoformat(x["next"]) - today).days <= 3)
            if n:
                b["perso"] = n
        except Exception:
            pass
        try:
            import pepites
            n = sum(1 for x in pepites.load().get("top", []) if x.get("score", 0) >= 70)
            if n:
                b["pepites"] = n
        except Exception:
            pass
        return b
    return nexus.cached("badges", 60, f)["data"] or {}


NAV = [("today", "🏠", "Accueil"), ("marche", "📊", "Marché"), ("pf", "💰", "Argent"), ("memes", "🐸", "Memes"), ("pepites", "🐋", "Radar"), ("plus", "☰", "Plus")]
SUBS = {"biz", "sante", "perso", "trading"}
NAVCSS = """<style>.bnav{position:fixed;left:0;right:0;bottom:0;z-index:50;display:flex;justify-content:space-around;background:rgba(10,15,22,.94);
-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px);border-top:1px solid rgba(255,255,255,.09);padding:6px 4px calc(6px + env(safe-area-inset-bottom))}
.bnav a{position:relative;flex:1;max-width:110px;display:flex;flex-direction:column;align-items:center;gap:3px;padding:5px 0 4px;color:#8a9bb0;text-decoration:none;font-size:11px;font-weight:700;border-radius:12px}
.bnav a i{font-style:normal;font-size:22px;line-height:1;filter:grayscale(.6);opacity:.8}.bnav a.on{color:#fff;background:rgba(90,169,255,.18)}.bnav a.on i{filter:none;opacity:1}
.dot{position:absolute;top:-2px;right:16%;min-width:16px;height:16px;padding:0 4px;border-radius:8px;background:#ff4d5e;color:#fff;font-size:10px;font-weight:800;line-height:16px;text-align:center}
body{padding-bottom:86px}.back{display:inline-block;margin:-2px 4px 10px;color:var(--acc);text-decoration:none;font-weight:700}</style>"""


SWIPE = """<script>(function(){var N=["today","marche","pf","memes","pepites","plus"],cur="__ACT__",x0=null,y0,ok;
document.addEventListener("touchstart",function(e){var t=e.target,X=e.touches[0].clientX;ok=!(t.closest&&t.closest(".tl,.tabs,input,textarea,select,.mbig,.bnav"))&&X>25&&X<innerWidth-25;x0=ok?X:null;y0=e.touches[0].clientY},{passive:true});
document.addEventListener("touchend",function(e){if(x0===null)return;var dx=e.changedTouches[0].clientX-x0,dy=e.changedTouches[0].clientY-y0;x0=null;
if(Math.abs(dx)>90&&Math.abs(dy)<45){var i=N.indexOf(cur)+(dx<0?1:-1);if(i>=0&&i<N.length)location.href="/?t="+N[i]}},{passive:true})})()</script>"""


def tabs(cur):
    b = dict(badges())
    sub = sum(b.get(k, 0) for k in SUBS)
    if sub:
        b["plus"] = sub
    act = "plus" if cur in SUBS else cur
    nav = '<nav class=bnav>' + "".join(
        f'<a href="/?t={k}" class="{"on" if k == act else ""}"><i>{i}</i>{t}{f"<span class=dot>{b[k]}</span>" if b.get(k) and k != act else ""}</a>' for k, i, t in NAV) + "</nav>"
    back = '<a class=back href="/?t=plus">‹ Plus</a>' if cur in SUBS else ""
    return CSS + NAVCSS + back + nav + SWIPE.replace("__ACT__", act)


# ---------------- petits graphiques ----------------
def series(key):
    def f():
        if key == "BTC":
            k = nexus.get(nexus.BIN + "/api/v3/klines?symbol=BTCUSDT&interval=2h&limit=84")
            return [float(x[4]) for x in k]
        j = nexus.get("https://query1.finance.yahoo.com/v8/finance/chart/" + key.replace("^", "%5E").replace("=", "%3D") + "?range=5d&interval=1h")
        return [c for c in j["chart"]["result"][0]["indicators"]["quote"][0]["close"] if c is not None]
    return nexus.cached("spark:" + key, 900, f)["data"] or []


def spark(vals, w=92, h=30):
    if len(vals) < 3:
        return ""
    lo, hi = min(vals), max(vals)
    rng = (hi - lo) or 1
    pts = [(i * w / (len(vals) - 1), h - 3 - (v - lo) / rng * (h - 6)) for i, v in enumerate(vals)]
    col = "#2fd08a" if vals[-1] >= vals[0] else "#ff5c6c"
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    gid = "g" + str(abs(hash(line)) % 99999)
    return (f'<svg width={w} height={h} viewBox="0 0 {w} {h}"><defs><linearGradient id={gid} x1=0 y1=0 x2=0 y2=1><stop offset=0 stop-color="{col}" stop-opacity=.35 />'
            f'<stop offset=1 stop-color="{col}" stop-opacity=0 /></linearGradient></defs><polygon points="0,{h} {line} {w},{h}" fill="url(#{gid})" />'
            f'<polyline points="{line}" fill=none stroke="{col}" stroke-width=2 stroke-linejoin=round stroke-linecap=round /></svg>')


def gauge(v):
    import math
    if v is None:
        return ""
    segs = [(0, 25, "#ff5c6c"), (25, 45, "#ff9f43"), (45, 55, "#f5d547"), (55, 75, "#9bd85c"), (75, 100, "#2fd08a")]
    cx, cy, r = 110, 105, 85
    def pt(p, rr=r):
        a = math.pi * (1 - p / 100)
        return cx + rr * math.cos(a), cy - rr * math.sin(a)
    arcs = ""
    for a, b, c in segs:
        x1, y1 = pt(a + .6)
        x2, y2 = pt(b - .6)
        arcs += f'<path d="M{x1:.1f},{y1:.1f} A{r},{r} 0 0 1 {x2:.1f},{y2:.1f}" stroke="{c}" stroke-width=16 fill=none stroke-linecap=round />'
    nx, ny = pt(v, r - 22)
    lab = "Peur extrême" if v <= 25 else "Peur" if v <= 45 else "Neutre" if v < 55 else "Avidité" if v < 75 else "Euphorie"
    col = "#ff5c6c" if v <= 25 else "#ff9f43" if v <= 45 else "#f5d547" if v < 55 else "#9bd85c" if v < 75 else "#2fd08a"
    return (f'<div class=gauge><svg width=220 height=128 viewBox="0 0 220 128">{arcs}'
            f'<line x1={cx} y1={cy} x2="{nx:.1f}" y2="{ny:.1f}" stroke="#fff" stroke-width=4 stroke-linecap=round />'
            f'<circle cx={cx} cy={cy} r=7 fill="#fff" /><text x={cx} y={cy - 28} text-anchor=middle fill="#fff" font-size=26 font-weight=800>{v}</text>'
            f'<text x={cx} y={cy + 20} text-anchor=middle fill="{col}" font-size=14 font-weight=800>{lab}</text></svg></div>'
            '<div class=sub style="text-align:center;margin-top:-4px">Indice peur et avidité crypto</div>')


def money(x, cur="€", d=0):
    if x is None:
        return "—"
    s = f"{x:,.{d}f}".replace(",", " ").replace(".", ",")
    return f"{s} {cur}"


def pc(x):
    if x is None:
        return '<span class=sub>—</span>'
    return f'<span class={"up" if x >= 0 else "dn"}>{"+" if x >= 0 else ""}{x:.1f} %</span>'.replace(".", ",")


# ---------------- météo ----------------
WMO = {0: "☀️ Grand soleil", 1: "🌤️ Plutôt beau", 2: "⛅ Quelques nuages", 3: "☁️ Couvert", 45: "🌫️ Brouillard", 48: "🌫️ Brouillard givrant",
       51: "🌦️ Bruine", 53: "🌦️ Bruine", 55: "🌦️ Bruine forte", 61: "🌧️ Pluie faible", 63: "🌧️ Pluie", 65: "🌧️ Forte pluie",
       71: "🌨️ Neige faible", 73: "🌨️ Neige", 75: "❄️ Forte neige", 80: "🌦️ Averses", 81: "🌧️ Averses", 82: "⛈️ Fortes averses",
       95: "⛈️ Orage", 96: "⛈️ Orage et grêle", 99: "⛈️ Orage et grêle"}


def meteo():
    def f():
        j = nexus.get("https://api.open-meteo.com/v1/forecast?latitude=43.60&longitude=1.44&current=temperature_2m,weather_code"
                      "&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code&timezone=Europe%2FParis&forecast_days=1")
        return {"t": j["current"]["temperature_2m"], "code": j["current"]["weather_code"], "max": j["daily"]["temperature_2m_max"][0],
                "min": j["daily"]["temperature_2m_min"][0], "rain": j["daily"]["precipitation_probability_max"][0]}
    return nexus.cached("meteo", 1800, f)["data"]


# ---------------- Aujourd'hui ----------------
def fold(title, body):
    """Carte repliée : une seule ligne, on l'ouvre d'un appui (pour ce qu'on regarde moins souvent)."""
    return (f'<details class=card style="padding:12px 14px"><summary class=t style="cursor:pointer;list-style:none;margin:0">{title} '
            f'<span class=sub style="float:right">▾</span></summary><div style="margin-top:8px">{body}</div></details>')


def card(title, body, col=None):
    st = f' style="border-left:4px solid {col};box-shadow:0 10px 30px rgba(0,0,0,.28),inset 4px 0 18px -10px {col}"' if col else ""
    return f'<div class=card{st}><div class=t>{title}</div>{body}</div>'


def _due(n):
    """Échéance lisible : en retard (2 j), aujourd'hui, demain, J-5."""
    if n is None or n > 7:
        return ""
    t = f"en retard ({-n} j)" if n < 0 else "aujourd" + chr(39) + "hui" if n == 0 else "demain" if n == 1 else f"J-{n}"
    return f' <b style="color:{R}">· {t}</b>'


def _blocks(want):
    """Prépare les cartes demandées (chaque carte est indépendante : si l'une plante, les autres s'affichent)."""
    C = {}
    ok = lambda k: k in want
    if ok("search"):
        try:
            import movers
            C["search"] = movers.searchbox()
        except Exception:
            pass
    if ok("tape") or ok("baleines"):
        try:
            import baleines
            b_tape, b_card = baleines.block()
            C["tape"], C["baleines"] = b_tape, (card("🐋 Les baleines", b_card) if b_card else "")
        except Exception:
            pass
    if ok("plan"):
        try:
            import plan
            pb, plv = plan.card()
            C["plan"] = card("🎯 Que faire aujourd" + chr(39) + "hui", pb)
        except Exception:
            pass
    if ok("priere"):
        try:
            import priere
            pb = priere.card()
            if pb:
                C["priere"] = card("🕌 Prière · Mosquée du Mirail", pb)
        except Exception:
            pass
    if ok("pourquoi") or ok("pourquoi_court"):
        try:
            import pourquoi
            pq = pourquoi.card(short=ok("pourquoi_court"))
            if pq:
                C["pourquoi"] = card("📰 Le marché en 2 phrases", pq)
        except Exception:
            pass
    if ok("cycle"):
        try:
            import cycle
            cb, ccol = cycle.card()
            if cb:
                C["cycle"] = card("🧭 Où en est le cycle", cb)
        except Exception:
            pass
    if ok("serveur"):
        try:
            down = [lbl for s, lbl in (("quantum-alpha", "Quantum Alpha"), ("alertes", "Alertes"), ("fastbots", "Bots rapides"), ("veille", "Veille")) if D.svc(s) != "active"]
            C["serveur"] = f'<div class=banner style="background:{R if down else G}">{"⚠️ À l" + chr(39) + "arrêt : " + ", ".join(down) if down else "✅ Tout tourne sur ton serveur"}</div>'
        except Exception:
            pass
    if ok("bilan"):
        try:
            import bilan
            wd = datetime.date.today().weekday()
            if wd in (6, 0):
                b = bilan.card()
                if b:
                    C["bilan"] = card("📊 Bilan de ta semaine", b, "#2fd08a")
        except Exception:
            pass
    if ok("brief"):
        try:
            import ia
            b = ia.brief_card()
            if b:
                C["brief"] = card("🤖 Le brief du jour", b + '<a href="/?t=marche" class=sub style="display:inline-block;margin-top:4px;color:var(--acc)">Poser une question →</a>', "#8b6cff")
        except Exception:
            pass
    if ok("marches"):
        try:
            d = moi.dca_hint()
            m = nexus.cached("markets", 120, nexus.markets)["data"] or []
            q = {x["sym"]: x for x in m if not x.get("err")}
            btc = nexus.cached("btc1", 120, lambda: nexus.get(nexus.BIN + "/api/v3/ticker/24hr?symbol=BTCUSDT"))["data"] or {}
            lines = []
            def row(key, name, price, chg, cur):
                pct = ("+" if chg >= 0 else "") + f"{chg:.1f}".replace(".", ",")
                return (f'<div class=mk data-k="{key}" data-v="{price}"><span><b>{name}</b><div class=sub>{money(price, cur, 0)}</div></span>'
                        f'{spark(series(key))}<span class="chip {"up" if chg >= 0 else "dn"}">{pct} %</span></div>')
            if btc:
                bchg = float(btc["priceChangePercent"])
                lines.append(row("BTC", "₿ Bitcoin", float(btc["lastPrice"]), bchg, "$"))
                C["mood"] = "<style>:root{--mood1:%s;--mood2:%s}</style>" % (("rgba(47,208,138,.20)", "rgba(90,169,255,.14)") if bchg >= 0 else ("rgba(255,92,108,.20)", "rgba(139,108,255,.14)"))
            for s_, n in (("^GSPC", "🇺🇸 S&P 500"), ("^FCHI", "🇫🇷 CAC 40"), ("GC=F", "🥇 Or")):
                if s_ in q:
                    lines.append(row(s_, n, q[s_]["price"], q[s_]["chg"] or 0, ""))
            col = {"g": G, "o": O, "b": B, "r": R}.get(d.get("col"), B)
            C["marches"] = card("📊 Les marchés en bref", gauge(d.get("fng")) + f'<div class=line>{esc(d.get("txt"))}</div>' + "".join(lines)
                                + (f'<div class=sub style="margin-top:6px">{esc(d.get("txt2"))}</div>' if d.get("txt2") else ""), col)
        except Exception:
            pass
    if ok("movers"):
        try:
            import movers
            mb = movers.card()
        except Exception as e:
            mb = f'<div class=sub>Tableau momentanément indisponible ({esc(type(e).__name__)}). Il revient tout seul dans quelques minutes.</div>'
        C["movers"] = card("🔥 Mouvements du marché", mb or '<div class=sub>CoinGecko ne répond pas pour l' + chr(39) + 'instant. Le tableau revient tout seul dans quelques minutes.</div>')
    if ok("afaire"):
        try:
            a = nexus.cached("actions", 120, actions.actions)["data"] or {"actions": []}
            L = a["actions"]
            icon = {"achat": "💰", "admin": "📅", "business": "🕌", "radar": "📊", "mail": "📧", "important": "📬", "facture": "🧾"}
            rows = "".join(f'<div class=line>{icon.get(x.get("type"), "📌")} {esc(x.get("title"))}'
                           f'{_due(x.get("in"))}</div>' for x in L[:4])
            more = f'<div class=sub>… et {len(L) - 4} autre(s)</div>' if len(L) > 4 else ""
            try:
                import plan
                pp = plan.plan()
                if pp.get("split"):
                    det = ", ".join(f"{s} {a} $" for s, a in pp["split"])
                    rows = (f'<div class=line style="background:rgba(47,208,138,.10);border-radius:10px;padding:8px 10px">💰 <b>DCA du jour sur Phantom : {pp["amount"]} $</b>'
                            f'<div class=sub>{det}</div><div style="margin-top:6px">{plan.buy_button(pp, True)}</div></div>') + rows
                    L = [None] + L
            except Exception:
                pass
            body = (rows + more if L else '<div class=line>🎉 Rien à faire pour l' + chr(39) + 'instant.</div>') + '<a class=btn href="/nexus" style="margin-top:10px">Tout voir et cocher</a>'
            C["afaire"] = card(f"✅ À faire ({len(L)})", body)
        except Exception:
            pass
    if ok("bonsplans"):
        try:
            import plus
            bp = plus.bons_plans_card()
            if bp:
                C["bonsplans"] = card("🎁 Bons plans d" + chr(39) + "hier", bp)
        except Exception:
            pass
    if ok("rdv"):
        try:
            today = datetime.date.today()
            ev = []
            for x in moi.load_wl():
                for c in x["cats"]:
                    dd = (datetime.date.fromisoformat(c["d"]) - today).days
                    if 0 <= dd <= 14:
                        ev.append((dd, c["t"]))
            ev.sort()
            if ev:
                C["rdv"] = card("📅 Cette semaine et la suivante", "".join(
                    f'<div class=kv><span>{esc(t)}</span><b>{"aujourd" + chr(39) + "hui" if dd == 0 else "demain" if dd == 1 else "J-" + str(dd)}</b></div>' for dd, t in ev[:5]))
        except Exception:
            pass
    if ok("bots"):
        try:
            ranking, qa = D.bots()
            if ranking:
                best, worst = ranking[0], ranking[-1]
                qa_line = ""
                if qa:
                    emo, txt, _ = D.REG.get(D.regime(), D.REG["chauffe"])
                    qa_line = f'<div class=kv><span>🧠 Quantum Alpha</span><span>{money(qa[1], "€", 2)} {D.pct(qa[1])}</span></div><div class=sub>{emo} {esc(txt)}</div>'
                C["bots"] = card("🤖 Mes bots (argent fictif)",
                                 f'<div class=kv><span>🥇 {esc(best[0])}</span><span>{money(best[1])} {D.pct(best[1])}</span></div>'
                                 f'<div class=kv><span>🐢 {esc(worst[0])}</span><span>{money(worst[1])} {D.pct(worst[1])}</span></div>{qa_line}'
                                 '<a class=btn href="/?t=trading" style="margin-top:10px">Voir le classement</a>')
        except Exception:
            pass
    if ok("pf"):
        try:
            v = pf_value()
            if v["total"]:
                C["pf"] = card("💼 Mon portefeuille", f'<div class=big>{money(v["total"], "$", 0)}</div><div class=line>Gain ou perte : {money(v["pnl"], "$", 0)} {pc(v["pnl_pct"])}</div>'
                               '<a class=btn href="/?t=pf" style="margin-top:6px">Voir le détail</a>')
            else:
                C["pf"] = card("💼 Mon portefeuille", '<div class=line>Il est encore vide. Ajoute tes positions pour voir ta valeur totale et tes gains.</div>'
                               '<a class=btn href="/?t=pf" style="margin-top:8px">➕ Ajouter mes positions</a>', B)
        except Exception:
            pass
    if ok("meteo"):
        try:
            w = meteo()
            if w:
                C["meteo"] = card("🌡️ Météo à Toulouse", f'<div class=line><b style="font-size:20px">{WMO.get(w["code"], "🌡️")} · {w["t"]:.0f} °C</b></div>'
                                  f'<div class=sub>Aujourd' + chr(39) + f'hui de {w["min"]:.0f} à {w["max"]:.0f} °C · risque de pluie {w["rain"]} %</div>')
        except Exception:
            pass
    return C


SECCSS = ("<style>.sec{display:flex;align-items:center;gap:10px;margin:22px 2px 10px;padding:10px 14px;border-radius:14px;"
          "background:linear-gradient(90deg,color-mix(in srgb,var(--c) 30%,transparent),transparent);border-left:6px solid var(--c);"
          "font-size:19px;font-weight:800;letter-spacing:.3px}"
          ".secw .card{border-left:4px solid var(--c)!important}</style>")


def _secs(C, layout):
    out = SECCSS
    for t, c, keys in layout:
        body = "".join(C.get(k, "") for k in keys)
        if body:
            out += (f'<div class=sec style="--c:{c}">{t}</div>' if t else "") + f'<div class=secw style="--c:{c}">{body}</div>'
    return out


def today_page():
    now = datetime.datetime.now()
    C = _blocks({"search", "tape", "plan", "priere", "pourquoi_court", "cycle", "serveur", "marches", "afaire", "pf", "brief", "bilan"})
    parts = [C.get("mood", ""), f'<h1>☀️ Bonjour Julien</h1><div class=sub style="margin:-6px 4px 10px">{JOURS[now.weekday()].capitalize()} {now.day} {MOIS[now.month - 1]} · <span id=clk>{now:%H:%M}</span></div>'
             '<script>(function(){function t(){var d=new Date(),e=document.getElementById("clk");if(e)e.textContent=("0"+d.getHours()).slice(-2)+":"+("0"+d.getMinutes()).slice(-2)}t();setInterval(t,15000)})()</script>', tabs("today")]
    try:
        import vie
        parts.append(vie.resume_block())
    except Exception:
        pass
    try:
        import qg2
        parts.append(qg2.coup_doeil())
    except Exception:
        pass
    parts.append(C.get("search", "") + C.get("tape", ""))
    parts.append(_secs(C, [("🕌 Ma journée", "#2fd08a", ["bilan", "priere", "afaire", "serveur"]),
                           ("💰 Mon argent", "#e0a030", ["plan", "pf"]),
                           ("📊 Le marché", "#5aa9ff", ["brief", "pourquoi", "cycle", "marches"])]))
    parts.append('<a class=histbtn href="/?t=marche" style="background:#4f9bd9">🔥 Voir le tableau du marché</a>')
    return D.shell("".join(parts), refresh=120)


def marche_page():
    C = _blocks({"search", "movers", "pourquoi", "marches", "cycle"})
    try:
        import alertes_prix
        al = alertes_prix.card()
        al = card("🔔 Mes alertes de prix", al, "#e0a030") if al else ""
    except Exception:
        al = ""
    try:
        import ia
        iac = card("🤖 Assistant marché", ia.card("marche", 1), "#8b6cff")
    except Exception:
        iac = ""
    parts = [C.get("mood", ""), '<h1>📊 Le marché</h1>', tabs("marche"), C.get("search", ""), iac, al,
             _secs(C, [("", "#5aa9ff", ["movers", "pourquoi", "marches", "cycle"])]),
             '<a class=histbtn href="/nexus" style="background:#4f9bd9">📊 Ouvrir Market Nexus</a>']
    return D.shell("".join(parts), refresh=180)


def plus_page():
    C = _blocks({"meteo", "rdv"})
    b = badges()
    tiles = [("biz", "🕌", "Business", "#2fd08a"), ("sante", "💪", "Santé", "#e0574c"), ("perso", "🏡", "Perso", "#e0a030"),
             ("trading", "📈", "Trading et bots", "#8b6cff")]
    grid = '<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:14px">' + "".join(
        f'<a href="/?t={k}" style="position:relative;display:flex;flex-direction:column;align-items:center;gap:6px;padding:18px 8px;border-radius:18px;'
        f'background:color-mix(in srgb,{c} 18%,#141c27);border:1px solid color-mix(in srgb,{c} 40%,transparent);color:#fff;text-decoration:none;font-weight:800">'
        f'<span style="font-size:30px">{i}</span>{t}{f"<span class=dot>{b[k]}</span>" if b.get(k) else ""}</a>' for k, i, t, c in tiles)
    grid += ('<a href="/nexus" style="grid-column:1/3;display:flex;justify-content:center;align-items:center;gap:8px;padding:14px;border-radius:18px;'
             'background:color-mix(in srgb,#4f9bd9 18%,#141c27);border:1px solid color-mix(in srgb,#4f9bd9 40%,transparent);color:#fff;text-decoration:none;font-weight:800">📊 Market Nexus</a></div>')
    link = ('<div class=card><div class=t>🔗 Adresse du site</div><div class=line id=qgurl style="word-break:break-all"></div>'
            '<a class=btn id=qgsaf target=_blank style="margin-top:6px">📲 Ouvrir dans Safari</a>'
            '<div class=sub style="margin-top:6px">Pour remettre l' + chr(39) + 'icône sur ton écran d' + chr(39) + 'accueil : ouvre dans Safari, bouton Partager, puis « Sur l' + chr(39) + 'écran d' + chr(39) + 'accueil ».</div>'
            '<script>var o=location.origin+"/";document.getElementById("qgurl").textContent=o;document.getElementById("qgsaf").href=o</script></div>')
    try:
        import bilan
        bc = bilan.card()
        bilan_c = card("📊 Bilan de la semaine", (bc or '<div class=sub>Ton premier bilan arrive dimanche vers 19 h 30, par notification et e-mail.</div>')
                       + '<form method=post action="/qg" style="margin-top:8px"><input type=hidden name=act value=bilannow>'
                       '<button class=btn style="padding:6px 10px;font-size:13px">🔄 Calculer maintenant</button></form>', "#2fd08a")
    except Exception:
        bilan_c = ""
    parts = ['<h1>☰ Plus</h1>', tabs("plus"), bilan_c, grid, C.get("meteo", ""), C.get("rdv", ""), link]
    return D.shell("".join(parts), refresh=600)


def radar_extra():
    """Baleines et bons plans, en bas de l'onglet Radar (pépites)."""
    C = _blocks({"baleines", "bonsplans"})
    return _secs(C, [("🐋 Baleines et bons plans", "#a26bff", ["baleines", "bonsplans"])])


def argent_extra():
    """Les bots, dans l'onglet Argent."""
    return _blocks({"bots"}).get("bots", "")


# ---------------- Portefeuille ----------------
IMPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "pf_import.json")


def pf_load():
    try:
        p = json.load(open(PF, encoding="utf-8"))
    except Exception:
        p = {"cash": [], "pos": []}
    return pf_import(p)


def pf_import(p):
    """Achats saisis pour toi depuis le chat (data/pf_import.json) : ajoutes une seule fois, tu peux ensuite les retirer."""
    try:
        imp = json.load(open(IMPORT, encoding="utf-8"))
    except Exception:
        return p
    done, changed = set(p.get("imported", [])), False
    for x in imp.get("pos", []):
        if x.get("id") and x["id"] not in done:
            p["pos"].append(x)
            done.add(x["id"])
            changed = True
    for c in imp.get("cash", []):
        k = "cash:" + c.get("id", c["label"])
        if k not in done:
            p["cash"] = [y for y in p["cash"] if y["label"] != c["label"]] + [{k2: c[k2] for k2 in ("label", "amount", "cur")}]
            done.add(k)
            changed = True
    if changed:
        p["imported"] = sorted(done)
        pf_save(p)
    return p


def pf_save(p):
    os.makedirs(DATA, exist_ok=True)
    json.dump(p, open(PF, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    nexus._cache.pop("pfv", None)


def eurusd():
    c = nexus.cached("eurusd", 600, lambda: moi._yahoo("EURUSD=X"))["data"]
    return c["p"] if c else 1.08


def quote(sym):
    sym = sym.strip().upper()
    if re.fullmatch(r"[A-Z0-9]{2,12}", sym):
        try:
            x = nexus.get(f"{nexus.BIN}/api/v3/ticker/24hr?symbol={sym}USDT")
            return {"p": float(x["lastPrice"]), "c1": float(x["priceChangePercent"]), "cur": "USD", "kind": "crypto"}
        except Exception:
            pass
    y = moi._yahoo(sym)
    return {"p": y["p"], "c1": y["c1"], "cur": y["cur"], "kind": "titre"}


def to_usd(x, cur, fx):
    """Tout le portefeuille est en dollars US (comme Phantom)."""
    if cur in ("USD", "USDT", "USDC", "$"):
        return x
    if cur == "GBp":
        return x / 100 * 1.17 * fx
    if cur == "CHF":
        return x * 1.13
    return x * fx          # EUR


to_eur = to_usd            # ancien nom garde pour compatibilite


PFH = os.path.join(DATA, "pf_hist.json")


def pf_snapshot():
    """Photo de la valeur du portefeuille : une valeur par jour (la dernière de la journée), pour la courbe."""
    v = pf_value()
    if not v.get("total"):
        return
    try:
        h = json.load(open(PFH))
    except Exception:
        h = {}
    h[datetime.date.today().isoformat()] = round(v["total"], 2)
    os.makedirs(DATA, exist_ok=True)
    json.dump(dict(sorted(h.items())[-730:]), open(PFH, "w"))


def pf_curve():
    try:
        h = sorted(json.load(open(PFH)).items())
    except Exception:
        h = []
    if len(h) < 2:
        return card("📈 Évolution du portefeuille", '<div class=sub>La courbe se remplit toute seule : une valeur par jour à partir d' + chr(39) + 'aujourd' + chr(39) + 'hui. Reviens dans quelques jours.</div>')
    vals = [v for _, v in h]
    lo, hi = min(vals), max(vals)
    r = (hi - lo) or 1
    W, H = 320, 110
    pts = " ".join(f"{i * W / (len(vals) - 1):.1f},{H - 6 - (v - lo) / r * (H - 12):.1f}" for i, v in enumerate(vals))
    up = vals[-1] >= vals[0]
    col = "#2fd08a" if up else "#ff5c6c"
    chg = (vals[-1] / vals[0] - 1) * 100 if vals[0] else 0
    d0 = datetime.date.fromisoformat(h[0][0])
    svg = (f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto"><polyline points="0,{H} {pts} {W},{H}" fill="{col}" opacity=".12" stroke=none />'
           f'<polyline points="{pts}" fill=none stroke="{col}" stroke-width=2.5 stroke-linejoin=round /></svg>')
    return card("📈 Évolution du portefeuille", svg + f'<div class=kv><span class=sub>Depuis le {d0:%d/%m} ({len(vals)} jours)</span>'
                f'<b style="color:{col}">{chg:+.1f} %</b></div>'.replace(".", ",", 1)
                + f'<div class=sub>Plus bas {money(lo, "$", 0)} · plus haut {money(hi, "$", 0)}</div>')


def pf_value():
    def f():
        p, fx = pf_load(), eurusd()
        rows, tot, cost = [], 0.0, 0.0
        for x in p["pos"]:
            try:
                q = nexus.cached("pfq:" + x["sym"], 120, lambda s=x["sym"]: quote(s))["data"]
            except Exception:
                q = None
            cur = (q or {}).get("cur") or x.get("cur", "EUR")
            val = to_usd(q["p"] * x["qty"], cur, fx) if q else None
            c = to_usd(x["price"] * x["qty"], x.get("cur") or cur, fx)
            rows.append(dict(x, q=q, val=val, cost=c, pnl=(val - c) if val is not None else None))
            if val is not None:
                tot += val
                cost += c
        cash = sum(to_usd(c["amount"], c.get("cur", "EUR"), fx) for c in p["cash"])
        return {"rows": rows, "cash": cash, "cash_list": p["cash"], "total": tot + cash, "invested": tot,
                "pnl": tot - cost, "pnl_pct": (tot / cost - 1) * 100 if cost else None, "fx": fx}
    return nexus.cached("pfv", 60, f)["data"]


def pf_page(msg=""):
    v = pf_value()
    parts = ['<h1>💼 Mon portefeuille</h1>', tabs("pf")]
    if msg:
        parts.append(f'<div class=banner style="background:{B}">{esc(msg)}</div>')
    parts.append(card("Valeur totale", f'<div class=big>{money(v["total"], "$", 0)}</div>'
                      f'<div class=kv><span>💵 Liquidités</span><b>{money(v["cash"], "$", 0)}</b></div>'
                      f'<div class=kv><span>📦 Placé</span><b>{money(v["invested"], "$", 0)}</b></div>'
                      f'<div class=kv><span>Gain ou perte latent</span><b>{money(v["pnl"], "$", 0)} {pc(v["pnl_pct"])}</b></div>'
                      f'<div class=sub style="margin-top:6px">Tout est en dollars US. Prix en direct (Binance, Yahoo). 1 € = {v["fx"]:.3f} $.</div>'))
    # répartition
    groups = {}
    for r in v["rows"]:
        if r["val"]:
            groups[r["env"]] = groups.get(r["env"], 0) + r["val"]
    if v["cash"]:
        groups["Liquidités"] = v["cash"]
    if v["total"]:
        cols = {"PEA": G, "CTO": B, "Crypto": O, "Liquidités": "#8b9bab"}
        bar = "".join(f'<i style="width:{g / v["total"] * 100:.1f}%;background:{cols.get(k, B)}"></i>' for k, g in groups.items())
        leg = "".join(f'<div class=kv><span><span style="color:{cols.get(k, B)}">●</span> {esc(k)}</span><span>{money(g, "$")} · {g / v["total"] * 100:.0f} %</span></div>' for k, g in groups.items())
        crypto = groups.get("Crypto", 0)
        stocks = groups.get("PEA", 0) + groups.get("CTO", 0)
        stress = crypto * 0.30 + stocks * 0.20
        parts.append(card("🧩 Répartition", f'<div class=bar>{bar}</div><div style="margin-top:8px">{leg}</div>'
                          f'<div class=line style="margin-top:8px">🧯 <b>Si la crypto perd 30 % et les actions 20 %</b> : tu perdrais environ <b class=dn>{money(stress, "$")}</b> '
                          f'({(stress / v["total"] * 100) if v["total"] else 0:.0f} % du total).</div>'))
    # positions
    if v["rows"]:
        rows = ""
        for r in v["rows"]:
            q = r["q"]
            rows += (f'<div class=kv><span><b>{esc(r["label"] or r["sym"])}</b> <span class=sub>{esc(r["env"])} · {r["qty"]:g} × {r["price"]:g} {esc(r.get("cur", ""))}</span>'
                     f'<br><span class=sub>{"jour " + pc(q["c1"]) if q else "cours indisponible"}</span></span>'
                     f'<span style="text-align:right">{money(r["val"], "$")}<br>{pc((r["pnl"] / r["cost"] * 100) if r["pnl"] is not None and r["cost"] else None)}'
                     f'<form method=post action="/pf" style="margin:4px 0 0"><input type=hidden name=act value=del><input type=hidden name=id value="{esc(r["id"])}">'
                     f'<button class=btn style="background:#3a2328;padding:4px 8px;font-size:12px">Retirer</button></form></span></div>')
        parts.append(card("📦 Mes positions", rows))
    else:
        parts.append(card("📦 Mes positions", '<div class=line>Aucune position pour l' + chr(39) + 'instant. Quand tu achètes quelque chose, ajoute-le ci-dessous : la page suivra son prix toute seule.</div>'))
    # formulaire ajout
    parts.append(card("➕ Ajouter un achat", '''<form method=post action="/pf"><input type=hidden name=act value=add>
<div class=f2><select name=env><option>Crypto</option><option>PEA</option><option>CTO</option></select>
<input name=sym placeholder="Symbole : BTC, SOL, AIR.PA, MSFT…" autocapitalize=characters required></div>
<div class=f2><input name=qty inputmode=decimal placeholder="Quantité" required><input name=price inputmode=decimal placeholder="Prix d'achat unitaire" required></div>
<div class=f2><select name=cur><option>USD</option><option>EUR</option></select><input name=label placeholder="Nom (facultatif)"></div>
<button class=btn>Ajouter</button></form>
<div class=sub style="margin-top:6px">Crypto : symbole seul (BTC, SOL, HYPE). Action ou ETF : symbole Yahoo (AIR.PA, ASML.AS, NVDA, PUST.PA).</div>'''))
    # liquidités
    cl = "".join(f'<div class=kv><span>{esc(c["label"])}</span><span>{money(c["amount"], esc(c.get("cur", "EUR")), 0)}'
                 f'<form method=post action="/pf" style="display:inline"><input type=hidden name=act value=delcash><input type=hidden name=label value="{esc(c["label"])}">'
                 f' <button class=btn style="background:#3a2328;padding:4px 8px;font-size:12px">×</button></form></span></div>' for c in v["cash_list"])
    parts.append(card("💵 Mes liquidités", (cl or '<div class=sub>Aucune liquidité saisie.</div>') + '''<form method=post action="/pf" style="margin-top:8px"><input type=hidden name=act value=cash>
<div class=f2><input name=label placeholder="Où : Phantom, Bourse Direct…" required><input name=amount inputmode=decimal placeholder="Montant" required></div>
<div class=f2><select name=cur><option>USD</option><option>EUR</option></select><button class=btn>Enregistrer</button></div></form>
<div class=sub>Les USDT/USDC comptent comme des dollars. Même nom = montant remplacé.</div>'''))
    parts.append('<div class=sub style="text-align:center;margin:14px">Tes données restent sur ton serveur. Information, pas un conseil.</div>')
    try:
        pf_snapshot()
        parts.insert(4 if msg else 3, pf_curve())
    except Exception:
        pass
    parts.append(argent_extra())
    return D.shell("".join(parts), refresh=300)


def pf_post(form):
    g = lambda k: (form.get(k, [""])[0] or "").strip()
    num = lambda k: float(g(k).replace(",", ".").replace(" ", ""))
    p = pf_load()
    act = g("act")
    if act == "add":
        sym = g("sym").upper()
        p["pos"].append({"id": f"{sym}-{int(time.time())}", "env": g("env") or "Crypto", "sym": sym, "label": g("label") or sym,
                         "qty": num("qty"), "price": num("price"), "cur": g("cur") or "USD", "date": datetime.date.today().isoformat()})
        msg = f"{sym} ajouté."
    elif act == "del":
        p["pos"] = [x for x in p["pos"] if x["id"] != g("id")]
        msg = "Position retirée."
    elif act == "cash":
        p["cash"] = [c for c in p["cash"] if c["label"] != g("label")] + [{"label": g("label"), "amount": num("amount"), "cur": g("cur") or "EUR"}]
        msg = "Liquidités enregistrées."
    elif act == "delcash":
        p["cash"] = [c for c in p["cash"] if c["label"] != g("label")]
        msg = "Liquidités retirées."
    else:
        return "Action inconnue."
    pf_save(p)
    return msg
