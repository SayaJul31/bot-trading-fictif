"""🧭 Narratifs : où va l'argent ? Taille (capitalisation), élan (variations), activité réelle (frais payés par les
utilisateurs, DefiLlama) et cryptos très attendues (export de la tâche Radar). Information, pas un conseil."""
import os, json, time, datetime, html
import nexus

esc = lambda s: html.escape(str(s or ""))
HIST = os.path.expanduser("~/nexus-data/narr_hist.json")
HERE = os.path.dirname(os.path.abspath(__file__))
# (nom, categorie CoinGecko, categories DefiLlama des frais, note charia)
N = [
    ("🤖 Intelligence artificielle", "artificial-intelligence", ["AI Agents"], ""),
    ("🏦 Actifs réels tokenisés (RWA)", "real-world-assets-rwa", ["RWA"], "w"),
    ("📈 Perps décentralisés", "decentralized-perpetuals", ["Derivatives"], "w"),
    ("🔄 Échanges décentralisés (DEX)", "decentralized-exchange", ["Dexs", "DEX Aggregator"], ""),
    ("🏛️ Prêt / emprunt", "lending-borrowing", ["Lending", "CDP"], "x"),
    ("🔮 Marchés prédictifs", "prediction-markets", ["Prediction Market"], "w"),
    ("🕵️ Vie privée", "privacy-coins", ["Privacy"], ""),
    ("📡 DePIN (réseaux physiques)", "depin", [], ""),
    ("🐸 Memecoins", "meme-token", ["Launchpad"], "w"),
    ("🧪 Zero-knowledge (ZK)", "zero-knowledge-zk", [], ""),
    ("🔗 Oracles", "oracle", ["Oracle"], ""),
    ("💧 Staking liquide", "liquid-staking", ["Liquid Staking"], ""),
    ("🎮 Jeux vidéo", "gaming", ["Gaming"], ""),
    ("🧱 Layer 2", "layer-2", [], ""),
    ("⚛️ Résistant au quantique", "quantum-resistant", [], ""),
    ("💵 Stablecoins", "stablecoins", [], ""),
]


def _cats():
    j = nexus.get("https://api.coingecko.com/api/v3/coins/categories", timeout=25)
    return {c["id"]: c for c in j}


def _fees():
    j = nexus.get("https://api.llama.fi/overview/fees?excludeTotalDataChart=true&excludeTotalDataChartBreakdown=true", timeout=40)
    out = {}
    for p in j.get("protocols", []):
        c = p.get("category")
        o = out.setdefault(c, [0.0, 0.0])
        o[0] += p.get("total30d") or 0
        o[1] += p.get("total60dto30d") or 0
    return out


def _hist_add(cats):
    try:
        h = json.load(open(HIST))
    except Exception:
        h = {}
    day = datetime.date.today().isoformat()
    if day not in h:
        h[day] = {cid: (cats.get(cid) or {}).get("market_cap") or 0 for _, cid, _, _ in N}
        h = dict(sorted(h.items())[-120:])
        os.makedirs(os.path.dirname(HIST), exist_ok=True)
        json.dump(h, open(HIST, "w"))
    return h


def _chg(h, cid, days, now):
    d = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
    old = [v.get(cid) for k, v in h.items() if k <= d and v.get(cid)]
    return (now / old[-1] - 1) * 100 if old and now else None


def data():
    def f():
        cats = _cats()
        try:
            fees = nexus.cached("llamafees", 6 * 3600, _fees)["data"] or {}
        except Exception:
            fees = {}
        h = _hist_add(cats)
        rows = []
        for name, cid, fc, sh in N:
            c = cats.get(cid) or {}
            mc = c.get("market_cap") or 0
            f30 = sum((fees.get(k) or [0, 0])[0] for k in fc)
            f60 = sum((fees.get(k) or [0, 0])[1] for k in fc)
            fg = (f30 / f60 - 1) * 100 if f60 > 1e5 else None
            pf = mc / (f30 * 12) if f30 > 1e5 and mc else None
            act = (c.get("volume_24h") or 0) / mc * 100 if mc else None
            c7, c30 = _chg(h, cid, 7, mc), _chg(h, cid, 30, mc)
            # elan : croissance des frais (usage reel) + variation de la capitalisation + activite
            score = (max(-30, min(60, fg)) if fg is not None else 0) * 0.6 + (c30 if c30 is not None else c7 if c7 is not None else max(-10, min(10, c.get("market_cap_change_24h") or 0)) * 0.3) * 0.4
            rows.append(dict(name=name, id=cid, mc=mc, c24=c.get("market_cap_change_24h"), c7=c7, c30=c30, f30=f30, fg=fg, pf=pf, act=act,
                             top=c.get("top_3_coins_id") or [], sh=sh, score=score))
        rows.sort(key=lambda r: -r["score"])
        return rows
    return nexus.cached("narratifs", 3600, f)["data"] or []


def _m(x):
    if not x:
        return "-"
    return f"{x / 1e9:.1f} Md$".replace(".", ",") if x >= 1e9 else f"{x / 1e6:.0f} M$"


def _p(x):
    if x is None:
        return '<span class=sub>-</span>'
    return f'<span class={"up" if x >= 0 else "dn"}>{x:+.0f} %</span>'


def attendus():
    try:
        import actions
        return actions.raw_json("attendus.json") or json.load(open(os.path.join(HERE, "data", "attendus.json"), encoding="utf-8"))
    except Exception:
        return {}


def card():
    rows = data()
    if not rows:
        return '<div class=card><div class=t>🧭 Narratifs</div><div class=sub>Données en cours de chargement.</div></div>'
    out = ""
    for i, r in enumerate(rows):
        hot = "🔥" if (r["fg"] or 0) >= 20 else ""
        shb = (' <span style="background:#5a1f26;color:#ffb3b3;border-radius:6px;padding:1px 6px;font-size:11px">⛔ charia</span>' if r["sh"] == "x"
               else ' <span style="background:#4a3a12;color:#ffd78a;border-radius:6px;padding:1px 6px;font-size:11px">⚠️ charia ?</span>' if r["sh"] == "w" else "")
        fees = (f'frais 30 j {_m(r["f30"])} ({_p(r["fg"])} vs mois d' + chr(39) + 'avant)') if r["f30"] > 1e5 else "pas de frais mesurés"
        pf = ""
        out += (f'<div style="padding:8px 0;border-bottom:1px solid rgba(255,255,255,.06)"><div class=kv><span><b>{i + 1}. {esc(r["name"])}</b> {hot}{shb}</span>'
                f'<span><b>{_m(r["mc"])}</b></span></div>'
                f'<div class=sub>24 h {_p(r["c24"])} · 7 j {_p(r["c7"])} · 30 j {_p(r["c30"])} · {fees}{pf}</div>'
                f'<div class=sub>Leaders : {esc(", ".join(t.replace("-", " ") for t in r["top"][:3]))}</div></div>')
    body = ('<div class=sub style="margin-bottom:6px">Classés par élan : l' + chr(39) + 'usage réel (les frais que les utilisateurs paient, comme un chiffre d' + chr(39) + 'affaires) '
            'qui grandit compte plus que le prix. 🔥 = frais en hausse de plus de 20 % sur un mois. '
            'Les variations 7 et 30 jours se remplissent au fil des jours.</div>' + out)
    html_ = '<div class=card><div class=t>🧭 Narratifs : où va l' + chr(39) + 'argent</div>' + body + '</div>'
    a = attendus()
    items = a.get("items") or []
    if items:
        rows_ = "".join(
            f'<div style="padding:7px 0;border-bottom:1px solid rgba(255,255,255,.06)"><div class=kv><span><b>{esc(x.get("name"))}</b>'
            f'{" <span class=sub>(" + esc(x.get("sym")) + ")</span>" if x.get("sym") else ""}</span><span class=sub>{esc(x.get("when") or "")}</span></div>'
            f'<div class=sub>{esc(x.get("narratif") or "")} · levée {esc(x.get("raised") or "?")} · {esc(x.get("investors") or "")}</div>'
            f'<div class=sub>{esc(x.get("why") or "")}{(" · " + ("⛔ " if x.get("sharia") == "x" else "⚠️ ") + "charia : " + esc(x.get("sharia_why") or "")) if x.get("sharia") in ("x", "w") else ""}</div></div>'
            for x in items[:10])
        html_ += (f'<div class=card><div class=t>🚀 Cryptos très attendues</div><div class=sub style="margin-bottom:6px">Projets pas encore cotés ou tout juste sortis, '
                  f'soutenus par de gros investisseurs. Mise à jour par la tâche Radar ({esc(a.get("updated", "")[:10])}). '
                  'Attention : beaucoup chutent après leur sortie, à cause des tokens débloqués par les investisseurs.</div>{rows_}</div>')
    return html_
