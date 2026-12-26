#!/usr/bin/env python3
"""📬 Mailwatch : lit (en lecture seule) les mails d'alerte eBay, Catawiki, Chrono24, Vinted, Vestiaire,
Interencheres et Drouot toutes les 10 minutes, en extrait les annonces (titre, prix, lien) et les écrit dans
~/nexus-data/mail_items.json pour l'onglet Bons plans de Mon QG. Aucun crédit Claude, aucune IA.
Identifiants : ~/nexus-data/gmail_imap.txt (ligne 1 : adresse, ligne 2 : mot de passe d'application), chmod 600.
Ne marque rien comme lu (EXAMINE + BODY.PEEK), ne supprime rien, n'envoie rien."""
import os, re, json, time, base64, imaplib, email, unicodedata, traceback
from email.header import decode_header
from html.parser import HTMLParser
from urllib.parse import unquote

DATA = os.path.expanduser("~/nexus-data")
CRED = os.path.join(DATA, "gmail_imap.txt")
OUT = os.path.join(DATA, "mail_items.json")
STATE = os.path.join(DATA, "mailwatch_state.json")
STATUS = os.path.join(DATA, "mailwatch_status.json")
EVERY = 600            # secondes entre deux lectures
KEEP = 3 * 86400       # on garde 3 jours d'annonces
MAXN = 800
SENDERS = {"ebay": "eBay", "catawiki": "Catawiki", "chrono24": "Chrono24", "vinted": "Vinted",
           "vestiairecollective": "Vestiaire", "interencheres": "Interencheres", "drouot": "Drouot"}

ITEM_RE = [
    (re.compile(r"ebay\.[a-z.]+/itm/(?:[^/?#]*/)?(\d{9,})"), "eBay", lambda m: f"https://www.ebay.fr/itm/{m.group(1)}"),
    (re.compile(r"catawiki\.[a-z.]+/[^\s\"'<>]*?/l/(\d+)"), "Catawiki", lambda m: f"https://www.catawiki.com/fr/l/{m.group(1)}"),
    (re.compile(r"(https?://(?:www\.)?chrono24\.[a-z.]+/[^\s\"'<>?#]*--id\d+\.htm)"), "Chrono24", lambda m: m.group(1)),
    (re.compile(r"vinted\.[a-z.]+/items/(\d+)"), "Vinted", lambda m: f"https://www.vinted.fr/items/{m.group(1)}"),
    (re.compile(r"(https?://(?:[a-z]+\.)?vestiairecollective\.com/[^\s\"'<>?#]*-\d+\.shtml)"), "Vestiaire", lambda m: m.group(1)),
    (re.compile(r"(https?://(?:www\.)?interencheres\.com/[^\s\"'<>?#]*/(?:lot|vente)[^\s\"'<>?#]*)"), "Interencheres", lambda m: m.group(1)),
    (re.compile(r"(https?://(?:www\.)?drouot\.com/[^\s\"'<>?#]*/lot[^\s\"'<>?#]*)"), "Drouot", lambda m: m.group(1)),
]
PRICE_RE = re.compile(r"(?<![\d.,])((?:\d{1,3}(?:[ \u00a0\u202f.]\d{3})+|\d+)(?:,\d{1,2})?)\s*(?:EUR|€)|€\s*((?:\d{1,3}(?:[ \u00a0\u202f.,]\d{3})+|\d+)(?:[.,]\d{1,2})?)")
STOP = ("vous aimerez peut-etre aussi", "vous aimerez peut etre aussi", "recommande pour vous", "recommandations")
BAD = ("replica", "replique", "imitation", "factice", "boite vide", "boite seule", "coffret vide", "box only", "empty box",
       "pour pieces", "for parts", "hs ", "ne fonctionne pas", "not working", "style cartier", "type cartier", "facon",
       "zippo", "dunhill", "berluti", "delvaux")


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    s = s.replace("s.t.", "st").replace("st.", "st").replace("-", " ").replace("'", " ").replace("’", " ")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", s)).strip()


# 🎯 Pièces « must » du catalogue de Julien : (nom, mots obligatoires, bas, haut)
MUST = [
    ("Tissot PR 516", ["tissot", "pr 516"], 150, 350), ("Tissot Visodate", ["tissot", "visodate"], 150, 400),
    ("Lip Nautic-Ski", ["lip", "nautic"], 250, 650), ("Lip Mach 2000", ["lip", "mach 2000"], 150, 500),
    ("King Seiko", ["king seiko"], 350, 800), ("Seiko 5 automatique", ["seiko 5"], 80, 250),
    ("Hamilton Boulton", ["hamilton", "boulton"], 250, 700), ("Hamilton Thin-O-Matic", ["hamilton", "thin"], 250, 650),
    ("Longines Flagship", ["longines", "flagship"], 400, 1200), ("Longines Conquest", ["longines", "conquest"], 400, 1200),
    ("Omega De Ville", ["omega", "de ville"], 400, 1500), ("Omega Seamaster", ["omega", "seamaster"], 500, 1500),
    ("Omega Genève", ["omega", "geneve"], 350, 900), ("Zenith Elite", ["zenith", "elite"], 1200, 3000),
    ("Zenith automatique", ["zenith", "automat"], 500, 1500), ("Cartier Must de Tank", ["must", "tank"], 1000, 2500),
    ("Cartier Santos Galbée", ["santos", "galbee"], 1800, 4000), ("Cartier Tank Louis Cartier", ["tank louis"], 3500, 7000),
    ("Tudor Prince", ["tudor", "prince"], 1200, 2800), ("Jaeger-LeCoultre Reverso", ["reverso"], 3000, 6000),
    ("Jaeger-LeCoultre Memovox", ["memovox"], 1800, 4500), ("Rolex Datejust 36", ["rolex", "datejust"], 3500, 6500),
    ("Rolex Oyster Perpetual", ["rolex", "oyster perpetual"], 2500, 5000), ("Piaget ultra-plate en or", ["piaget", "or"], 2000, 5000),
    ("Briquet Cartier Santos", ["cartier", "santos", "briquet"], 200, 600), ("Briquet Cartier", ["cartier", "briquet"], 150, 500),
    ("S.T. Dupont Ligne 1", ["dupont", "ligne 1"], 100, 300), ("S.T. Dupont Ligne 2", ["dupont", "ligne 2"], 250, 650),
    ("S.T. Dupont Gatsby", ["dupont", "gatsby"], 150, 400), ("S.T. Dupont briquet de table", ["dupont", "briquet", "table"], 250, 800),
    ("Briquet Yves Saint Laurent", ["saint laurent", "briquet"], 50, 180), ("Briquet YSL", ["ysl", "briquet"], 50, 180),
    ("Briquet Givenchy", ["givenchy", "briquet"], 40, 150), ("Briquet Dior", ["dior", "briquet"], 60, 200),
    ("Montblanc Meisterstück 149", ["montblanc", "149"], 350, 700), ("Montblanc Meisterstück 146", ["montblanc", "146"], 200, 450),
    ("Montblanc Meisterstück 144", ["montblanc", "144"], 100, 250), ("Montblanc Noblesse", ["montblanc", "noblesse"], 80, 250),
    ("Montblanc Bohème", ["montblanc", "boheme"], 250, 600), ("Stylo Cartier Panthère", ["cartier", "stylo", "panthere"], 250, 650),
    ("Stylo Cartier Santos", ["cartier", "stylo", "santos"], 180, 450), ("Stylo Cartier", ["cartier", "stylo"], 120, 400),
    ("S.T. Dupont Olympio", ["olympio"], 200, 500), ("S.T. Dupont Classique (stylo)", ["dupont", "stylo", "classique"], 100, 300),
    ("Parker 75 Ciselé", ["parker", "75"], 100, 300), ("Waterman Edson", ["edson"], 400, 900),
    ("Montblanc étui à stylos", ["montblanc", "etui"], 50, 150), ("Montblanc encrier", ["montblanc", "encrier"], 30, 150),
    ("Cartier étui à briquet", ["cartier", "etui", "briquet"], 50, 150), ("Cartier sous-main", ["cartier", "sous main"], 150, 500),
    ("Cartier manchettes Trinity", ["trinity", "manchette"], 700, 1800), ("Gucci manchettes", ["gucci", "manchette"], 80, 250),
    ("Hermès pince à billets", ["hermes", "pince"], 150, 400), ("Cartier pince à billets", ["cartier", "pince"], 150, 350),
    ("Cartier lunettes Santos", ["cartier", "lunettes"], 350, 1200), ("Cartier ceinture Must", ["cartier", "ceinture"], 100, 300),
    ("Hermès porte-clés", ["hermes", "porte cle"], 100, 300), ("S.T. Dupont coupe-cigare", ["dupont", "coupe cigare"], 100, 300),
    ("Hermès vide-poches", ["hermes", "vide poche"], 120, 450), ("Hermès cendrier", ["hermes", "cendrier"], 150, 450),
    ("Cartier vide-poches", ["cartier", "vide poche"], 150, 400), ("Gucci cendrier", ["gucci", "cendrier"], 100, 300),
    ("Dior vide-poches", ["dior", "vide poche"], 80, 300), ("Versace cendrier", ["versace", "cendrier"], 80, 250),
    ("Bulgari cendrier", ["bulgari", "cendrier"], 60, 180), ("Bvlgari cendrier", ["bvlgari", "cendrier"], 60, 180),
    ("Tiffany coupelle argent", ["tiffany", "coupelle"], 100, 350), ("Cartier pendulette", ["cartier", "pendulette"], 300, 1200),
    ("Cartier horloge Panthère", ["cartier", "horloge"], 500, 1500), ("Hermès loupe", ["hermes", "loupe"], 150, 500),
    ("Gucci presse-papiers", ["gucci", "presse papier"], 100, 350), ("Tiffany coupe-papier", ["tiffany", "coupe papier"], 100, 300),
    ("Cartier coffret à bijoux", ["cartier", "coffret"], 100, 400), ("Hermès boîte porcelaine", ["hermes", "boite"], 150, 450),
    ("Louis Vuitton coffret à bijoux", ["vuitton", "coffret"], 800, 2500), ("Tiffany boîte argent", ["tiffany", "boite"], 200, 700),
    ("S.T. Dupont cave à cigares", ["dupont", "cave"], 300, 1200), ("Versace boîte Medusa", ["versace", "boite"], 100, 300),
    ("Hermès jeu de cartes", ["hermes", "cartes"], 80, 250), ("Gucci backgammon", ["gucci", "backgammon"], 300, 1000),
    ("Hermès décapsuleur", ["hermes", "decapsuleur"], 100, 350), ("Louis Vuitton étui à montres", ["vuitton", "etui", "montre"], 400, 1000),
    ("Cartier cadre photo", ["cartier", "cadre"], 150, 500), ("Longchamp portefeuille", ["longchamp", "portefeuille"], 40, 120),
    ("Longchamp porte-documents", ["longchamp", "porte document"], 60, 200), ("Cartier portefeuille Must", ["cartier", "portefeuille"], 80, 250),
    ("Celine pochette Macadam", ["celine", "macadam"], 100, 300), ("Yves Saint Laurent pochette", ["saint laurent", "pochette"], 100, 300),
    ("Prada portefeuille Saffiano", ["prada", "portefeuille"], 100, 300), ("Gucci pochette GG", ["gucci", "pochette"], 120, 350),
    ("Fendi pochette Zucca", ["fendi", "pochette"], 150, 400), ("Dior pochette Trotter", ["dior", "pochette"], 150, 400),
    ("Loewe pochette Anagram", ["loewe", "pochette"], 150, 400), ("Bottega Veneta Intrecciato", ["bottega"], 150, 400),
    ("Hermès porte-cartes", ["hermes", "porte carte"], 200, 500), ("Goyard Saint-Sulpice", ["goyard", "sulpice"], 250, 500),
    ("Chanel portefeuille", ["chanel", "portefeuille"], 250, 650), ("Prada sac de voyage", ["prada", "voyage"], 200, 600),
    ("Gucci sac de voyage", ["gucci", "voyage"], 300, 800), ("Louis Vuitton Keepall 45", ["keepall", "45"], 450, 950),
    ("Louis Vuitton Keepall 55", ["keepall", "55"], 500, 1100), ("Dior sac de voyage", ["dior", "voyage"], 350, 900),
    ("Goyard sac de voyage", ["goyard", "voyage"], 1200, 3500), ("Hermès Victoria", ["hermes", "victoria"], 1500, 4000),
]
WATCH_BRANDS = ("rolex", "omega", "tudor", "tissot", "longines", "zenith", "seiko", "credor", "universal geneve", "hamilton",
                "jaeger", "lecoultre", "patek", "audemars", "vacheron", "breitling", "iwc", "panerai", "lip ", "piaget", "breguet")


def tab_of(title, search):
    t = " " + norm(title) + " "
    if "pokemon" in t:
        return "pokemon"
    if re.search(r" (stylo|plume|bille|roller|fountain|pen|meisterstuck|porte mine|encrier|penna|penne|stilografica|waterman|parker) ", t):
        return "stylo"
    if re.search(r" (briquet|lighter|feuerzeug|accendino|accendini|mechero) ", t):
        return "briquet"
    if re.search(r" (sac|sacs|keepall|valise|bagage|voyage|porte document|sacoche|cabas|trolley|malle|duffle|weekender|speedy|neverfull|alma|noe|artois|saint louis|anjou|lady dior|saddle|birkin|kelly|evelyne|garden party|picotin|baguette|peekaboo|puzzle|arco|jodie|cassette|boy|timeless|jackie|dionysus|marmont|cleo|galleria|besace|tote|shopper|bandouliere|handbag|bag|portefeuille|porte cartes|porte carte|porte monnaie|pochette|clutch|wallet|cardholder|trousse|maroquinerie|minaudiere|vide poche cuir|borsa|borsello|portafoglio|portafogli|porta documenti|cartella|pochette|bolso|cartera) ", t):
        return "bag"
    if re.search(r" (montre|watch|orologio|orologi|reloj|chrono|chronographe|automatique|automatic|quartz|remontage|seamaster|constellation|datejust|submariner|reverso|tank|speedmaster) ", t):
        return "montre"
    s = " " + norm(search) + " "
    if any(b in t or b in s for b in WATCH_BRANDS) and not re.search(r" (bracelet|bague|collier|boucle|porte|ceinture|cravate|foulard) ", t):
        return "montre"
    return "acc"


def must_of(title, price):
    t = " " + norm(title) + " "
    for name, kws, lo, hi in MUST:
        if all((" " + k) in t for k in kws):
            if price is None or price > hi:
                return None
            return {"name": name, "lo": lo, "hi": hi, "good": price <= lo + (hi - lo) * 0.25}
    return None


class P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tok, self.href, self.skip, self.imgs = [], None, 0, []

    def handle_starttag(self, tag, a):
        if tag in ("style", "script"):
            self.skip += 1
        if tag == "a":
            self.href = dict(a).get("href")
        if tag == "img" and self.href:
            d = dict(a)
            src = d.get("src") or ""
            try:
                w = int(re.sub(r"\D", "", str(d.get("width") or "")) or 99)
            except ValueError:
                w = 99
            if src.startswith("https://") and w >= 40 and not re.search(r"(pixel|track|spacer|logo|icon|1x1|blank)", src, re.I):
                self.imgs.append((self.href, src))

    def handle_endtag(self, tag):
        if tag in ("style", "script"):
            self.skip = max(0, self.skip - 1)
        if tag == "a":
            self.href = None

    def handle_data(self, d):
        if self.skip:
            return
        d = re.sub(r"[\s͏‌ ]+", " ", d).strip()
        if d:
            self.tok.append((d, self.href))


def item_url(href):
    if not href:
        return None, None
    m = re.search(r"links\.vinted\.com/(?:e/)?t/([A-Za-z0-9_-]+)", href)
    if m:  # lien de suivi Vinted : l'adresse de l'annonce est encodée dedans
        b = m.group(1)
        t = base64.urlsafe_b64decode(b + "=" * (-len(b) % 4) if len(b) % 4 != 1 else b[:-1]).decode("utf-8", "ignore")
        m = re.match(r"https://www\.vinted\.[a-z.]+/(?:e/item\?id=|items/)(\d+)", t)
        return (f"https://www.vinted.fr/items/{m.group(1)}", "Vinted") if m else (None, None)
    h = unquote(unquote(href))
    for rx, src, mk in ITEM_RE:
        m = rx.search(h)
        if m:
            return mk(m), src
    return None, None


def parse_price(s):
    m = PRICE_RE.search(s)
    if not m:
        return None
    v = (m.group(1) or m.group(2) or "")
    v = re.sub(r"[   ]", "", v)
    if m.group(1):
        v = v.replace(".", "").replace(",", ".")
    else:
        v = v.replace(",", "") if re.search(r"\.\d{1,2}$", v) else v.replace(".", "").replace(",", ".")
    try:
        return float(v)
    except ValueError:
        return None


def extract_vc(p, search):
    """Mails Vestiaire Collective : liens de suivi opaques ; on lit marque, type, prix avant chaque « Achetez maintenant »."""
    toks, out = p.tok, []
    pics = [src for _, src in p.imgs if "vestiairecollective.com" in src and "/produit/" in src]
    n, sec = 0, search
    for i, (txt, href) in enumerate(toks):
        if i + 1 < len(toks) and re.match(r"^\d+ nouveau", norm(toks[i + 1][0])):
            sec = txt
        if not href or norm(txt) != "achetez maintenant" or i < 3:
            continue
        price = parse_price(toks[i - 1][0])
        if price is None:
            continue
        brand = toks[i - 3][0].replace("...", "").strip(" .")
        kind = toks[i - 2][0].replace("...", "").strip(" .")
        img = pics[n] if n < len(pics) else ""
        n += 1
        title = f"{brand} · {kind}".strip(" ·")
        if any(b in " " + norm(title) + " " for b in BAD):
            continue
        pid = re.search(r"/produit/(\d+)", img)
        out.append({"title": title, "price": price, "ptxt": toks[i - 1][0], "auction": False, "seller": "",
                    "src": "Vestiaire", "search": sec, "url": href, "img": img,
                    "key": ("vc" + pid.group(1)) if pid else href})
    return out


VCAT = (("montre", "montre"), ("stylo", "stylo"), ("papeterie", "stylo"), ("briquet", "briquet"), ("sac", "bag"), ("bagage", "bag"),
        ("portefeuille", "bag"), ("maroquinerie", "bag"), ("accessoire", "acc"), ("bijou", "acc"), ("ceinture", "acc"))


def extract_vinted(p):
    """Mails Vinted : nouvel article d'un vendeur suivi, baisse de prix d'un favori, offre d'un vendeur. Les reçus et messages sont ignorés."""
    head = " ".join(t for t, _ in p.tok[:8])
    n = norm(head)
    off = re.search(r"te propose d.acheter (.+?) à un prix plus bas", head)
    kind = ("offre du vendeur" if off else "prix baissé sur un favori" if "baisse" in n and "prix" in n
            else "nouvelle annonce" if "nouvel article" in n or "nouveaux articles" in n or "nouveautes" in n else "")
    if not kind:
        return []
    m = re.search(r"Nouveautés dans (.+?) pour", head)
    cat = norm(m.group(1)) if m else ""
    tab = next((v for k, v in VCAT if k in cat), None)
    pics, by, order = {}, {}, []
    for h, src in p.imgs:
        u, _ = item_url(h)
        if u:
            pics.setdefault(u, src)
    for t, h in p.tok:
        u, _ = item_url(h)
        if u:
            if u not in by:
                by[u] = []
                order.append(u)
            by[u].append(t)
    out = []
    for u in order:
        price = next((parse_price(t) for t in by[u] if parse_price(t) is not None), None)
        title = off.group(1) if off else next((t for t in by[u] if parse_price(t) is None and norm(t) not in ("acheter", "voir les annonces")), "")
        if title:
            out.append({"title": title, "price": price, "ptxt": "", "auction": False, "seller": "", "src": "Vinted",
                        "search": cat, "kind": kind, "cat_tab": tab, "url": u, "img": pics.get(u, "")})
    return out


def extract(html_body, sender, search):
    p = P()
    try:
        p.feed(html_body)
    except Exception:
        return []
    if sender == "vestiairecollective":
        return extract_vc(p, search)
    if sender == "vinted":
        return extract_vinted(p)
    toks, out, seen = p.tok, [], set()
    pics = {}
    for h, src in p.imgs:
        u, _ = item_url(h)
        if u and u not in pics:
            pics[u] = src
    for i, (txt, href) in enumerate(toks):
        if any(s in norm(txt) for s in STOP):
            break
        url, src = item_url(href)
        if not url or len(txt) < 8 or url in seen or parse_price(txt) is not None:
            continue
        price, auction, seller, ptxt = None, False, "", ""
        for txt2, href2 in toks[i + 1:i + 9]:
            u2, _ = item_url(href2)
            if u2 and u2 != url:
                break
            n2 = norm(txt2)
            if price is None:
                pv = parse_price(txt2)
                if pv is not None:
                    price, ptxt = pv, txt2
                    continue
            if "enchere" in n2 or "offre" in n2 and "en cours" in n2:
                auction = True
                ptxt += (" · " + txt2) if ptxt else txt2
            if n2 in ("particulier", "pro", "professionnel"):
                seller = txt2
        seen.add(url)
        title = txt.strip(" #").strip()
        if any(b in " " + norm(title) + " " for b in BAD):
            continue
        out.append({"title": title, "price": price, "ptxt": ptxt, "auction": auction or src in ("Catawiki", "Interencheres", "Drouot"),
                    "seller": seller, "src": src or SENDERS.get(sender, sender), "search": search, "url": url, "img": pics.get(url, "")})
    return out


def dec(h):
    try:
        return "".join((b.decode(c or "utf-8", "ignore") if isinstance(b, bytes) else b) for b, c in decode_header(h or ""))
    except Exception:
        return str(h or "")


def body_html(msg):
    parts = msg.walk() if msg.is_multipart() else [msg]
    html, text = "", ""
    for p in parts:
        ct = p.get_content_type()
        if ct not in ("text/html", "text/plain"):
            continue
        try:
            b = p.get_payload(decode=True).decode(p.get_content_charset() or "utf-8", "ignore")
        except Exception:
            continue
        if ct == "text/html":
            html += b
        else:
            text += b
    return html or "<pre>" + text + "</pre>"


def load(f, d):
    try:
        return json.load(open(f, encoding="utf-8"))
    except Exception:
        return d


def save(f, o):
    tmp = f + ".tmp"
    json.dump(o, open(tmp, "w", encoding="utf-8"), ensure_ascii=False)
    os.replace(tmp, f)


def run_once():
    user, pwd = [l.strip() for l in open(CRED, encoding="utf-8").read().splitlines()[:2]]
    st = load(STATE, {})
    items = load(OUT, {"items": {}}).get("items", {})
    M = imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=60)
    M.login(user, pwd.replace(" ", ""))
    try:
        typ, d = M.select("INBOX", readonly=True)
        uv = M.response("UIDVALIDITY")[1][0]
        uv = uv.decode() if isinstance(uv, bytes) else str(uv)
        last = int(st.get("last", 0)) if st.get("uv") == uv and st.get("v") == 4 else 0
        since = time.strftime("%d-%b-%Y", time.gmtime(time.time() - 2 * 86400))
        uids = set()
        for s in SENDERS:
            crit = f'(UID {last + 1}:* FROM "{s}")' if last else f'(SINCE {since} FROM "{s}")'
            typ, r = M.uid("search", None, crit)
            if typ == "OK" and r and r[0]:
                uids |= {int(x) for x in r[0].split() if int(x) > last}
        new, top = 0, last
        for u in sorted(uids)[-150:]:
            typ, r = M.uid("fetch", str(u), "(BODY.PEEK[])")
            if typ != "OK" or not r or not r[0]:
                continue
            msg = email.message_from_bytes(r[0][1])
            frm = norm(dec(msg.get("From")))
            sender = next((k for k in SENDERS if k in frm.replace(" ", "")), "")
            subj = dec(msg.get("Subject"))
            search = subj.split(" : ")[0].strip() if sender == "ebay" and " : " in subj else subj[:60]
            try:
                ts = email.utils.parsedate_to_datetime(msg.get("Date")).timestamp()
            except Exception:
                ts = time.time()
            for it in extract(body_html(msg), sender, search):
                k = it.get("key") or it["url"]
                if k in items and it.get("kind") and ts > items[k].get("t", 0):
                    items.pop(k)  # Vinted : le dernier prix reçu remplace l'ancien
                if k in items:
                    if it.get("img") and not items[k].get("img"):
                        items[k]["img"] = it["img"]
                    continue
                it["t"] = ts
                it["tab"] = it.pop("cat_tab", None) or tab_of(it["title"], search)
                it["must"] = must_of(it["title"], it["price"])
                items[k] = it
                new += 1
            top = max(top, u)
        st.update(uv=uv, last=top, v=4)
    finally:
        try:
            M.logout()
        except Exception:
            pass
    now = time.time()
    items = {k: v for k, v in items.items() if now - v.get("t", now) < KEEP}
    if len(items) > MAXN:
        items = dict(sorted(items.items(), key=lambda kv: -kv[1].get("t", 0))[:MAXN])
    save(OUT, {"updated": now, "items": items})
    save(STATE, st)
    return new, len(items)


def main():
    os.makedirs(DATA, exist_ok=True)
    while True:
        if not os.path.exists(CRED):
            save(STATUS, {"t": time.time(), "ok": False, "msg": "identifiants absents (lance le réglage)"})
            time.sleep(EVERY)
            continue
        try:
            new, n = run_once()
            save(STATUS, {"t": time.time(), "ok": True, "new": new, "n": n})
        except Exception as e:
            msg = str(e)
            if "AUTHENTICATIONFAILED" in msg or "Invalid credentials" in msg:
                msg = "mot de passe d'application refusé par Gmail"
            save(STATUS, {"t": time.time(), "ok": False, "msg": msg[:200]})
            with open(os.path.join(DATA, "mailwatch.log"), "a") as f:
                f.write(time.strftime("%d/%m %H:%M ") + traceback.format_exc()[-800:] + "\n")
        time.sleep(EVERY)


if __name__ == "__main__":
    import sys
    if "--once" in sys.argv:
        print(run_once())
    else:
        main()
