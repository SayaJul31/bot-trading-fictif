#!/usr/bin/env python3
"""Veille 24h/24 : vols pas chers depuis Toulouse, grosses promos sapes/montres,
sorties et raffles sneakers, montres en edition limitee. Alertes par e-mail + sur Mon QG."""
import os, re, json, time, html, smtplib, ssl, logging, datetime
import xml.etree.ElementTree as ET
from email.mime.text import MIMEText
import requests

ENV = os.path.expanduser("~/.alertes.env")
if os.path.exists(ENV):
    for line in open(ENV):
        if "=" in line:
            k, v = line.strip().split("=", 1)
            os.environ.setdefault(k, v)
GMAIL = os.environ.get("GMAIL_USER", "")
GPASS = os.environ.get("GMAIL_APP_PASSWORD", "").replace(" ", "")
DATA = os.path.expanduser("~/veille-data")
ALOG = os.path.expanduser("~/alertes-data/log.jsonl")
os.makedirs(DATA, exist_ok=True)
os.makedirs(os.path.dirname(ALOG), exist_ok=True)
SEEN = os.path.join(DATA, "seen.json")
ME = os.path.abspath(__file__)
BORN = os.path.getmtime(ME)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.info
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept": "application/rss+xml, application/xml, text/xml, */*"}

# ---------- sources ----------
FLIGHTS = ["https://www.secretflying.com/feed/", "https://www.secretflying.com/europe/feed/",
           "https://www.voyagespirates.fr/feed", "https://www.fly4free.com/feed/",
           "https://jacksflightclub.com/blog/rss.xml", "https://www.dealabs.com/rss/groupe/voyages"]
DEALS = ["https://www.dealabs.com/rss/hot", "https://www.dealabs.com/rss/groupe/mode-accessoires",
         "https://www.dealabs.com/rss/groupe/montres", "https://www.dealabs.com/rss/groupe/sneakers",
         "https://www.hotukdeals.com/rss/hot"]
SNEAKERS = ["https://www.sneakers-actus.fr/feed/", "https://sneakernews.com/feed/", "https://www.highsnobiety.com/feed/",
            "https://www.wearestreet.fr/feed/", "https://www.hypebeast.com/footwear/feed", "https://www.whentocop.fr/feed/"]
WATCHES = ["https://monochrome-watches.com/feed/", "https://www.fratellowatches.com/feed/", "https://www.hodinkee.com/articles/rss.xml",
           "https://www.ablogtowatch.com/feed/", "https://www.montres-de-luxe.com/xml/syndication.rss", "https://wornandwound.com/feed/"]

# ---------- filtres ----------
WATCH_OK = r"tissot|seiko|grand seiko|hamilton|longines|citizen|herbelin|\blip\b|baume|omega|tudor|rolex|oris|zenith|tag heuer|breitling|mido|certina|" \
           r"frederique constant|fr[ée]d[ée]rique constant|orient|rado|sinn|nomos|junghans|bell ?& ?ross|panerai|iwc|jaeger|cartier|blancpain|breguet|" \
           r"yema|baltic|doxa|\bball\b|tissot|glash[uü]tte|audemars|patek|vacheron|chopard|ulysse nardin|montblanc|alpina|edox|maurice lacroix|" \
           r"swatch|moonswatch|blancpain|squale|serica|formex|christopher ward|minase|credor|g-shock mr-g|kurono|norqain|bulova"
WATCH_BAD = r"lacoste|festina|guess|michael kors|fossil|tommy|hilfiger|hugo boss|\bboss\b|armani|daniel wellington|lotus|police|diesel|calvin klein|" \
            r"casio(?!.*mr-g)|smartwatch|apple watch|galaxy watch|garmin|amazfit|huawei|xiaomi|montre connect"
LIMITED = r"limit[ée]e?|limited|[ée]dition sp[ée]ciale|special edition|s[ée]rie limit|\bpieces?\b|exemplaires|numbered|num[ée]rot|boutique edition|exclusive"
SNEAK_BRANDS = r"nike|jordan|air max|dunk|new balance|\bnb ?\d|adidas|yeezy|asics|salomon|on running|hoka|puma|converse|vans|reebok|saucony|travis|off-white"
SNEAK_EVENT = r"raffle|tirage|release|sortie|drop|collab|\bx\b|restock|date de sortie|en vente|disponible|launch|first look|officiel|official|snkrs|exclusive|limited"
CLOTHES = r"nike|jordan|new balance|adidas|ralph lauren|lacoste|carhartt|stone island|the north face|tommy|levi|zalando|veepee|showroompriv|asos|jd sports|footlocker|courir|snipes"
CHEAP = r"\b[0-9]{2,3}\s?(?:€|eur)|\b1[0-4][0-9]\s?(?:€|eur)"
FROM_TLS = r"toulouse|\btls\b"


def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def fetch(url):
    try:
        r = requests.get(url, headers=UA, timeout=25)
        if r.status_code != 200:
            return []
        root = ET.fromstring(r.content)
    except Exception:
        return []
    out = []
    for it in root.iter():
        tag = it.tag.split("}")[-1]
        if tag not in ("item", "entry"):
            continue
        d = {c.tag.split("}")[-1]: c for c in it}
        title = text(d["title"].text if "title" in d else "")
        link = ""
        if "link" in d:
            link = d["link"].text or d["link"].get("href", "")
        desc = text((d.get("description") if "description" in d else d.get("summary", d.get("content"))).text
                    if any(k in d for k in ("description", "summary", "content")) else "")
        gid = (d["guid"].text if "guid" in d else d["id"].text if "id" in d else link) or title
        if title:
            out.append(dict(id=gid.strip(), title=title, link=(link or "").strip(), desc=desc[:400], src=url.split("/")[2]))
    return out


def pct_off(s):
    m = [int(x) for x in re.findall(r"-\s?(\d{2})\s?%", s)]
    return max(m) if m else 0


def classify(cat, it):
    t = (it["title"] + " " + it["desc"]).lower()
    tt = it["title"].lower()
    if cat == "vol":
        if re.search(FROM_TLS, t):
            err = re.search(r"error fare|erreur de prix|bug|mistake fare", t)
            return ("✈️", "Vol pas cher depuis Toulouse" + (" — ERREUR DE PRIX" if err else ""), bool(err))
        if re.search(r"error fare|erreur de prix|mistake fare", t) and re.search(r"france|paris|europe|bordeaux|barcelon|marseille", t):
            return ("✈️", "Erreur de prix (départ France/Europe)", True)
    elif cat == "montre":
        if re.search(WATCH_OK, t) and not re.search(WATCH_BAD, tt) and re.search(LIMITED, t):
            return ("⌚", "Montre en édition limitée", False)
    elif cat == "sneaker":
        if re.search(SNEAK_BRANDS, tt) and re.search(SNEAK_EVENT, t):
            urgent = bool(re.search(r"raffle|tirage", t))
            return ("👟", "Raffle sneakers ouverte" if urgent else "Sortie / collab sneakers", urgent)
    elif cat == "deal":
        off = pct_off(t)
        if re.search(WATCH_OK, t) and not re.search(WATCH_BAD, tt) and (off >= 30 or "montre" in t or "watch" in t):
            return ("⌚", f"Promo montre{f' -{off}%' if off else ''}", off >= 50)
        if re.search(SNEAK_BRANDS + "|" + CLOTHES, tt) and not re.search(r"lacoste", tt) and off >= 40:
            return ("👕", f"Grosse promo sapes -{off}%", off >= 60)
        if re.search(r"vol|flight|avion|billet", tt) and re.search(FROM_TLS, t):
            return ("✈️", "Bon plan vol depuis Toulouse", False)
    return None


def send(subject, items):
    if not (GMAIL and GPASS):
        return
    rows = "".join(
        f'<div style="background:#fff;border-left:6px solid {"#e0574c" if a["urgent"] else "#4f9bd9"};border-radius:10px;padding:12px;margin:10px 0">'
        f'<div style="font-weight:700;font-size:16px">{a["emoji"]} {html.escape(a["title"])}</div>'
        f'<div style="margin:4px 0">{html.escape(a["text"])}</div>'
        f'<a href="{html.escape(a["url"])}" style="color:#2a6fb0;font-weight:700">Voir l\'offre →</a>'
        f' <span style="color:#888;font-size:12px">· {html.escape(a["src"])}</span></div>' for a in items)
    body = (f'<div style="font-family:-apple-system,Arial;background:#f3f6f9;padding:16px">'
            f'<div style="background:linear-gradient(90deg,#ff7a59,#ffb347);color:#fff;border-radius:14px;padding:14px 16px;font-size:19px;font-weight:800">'
            f'{html.escape(subject)}</div>{rows}'
            f'<div style="color:#888;font-size:12px;margin-top:12px">Envoye par ton serveur Oracle · veille vols, promos, sneakers et montres</div></div>')
    msg = MIMEText(body, "html", "utf-8")
    msg["Subject"], msg["From"], msg["To"] = subject, GMAIL, GMAIL
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context(), timeout=30) as s:
            s.login(GMAIL, GPASS)
            s.send_message(msg)
        log(f"mail envoye : {subject} ({len(items)})")
    except Exception as e:
        log(f"mail KO {e!r}")


def to_board(a):
    try:
        with open(ALOG, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(kind="alerte" if a["urgent"] else "info", emoji=a["emoji"], title=a["title"],
                                     text=a["text"], url=a["url"], t=time.time(), urgent=a["urgent"]), ensure_ascii=False) + "\n")
    except Exception:
        pass


def main():
    st = json.load(open(SEEN)) if os.path.exists(SEEN) else {"seen": [], "pending": [], "last": 0, "init": False}
    seen = set(st["seen"])
    groups = [("vol", FLIGHTS), ("deal", DEALS), ("sneaker", SNEAKERS), ("montre", WATCHES)]
    while True:
        new, nfeeds = [], 0
        for cat, urls in groups:
            for u in urls:
                items = fetch(u)
                nfeeds += bool(items)
                for it in items:
                    if it["id"] in seen:
                        continue
                    seen.add(it["id"])
                    c = classify(cat, it)
                    if c and st["init"]:
                        emo, kind, urgent = c
                        new.append(dict(emoji=emo, title=kind, text=it["title"][:200], url=it["link"], src=it["src"], urgent=urgent))
        log(f"{nfeeds} sources lues, {len(new)} nouveautes")
        if not st["init"]:
            st["init"] = True
            send("🛰️ Veille vols, promos, sneakers et montres démarrée", [dict(
                emoji="✅", title="Ta veille tourne sur le serveur", text=f"{nfeeds} sources lues toutes les 15 minutes. "
                "Les erreurs de prix et les raffles arrivent tout de suite, le reste regroupé toutes les 3 h.",
                url="https://github.com/SayaJul31/bot-trading-fictif", src="serveur", urgent=False)])
        for a in new:
            to_board(a)
        urgent = [a for a in new if a["urgent"]]
        if urgent:
            send(f"🚨 {urgent[0]['title']} — {datetime.datetime.now():%d/%m %Hh%M}", urgent)
        st["pending"] += [a for a in new if not a["urgent"]]
        st["pending"] = st["pending"][-60:]
        if st["pending"] and time.time() - st["last"] > 3 * 3600:
            p = st["pending"]
            cats = sorted({a["emoji"] for a in p})
            send(f"🛍️ Veille {' '.join(cats)} : {len(p)} nouveauté{'s' if len(p) > 1 else ''} — {datetime.datetime.now():%d/%m %Hh%M}", p)
            st["pending"], st["last"] = [], time.time()
        st["seen"] = list(seen)[-6000:]
        json.dump(st, open(SEEN, "w"))
        for _ in range(15):
            time.sleep(60)
            if os.path.getmtime(ME) != BORN:
                log("nouvelle version, redemarrage")
                raise SystemExit(0)


if __name__ == "__main__":
    main()
