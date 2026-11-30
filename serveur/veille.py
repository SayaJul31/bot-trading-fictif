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


def push(title, msg, url="", prio="high"):
    """Notification sur le telephone via l'app ntfy (sujet secret dans ~/.ntfy_topic)."""
    try:
        topic = open(os.path.expanduser("~/.ntfy_topic")).read().strip()
    except Exception:
        return
    try:
        body = {"topic": topic, "title": title[:120], "message": msg[:400], "priority": 4 if prio == "high" else 3, "tags": ["bell"]}
        if url:
            body["click"] = url
        requests.post("https://ntfy.sh/", json=body, timeout=10)
    except Exception:
        pass


EXCH = [("Binance", "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&catalogId=48&pageNo=1&pageSize=15",
         "https://www.binance.com/en/support/announcement/"),
        ("Binance", "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&catalogId=161&pageNo=1&pageSize=10",
         "https://www.binance.com/en/support/announcement/"),
        ("OKX", "https://www.okx.com/api/v5/support/announcements?annType=announcements-new-listings", ""),
        ("OKX", "https://www.okx.com/api/v5/support/announcements?annType=announcements-delistings", ""),
        ("Bybit", "https://api.bybit.com/v5/announcements/index?locale=en-US&type=new_crypto&limit=15", ""),
        ("Bybit", "https://api.bybit.com/v5/announcements/index?locale=en-US&type=delistings&limit=10", ""),
        ("Upbit", "https://api-manager.upbit.com/api/v1/announcements?os=web&page=1&per_page=20&category=trade",
         "https://upbit.com/service_center/notice?id=")]


def _walk(o):
    if isinstance(o, dict):
        if o.get("title") and (o.get("url") or o.get("code") or o.get("id")):
            yield o
        for v in o.values():
            yield from _walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from _walk(v)


def my_tickers():
    try:
        p = os.path.expanduser("~/bot-trading-fictif/dashboard/wl.txt")
        return {l.split("|")[1].upper() for l in open(p, encoding="utf-8") if "|" in l}
    except Exception:
        return set()


def listings(seen, init):
    """Annonces officielles de cotation / retrait sur les grandes plateformes + nouvelles paires Coinbase."""
    out, mine = [], my_tickers()
    for ex, url, base in EXCH:
        try:
            j = requests.get(url, headers=UA, timeout=20).json()
        except Exception:
            continue
        for a in list(_walk(j))[:30]:
            t = text(str(a["title"]))
            k = f"lst:{ex}:{a.get('code') or a.get('url') or a.get('id')}"
            if k in seen:
                continue
            seen.add(k)
            if init:
                continue
            tl = t.lower()
            delist = bool(re.search(r"delist|remov|cessation|retrait|상장폐지|거래지원 종료", tl))
            if not delist and not re.search(r"list|launchpool|hodler|will add|support|trading|상장|거래지원|megadrop|launchpad|pre-market", tl):
                continue
            link = a.get("url") or (base + str(a.get("code") or a.get("id")))
            toks = set(re.findall(r"\b[A-Z0-9]{2,10}\b", t))
            star = " ⭐ dans ta liste" if toks & mine else ""
            out.append(dict(emoji="🗑️" if delist else "🆕", title=f"{ex} : {'retrait' if delist else 'nouvelle cotation'}{star}",
                            text=t[:200], url=link, src=ex.lower(), urgent=True))
    try:
        prods = {p["base_currency"] for p in requests.get("https://api.exchange.coinbase.com/products", headers=UA, timeout=20).json()}
        known = {k[7:] for k in seen if k.startswith("cbprod:")}
        for b in sorted(prods - known):
            seen.add("cbprod:" + b)
            if known and not init:
                out.append(dict(emoji="🆕", title="Coinbase : nouvelle crypto" + (" ⭐ dans ta liste" if b in mine else ""),
                                text=f"{b} vient d'apparaître sur Coinbase", url=f"https://www.coinbase.com/price/{b.lower()}", src="coinbase", urgent=True))
    except Exception:
        pass
    return out


MOIS = {"janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6, "juillet": 7, "août": 8, "aout": 8,
        "septembre": 9, "octobre": 10, "novembre": 11, "décembre": 12, "decembre": 12, "january": 1, "february": 2, "march": 3, "april": 4,
        "may": 5, "june": 6, "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
        "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7, "aug": 8, "sept": 9, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
SORTIES = os.path.join(DATA, "sorties.json")


def find_date(t):
    today = datetime.date.today()
    alt = "|".join(sorted(MOIS, key=len, reverse=True))
    pats = [r"\b(\d{1,2})(?:er)?\s+(" + alt + r")\b\.?(?:\s+(20\d\d))?", r"\b(" + alt + r")\b\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b(?:,?\s+(20\d\d))?"]
    for i, p in enumerate(pats):
        for m in re.finditer(p, t, re.I):
            g = m.groups()
            d, mo = (g[0], g[1]) if i == 0 else (g[1], g[0])
            try:
                y = int(g[2]) if g[2] else today.year
                dt = datetime.date(y, MOIS[mo.lower()], int(d))
                if dt < today and not g[2]:
                    dt = datetime.date(y + 1, dt.month, dt.day)
                if today <= dt <= today + datetime.timedelta(days=150):
                    return dt
            except Exception:
                continue
    return None


def add_sortie(kind, it):
    t = it["title"] + " " + it["desc"]
    if not re.search(r"release|sortie|launch|drop|available|disponible|raffle|tirage|en vente|arrive|débarque|lancement", t, re.I):
        return
    d = find_date(t)
    if not d:
        return
    try:
        cur = json.load(open(SORTIES))
    except Exception:
        cur = []
    if any(x["url"] == it["link"] for x in cur):
        return
    cur.append({"date": d.isoformat(), "kind": kind, "title": it["title"][:140], "url": it["link"], "src": it["src"]})
    today = datetime.date.today().isoformat()
    cur = sorted([x for x in cur if x["date"] >= today], key=lambda x: x["date"])[:80]
    json.dump(cur, open(SORTIES, "w"), ensure_ascii=False)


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
                    if cat in ("montre", "sneaker") and c:
                        add_sortie(cat, it)
                    if c and st["init"]:
                        emo, kind, urgent = c
                        new.append(dict(emoji=emo, title=kind, text=it["title"][:200], url=it["link"], src=it["src"], urgent=urgent))
        new += listings(seen, not st.get("lst_init"))
        st["lst_init"] = True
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
            for a in urgent[:5]:
                push(f"{a['emoji']} {a['title']}", a["text"], a["url"])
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
