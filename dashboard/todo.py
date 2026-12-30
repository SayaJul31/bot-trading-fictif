"""✅ À faire : ma liste à cocher. Une case cochée ici éteint aussi l'alerte correspondante ailleurs sur le site."""
import os, json, time, html
import actions

F = os.path.join(os.path.expanduser("~/nexus-data"), "todo.json")
esc = lambda x: html.escape(str(x if x is not None else ""))
GROUPES = [("tot", "D’abord : pour le 31 décembre", "#ff5c6c"), ("salwa", "Salwa Paris", "#2fd08a"), ("msg", "Répondre aux gens", "#5aa9ff"),
           ("argent", "Placements", "#e0a030"), ("autre", "Le reste", "#8b9bab")]
MSG_NERISSA = ("Hi Nerissa, sorry for the late reply! The parcel is here, I'm checking the samples and I'll tell you very soon. "
               "If all is good, how many days would you need for the 200 pcs, and when is your last shipping day before Chinese New Year?")
# (id, groupe, titre, détail, lien, alertes éteintes en même temps)
SEED = [
    ("urssaf", "tot", "Déclarer novembre à l’URSSAF", "Mets 0 € si tu n’as rien vendu. Date limite : 31 décembre.", "https://www.autoentrepreneur.urssaf.fr",
     ["pap-urssaf-2026-11", "admin-urssaf-novembre-2026-12-31"]),
    ("cfe", "tot", "Poster le formulaire CFE 1447-C", "Par courrier, au service des impôts des entreprises. Cachet de la poste au plus tard le 31 décembre.", "",
     ["pap-1447c", "admin-cfe-1447c-2026-12-31"]),
    ("pea", "tot", "Faire le premier versement sur ton PEA", "Les 5 ans démarrent au premier versement, même petit. Si ça glisse en janvier, rien de grave.", "",
     ["admin-pea-versement-2026-12-31"]),
    ("nerissa", "salwa", "Répondre à Nerissa", "Envoie ce message maintenant, même avant d’ouvrir le colis.", "", []),
    ("colis", "salwa", "Ouvrir le colis des échantillons", "Prends des photos à plat de NUIT et AURORE.", "", []),
    ("mesures", "salwa", "Mesurer les 4 marges et choisir la couleur", "Cadre à 45 ± 3 mm du bord, des 4 côtés. Couleur de SALWA à choisir sur la planche TST-016.", "", ["salwa-2026-S52"]),
    ("insta", "salwa", "Passer l’Instagram Salwa en compte pro", "Dans Instagram : Paramètres, puis Type de compte et outils.", "https://www.instagram.com/", ["lanc-insta-pro"]),
    ("collegues", "msg", "Répondre aux collègues par message", "", "", []),
    ("dm", "msg", "Répondre aux messages Instagram", "", "", []),
    ("cto", "argent", "Alimenter ton CTO", "Interactive Brokers. Pas de date limite.", "", []),
]


def load():
    try:
        with open(F, encoding="utf-8") as fh:
            L = json.load(fh)
    except Exception:
        L = [dict(id=i, g=g, t=t, d=d, url=u, ids=ids, done=False) for i, g, t, d, u, ids in SEED]
    faits = actions.done_ids()
    for x in L:
        if x.get("ids") and any(a in faits for a in x["ids"]):
            x["done"] = True        # déjà coché ailleurs sur le site
    return L


def save(L):
    os.makedirs(os.path.dirname(F), exist_ok=True)
    with open(F + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(L, fh, ensure_ascii=False, indent=1)
    os.replace(F + ".tmp", F)


def reste():
    """Tâches non cochées, dans l'ordre où les faire."""
    rang = {k: i for i, (k, _, _) in enumerate(GROUPES)}
    return sorted((x for x in load() if not x["done"]), key=lambda x: rang.get(x["g"], 9))


def post(form):
    g = lambda k: (form.get(k, [""])[0] or "").strip()
    L = load()
    if g("act") == "todoadd" and g("t"):
        L.append(dict(id=f"t{int(time.time() * 1000)}", g=g("g") if g("g") in {k for k, _, _ in GROUPES} else "autre", t=g("t")[:140], d="", url="", ids=[], done=False))
    elif g("act") == "tododel":
        L = [x for x in L if x["id"] != g("id")]
    elif g("act") == "todotick":
        for x in L:
            if x["id"] == g("id"):
                x["done"] = g("v") == "1"
                for a in x.get("ids") or []:
                    actions.mark_done(a, undo=not x["done"])
    save(L)
    return page()


def _row(x):
    hid = f'<input type=hidden name=id value="{esc(x["id"])}">'
    ok = x["done"]
    box = ('<span style="flex:0 0 28px;height:28px;border-radius:9px;display:flex;align-items:center;justify-content:center;font-weight:900;color:#0a0f16;'
           + ('background:#2fd08a">✓' if ok else 'border:2px solid #8b9bab;box-sizing:border-box">') + '</span>')
    plus = ""
    if not ok:
        plus = (f'<div class=sub style="margin:0 0 4px 40px">{esc(x["d"])}</div>' if x.get("d") else "")
        if x["id"] == "nerissa":
            plus += (f'<div style="margin:4px 0 6px 40px;background:rgba(90,169,255,.12);border-radius:12px;padding:10px"><div id=mn style="-webkit-user-select:all;user-select:all;font-size:15px">{esc(MSG_NERISSA)}</div>'
                     '<button type=button class="btn tdc" style="padding:7px 12px;font-size:13px;margin-top:8px">Copier le message</button></div>')
        if x.get("url"):
            plus += f'<a class=btn href="{esc(x["url"])}" target=_blank rel=noopener style="margin:4px 0 6px 40px;padding:7px 12px;font-size:13px">Ouvrir le site</a>'
    return (f'<div style="padding:6px 0;border-bottom:1px solid rgba(255,255,255,.07)"><div style="display:flex;align-items:center;gap:4px">'
            f'<form method=post action="/qg" class=tdf style="flex:1;margin:0"><input type=hidden name=act value=todotick>{hid}<input type=hidden name=v value={0 if ok else 1}>'
            f'<button aria-label="{"Décocher" if ok else "Cocher"} : {esc(x["t"])}" style="all:unset;box-sizing:border-box;cursor:pointer;width:100%;min-height:44px;display:flex;align-items:center;gap:12px;font-size:17px;font-weight:700;'
            f'{"color:#6c7a88;text-decoration:line-through" if ok else "color:#fff"}">{box}<span>{esc(x["t"])}</span></button></form>'
            f'<form method=post action="/qg" class=tdf style="margin:0"><input type=hidden name=act value=tododel>{hid}'
            f'<button aria-label="Supprimer : {esc(x["t"])}" style="all:unset;cursor:pointer;min-width:36px;min-height:44px;line-height:44px;text-align:center;color:#6c7a88;font-size:20px">×</button></form></div>{plus}</div>')


JS = """<script>if(!window.tdOn){window.tdOn=1;
document.addEventListener("submit",function(e){var f=e.target;if(!f.classList||!f.classList.contains("tdf")||!window.fetch)return;e.preventDefault();
if(f.dataset.b)return;f.dataset.b=1;
fetch("/qg",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/x-www-form-urlencoded"},body:new URLSearchParams(new FormData(f)).toString()})
.then(function(r){if(!r.ok)throw 0;return r.text()}).then(function(h){var n=new DOMParser().parseFromString(h,"text/html").querySelector(".wrap");if(!n)throw 0;document.querySelector(".wrap").innerHTML=n.innerHTML})
.catch(function(){f.dataset.b="";alert("Pas enregistré. Vérifie ta connexion et réessaie.")})});
document.addEventListener("click",function(e){var b=e.target;if(!b.classList||!b.classList.contains("tdc"))return;var r=document.createRange();r.selectNodeContents(document.getElementById("mn"));
var s=getSelection();s.removeAllRanges();s.addRange(r);var ok=false;try{ok=document.execCommand("copy")}catch(x){}b.textContent=ok?"Copié":"Appuie sur le texte pour le copier"})}</script>"""


def page():
    import qg
    L = load()
    n = sum(1 for x in L if x["done"])
    pct = n / len(L) * 100 if L else 0
    body = (f'<div class=card><div class=kv style="border:0"><b style="font-size:18px">{n} sur {len(L)} fait{"s" if n > 1 else ""}</b><b>{pct:.0f} %</b></div>'
            f'<div class=bar><i style="width:{pct:.0f}%;background:#2fd08a"></i></div></div>')
    for k, nom, col in GROUPES:
        R = [x for x in L if x["g"] == k and not x["done"]]
        if R:
            body += f'<div class=card style="border-left:5px solid {col}"><div class=t>{nom}</div>{"".join(_row(x) for x in R)}</div>'
    opts = "".join(f'<option value={k}{" selected" if k == "autre" else ""}>{nom}</option>' for k, nom, _ in GROUPES)
    body += ('<div class=card><div class=t>Ajouter</div><form method=post action="/qg" class=tdf><input type=hidden name=act value=todoadd>'
             f'<input name=t placeholder="Ex. répondre à un collègue" maxlength=140 required><div class=f2><select name=g aria-label="Rubrique">{opts}</select><button class=btn>Ajouter</button></div></form></div>')
    D = [x for x in L if x["done"]]
    if D:
        body += f'<details class=card open><summary><b>Fait ({len(D)})</b></summary>{"".join(_row(x) for x in D)}</details>'
    return qg.D.shell('<h1>À faire</h1>' + qg.tabs("todo") + '<style>.card{animation:none!important}</style>' + body + JS, refresh=1800)


def button():
    """Gros bouton en haut de l'accueil."""
    n = len(reste())
    return f'<a class=histbtn href="/?t=todo">Ma liste à cocher · {f"{n} à faire" if n else "tout est fait"}</a>'
