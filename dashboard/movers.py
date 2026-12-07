"""Mouvements du jour : top hausses / baisses crypto, tes cryptos suivies et alerte DCA, d'un coup d'oeil."""
import html, time, datetime
import nexus

WATCH = ["BTC", "ETH", "SOL", "HYPE"]
SKIP = {"USDT", "STETH", "WSTETH", "WBTC", "WETH", "WEETH", "CBBTC", "BSC-USD", "USDS", "SUSDS", "BUIDL", "SUSDE", "JITOSOL", "MSOL", "RETH", "LBTC", "SOLVBTC", "CLBTC", "BNSOL",
        "FIGR_HELOC", "USYC", "U", "USTB", "JAAA", "OUSG", "USDY", "SYRUPUSDC", "SYRUPUSDT", "USCC", "XAUT", "PAXG", "BFUSD"}
esc = lambda s: html.escape(str(s or ""))


def data():
    import os, json
    disk = os.path.expanduser("~/nexus-data/movers_last.json")
    def f():
        out, err = [], None
        for page in (1, 2, 3, 4):
            url = ("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=250"
                   f"&page={page}&price_change_percentage=1h,24h,7d,30d&sparkline=true")
            j = None
            for essai in (0, 1):
                try:
                    j = nexus.get(url, timeout=30)
                    break
                except Exception as e:
                    err = e
                    time.sleep(6)
            if j is None:
                break
            for x in j:
                s = (x.get("symbol") or "").upper()
                n = x.get("name") or ""
                if s in nexus.STABLES or s in SKIP or "usd" in s.lower() or any(k in n.lower() for k in ("wrapped", "staked", "bridged", "tokenized", "xstock", "(", "ondo ")):
                    continue
                out.append({"id": x.get("id"), "spark": ((x.get("sparkline_in_7d") or {}).get("price") or [])[::6],
                            "c30": x.get("price_change_percentage_30d_in_currency"), "s": s, "n": n, "p": x.get("current_price"), "mc": x.get("market_cap") or 0, "v": x.get("total_volume") or 0,
                            "r": x.get("market_cap_rank"), "c24": x.get("price_change_percentage_24h_in_currency"), "c1h": x.get("price_change_percentage_1h_in_currency"),
                            "c7": x.get("price_change_percentage_7d_in_currency"), "img": x.get("image"),
                            "ath": x.get("ath"), "athd": x.get("ath_date"), "athc": x.get("ath_change_percentage"),
                            "atl": x.get("atl"), "atld": x.get("atl_date"), "atlc": x.get("atl_change_percentage")})
            time.sleep(1.5)
        if not out:
            raise err or RuntimeError("CoinGecko vide")
        try:
            os.makedirs(os.path.dirname(disk), exist_ok=True)
            json.dump(out, open(disk, "w"))
        except Exception:
            pass
        return out
    d = nexus.cached("movers", 180, f)["data"]
    if not d:
        try:
            d = json.load(open(disk))
        except Exception:
            d = []
    return d or []


def trending_full():
    """Cryptos les plus recherchees sur CoinGecko (tout le marche) dans les dernieres 24 h."""
    try:
        j = nexus.cached("cgtrend", 600, lambda: nexus.get("https://api.coingecko.com/api/v3/search/trending"))["data"] or {}
        out = []
        for c in j.get("coins", []):
            it = c["item"]
            dd = it.get("data") or {}
            out.append({"id": it.get("id"), "img": it.get("small") or it.get("thumb"), "s": it["symbol"].upper(), "n": it.get("name"), "r": it.get("market_cap_rank"),
                        "p": dd.get("price"), "c24": (dd.get("price_change_percentage_24h") or {}).get("usd")})
        return out
    except Exception:
        return []


def trending():
    return [x["s"] for x in trending_full()]


def hot(d):
    """Chaudes en ce moment : beaucoup de volume par rapport a leur taille + mouvement sur 1 h + tres recherchees."""
    tr = set(trending())
    out = []
    for x in d:
        if x["mc"] < 50e6 or x["v"] < 10e6 or x.get("c1h") is None:
            continue
        if abs(x["c24"] or 0) < 1 and abs(x["c1h"]) < 0.3:      # rien ne bouge (stablecoins, jetons de rendement)
            continue
        turn = x["v"] / x["mc"]
        s = min(turn, 2) * 30 + min(abs(x["c1h"]), 10) * 4 + min(abs(x["c24"] or 0), 40) * 0.5 + (25 if x["s"] in tr else 0)
        out.append((s, x, x["s"] in tr, turn))
    out.sort(key=lambda t: -t[0])
    return out[:6]


def fng():
    try:
        return int(nexus.cached("fng1", 900, lambda: nexus.get("https://api.alternative.me/fng/?limit=1"))["data"]["data"][0]["value"])
    except Exception:
        return None


def _pc(x):
    if x is None:
        return '<span class=sub>-</span>'
    return f'<span class="chip {"up" if x >= 0 else "dn"}">{"+" if x >= 0 else ""}{x:.1f} %</span>'.replace(".", ",", 1)


def _px(p):
    """Prix lisible, sans notation scientifique : 77 412 $ · 2,06 $ · 0,1123 $ · 0,00000377 $."""
    if p is None:
        return "-"
    if p >= 100:
        return f"{p:,.0f}\u00a0$".replace(",", "\u202f")
    if p >= 1:
        return f"{p:.2f}\u00a0$".replace(".", ",")
    if p <= 0:
        return "0\u00a0$"
    import math
    dec = min(12, max(4, -int(math.floor(math.log10(p))) + 3))
    return (f"{p:.{dec}f}".rstrip("0").rstrip(".") + "\u00a0$").replace(".", ",")


def _sh(sym):
    try:
        import sharia
        return sharia.badge(sym)
    except Exception:
        return ""


def _vol(v):
    return (f"{v / 1e9:.1f} Md$" if v >= 1e9 else f"{v / 1e6:.0f} M$").replace(".", ",")


def tv(sym):
    """Nom cliquable : ouvre le graphique TradingView (l'appli s'ouvre sur téléphone)."""
    s = esc(sym)
    return (f'<a href="https://www.tradingview.com/chart/?symbol={s}USDT" target=_blank '
            f'style="color:inherit;text-decoration:none;border-bottom:1px dotted rgba(255,255,255,.35)"><b>{s}</b> <span style="font-size:11px">📈</span></a>')


def _row(x, k="c24"):
    img = f'<img src="{esc(x["img"])}" width=18 height=18 style="border-radius:50%;vertical-align:middle;margin-right:6px" loading=lazy>' if x.get("img") else ""
    return (f'<div class=kv><span>{img}{tv(x["s"])}{_sh(x["s"])} <span class=sub>#{x["r"] or "?"} · {_px(x["p"])}</span></span>'
            f'<span>{_pc(x.get(k))}</span></div>')


def _recent(iso, hours=48):
    try:
        t = datetime.datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()
        return time.time() - t < hours * 3600
    except Exception:
        return False


def near_records(d):
    """Cryptos proches de leur plus haut (ATH) ou plus bas (ATL) historique : toujours rempli, avec l'écart."""
    d = [x for x in d if x["mc"] >= 30e6 and x["v"] >= 2e6 and abs(x.get("c7") or 0) >= 1.5]
    hi = sorted([x for x in d if x.get("athc") is not None and x["athc"] > -20], key=lambda x: -x["athc"])[:8]
    lo = sorted([x for x in d if x.get("atlc") is not None and x["atlc"] < 25], key=lambda x: x["atlc"])[:8]
    return hi, lo


def records(d):
    d = [x for x in d if x["v"] >= 2e6 and abs(x.get("c7") or 0) >= 3]   # ecarte les jetons de rendement / quasi-stables
    """Nouveaux plus hauts (ATH) et plus bas (ATL) historiques des 48 dernieres heures, ou a moins de 3 % du record."""
    ath = [x for x in d if x["mc"] >= 50e6 and (_recent(x.get("athd")) or (x.get("athc") is not None and x["athc"] > -3))]
    atl = [x for x in d if x["mc"] >= 50e6 and (_recent(x.get("atld")) or (x.get("atlc") is not None and x["atlc"] < 3))]
    return sorted(ath, key=lambda x: x["r"] or 9999)[:6], sorted(atl, key=lambda x: x["r"] or 9999)[:6]


def watchlist():
    try:
        import qg
        syms = [p["sym"] for p in qg.pf_load().get("pos", []) if p.get("env") == "Crypto"]
    except Exception:
        syms = []
    try:
        import moi
        wl = [x["label"].upper() for x in moi.load_wl() if x.get("env") == "Crypto"]
    except Exception:
        wl = []
    return list(dict.fromkeys(WATCH + syms + wl))


THEMES = {"SEMI": "Semi-conducteurs", "CLOUD": "Cloud et IA", "ENER": "Énergie", "DEF": "Défense", "SANTE": "Santé", "AUTRE": "Autre"}


def stocks():
    """Actions et ETF de la liste de suivi (Yahoo), prix convertis en dollars, variation 1 jour et 5 jours de bourse."""
    import os, json, urllib.parse
    disk = os.path.expanduser("~/nexus-data/stocks_last.json")
    def f():
        import moi
        items = [x for x in moi.load_wl() if x.get("env") != "Crypto" and (x.get("src") or "").startswith("y:")]
        syms = [x["src"][2:] for x in items] + ["EURUSD=X", "CNY=X", "KRW=X"]
        res = {}
        for i in range(0, len(syms), 20):
            res.update(nexus.get("https://query1.finance.yahoo.com/v8/finance/spark?symbols=" + urllib.parse.quote(",".join(syms[i:i + 20]), safe=",")
                                 + "&range=1mo&interval=1d", timeout=20) or {})
            time.sleep(0.4)
        last = lambda k: [c for c in ((res.get(k) or {}).get("close") or []) if c]
        eur = (last("EURUSD=X") or [1.08])[-1]
        cny = (last("CNY=X") or [7.2])[-1]
        krw = (last("KRW=X") or [1400])[-1]
        out = []
        for x in items:
            y = x["src"][2:]
            c = last(y)
            if len(c) < 2:
                continue
            k = 1.0
            if y.endswith((".PA", ".AS", ".DE", ".MI")):
                k = eur
            elif y.endswith(".SS"):
                k = 1 / cny
            elif y.endswith(".KS"):
                k = 1 / krw
            out.append({"s": x["label"], "n": x["name"], "y": y, "p": c[-1] * k, "c24": (c[-1] / c[-2] - 1) * 100,
                        "c7": (c[-1] / c[-6] - 1) * 100 if len(c) >= 6 else None, "c1h": None, "spark": c,
                        "sub": THEMES.get(x.get("theme"), x.get("theme") or ""), "mc": 0, "v": 0})
        if not out:
            raise RuntimeError("Yahoo vide")
        try:
            os.makedirs(os.path.dirname(disk), exist_ok=True)
            json.dump(out, open(disk, "w"))
        except Exception:
            pass
        return out
    d = nexus.cached("stocks_wl", 600, f)["data"]
    if not d:
        try:
            d = json.load(open(disk))
        except Exception:
            d = []
    return d or []


def _holdings():
    try:
        import qg
        h = {}
        for p in qg.pf_load().get("pos", []):
            if p.get("env") == "Crypto":
                h[p["sym"]] = h.get(p["sym"], 0) + p["qty"]
        return h
    except Exception:
        return {}


def _spark(vals, w, h):
    """Mini graphique léger (une simple ligne)."""
    if not vals or len(vals) < 4:
        return ""
    lo, hi = min(vals), max(vals)
    r = (hi - lo) or 1
    pts = " ".join(f"{i * w / (len(vals) - 1):.0f},{h - 2 - (v - lo) / r * (h - 4):.0f}" for i, v in enumerate(vals))
    return f'<svg width={w} height={h}><polyline points="{pts}" fill=none stroke="{"#2fd08a" if vals[-1] >= vals[0] else "#ff5c6c"}" stroke-width=1.6 /></svg>'


def _chip(x, big=False):
    if x is None:
        return '<span class=sub>–</span>'
    return f'<span class="chip {"up" if x >= 0 else "dn"}">{x:+.1f}%</span>'.replace(".", ",")


def _logo(x, size=22):
    src = x.get("img")
    if src:
        return f'<img src="{esc(src)}" width={size} height={size} loading=lazy style="border-radius:50%;background:#1b2530;flex:0 0 auto" onerror="this.style.visibility=\'hidden\'">'
    return f'<span style="width:{size}px;height:{size}px;border-radius:50%;background:#2a3542;display:inline-flex;align-items:center;justify-content:center;font-size:10px;flex:0 0 auto">{esc(x["s"][:3])}</span>'


def trow(x, mid=None, hold=None):
    """Une ligne de tableau ; un appui l'ouvre en aperçu (graphique 7 j, records, volume, liens)."""
    mlab, mval, mtxt = mid if mid else ("1h", x.get("c1h"), None)
    midcell = mtxt if mtxt is not None else _chip(mval)
    sp = _spark(x.get("spark"), 64, 24)
    mine = f'<br><span class=sub style="color:#2fd08a">tu en as {hold:g}</span>' if hold else ""
    det = []
    if x.get("mc"):
        det.append(f'<div><span class=sub>Capitalisation</span><b>{_vol(x["mc"])}</b></div>')
    if x.get("v"):
        det.append(f'<div><span class=sub>Volume 24 h</span><b>{_vol(x["v"])}</b></div>')
    if x.get("athc") is not None:
        det.append(f'<div><span class=sub>Depuis le plus haut</span><b>{x["athc"]:+.0f} %</b></div>'.replace(".", ","))
    if x.get("atlc") is not None:
        det.append(f'<div><span class=sub>Depuis le plus bas</span><b>{x["atlc"]:+.0f} %</b></div>'.replace(".", ","))
    if x.get("c30") is not None:
        det.append(f'<div><span class=sub>30 jours</span><b>{x["c30"]:+.0f} %</b></div>'.replace(".", ","))
    try:
        import sharia
        note = "" if x.get("y") else sharia.note(x["s"])
    except Exception:
        note = ""
    bell = (f'<button type=button class=btn style="background:#4a3a12;flex:0 0 auto" '
            f'onclick="qgAl(\'{esc(x["s"])}\',\'{"a" if x.get("y") else "c"}\',\'{_px(x.get("p"))}\')">🔔</button>')
    expl = (f'<button type=button class=btn style="background:#3a2d6b;flex:0 0 auto" onclick="qgIA(\'{esc(x["s"])}\')">🤖</button>')
    links = bell + expl + (f'<a class=btn href="https://finance.yahoo.com/quote/{esc(x["y"])}" target=_blank>📈 Graphique</a>' if x.get("y") else
             f'<a class=btn href="https://www.tradingview.com/chart/?symbol={esc(x["s"])}USDT" target=_blank>📈 Graphique</a>'
             + (f'<a class=btn href="https://www.coingecko.com/fr/pi%C3%A8ces/{esc(x["id"])}" target=_blank style="background:#2a3542">ℹ️ Fiche</a>' if x.get("id") else ""))
    return (f'<details class=mr data-s="{esc(x["s"])}" data-p="{x.get("p") or 0}" data-m="{mval if isinstance(mval, (int, float)) else 0}" '
            f'data-d="{x.get("c24") or 0}" data-w="{x.get("c7") or 0}"><summary class=mrow>'
            f'<span class=mc1>{_logo(x)}<span><b>{esc(x["s"])}</b><br><span class=sub>{esc(x["sub"]) if x.get("sub") else "#" + str(x.get("r") or "?") + _sh(x["s"])}{mine}</span></span></span>'
            f'<span class=mpx>{_px(x.get("p"))}</span><span>{midcell}</span><span>{_chip(x.get("c24"))}</span><span>{_chip(x.get("c7"))}</span><span class=msp>{sp}</span></summary>'
            f'<div class=mdet><div style="display:flex;align-items:center;gap:10px">{_logo(x, 34)}<div><b style="font-size:16px">{esc(x.get("n") or x["s"])}</b>'
            f'<div class=sub>{_px(x.get("p"))} · 7 derniers jours</div></div></div>'
            f'<div class=mbig data-sp="{",".join(f"{v:.4g}" for v in (x.get("spark") or []))}" style="margin:6px 0;min-height:20px"></div>'
            f'<div class=mgrid>{"".join(det)}</div>' + (f'<div class=sub style="margin:6px 0;color:#ffd78a">{esc(note)}</div>' if note else "")
            + f'<div style="display:flex;gap:6px;margin-top:8px">{links}</div></div></details>')


CSS = ("<style>"
       ".mvt input[type=radio]{display:none}"
       ".mvt .tl{display:flex;gap:6px;overflow-x:auto;margin:8px 0 6px;padding-bottom:2px;scrollbar-width:none}"
       ".mvt .tl label{flex:0 0 auto;padding:8px 13px;border-radius:12px;background:rgba(255,255,255,.07);font-size:14px;font-weight:600;cursor:pointer;white-space:nowrap}"
       ".mvt .tp{display:none}"
       ".mhead,.mrow{display:grid;grid-template-columns:minmax(0,1.6fr) 1fr .8fr .8fr .8fr 64px;gap:4px;align-items:center}"
       ".mhead{font-size:11px;opacity:.6;padding:4px 2px;border-bottom:1px solid rgba(255,255,255,.08)}.mhead span{cursor:pointer}"
       ".mrow{padding:7px 2px;cursor:pointer;list-style:none;border-bottom:1px solid rgba(255,255,255,.05)}.mrow::-webkit-details-marker{display:none}"
       ".mc1{display:flex;align-items:center;gap:7px;min-width:0}.mc1>span{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;line-height:1.15}"
       ".mpx{font-size:13px;white-space:nowrap;letter-spacing:-.2px}.mrow .chip{font-size:11px;padding:2px 5px}"
       ".mr[open]>.mrow{background:rgba(90,169,255,.10);border-radius:10px}"
       ".mdet{padding:10px 8px 12px;margin:4px 0 8px;border-radius:12px;background:rgba(255,255,255,.04)}"
       ".mgrid{display:grid;grid-template-columns:1fr 1fr;gap:6px}.mgrid div{display:flex;flex-direction:column;background:rgba(255,255,255,.04);padding:6px 8px;border-radius:8px}"
       ".mdet .btn{flex:1;text-align:center;padding:8px}"
       "@media (max-width:420px){.mhead,.mrow{grid-template-columns:minmax(0,1.5fr) .95fr .75fr .75fr .75fr 48px}.msp svg{width:48px}"
       ".tp.h1 .mhead>span:nth-child(3),.tp.h1 .mrow>span:nth-child(3){display:none}"
       ".tp.h1 .mhead,.tp.h1 .mrow{grid-template-columns:minmax(0,1.9fr) 1.1fr .8fr .8fr 48px}.mpx{font-size:12px}}"
       "#msq{width:100%;box-sizing:border-box;padding:11px 14px;border-radius:12px;border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.05);color:inherit;font-size:15px}"
       "</style>")

JS = r"""<script>
(function(){
 document.querySelectorAll('.mhead span[data-k]').forEach(function(h){h.onclick=function(){
  var box=h.closest('.tp'),k=h.dataset.k,rows=[].slice.call(box.querySelectorAll('details.mr'));
  var dir=h.dataset.dir=h.dataset.dir=='1'?'-1':'1';
  rows.sort(function(a,b){return (parseFloat(b.dataset[k])-parseFloat(a.dataset[k]))*(dir=='1'?1:-1)});
  rows.forEach(function(r){box.appendChild(r)});}});
 function drawBig(d){var b=d.querySelector('.mbig');if(!b||b.dataset.done)return;b.dataset.done=1;
  var v=(b.dataset.sp||'').split(',').filter(String).map(Number);b.innerHTML=v.length>3?sp(v,300,70,1):'<span class=sub>Graphique indisponible pour cette crypto.</span>'}
 document.querySelectorAll('details.mr').forEach(function(d){d.addEventListener('toggle',function(){if(d.open)drawBig(d)})});
 var f=document.getElementById('msf');if(!f)return;
 f.onsubmit=function(e){e.preventDefault();var q=document.getElementById('msq').value.trim(),out=document.getElementById('msr');if(!q)return;
  out.innerHTML='<div class=sub>Recherche…</div>';
  fetch('https://api.coingecko.com/api/v3/search?query='+encodeURIComponent(q)).then(function(r){return r.json()}).then(function(j){
   var ids=(j.coins||[]).slice(0,5).map(function(c){return c.id});
   if(!ids.length){out.innerHTML='<div class=sub>Aucune crypto trouvée pour « '+q+' ».</div>';return}
   return fetch('https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&sparkline=true&price_change_percentage=1h,24h,7d,30d&ids='+ids.join(',')).then(function(r){return r.json()}).then(function(L){
    L.sort(function(a,b){return ids.indexOf(a.id)-ids.indexOf(b.id)});
    out.innerHTML=L.map(row).join('')||'<div class=sub>Rien trouvé.</div>';});
  }).catch(function(){out.innerHTML='<div class=sub>Recherche indisponible, réessaie dans une minute.</div>'});};
 var SH=__SH__,HOLD=__HOLD__;
 function px(p){if(p==null)return '–';return p>=100?Math.round(p).toLocaleString('fr-FR')+' $':p>=1?p.toFixed(2).replace('.',',')+' $':p.toPrecision(4).replace('.',',')+' $'}
 function ch(x){if(x==null)return '<span class=sub>–</span>';return '<span class="chip '+(x>=0?'up':'dn')+'">'+(x>=0?'+':'')+x.toFixed(1).replace('.',',')+'%</span>'}
 function big(v){return v>=1e9?(v/1e9).toFixed(1).replace('.',',')+' Md$':Math.round(v/1e6)+' M$'}
 function sp(v,w,h,raw){if(!v||v.length<4)return '';if(!raw)v=v.filter(function(_,i){return i%6==0});var lo=Math.min.apply(0,v),hi=Math.max.apply(0,v),r=(hi-lo)||1,
  pts=v.map(function(y,i){return (i*w/(v.length-1)).toFixed(1)+','+(h-3-(y-lo)/r*(h-6)).toFixed(1)}).join(' '),c=v[v.length-1]>=v[0]?'#2fd08a':'#ff5c6c';
  return '<svg width='+w+' height='+h+'><polyline points="'+pts+'" fill=none stroke="'+c+'" stroke-width=2 /></svg>'}
 function row(x){var s=x.symbol.toUpperCase(),b=SH[s],sh=b?(' <span style="font-size:11px">'+(b[0]=='x'?'⛔':'⚠️')+'</span>'):'',mine=HOLD[s]?'<br><span style="color:#2fd08a">tu en as '+HOLD[s]+'</span>':'';
  var sv=(x.sparkline_in_7d||{}).price;
  return '<details class=mr open><summary class=mrow><span class=mc1><img src="'+x.image+'" width=22 height=22 style="border-radius:50%"><span><b>'+s+'</b>'+sh+'<br><span class=sub>#'+(x.market_cap_rank||'?')+mine+'</span></span></span>'
   +'<span class=mpx>'+px(x.current_price)+'</span><span>'+ch(x.price_change_percentage_1h_in_currency)+'</span><span>'+ch(x.price_change_percentage_24h_in_currency)+'</span><span>'+ch(x.price_change_percentage_7d_in_currency)+'</span><span class=msp>'+sp(sv,64,24)+'</span></summary>'
   +'<div class=mdet><b style="font-size:16px">'+x.name+'</b><div style="margin:6px 0">'+sp(sv,300,70)+'</div><div class=mgrid>'
   +'<div><span class=sub>Capitalisation</span><b>'+big(x.market_cap||0)+'</b></div><div><span class=sub>Volume 24 h</span><b>'+big(x.total_volume||0)+'</b></div>'
   +'<div><span class=sub>Depuis le plus haut</span><b>'+Math.round(x.ath_change_percentage||0)+' %</b></div><div><span class=sub>30 jours</span><b>'+Math.round(x.price_change_percentage_30d_in_currency||0)+' %</b></div></div>'
   +(b?'<div class=sub style="margin:6px 0;color:#ffd78a">'+(b[0]=='x'?'⛔':'⚠️')+' Charia : '+b[1]+'</div>':'')
   +'<div style="display:flex;gap:6px;margin-top:8px"><a class=btn href="https://www.tradingview.com/chart/?symbol='+s+'USDT" target=_blank>📈 Graphique</a><a class=btn style="background:#2a3542" href="https://www.coingecko.com/fr/pi%C3%A8ces/'+x.id+'" target=_blank>ℹ️ Fiche</a></div></div></details>'}
})();
</script>"""


def searchbox():
    """Barre de recherche (en haut de l'accueil) : la fiche s'affiche juste en dessous, au même format que le tableau."""
    return (CSS + '<form id=msf style="margin:4px 0 10px"><input id=msq type=search enterkeyhint=search '
            'placeholder="🔎 Chercher une crypto : BTC, MUBARAK, PEPE…" autocomplete=off></form><div id=msr style="margin-bottom:8px"></div>')


def card():
    d = data()
    if not d:
        return ""
    by = {}
    for x in d:
        by.setdefault(x["s"], x)
    hold = _holdings()
    liquid = [x for x in d if x["c24"] is not None and x["mc"] >= 100e6 and x["v"] >= 5e6]
    wide = [x for x in d if x["c24"] is not None and x["mc"] >= 20e6 and x["v"] >= 2e6]
    up = sorted(wide, key=lambda x: -x["c24"])[:10]
    dn = sorted(wide, key=lambda x: x["c24"])[:10]
    dn7 = sorted([x for x in liquid if x["c7"] is not None and (x["r"] or 999) <= 100], key=lambda x: x["c7"])[:10]
    vol = sorted([x for x in liquid if not (abs(x["c24"] or 0) < 1 and 0.97 < (x["p"] or 0) < 1.03)], key=lambda x: -x["v"])[:10]
    nhi, nlo = near_records(d)
    hh = hot(d)
    tr = []
    for t in trending_full()[:10]:
        tr.append(dict(t, **{k: v for k, v in (by.get(t["s"]) or {}).items() if v is not None}))
    mine = [by[s] for s in watchlist() if s in by]
    try:
        stk = stocks()
    except Exception:
        stk = []
    H = lambda x: hold.get(x["s"])
    dist = lambda k: (lambda x: (k.upper(), x.get(k + "c"), f'<span class=sub style="font-size:12px">{(x.get(k + "c") or 0):+.0f}%</span>' + (" 🆕" if _recent(x.get(k + "d")) else "")))
    tabs = [
        ("🔥 Chaudes", [(t[1], ("1h", t[1].get("c1h"), None)) for t in hh], "Beaucoup de volume par rapport à leur taille, mouvement sur 1 h, 🔎 très recherchées."),
        ("⭐ Les miennes", [(x, None) for x in mine], "Tes cryptos et celles de ton portefeuille."),
        ("📈 Mes actions", [(x, None) for x in stk], "Tes actions et ETF suivis, prix convertis en dollars · variation sur 1 jour et 5 jours de bourse (Yahoo)."),
        ("🔎 Recherches", [(x, None) for x in tr], "Les plus recherchées sur CoinGecko (tout le marché, 24 h)."),
        ("🚀 Hausses", [(x, None) for x in up], "Plus fortes hausses sur 24 h (capitalisation > 20 M$)."),
        ("🩸 Baisses", [(x, None) for x in dn], "Plus fortes baisses sur 24 h (capitalisation > 20 M$)."),
        ("📊 Volume", [(x, ("Vol.", x["v"], f'<span class=sub style="font-size:12px">{_vol(x["v"])}</span>')) for x in vol], "Les plus échangées sur 24 h."),
        ("📉 7 jours", [(x, None) for x in dn7], "Plus grosses chutes de la semaine (top 100)."),
        ("🏔️ Près ATH", [(x, dist("ath")(x)) for x in nhi], "Les plus proches de leur plus haut historique · 🆕 record ces 48 h."),
        ("🕳️ Près ATL", [(x, dist("atl")(x)) for x in nlo], "Les plus proches de leur plus bas historique · 🆕 nouveau plus bas ces 48 h."),
    ]
    out = CSS
    out += '<div class=mvt>' + "".join(f'<input type=radio name=mvt id=mv{i}{" checked" if i == 0 else ""}>' for i in range(len(tabs)))
    out += '<div class=tl>' + "".join(f'<label for=mv{i}>{n}</label>' for i, (n, _, _) in enumerate(tabs)) + "</div>"
    for i, (n, rows, note) in enumerate(tabs):
        mlab = (rows[0][1] or ("1h",))[0] if rows else "1h"
        out += (f'<div class="tp tp{i}{" h1" if mlab == "1h" else ""}"><div class=sub style="margin:0 2px 4px">{note}</div>'
                f'<div class=mhead><span data-k=s>Crypto</span><span data-k=p>Prix</span><span data-k=m>{mlab}</span><span data-k=d>24h</span><span data-k=w>7j</span><span>7 jours</span></div>'
                + ("".join(trow(x, mid, H(x)) for x, mid in rows) or '<div class=sub style="padding:10px 2px">Rien pour l' + chr(39) + 'instant.</div>') + "</div>")
    out += "<style>" + "".join(f"#mv{i}:checked~.tl label[for=mv{i}]{{background:#5aa9ff;color:#07121d}}#mv{i}:checked~.tp{i}{{display:block}}" for i in range(len(tabs))) + "</style></div>"
    try:
        import sharia, json as _j
        shm = {k: [v[0], v[1][:60]] for k, v in (sharia._data.get("m") or sharia._load().get("m") or {}).items()}
        shm.update(sharia.MANUAL)
    except Exception:
        shm = {}
    import json as _j
    out += ('<script>function qgIA(s){var f=document.createElement("form");f.method="post";f.action="/qg";'
            '[["act","iaask"],["back","marche"],["q","Explique-moi simplement pourquoi "+s+" bouge comme ça en ce moment, et si ça m\\u0027intéresse pour mon DCA ou pas."]].forEach(function(a){'
            'var i=document.createElement("input");i.type="hidden";i.name=a[0];i.value=a[1];f.appendChild(i)});document.body.appendChild(f);f.submit()}</script>')
    out += ('<script>function qgAl(s,k,p){var v=prompt("🔔 Préviens-moi quand "+s+" atteint quel prix (en $) ?\\nPrix actuel : "+p,"");'
            'if(!v)return;var f=document.createElement("form");f.method="post";f.action="/qg";[["act","pxadd"],["sym",s],["k",k],["px",v]].forEach(function(a){'
            'var i=document.createElement("input");i.type="hidden";i.name=a[0];i.value=a[1];f.appendChild(i)});document.body.appendChild(f);f.submit()}</script>')
    out += JS.replace("__SH__", _j.dumps(shm, ensure_ascii=False)).replace("__HOLD__", _j.dumps({k: round(v, 6) for k, v in hold.items()}))
    out += ('<div class=sub style="margin-top:8px">Touche une ligne pour l' + chr(39) + 'aperçu (graphique 7 jours, records, volume, liens) · touche un titre de colonne pour trier. '
            'CoinGecko, mis à jour toutes les 3 min. ⛔/⚠️ = avis charia indicatif. Information, pas un conseil.</div>')
    return out
