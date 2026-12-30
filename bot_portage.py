"""Portage du financement (cash and carry), argent fictif.
Achat au comptant + vente du meme montant a terme : le prix s'annule, on encaisse le financement paye par la foule a levier.
Verifie toutes les heures (Hyperliquid paie chaque heure) mais decide sur la moyenne de 7 jours : aller plus vite perd tout en frais.
Regles figees le 30/12/2026. Test Binance, 30 cryptos : 2023-2024 +8,4 %/an, 2025-2026 +1,3 %/an.
Test a 1 h sur 90 jours Hyperliquid : -13,7 % (frais), a 7 jours : +0,3 %."""
import json, os, time, requests
F="state_portage.json"; L="PORTAGE FINANCEMENT"; IN_=0.10; OUT=0.0; SLOTS=5; COST=0.002   # frais + glissement, par sens
U="BTC ETH SOL XRP BNB DOGE ADA AVAX LINK LTC UNI AAVE NEAR CRV ARB INJ SUI ZEC HYPE ENA".split()
def hl(b): 
    r=requests.post("https://api.hyperliquid.xyz/info",json=b,timeout=20); r.raise_for_status(); return r.json()

def valeur(p):
    """Gain latent : comptant + terme (s'annulent presque) + financement encaisse - frais d'entree."""
    return p["qty"]*((p["spot"]-p["spot0"])-(p["perp"]-p["perp0"]))+p["fund"]-p["fee"]

def main():
    from common import issue, BASE
    st=json.load(open(F)) if os.path.exists(F) else {"cash":1000.0,"pos":{},"history":[],"trades":[]}
    now=time.time(); day=time.strftime("%Y-%m-%d %H:%M",time.gmtime()); msgs=[]
    px={x["symbol"]:float(x["price"]) for x in requests.get(BASE+"/ticker/price",timeout=20).json()}
    m,cx=hl({"type":"metaAndAssetCtxs"}); perp={u["name"]:float(c["markPx"]) for u,c in zip(m["universe"],cx) if c.get("markPx")}
    moy={}
    for c in U:
        s=c+"USDT"
        if s not in px or c not in perp: continue
        try: h=hl({"type":"fundingHistory","coin":c,"startTime":int((now-7*86400)*1000)})
        except Exception: continue
        if len(h)>=150: moy[s]=sum(float(x["fundingRate"]) for x in h)/len(h)*24*365
        p=st["pos"].get(s)
        if p:
            for x in h:
                if x["time"]>p["paid"]: p["fund"]+=float(x["fundingRate"])*p["qty"]*perp[c]; p["paid"]=x["time"]
        time.sleep(.1)
    for s in list(st["pos"]):
        p=st["pos"][s]; p["spot"]=px.get(s,p["spot"]); p["perp"]=perp.get(s[:-4],p["perp"]); p["last"]=p["spot"]
        if s in moy and moy[s]<=OUT:
            out=p["cost"]+valeur(p)-p["qty"]*p["spot"]*COST; pnl=out/p["cost"]-1; st["cash"]+=out; del st["pos"][s]
            st["trades"].append(dict(day=day,side="VENTE",sym=s,price=p["spot"],pnl=round(pnl,4),why="financement retombe"))
            msgs.append((f"[{L}] FERMETURE {s[:-4]} {pnl:+.2%}",f"Le financement moyen sur 7 jours est retombe a {moy[s]:+.1%} par an. Encaisse : {p['fund']:.2f} EUR."))
    eq=st["cash"]+sum(p["cost"]+valeur(p) for p in st["pos"].values())
    for s in sorted([s for s in moy if s not in st["pos"] and moy[s]>IN_],key=lambda s:-moy[s])[:max(0,SLOTS-len(st["pos"]))]:
        a=min(eq/SLOTS,st["cash"])
        if a<5: break
        w=a/2; st["cash"]-=a      # moitie au comptant, moitie en garantie de la vente a terme (pas de levier)
        st["pos"][s]=dict(cost=a,qty=w/px[s],spot0=px[s],perp0=perp[s[:-4]],spot=px[s],perp=perp[s[:-4]],last=px[s],entry=px[s],fund=0.0,fee=w*COST,paid=int(now*1000),day=day)
        st["trades"].append(dict(day=day,side="ACHAT",sym=s,price=px[s],amount=round(a,2)))
        msgs.append((f"[{L}] OUVERTURE {s[:-4]}",f"Achat au comptant et vente a terme de {w:.0f} EUR chacun. Financement moyen sur 7 jours : {moy[s]:+.1%} par an."))
    eq=st["cash"]+sum(p["cost"]+valeur(p) for p in st["pos"].values())
    st["taux"]={s[:-4]:round(v*100,1) for s,v in sorted(moy.items(),key=lambda x:-x[1])}
    st["history"].append(dict(day=day,equity=round(eq,2),positions=len(st["pos"]))); st["history"]=st["history"][-3000:]
    json.dump(st,open(F,"w"),indent=1)
    for t,b in msgs: issue(t,b+f"\n\nCapital fictif {L} : {eq:.2f} EUR (depart 1000 EUR).")
    print(L,day,round(eq,2),st["taux"],[m[0] for m in msgs])

if __name__=="__main__": main()
