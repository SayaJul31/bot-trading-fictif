"""📰 Pourquoi ça bouge : une à deux phrases simples (écrites chaque soir par la tâche planifiée « Pourquoi le marché bouge »),
plus les derniers titres de la presse crypto française (Cryptoast, Journal du Coin) récupérés en direct."""
import os, json, time, html, email.utils, urllib.request, re
import xml.etree.ElementTree as ET
import nexus, movers

esc = lambda s: html.escape(str(s or ""))
HERE = os.path.dirname(os.path.abspath(__file__))
FEEDS = [("Cryptoast", "https://cryptoast.fr/feed/"), ("Journal du Coin", "https://journalducoin.com/feed/")]
KEY = re.compile(r"bitcoin|btc|crypto|march|chute|baisse|hausse|rebond|krach|ethereum|liquidation|etf|fed|taux|nsa|quantique|ia\b", re.I)


def _rss():
    out = []
    for name, u in FEEDS:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            root = ET.fromstring(urllib.request.urlopen(req, timeout=15).read())
            for it in root.findall(".//item")[:15]:
                t = (it.findtext("title") or "").strip()
                try:
                    ts = email.utils.parsedate_to_datetime(it.findtext("pubDate")).timestamp()
                except Exception:
                    ts = 0
                if t and KEY.search(t) and time.time() - ts < 72 * 3600:
                    out.append({"t": t, "src": name, "url": it.findtext("link"), "ts": ts})
        except Exception:
            pass
    out.sort(key=lambda x: -x["ts"])
    return out[:4]


def explication():
    try:
        import actions          # lu en direct sur GitHub : la tache du soir met a jour sans redemarrage
        d = actions.raw_json("pourquoi.json") or json.load(open(os.path.join(HERE, "data", "pourquoi.json"), encoding="utf-8"))
        return d if d.get("text") else None
    except Exception:
        return None


def _first(t):
    """Garde seulement la première phrase (coupe au premier point ou point-virgule)."""
    t = (t or "").strip()
    cuts = [i for i in (t.find(". "), t.find(" ; ")) if 40 < i < len(t) - 5]
    if not cuts:
        return t
    i = min(cuts)
    return t[:i].rstrip(" ;.") + "."


def card(short=False):
    """Deux petits cadrans cote a cote : pourquoi ca bouge / ce qui arrive. Les titres de presse sont replies."""
    by = {x["s"]: x for x in movers.data()}
    b = by.get("BTC") or {}
    c24 = b.get("c24")
    e = explication() or {}
    why = e.get("text") or (f'Le Bitcoin {"monte" if (c24 or 0) >= 0 else "baisse"} de {abs(c24 or 0):.1f} % sur 24 h.'.replace(".", ",", 1) if c24 is not None else "")
    nxt = e.get("avenir") or "Pas d'événement majeur repéré pour les prochains jours."
    if short:
        why, nxt = _first(why), _first(nxt)
    box = lambda t, txt, col: (f'<div style="flex:1;min-width:150px;background:rgba(255,255,255,.04);border-left:3px solid {col};border-radius:10px;padding:8px 10px">'
                               f'<div class=sub style="margin-bottom:3px"><b>{t}</b></div><div style="font-size:14px;line-height:1.35">{esc(txt)}</div></div>')
    body = '<div style="display:flex;gap:8px;flex-wrap:wrap">' + box("💡 Pourquoi ça bouge", why, "#5aa9ff") + box("🔮 À venir", nxt, "#e0a030") + "</div>"
    if short:
        return body + '<a href="/?t=marche" class=sub style="display:inline-block;margin-top:6px;color:var(--acc)">Lire la suite et les titres →</a>'
    news = nexus.cached("rssfr", 900, _rss)["data"] or []
    if news:
        body += ('<details style="margin-top:6px"><summary class=sub>📰 Derniers titres</summary>' + "".join(
            f'<div class=line style="font-size:13px">• <a href="{esc(n["url"])}" target=_blank>{esc(n["t"])}</a> <span class=sub>({esc(n["src"])})</span></div>' for n in news) + "</details>")
    if e.get("updated"):
        body += f'<div class=sub style="margin-top:4px">Mis à jour le {esc(e["updated"][8:10])}/{esc(e["updated"][5:7])} à {esc(e["updated"][11:16])}. Ce qui est « à venir » peut faire bouger dans les deux sens : ce n' + chr(39) + 'est pas une prévision.</div>'
    return body
