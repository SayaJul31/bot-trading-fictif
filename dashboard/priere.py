"""🕌 Heures de prière de la Mosquée du Mirail (Toulouse) : mêmes réglages que le site de la mosquée
(calcul adhan, Ligue islamique mondiale avec Fajr et Icha à 15°, Maghrib +5 min, coordonnées de Toulouse).
Le tableau data/priere_mirail.json est précalculé avec le script de la mosquée elle-même."""
import os, json, datetime, html

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = ["Fajr", "Shourouk", "Dohr", "Asr", "Maghrib", "Icha"]
_tab = None


def table():
    global _tab
    if _tab is None:
        try:
            _tab = json.load(open(os.path.join(HERE, "data", "priere_mirail.json"), encoding="utf-8"))
        except Exception:
            _tab = {}
    return _tab


MO = ["Muharram", "Safar", "Rabi al-awwal", "Rabi ath-thani", "Joumada al-oula", "Joumada ath-thania", "Rajab", "Chaabane", "Ramadan", "Chawwal", "Dhou al-Qi'da", "Dhou al-Hijja"]
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


def islam_block(d):
    """Date hégirienne, ce qui est spécial aujourd'hui, et les prochains jours importants (30 jours)."""
    D = table()
    h = (D.get("h") or {}).get(d.isoformat())
    out = ""
    if h:
        out += f'<div class=sub style="margin-top:6px">📅 {h[0]} {MO[h[1] - 1]} {h[2]}</div>'
    today, soon = [], []
    for k, txt, lvl in D.get("ev") or []:
        try:
            n = (datetime.date.fromisoformat(k) - d).days
        except Exception:
            continue
        if n == 0:
            today.append(txt)
        elif 0 < n <= 30 and (lvl >= 2 or n <= 10):
            soon.append((n, txt, k))
    if h and h[0] in (13, 14, 15) and h[1] != 9:
        today.append("🌕 Jour blanc (13, 14, 15 du mois) : jeûne recommandé")
    wd = d.weekday()
    if wd == 4:
        today.append("🕌 Vendredi : Joumou'a, sourate Al-Kahf, beaucoup de prières sur le Prophète ﷺ")
    elif wd in (0, 3) and not (h and h[1] == 9):
        today.append(f"🤲 {JOURS[wd].capitalize()} : jeûne sunna possible")
    if today:
        out += '<div class=line style="margin-top:4px">' + "<br>".join(html.escape(x) for x in today) + "</div>"
    if soon:
        out += '<div class=sub style="margin-top:4px">' + " · ".join(
            html.escape(f"{t} dans {n} j ({datetime.date.fromisoformat(k):%d/%m})") for n, t, k in soon[:3]) + "</div>"
    return out


def card():
    D = table()
    t = D.get("t") or {}
    d = datetime.date.today()
    today, tom = t.get(d.isoformat()), t.get((d + datetime.timedelta(days=1)).isoformat())
    if not today:
        return ""
    cells = "".join(f'<div class=pr data-t="{h}"><span class=sub>{n}</span><b>{h}</b></div>' for n, h in zip(NAMES, today))
    js = ("<script>(function(){var T=%s,N=%s,F=%s;function m(s){var a=s.split(':');return a[0]*60+ +a[1]}"
          "function u(){var d=new Date(),now=d.getHours()*60+d.getMinutes()+d.getSeconds()/60,i,nx=-1;"
          "for(i=0;i<6;i++){if(i==1)continue;if(m(T[i])>now){nx=i;break}}"
          "var el=document.querySelectorAll('.pr');el.forEach(function(e,j){e.classList.toggle('on',j==nx)});"
          "var name,left;if(nx<0){name='Fajr (demain)';left=24*60-now+m(F)}else{name=N[nx];left=m(T[nx])-now}"
          "var h=Math.floor(left/60),mn=Math.floor(left%%60);var x=document.getElementById('prnext');"
          "if(x)x.textContent=name+' dans '+(h?h+' h ':'')+mn+' min'}u();setInterval(u,30000)})();</script>"
          ) % (json.dumps(today), json.dumps(NAMES), json.dumps((tom or today)[0]))
    css = ("<style>.prg{display:grid;grid-template-columns:repeat(6,1fr);gap:4px;margin-top:6px}"
           ".pr{text-align:center;padding:6px 2px;border-radius:10px;background:rgba(255,255,255,.04)}"
           ".pr b{display:block;font-size:15px}.pr.on{background:rgba(47,208,138,.22);outline:1px solid #2fd08a}</style>")
    return (css + f'<div class=line>Prochaine : <b id=prnext>…</b></div><div class=prg>{cells}</div>'
            + islam_block(d)
            + '<div class=sub style="margin-top:6px">Mêmes horaires que le site de la Mosquée du Mirail. Dates du calendrier hégirien calculées : '
            'elles peuvent bouger d' + chr(39) + 'un jour selon l' + chr(39) + 'observation de la lune et l' + chr(39) + 'annonce officielle.</div>' + js)
