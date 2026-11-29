
import sys, json, os, time, requests, numpy as np, pandas as pd
from common import issue, FEE, BASE
TH=float(sys.argv[1]); name="flux"+sys.argv[1].replace(".",""); L=f"FLUX ACHETEURS z>{TH}"
f=f"state_{name}.json"
st=json.load(open(f)) if os.path.exists(f) else {"cash":1000.0,"pos":{},"history":[],"trades":[],"last_bar":0}
SL=0.05; TP=0.08; TRAIL=0.05; MAXH=48; MAXP=10; SZ=0.10; SLIP=0.002; WIN=3
ST={"USDC","FDUSD","TUSD","DAI","USDP","EUR","BUSD","USDE","PAXG","WBTC","USD1","RLUSD","XAUT","USDS","PYUSD","EURI","BFUSD","WBETH","AEUR","XUSD","U"}
now=time.time(); day=time.strftime("%Y-%m-%d %H:%M",time.gmtime()); msgs=[]
bar=int(now//3600)*3600*1000
if bar<=st.get("last_bar",0): print(L,"deja passe cette heure"); raise SystemExit
st["last_bar"]=bar
def zl(x,n):
    lag=(n-1)//2; return (x+(x-x.shift(lag))).ewm(span=n,adjust=False).mean()
def rsi(c,n=14):
    d=c.diff(); u=d.clip(lower=0).ewm(alpha=1/n).mean(); dn=(-d).clip(lower=0).ewm(alpha=1/n).mean(); return 100-100/(1+u/dn)
def kl(s,lim):
    k=requests.get(BASE+"/klines",params=dict(symbol=s,interval="1h",limit=lim),timeout=20).json()
    d=pd.DataFrame(k).iloc[:,[2,3,4,7,10]].astype(float); d.columns=["h","l","c","v","tb"]; return d.iloc[:-1]
for s in list(st["pos"]):
    p=st["pos"][s]
    try: d=kl(s,4)
    except Exception: continue
    why=None
    for _,r in d.iterrows():
        if not p.get("half") and r.l<=p["entry"]*(1-SL): why=f"stop -{SL:.0%}"; px=p["entry"]*(1-SL); break
        if not p.get("half") and r.h>=p["entry"]*(1+TP):
            q=p["qty"]/2; got=q*p["entry"]*(1+TP)*(1-FEE-SLIP); st["cash"]+=got; p["qty"]-=q; p["half"]=True
            st["trades"].append(dict(day=day,side="VENTE",sym=s,price=p["entry"]*(1+TP),pnl=round(TP-FEE-SLIP,4),why="moitie a +8 %"))
            msgs.append((f"[{L}] GAIN PARTIEL {s[:-4]} +{TP:.0%}","Moitie vendue, le reste suit un stop suiveur."))
        p["peak"]=max(p.get("peak",p["entry"]),r.h)
        if p.get("half") and r.l<=p["peak"]*(1-TRAIL): why="stop suiveur"; px=p["peak"]*(1-TRAIL); break
    p["last"]=float(d.c.iloc[-1])
    if not why and now-p["t"]>MAXH*3600: why=f"duree max {MAXH} h"; px=p["last"]
    if why:
        got=p["qty"]*px*(1-FEE-SLIP); st["cash"]+=got; pnl=px/p["entry"]-1-FEE-SLIP
        st["trades"].append(dict(day=day,side="VENTE",sym=s,price=px,pnl=round(pnl,4),why=why))
        msgs.append((f"[{L}] VENTE {s[:-4]} {pnl:+.1%}",f"{why}. Vente fictive a {px:g} $."))
        del st["pos"][s]
t=pd.DataFrame(requests.get(BASE+"/ticker/24hr",timeout=30).json())
t=t[t.symbol.str.endswith("USDT")&~t.symbol.str[:-4].isin(ST)]; t["qv"]=t.quoteVolume.astype(float)
U=t[t.qv>2e6].sort_values("qv",ascending=False).symbol.head(150).tolist()
eq=st["cash"]+sum(p["qty"]*p.get("last",p["entry"]) for p in st["pos"].values()); cands=[]
for s in U:
    if s in st["pos"]: continue
    try: d=kl(s,260)
    except Exception: continue
    if len(d)<250: continue
    c,v,tb=d.c,d.v,d.tb
    share=tb.rolling(WIN).sum()/v.rolling(WIN).sum()
    z=(share-share.rolling(168).mean())/share.rolling(168).std()
    rv=v.rolling(WIN).sum()/(v.shift(WIN).rolling(168).mean()*WIN)
    m=zl(c,12)-zl(c,26); g=m.ewm(span=9,adjust=False).mean(); cross=((m>g)&(m.shift()<=g.shift())).tail(3).any()
    if z.iloc[-1]>TH and rv.iloc[-1]>1.5 and rsi(c).iloc[-1]<70 and cross: cands.append((float(z.iloc[-1]),s,float(c.iloc[-1])))
for zz,s,px in sorted(cands,reverse=True):
    if len(st["pos"])>=MAXP: break
    a=min(eq*SZ,st["cash"])
    if a<5: break
    st["cash"]-=a; e=px*(1+SLIP)
    st["pos"][s]=dict(qty=a*(1-FEE)/e,entry=e,cost=a,last=px,t=now,peak=e)
    st["trades"].append(dict(day=day,side="ACHAT",sym=s,price=e,amount=round(a,2)))
    msgs.append((f"[{L}] ACHAT {s[:-4]}",f"Pression acheteuse forte (z={zz:.1f}) et croisement MACD Zero Lag. Achat fictif a {e:g} $ pour {a:.2f} EUR."))
eq=st["cash"]+sum(p["qty"]*p.get("last",p["entry"]) for p in st["pos"].values())
st["history"].append(dict(day=day,equity=round(eq,2),positions=len(st["pos"])))
st["history"]=st["history"][-2000:]
json.dump(st,open(f,"w"),indent=1)
for a,b in msgs: issue(a,b+f"\n\nCapital fictif {L} : {eq:.2f} EUR (depart 1000 EUR).")
print(L,day,round(eq,2),[m[0] for m in msgs])
