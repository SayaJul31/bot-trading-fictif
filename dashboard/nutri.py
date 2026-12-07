"""🍽️ Calcul des calories à partir d'une phrase (« 1 crêpe banane beurre de cacahuète ») : table d'aliments courants,
portions habituelles, calcul kcal + protéines + lipides + glucides. Valeurs moyennes (type Ciqual), arrondies."""
import re, unicodedata

# nom : (synonymes, portion affichée, grammes par portion, kcal, prot, lip, gluc pour 100 g)
F = {
    "crepe": (["crepe", "crepes"], "1 crêpe", 60, 220, 6, 7, 33),
    "galette": (["galette", "galette sarrasin", "galette de sarrasin", "galette bretonne"], "1 galette", 70, 160, 5, 1.5, 30),
    "pancake": (["pancake", "pancakes"], "1 pancake", 50, 230, 6, 9, 30),
    "gaufre": (["gaufre"], "1 gaufre", 60, 290, 7, 12, 38),
    "banane": (["banane"], "1 banane", 120, 90, 1.1, 0.3, 20),
    "pomme": (["pomme"], "1 pomme", 150, 52, 0.3, 0.2, 12),
    "orange": (["orange", "clementine", "mandarine"], "1 fruit", 130, 47, 1, 0.1, 9),
    "kiwi": (["kiwi"], "1 kiwi", 75, 60, 1, 0.5, 12),
    "fraise": (["fraise", "fruits rouges", "myrtille", "framboise"], "1 bol", 150, 35, 0.8, 0.4, 7),
    "raisin": (["raisin"], "1 grappe", 150, 70, 0.6, 0.2, 16),
    "datte": (["datte"], "1 datte", 8, 280, 2.5, 0.4, 67),
    "pb": (["beurre de cacahuete", "beurre cacahuete", "beurre d arachide", "peanut butter", "pb"], "1 c. à soupe", 15, 600, 25, 50, 15),
    "pate_tartiner": (["nutella", "pate a tartiner"], "1 c. à soupe", 20, 540, 6, 31, 57),
    "miel": (["miel"], "1 c. à café", 7, 320, 0.3, 0, 80),
    "confiture": (["confiture"], "1 c. à soupe", 20, 250, 0.4, 0.1, 60),
    "sucre": (["sucre"], "1 morceau", 5, 400, 0, 0, 100),
    "fb0": (["fromage blanc", "fromage blanc 0", "fromage blanc 0%"], "1 pot (200 g)", 200, 50, 7.5, 0.2, 4),
    "skyr": (["skyr"], "1 pot", 150, 60, 10, 0.2, 4),
    "yaourt": (["yaourt", "yogourt", "yaourt nature"], "1 yaourt", 125, 60, 4, 3, 5),
    "yaourt_grec": (["yaourt grec"], "1 pot", 150, 120, 6, 10, 4),
    "lait": (["lait"], "1 verre (250 ml)", 250, 46, 3.3, 1.6, 4.8),
    "avoine": (["flocon d avoine", "flocons d avoine", "flocon avoine", "avoine"], "40 g", 40, 370, 13, 7, 60),
    "cereales": (["cereale", "cereales"], "1 bol (40 g)", 40, 380, 8, 3, 80),
    "granola": (["granola", "muesli"], "1 bol (50 g)", 50, 450, 9, 18, 60),
    "pain": (["pain", "baguette"], "1 morceau (60 g)", 60, 260, 9, 1.5, 50),
    "pain_mie": (["pain de mie"], "1 tranche", 25, 270, 8, 4, 50),
    "croissant": (["croissant"], "1 croissant", 60, 410, 8, 21, 45),
    "pain_choc": (["pain au chocolat", "chocolatine"], "1 pain au chocolat", 70, 420, 7, 23, 47),
    "biscuit": (["biscuit", "gateau sec", "cookie"], "1 biscuit", 12, 470, 6, 18, 70),
    "gateau": (["gateau", "part de gateau", "patisserie", "tarte"], "1 part", 100, 380, 5, 18, 50),
    "glace": (["glace", "boule de glace"], "1 boule", 50, 200, 3.5, 10, 24),
    "choco_noir": (["chocolat noir"], "1 carré", 10, 550, 7, 40, 35),
    "choco_lait": (["chocolat", "chocolat au lait"], "1 carré", 10, 540, 7, 30, 57),
    "oeuf": (["oeuf", "oeufs"], "1 œuf", 55, 145, 12.5, 10, 0.7),
    "oeuf_plat": (["oeuf au plat", "oeufs au plat", "omelette"], "1 œuf", 60, 190, 13, 15, 1),
    "riz": (["riz", "riz cuit"], "1 portion (250 g cuit)", 250, 130, 2.7, 0.3, 28),
    "pates": (["pate", "pates", "spaghetti", "penne", "nouille"], "1 assiette (250 g cuit)", 250, 150, 5, 1, 30),
    "semoule": (["semoule", "couscous"], "1 assiette (200 g)", 200, 120, 4, 0.2, 24),
    "quinoa": (["quinoa"], "1 portion (200 g)", 200, 120, 4.4, 1.9, 21),
    "pdt": (["pomme de terre", "patate"], "1 portion (200 g)", 200, 85, 2, 0.1, 18),
    "patate_douce": (["patate douce"], "1 portion (200 g)", 200, 86, 1.6, 0.1, 20),
    "frites": (["frite", "frites"], "1 portion (150 g)", 150, 300, 3.5, 15, 37),
    "lentilles": (["lentille"], "1 portion (200 g)", 200, 115, 9, 0.4, 20),
    "pois_chiche": (["pois chiche", "houmous"], "1 portion (150 g)", 150, 140, 8, 2.5, 20),
    "poulet": (["poulet", "blanc de poulet", "escalope"], "1 portion (150 g)", 150, 165, 31, 3.6, 0),
    "dinde": (["dinde"], "1 portion (150 g)", 150, 110, 24, 1.5, 0),
    "steak": (["steak hache", "steak", "boeuf", "viande hachee"], "1 steak (125 g)", 125, 170, 20, 10, 0),
    "merguez": (["merguez", "saucisse"], "1 pièce", 50, 300, 14, 26, 1),
    "jambon": (["jambon"], "1 tranche", 40, 115, 20, 3, 1),
    "saumon": (["saumon"], "1 pavé (120 g)", 120, 200, 20, 13, 0),
    "thon": (["thon"], "1 boîte (100 g)", 100, 115, 26, 1, 0),
    "poisson": (["poisson", "cabillaud", "colin", "merlu", "lieu"], "1 portion (150 g)", 150, 80, 18, 0.7, 0),
    "crevette": (["crevette"], "1 portion (100 g)", 100, 90, 20, 1, 0),
    "emmental": (["fromage", "emmental", "comte", "gruyere", "cheddar"], "1 portion (30 g)", 30, 380, 28, 29, 0),
    "mozza": (["mozzarella", "feta", "chevre"], "1 portion (60 g)", 60, 250, 17, 19, 1),
    "avocat": (["avocat"], "1/2 avocat", 70, 160, 2, 15, 2),
    "huile": (["huile", "huile d olive"], "1 c. à soupe", 10, 900, 0, 100, 0),
    "beurre": (["beurre"], "1 noisette (10 g)", 10, 740, 0.7, 82, 0.6),
    "creme": (["sauce creme fraiche", "sauce a la creme fraiche", "creme fraiche", "creme", "sauce creme", "sauce a la creme", "creme fraiche epaisse"], "2 c. à soupe (30 g)", 30, 290, 2.5, 30, 3),
    "echalote": (["echalote", "oignon"], "1 portion (30 g)", 30, 70, 2, 0.1, 15),
    "mayo": (["mayonnaise", "mayo"], "1 c. à soupe", 15, 700, 1, 76, 1),
    "ketchup": (["ketchup"], "1 c. à soupe", 15, 100, 1, 0, 24),
    "sauce": (["sauce blanche", "sauce algerienne", "sauce samourai", "sauce"], "1 portion", 30, 400, 1, 40, 8),
    "noix": (["amande", "noix", "noisette", "cajou", "pistache", "fruits secs"], "1 poignée (25 g)", 25, 600, 21, 50, 10),
    "salade": (["salade", "salade verte"], "1 portion", 50, 15, 1.3, 0.2, 2),
    "tomate": (["tomate"], "1 tomate", 120, 18, 0.9, 0.2, 3.5),
    "legumes": (["legume", "brocoli", "haricot vert", "courgette", "carotte", "epinard", "poivron"], "1 portion (200 g)", 200, 30, 2.5, 0.3, 4),
    "soupe": (["soupe", "veloute"], "1 bol", 300, 40, 1.5, 1.5, 5),
    "chips": (["chips"], "1 paquet (30 g)", 30, 530, 6, 33, 52),
    "olive": (["olive"], "1 poignée (30 g)", 30, 140, 1, 15, 0),
    "pizza": (["pizza"], "1 part", 120, 260, 11, 10, 31),
    "burger": (["burger", "hamburger", "cheeseburger"], "1 burger", 220, 250, 13, 11, 24),
    "kebab": (["kebab", "doner", "grec"], "1 kebab", 350, 230, 12, 11, 22),
    "tacos": (["tacos"], "1 tacos", 450, 230, 10, 11, 23),
    "sandwich": (["sandwich", "jambon beurre"], "1 sandwich", 200, 240, 11, 8, 30),
    "wrap": (["wrap"], "1 wrap", 180, 220, 11, 8, 26),
    "sushi": (["sushi", "maki", "california"], "1 pièce", 30, 150, 6, 2, 28),
    "whey": (["whey", "proteine en poudre"], "1 dose (30 g)", 30, 380, 75, 6, 8),
    "barre_prot": (["barre proteinee", "barre de proteine"], "1 barre", 55, 360, 30, 12, 35),
    "coca": (["coca", "soda", "fanta", "ice tea"], "1 canette", 330, 42, 0, 0, 10.6),
    "jus": (["jus", "jus d orange"], "1 verre (200 ml)", 200, 45, 0.7, 0.2, 10),
    "cafe": (["cafe", "the", "eau"], "1 tasse", 100, 1, 0, 0, 0),
}
NUM = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "demi": 0.5, "moitie": 0.5}
STOP = {"de", "du", "des", "la", "le", "les", "au", "aux", "a", "avec", "et", "d", "l", "en", "sur", "petit", "petite", "grand", "grande",
        "gros", "grosse", "bien", "un", "peu", "mon", "ma", "mes", "+", "plus", "nature", "maison", "fait", "cuit", "cuite",
        "tranche", "part", "morceau", "portion", "bol", "verre", "cuillere", "cas", "cac", "c", "soupe", "assiette", "pot", "poignee", "piece", "paquet"}
GRAM = {"g", "gr", "gramme", "grammes"}
ML = {"ml", "cl"}


def norm(s):
    s = unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()
    s = re.sub(r"(?<!\d)[.,]|[.,](?!\d)", " ", s.replace("'", " ").replace("’", " "))
    s = re.sub(r"[^a-z0-9.,%]+", " ", s)
    return [w[:-1] if len(w) > 3 and w.endswith(("s", "x")) and w not in ("riz", "noix", "jus", "tacos", "mais") else w for w in s.split()]


_SYN = sorted(((tuple(norm(syn)), k) for k, v in F.items() for syn in v[0]), key=lambda x: -len(x[0]))


def parse(text):
    """Renvoie (aliments [(clé, grammes, libellé quantité)], mots non reconnus)."""
    toks = norm(text)
    out, unk, qty, unit, i = [], [], None, None, 0
    while i < len(toks):
        t = toks[i]
        hit = next(((syn, k) for syn, k in _SYN if tuple(toks[i:i + len(syn)]) == syn), None)
        if hit:
            syn, k = hit
            port = F[k][2]
            if qty is not None and unit in ("g", "ml"):
                g = qty * (10 if unit == "ml" and toks[i - 1:i] == ["cl"] else 1)
                lab = f"{qty:g} {'g' if unit == 'g' else 'ml'}"
            else:
                n = qty if qty is not None else 1
                base = F[k][1]
                lab = base if n == 1 else (base.replace("1 ", f"{n:g} ", 1) if base.startswith("1 ") else f"{n:g} × {base}")
                g = n * port
            out.append((k, g, lab))
            qty, unit, i = None, None, i + len(syn)
            continue
        m = re.fullmatch(r"(\d+(?:[.,]\d+)?)(g|gr|ml|cl)?", t)
        if m:
            qty = float(m.group(1).replace(",", "."))
            unit = ("g" if m.group(2) in ("g", "gr") else "ml") if m.group(2) else None
        elif t in NUM:
            qty = (qty or 1) * NUM[t] if t in ("demi", "moitie") and qty else NUM[t]
        elif t in GRAM:
            unit = "g"
        elif t in ML:
            unit = "ml"
        elif t not in STOP and not t.isdigit():
            unk.append(t)
        i += 1
    return out, unk


def macros(k, grams):
    _, _, _, kc, p, l, g = F[k]
    f = grams / 100
    return round(kc * f), round(p * f, 1), round(l * f, 1), round(g * f, 1)


NAMES = {"creme": "crème fraîche", "echalote": "échalote", 'crepe': 'crêpe', 'pb': 'beurre de cacahuète', 'pate_tartiner': 'pâte à tartiner', 'fb0': 'fromage blanc', 'yaourt_grec': 'yaourt grec', 'avoine': "flocons d'avoine", 'cereales': 'céréales', 'pain_mie': 'pain de mie', 'pain_choc': 'pain au chocolat', 'gateau': 'gâteau', 'choco_noir': 'chocolat noir', 'choco_lait': 'chocolat', 'oeuf': 'œuf', 'oeuf_plat': 'œufs au plat', 'pates': 'pâtes', 'pdt': 'pomme de terre', 'patate_douce': 'patate douce', 'pois_chiche': 'pois chiches', 'steak': 'steak haché', 'emmental': 'fromage', 'mozza': 'mozzarella', 'mayo': 'mayonnaise', 'noix': 'fruits secs', 'legumes': 'légumes', 'barre_prot': 'barre protéinée', 'coca': 'soda', 'cafe': 'café', 'crevette': 'crevettes', 'datte': 'dattes', 'fraise': 'fruits rouges', 'lentilles': 'lentilles', 'olive': 'olives'}


def label(k):
    return NAMES.get(k, F[k][0][0])
