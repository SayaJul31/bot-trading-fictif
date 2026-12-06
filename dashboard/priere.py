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


def card():
    t = table()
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
            '<div class=sub style="margin-top:6px">Mêmes horaires que le site de la Mosquée du Mirail.</div>' + js)
