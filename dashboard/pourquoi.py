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


def card():
    by = {x["s"]: x for x in movers.data()}
    b = by.get("BTC") or {}
    c24 = b.get("c24")
    if c24 is None:
        return ""
    sens = "monte" if c24 >= 1.5 else "baisse" if c24 <= -1.5 else "est stable"
    f = movers.fng()
    head = f'Le Bitcoin {sens} ({c24:+.1f} % sur 24 h, {(b.get("c7") or 0):+.1f} % sur 7 jours)'.replace(".", ",")
    head += f", peur à {f}/100." if f is not None else "."
    e = explication()
    body = f'<div class=line><b>{esc(head)}</b></div>'
    if e:
        body += f'<div class=line style="font-size:15px;margin-top:4px">💡 {esc(e["text"])}</div><div class=sub>Explication du {esc((e.get("updated") or "")[:10])}</div>'
    news = nexus.cached("rssfr", 900, _rss)["data"] or []
    if news:
        body += '<div class=sub style="margin:8px 0 2px">📰 Derniers titres</div>' + "".join(
            f'<div class=line style="font-size:13px">• <a href="{esc(n["url"])}" target=_blank>{esc(n["t"])}</a> <span class=sub>({esc(n["src"])})</span></div>' for n in news)
    return body
