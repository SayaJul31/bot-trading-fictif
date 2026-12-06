"""☪️ Filtre charia indicatif : signale les cryptos dont le modele repose probablement sur l'interet (riba),
le jeu de hasard (maysir) ou la speculation a levier (gharar). Ce n'est PAS une fatwa : liste construite a partir
des categories CoinGecko + une liste manuelle. Pour un avis sur, verifier aupres d'un savant ou d'un service
specialise (ex. Islamicly, Shariyah Review Bureau)."""
import os, json, time, threading
import nexus

H = os.path.expanduser("~/nexus-data/sharia.json")
# categorie CoinGecko -> (niveau, raison) ; niveau "x" = non conforme probable, "w" = douteux / avis partages
CATS = {
    "lending-borrowing": ("x", "prêt à intérêt (riba)"),
    "tokenized-private-credit": ("x", "crédit tokenisé à intérêt (riba)"),
    "tokenized-credit": ("x", "crédit tokenisé à intérêt (riba)"),
    "tokenized-treasuries": ("x", "obligations d'État à intérêt (riba)"),
    "us-treasury-backed-stablecoin": ("x", "adossé à des obligations à intérêt (riba)"),
    "yield-bearing-stablecoins": ("x", "stablecoin qui verse un intérêt (riba)"),
    "gambling": ("x", "jeux d'argent (maysir)"),
    "leveraged-token": ("x", "levier et dette (riba, gharar)"),
    "synthetic-dollar": ("w", "rendement issu de financement/levier, avis partagés"),
    "yield-tokenization": ("w", "échange de rendements futurs, avis partagés"),
    "decentralized-perpetuals": ("w", "plateforme de contrats à levier (gharar), avis partagés"),
    "decentralized-derivatives": ("w", "produits dérivés (gharar), avis partagés"),
    "prediction-markets": ("w", "paris sur des événements (maysir), avis partagés"),
    "meme-token": ("w", "pure spéculation sans utilité (gharar), avis partagés"),
}
MANUAL = {  # projets connus, en plus des categories
    "ONDO": ("x", "obligations et crédit tokenisés à intérêt (riba)"),
    "AAVE": ("x", "prêt à intérêt (riba)"), "COMP": ("x", "prêt à intérêt (riba)"), "MORPHO": ("x", "prêt à intérêt (riba)"),
    "SKY": ("x", "crédit et taux d'épargne (riba)"), "MKR": ("x", "crédit et taux d'épargne (riba)"),
    "SYRUP": ("x", "crédit institutionnel à intérêt (riba)"), "CFG": ("x", "crédit tokenisé (riba)"), "GFI": ("x", "crédit à intérêt (riba)"),
    "JST": ("x", "prêt à intérêt (riba)"), "XVS": ("x", "prêt à intérêt (riba)"), "KMNO": ("x", "prêt à intérêt (riba)"),
    "ENA": ("w", "dollar synthétique rémunéré par le financement des contrats à levier, avis partagés"),
    "PENDLE": ("w", "échange de rendements futurs, avis partagés"),
    "HYPE": ("w", "plateforme de contrats à levier (gharar), le token lui-même est débattu"),
    "DYDX": ("w", "plateforme de contrats à levier (gharar), avis partagés"),
    "GMX": ("w", "plateforme de contrats à levier (gharar), avis partagés"),
}
_data = {"at": 0, "m": {}}
_lock = threading.Lock()


def _load():
    try:
        return json.load(open(H))
    except Exception:
        return {"at": 0, "m": {}}


def refresh():
    m = {}
    for cat, (lv, why) in CATS.items():
        try:
            for page in (1, 2):
                j = nexus.get(f"https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&category={cat}&per_page=250&page={page}", timeout=25)
                for x in j:
                    s = (x.get("symbol") or "").upper()
                    old = m.get(s)
                    if not old or (old[0] == "w" and lv == "x"):
                        m[s] = (lv, why)
                if len(j) < 250:
                    break
                time.sleep(8)
        except Exception:
            pass
        time.sleep(8)
    for s, v in MANUAL.items():
        m[s] = v
    for s in ("BTC", "ETH", "SOL"):      # garde-fou : jamais signales par erreur de categorie
        m.pop(s, None)
    d = {"at": time.time(), "m": m}
    os.makedirs(os.path.dirname(H), exist_ok=True)
    json.dump(d, open(H, "w"), ensure_ascii=False)
    with _lock:
        _data.update(d)


def flag(sym):
    """('x'|'w', raison) ou None."""
    if not _data["m"]:
        with _lock:
            _data.update(_load())
    s = (sym or "").upper()
    return _data["m"].get(s) or MANUAL.get(s)


def badge(sym):
    f = flag(sym)
    if not f:
        return ""
    lv, why = f
    if lv == "x":
        return f' <span title="{why}" style="background:#5a1f26;color:#ffb3b3;border-radius:6px;padding:1px 6px;font-size:11px;font-weight:700">⛔ non halal ?</span>'
    return f' <span title="{why}" style="background:#4a3a12;color:#ffd78a;border-radius:6px;padding:1px 6px;font-size:11px;font-weight:700">⚠️ charia ?</span>'


def note(sym):
    f = flag(sym)
    return f"{'⛔' if f[0] == 'x' else '⚠️'} Charia : {f[1]}" if f else ""


def loop():
    time.sleep(240)
    while True:
        try:
            if time.time() - _load().get("at", 0) > 3 * 86400:
                refresh()
        except Exception:
            pass
        time.sleep(6 * 3600)
