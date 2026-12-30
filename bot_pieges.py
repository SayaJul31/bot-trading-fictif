"""Chasseur de pieges (4h, argent fictif).
Idee : quand au moins 60 % des cryptos cassent leur support en meme temps, les petits se font liquider.
On achete celles qui repassent aussitot au-dessus du support avec du volume, et on garde 5 jours.
Regles figees le 30/12/2026 apres un test sur 4 ans (voir la fin de l'entete) : ne pas les retoucher en cours de route.
Test, 0,2 % de frais : 2023-2024 +1,7 % par trade (573) ; 2025-2026 +0,09 % (499), soit l'equilibre."""
import json, os, time, requests, numpy as np, pandas as pd
F="state_pieges.json"; L="CHASSEUR DE PIEGES"; HOLD=5*86400; SLOTS=20; PANIC=0.60; N=50; BAR=14400
U="BTC ETH SOL XRP BNB DOGE ADA AVAX LINK LTC DOT TRX UNI AAVE NEAR ATOM ETC FIL BCH XLM ALGO SAND MANA CRV APE OP ARB INJ GALA AXS EOS FTM MATIC WAVES ZEC DASH LDO DYDX ENS SUI".split()

def lire(d):
    """d : bougies 4h cloturees (o,h,l,c,v). Renvoie (support casse ?, signal d'achat ?) sur la derniere bougie."""
    o,l,c,v=d.o.values,d.l.values,d.c.values,d.v.values
    if len(c)<N+25: return None
    sup=l[-N-3:-3].min(); bas=min(l[-1],l[-2])
    vol=max(v[-1],v[-2])>1.5*v[-22:-2].mean()
    return bool(bas<sup), bool(bas<sup*.998 and c[-1]>sup and c[-1]>o[-1] and c[-3]>sup and vol)

def main():
    from common import issue, FEE, BASE
    st=json.load(open(F)) if os.path.exists(F) else {"cash":1000.0,"pos":{},"history":[],"trades":[],"last_bar":0}
    now=time.time(); day=time.strftime("%Y-%m-%d %H:%M",time.gmtime()); msgs=[]
    px={x["symbol"]:float(x["price"]) for x in requests.get(BASE+"/ticker/price",timeout=20).json()}
    for s in list(st["pos"]):
        p=st["pos"][s]; p["last"]=px.get(s,p["last"])
        if now-p["t"]>=HOLD:
            out=p["qty"]*p["last"]*(1-FEE); pnl=out/p["cost"]-1; st["cash"]+=out; del st["pos"][s]
            st["trades"].append(dict(day=day,side="VENTE",sym=s,price=p["last"],pnl=round(pnl,4),why="5 jours"))
            msgs.append((f"[{L}] VENTE {s[:-4]} {pnl:+.1%}",f"Vente fictive a {p['last']:g} $ apres 5 jours."))
    bar=int(now//BAR)*BAR
    if bar>st.get("last_bar",0):
        R={}
        for b in U:
            try:
                k=requests.get(BASE+"/klines",params=dict(symbol=b+"USDT",interval="4h",limit=N+40),timeout=20).json()
                k=[x for x in k if x[0]/1000<bar]
                if not k or k[-1][0]/1000!=bar-BAR: continue       # crypto retiree ou donnees en retard
                d=pd.DataFrame(k).iloc[:,[1,2,3,4,7]].astype(float); d.columns=list("ohlcv"); r=lire(d)
            except Exception: continue
            if r: R[b+"USDT"]=r
        if len(R)>=20:
            st["last_bar"]=bar; part=sum(r[0] for r in R.values())/len(R); st["panique"]=round(part,3)
            eq=st["cash"]+sum(p["qty"]*p["last"] for p in st["pos"].values())
            for s in [s for s,r in R.items() if r[1] and s not in st["pos"] and s in px] if part>=PANIC else []:
                a=min(eq/SLOTS,st["cash"])
                if a<5 or len(st["pos"])>=SLOTS: break
                st["cash"]-=a; st["pos"][s]=dict(qty=a*(1-FEE)/px[s],entry=px[s],cost=a,last=px[s],t=now,day=day)
                st["trades"].append(dict(day=day,side="ACHAT",sym=s,price=px[s],amount=round(a,2)))
                msgs.append((f"[{L}] ACHAT {s[:-4]}",f"Achat fictif a {px[s]:g} $ pour {a:.0f} EUR. {part:.0%} des cryptos ont casse leur support, {s[:-4]} est repassee au-dessus. Vente dans 5 jours."))
    eq=st["cash"]+sum(p["qty"]*p["last"] for p in st["pos"].values())
    st["history"].append(dict(day=day,equity=round(eq,2),positions=len(st["pos"]))); st["history"]=st["history"][-3000:]
    json.dump(st,open(F,"w"),indent=1)
    for t,b in msgs: issue(t,b+f"\n\nCapital fictif {L} : {eq:.2f} EUR (depart 1000 EUR).")
    print(L,day,round(eq,2),"panique",st.get("panique"),[m[0] for m in msgs])

if __name__=="__main__": main()
