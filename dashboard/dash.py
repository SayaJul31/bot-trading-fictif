#!/usr/bin/env python3
import os, json, csv, html, base64, time, glob
from http.server import HTTPServer, BaseHTTPRequestHandler
H=os.path.expanduser("~")
LIVE=os.environ.get("QA_DATA",H+"/live-data"); AL=H+"/alertes-data"
PWD=os.environ.get("DASH_PASSWORD","")
def rd(p):
    try: return open(p,encoding="utf-8").read()
    except Exception: return None
def tail_csv(p,n=15):
    try:
        rows=list(csv.reader(open(p,encoding="utf-8")))
        return rows[:1],rows[1:][-n:][::-1]
    except Exception: return [],[]
def tbl(head,rows):
    if not rows: return "<p class=m>Rien pour l'instant</p>"
    h="".join(f"<th>{html.escape(c)}</th>" for c in (head[0] if head else []))
    b="".join("<tr>"+"".join(f"<td>{html.escape(str(c))}</td>" for c in r)+"</tr>" for r in rows)
    return f"<div class=s><table><tr>{h}</tr>{b}</table></div>"
def kv(d,depth=0):
    if isinstance(d,dict):
        return "<ul>"+"".join(f"<li><b>{html.escape(str(k))}</b> : {kv(v,depth+1) if isinstance(v,(dict,list)) else html.escape(str(v))}</li>" for k,v in list(d.items())[:40])+"</ul>"
    if isinstance(d,list):
        return "<ul>"+"".join(f"<li>{kv(v,depth+1) if isinstance(v,(dict,list)) else html.escape(str(v))}</li>" for v in d[:20])+"</ul>"
    return html.escape(str(d))
def svc(n):
    return os.popen(f"systemctl is-active {n} 2>/dev/null").read().strip() or "?"
def page():
    st=rd(LIVE+"/qa_state.json"); cards=[]
    sv=" ".join(f"<span class='p {'g' if svc(n)=='active' else 'r'}'>{n} : {svc(n)}</span>" for n in ("quantum-alpha","alertes"))
    up=os.popen("uptime -p").read().strip(); mem=os.popen("free -m | awk 'NR==2{print $3\"/\"$2\" Mo\"}'").read().strip()
    cards.append(f"<div class=c><h2>🖥️ Serveur</h2>{sv}<p>{html.escape(up)} · RAM {html.escape(mem)}</p>{'<p class=r2>⛔ ARRÊT D URGENCE ACTIF</p>' if os.path.exists(LIVE+'/STOP') else ''}</div>")
    try: cards.append("<div class=c><h2>🤖 Quantum Alpha</h2>"+kv(json.loads(st))+"</div>")
    except Exception: cards.append("<div class=c><h2>🤖 Quantum Alpha</h2><p class=m>État indisponible</p></div>")
    h,r=tail_csv(LIVE+"/qa_journal.csv"); cards.append("<div class=c><h2>📒 Derniers trades</h2>"+tbl(h,r)+"</div>")
    al=sorted(glob.glob(AL+"/*.json"),key=os.path.getmtime)[-3:]
    a="".join(f"<h3>{html.escape(os.path.basename(p))}</h3>"+kv(json.loads(rd(p) or "{}")) for p in al) if al else "<p class=m>Aucune donnée</p>"
    cards.append("<div class=c><h2>🚨 Alertes</h2>"+a+"</div>")
    return f"""<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><meta http-equiv=refresh content=60><title>Tableau de bord</title><style>
body{{font-family:-apple-system,sans-serif;background:#0f1720;color:#e6edf3;margin:0;padding:12px}}h1{{font-size:20px}}
.g2{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}}.c{{background:#16212c;border-radius:12px;padding:12px;overflow:hidden}}
h2{{font-size:16px;margin:0 0 8px;color:#6cb6ff}}h3{{font-size:13px;color:#b26a00}}ul{{padding-left:16px;margin:4px 0;font-size:13px}}
.p{{display:inline-block;padding:3px 8px;border-radius:8px;margin:2px;font-size:12px}}.g{{background:#1d7a4c}}.r{{background:#a3261e}}.r2{{color:#ff6b6b;font-weight:bold}}
.m{{color:#8b949e}}.s{{overflow-x:auto}}table{{border-collapse:collapse;font-size:11px}}td,th{{padding:3px 6px;border-bottom:1px solid #2a3846;white-space:nowrap}}
</style></head><body><h1>📊 Tableau de bord · {time.strftime('%d/%m %H:%M')}</h1><div class=g2>{''.join(cards)}</div></body></html>"""
class Hd(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self):
        ok=base64.b64encode(f"julien:{PWD}".encode()).decode()
        if not PWD or self.headers.get("Authorization")!="Basic "+ok:
            self.send_response(401); self.send_header("WWW-Authenticate",'Basic realm="dash"'); self.end_headers(); return
        b=page().encode(); self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.end_headers(); self.wfile.write(b)
HTTPServer(("0.0.0.0",int(os.environ.get("DASH_PORT","8080"))),Hd).serve_forever()
