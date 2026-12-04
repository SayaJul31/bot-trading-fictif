"""Quantum Alpha - boucle principale : collecte WebSocket, regimes, strategies, cerveau, risque, publication."""
import asyncio, json, time, os, random, subprocess, logging
import requests, websockets
from .config import CFG, DATA
from .market import Sym, backfill_bar, features
from .regime import detect
from . import strategies as S
from .brain import summary, status, size_frac, monte_carlo
from .portfolio import Portfolio
from .risk import Risk

REST = "https://data-api.binance.vision"
SPOT_WS = "wss://data-stream.binance.vision/stream?streams="
FUT_REST = "https://fapi.binance.com"
FUT_WS = "wss://fstream.binance.com/stream?streams=!forceOrder@arr/!markPrice@arr@1s"
OKX_WS = "wss://ws.okx.com:443/ws/v5/public"
OKX_REST = "https://www.okx.com"
STABLE = {"USDC", "FDUSD", "TUSD", "USDP", "DAI", "BUSD", "EUR", "USD1", "RLUSD", "USDE", "XUSD", "PAXG",
          "AEUR", "EURI", "BFUSD", "USDS", "XAUT"}
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.info


class Engine:
    def __init__(self):
        self.pf = Portfolio()
        self.risk = Risk(self.pf)
        self.syms = {}
        self.regime, self.regime_info = "chauffe", {}
        self.futures_ok = False
        self.okx_ok = False
        self.okx_deriv_ok = False             # secours : derives OKX si Binance Futures est injoignable
        self.okx_ct = {}
        self.liq_all = []
        self.last_ref = time.time()
        self.cross_last = {}

    def derivs_ok(self):
        return self.futures_ok or self.okx_deriv_ok

    def derivs_src(self):
        return "OK (Binance)" if self.futures_ok else "OK (OKX, secours)" if self.okx_deriv_ok else "indisponibles"

    # ---------- donnees ----------
    def get(self, base, path, **p):
        r = requests.get(base + path, params=p, timeout=20)
        r.raise_for_status()
        return r.json()

    def universe(self):
        out = []
        for x in self.get(REST, "/api/v3/ticker/24hr"):
            s = x["symbol"]
            if not s.endswith("USDT"):
                continue
            b = s[:-4]
            if b in STABLE or b.endswith(("UP", "DOWN", "BULL", "BEAR")) or (b.endswith("B") and b != "BNB"):
                continue
            out.append((float(x["quoteVolume"]), s))
        out.sort(reverse=True)
        names = [s for _, s in out[:CFG["top"]]]
        if "BTCUSDT" not in names:
            names.insert(0, "BTCUSDT")
        return names

    def backfill(self, name):
        s = self.syms.setdefault(name, Sym(name))
        if len(s.bars) < 240:
            now = time.time() * 1000
            for r in self.get(REST, "/api/v3/klines", symbol=name, interval="1m", limit=300):
                if r[6] < now:
                    s.bars.append(backfill_bar(r))
            s.price = s.bars[-1]["c"] if s.bars else None

    async def spot_stream(self, names):
        streams = "/".join(f"{n.lower()}@kline_1m/{n.lower()}@depth10@1000ms" for n in names)
        async with websockets.connect(SPOT_WS + streams, ping_interval=20, ping_timeout=30, max_size=2 ** 22) as ws:
            log(f"flux comptant ouvert ({len(names)} cryptos)")
            async for msg in ws:
                m = json.loads(msg)
                st, d = m.get("stream", ""), m.get("data", {})
                name = st.split("@")[0].upper()
                s = self.syms.get(name)
                if not s:
                    continue
                if "@kline" in st:
                    if not s.on_kline(d["k"]):
                        self.risk.health["bad_data"] += 1
                        self.pf.log("ALERTE", "", name, "", "prix aberrant ignore (protection donnees)")
                    self.pf.check_exits(s)
                else:
                    s.on_depth(d)

    async def futures_stream(self):
        while True:
            try:
                async with websockets.connect(FUT_WS, ping_interval=20, ping_timeout=30, max_size=2 ** 23) as ws:
                    log("flux derives ouvert")
                    async for msg in ws:
                        self.futures_ok = True
                        d = json.loads(msg).get("data")
                        if isinstance(d, list):
                            for x in d:
                                s = self.syms.get(x.get("s"))
                                if s and x.get("r") not in (None, ""):
                                    s.funding, s.next_funding = float(x["r"]), int(x["T"])
                        elif isinstance(d, dict) and d.get("e") == "forceOrder":
                            o = d["o"]
                            if o.get("S") == "SELL":
                                usd = float(o["ap"]) * float(o["z"])
                                self.liq_all.append((time.time(), usd))
                                s = self.syms.get(o["s"])
                                if s:
                                    s.liq.append((time.time(), usd))
            except Exception as e:
                self.futures_ok = False
                log(f"derives indisponibles: {e!r}")
                await asyncio.sleep(120)

    async def oi_poller(self):
        while True:
            if self.futures_ok:
                for n in list(self.syms):
                    try:
                        d = await asyncio.to_thread(self.get, FUT_REST, "/fapi/v1/openInterest", symbol=n)
                        self.syms[n].oi.append((time.time(), float(d["openInterest"])))
                    except Exception:
                        pass
                    await asyncio.sleep(0.3)
            elif self.okx_deriv_ok:
                try:   # une seule requete OKX pour tous les perpetuels ; oiCcy = en unites de la crypto, comme Binance
                    d = await asyncio.to_thread(self.get, OKX_REST, "/api/v5/public/open-interest", instType="SWAP")
                    now = time.time()
                    for x in d.get("data", []):
                        iid = x.get("instId", "")
                        if iid.endswith("-USDT-SWAP"):
                            s = self.syms.get(iid[:-10] + "USDT")
                            if s and x.get("oiCcy"):
                                s.oi.append((now, float(x["oiCcy"])))
                except Exception as e:
                    log(f"open interest OKX indisponible: {e!r}")
            await asyncio.sleep(300)

    async def okx_derivs_stream(self, names):
        """Secours : taux de financement + liquidations des perpetuels OKX (USDT), utilises seulement si Binance Futures ne repond pas."""
        while True:
            try:
                d = await asyncio.to_thread(self.get, OKX_REST, "/api/v5/public/instruments", instType="SWAP")
                self.okx_ct = {x["instId"]: float(x["ctVal"]) for x in d.get("data", []) if x.get("ctVal")}
                ids = [n[:-4] + "-USDT-SWAP" for n in names if n[:-4] + "-USDT-SWAP" in self.okx_ct]
                args = [{"channel": "liquidation-orders", "instType": "SWAP"}] + [{"channel": "funding-rate", "instId": i} for i in ids]
                async with websockets.connect(OKX_WS, ping_interval=None, max_size=2 ** 22) as ws:
                    await ws.send(json.dumps({"op": "subscribe", "args": args}))
                    log(f"flux derives OKX ouvert ({len(ids)} perpetuels)")
                    async def pinger():
                        while True:
                            await asyncio.sleep(20)
                            await ws.send("ping")
                    pt = asyncio.create_task(pinger())
                    try:
                        async for msg in ws:
                            if msg == "pong":
                                continue
                            if self.futures_ok:          # Binance prioritaire : pas de double comptage
                                self.okx_deriv_ok = False
                                continue
                            m = json.loads(msg)
                            ch = m.get("arg", {}).get("channel")
                            for x in m.get("data", []):
                                iid = x.get("instId", "")
                                if not iid.endswith("-USDT-SWAP"):
                                    continue
                                s = self.syms.get(iid[:-10] + "USDT")
                                if ch == "funding-rate":
                                    if s and x.get("fundingRate") not in (None, "") and x.get("fundingTime"):
                                        s.funding, s.next_funding = float(x["fundingRate"]), int(x["fundingTime"])
                                        self.okx_deriv_ok = True
                                elif ch == "liquidation-orders":
                                    ct = self.okx_ct.get(iid)
                                    for o in x.get("details", []):
                                        t = int(o.get("ts", 0)) / 1000
                                        # liquidation d'une position LONGUE (vente forcee), comme le filtre SELL de Binance ; recente seulement
                                        if ct and o.get("side") == "sell" and o.get("posSide") in ("long", "net") and time.time() - t < 600:
                                            usd = float(o["bkPx"]) * float(o["sz"]) * ct
                                            self.liq_all.append((t, usd))
                                            if s:
                                                s.liq.append((t, usd))
                                            self.okx_deriv_ok = True
                    finally:
                        pt.cancel()
            except Exception as e:
                self.okx_deriv_ok = False
                log(f"derives OKX indisponibles: {e!r}")
                await asyncio.sleep(120)

    async def okx_stream(self, names):
        args = [{"channel": "tickers", "instId": n[:-4] + "-USDT"} for n in names]
        while True:
            try:
                async with websockets.connect(OKX_WS, ping_interval=None, max_size=2 ** 22) as ws:
                    await ws.send(json.dumps({"op": "subscribe", "args": args}))
                    log("flux OKX ouvert")
                    async def pinger():
                        while True:
                            await asyncio.sleep(20)
                            await ws.send("ping")
                    pt = asyncio.create_task(pinger())
                    try:
                        async for msg in ws:
                            if msg == "pong":
                                continue
                            m = json.loads(msg)
                            for x in m.get("data", []):
                                s = self.syms.get(x["instId"].replace("-", ""))
                                if s and x.get("bidPx") and x.get("askPx"):
                                    s.okx_bid, s.okx_ask, s.okx_t = float(x["bidPx"]), float(x["askPx"]), time.time()
                                    self.okx_ok = True
                    finally:
                        pt.cancel()
            except Exception as e:
                self.okx_ok = False
                log(f"OKX indisponible: {e!r}")
                await asyncio.sleep(120)

    # ---------- decisions ----------
    def stats(self, name):
        return summary(self.pf.st["results"].get(name, []))

    def on_signal(self, strat, s, sig):
        self.pf.open(strat.name, s, sig, 0.0)              # toujours suivi en fantome
        st = self.stats(strat.name)
        frac = size_frac(st)
        if frac <= 0 or strat is S.REFERENCE:
            return
        cost = (s.spread() or 0) + 2 * CFG["fee"] + 2 * CFG["slip"]
        if st["ev"] - cost * 0 - CFG["ev_margin"] <= 0:     # EV mesuree deja nette des frais
            return
        notional = self.pf.equity() * frac
        why = self.risk.check(strat.name, s, notional)
        if why:
            self.pf.st["refused"][why] = self.pf.st["refused"].get(why, 0) + 1
            self.pf.log("REFUS", strat.name, s.name, f"{notional:.2f}", why)
            return
        self.pf.open(strat.name, s, sig, notional)

    def on_minute(self):
        btc = self.syms.get("BTCUSDT")
        now = time.time()
        self.liq_all = [x for x in self.liq_all if x[0] > now - 6 * 3600]
        l15 = sum(u for t, u in self.liq_all if t > now - 900)
        avg15 = sum(u for _, u in self.liq_all) / 24 if self.liq_all else 0
        if btc and btc.new_bar:
            reg, info = detect(btc, l15, avg15)
            self.regime_info = info
            if reg == self.regime:
                self.pending = None
            elif reg == "panique" or self.regime == "chauffe":
                self.pf.log("REGIME", "", "", reg, json.dumps(info))
                self.regime, self.pending = reg, None
            else:
                if not getattr(self, "pending", None) or self.pending[0] != reg:
                    self.pending = (reg, now)
                elif now - self.pending[1] >= 1800:   # le nouveau regime doit durer 30 min
                    self.pf.log("REGIME", "", "", reg, json.dumps(info))
                    self.regime, self.pending = reg, None
        ref_now = now - self.last_ref > CFG["ref_every"]
        cands = []
        for s in self.syms.values():
            if not s.new_bar:
                continue
            s.new_bar = False
            f = features(s)
            if not f or now < s.suspect_until:
                continue
            cands.append((s, f))
            for strat in S.DIRECTIONAL:
                if strat.needs and not self.derivs_ok():
                    continue
                if self.regime not in strat.regimes:
                    continue
                if any(p["strat"] == strat.name and p["sym"] == s.name for p in list(self.pf.st["shadow"].values()) + list(self.pf.st["pos"].values())):
                    continue
                try:
                    sig = strat.signal(s, f, self.regime, {})
                except Exception as e:
                    log(f"{strat.name} {s.name}: {e!r}")
                    sig = None
                if sig:
                    self.on_signal(strat, s, sig)
        if ref_now and cands:
            s, f = random.choice(cands)
            self.on_signal(S.REFERENCE, s, S.REFERENCE.signal(s, f, self.regime, {}))
            self.last_ref = now
        self.carry_step()
        self.cross_step()

    def carry_step(self):
        """Portage du financement : on enregistre chaque portage fictif (comptant + perpetuel) et son resultat net."""
        if not self.derivs_ok():
            return
        C = self.pf.st["carry"]
        cost = 2 * (CFG["fee"] + CFG["perp_fee"]) + 2 * CFG["slip"]
        now_ms = time.time() * 1000
        for s in self.syms.values():
            k = s.name
            if s.funding is None:
                continue
            c = C.get(k)
            if c is None and s.funding >= 0.0003:
                C[k] = dict(t=time.time(), notional=0.0, earned=0.0, next=s.next_funding, cost=cost)
                continue
            if c is None:
                continue
            if now_ms >= c["next"]:
                c["earned"] += s.funding
                c["next"] = s.next_funding if s.next_funding and s.next_funding > now_ms else c["next"] + 8 * 3600 * 1000
            if s.funding < 0.0001 or time.time() - c["t"] > 7 * 86400:
                ret = c["earned"] - c["cost"]
                self.pf.st["results"].setdefault("funding_carry", []).append(round(ret, 6))
                del C[k]

    def cross_step(self):
        if not self.okx_ok:
            return
        cost = 2 * CFG["fee"] + 2 * CFG["slip"]
        now = time.time()
        for s in self.syms.values():
            if not (s.okx_bid and s.bid and now - s.okx_t < 5 and now - s.book_t < 5):
                continue
            gross = max(s.okx_bid / s.ask - 1, s.bid / s.okx_ask - 1)
            if gross > cost and now - self.cross_last.get(s.name, 0) > 60:
                self.cross_last[s.name] = now
                self.pf.st["results"].setdefault("arbitrage_plateformes", []).append(round(gross - cost, 6))
                self.pf.log("OPPORTUNITE", "arbitrage_plateformes", s.name, f"{(gross - cost) * 100:.3f} %", "ecart Binance/OKX net des couts (fictif)")

    # ---------- publication ----------
    def strategies_table(self):
        rows = []
        names = [x.name for x in S.DIRECTIONAL] + list(S.SPECIAL) + [S.REFERENCE.name]
        for n in names:
            st = self.stats(n)
            stat = status(st)
            if n == S.REFERENCE.name:
                stat = "reference (ne trade pas)"
            elif n in S.SPECIAL:
                stat = stat + " - fictif"
            if n == "rebond_liquidations" and not self.derivs_ok():
                stat += " / derives indisponibles"
            f = lambda x: "-" if x is None else f"{x * 100:+.2f} %"
            win = "-" if st["win"] is None else f"{st['win'] * 100:.0f} %"
            pfx = "-" if not st["pf"] else f"{st['pf']:.2f}"
            rows.append(f"| {n} | {stat} | {st['n']} | {f(st['ev'])} | {f(st['lcb'])} | {win} | {pfx} |")
        for d in S.DISABLED:
            rows.append(f"| {d.name} | desactivee : {d.disabled} | - | - | - | - | - |")
        return rows

    def write_status(self):
        pf, st = self.pf, self.pf.st
        eq = pf.equity()
        real = [x for v in st["real"].values() for x in v]
        mc = monte_carlo(real)
        L = ["# Quantum Alpha - bot adaptatif (argent fictif)", "",
             f"Mis a jour : {time.strftime('%d/%m/%Y %H:%M', time.gmtime())} UTC", "",
             f"**Capital : {eq:.2f} EUR ({(eq / CFG['start'] - 1) * 100:+.2f} %)** | liquidites {st['cash']:.2f} | "
             f"plus haut {st['peak']:.2f} | {'ARRETE' if st['halted'] else 'actif'}", "",
             f"**Regime du marche : {self.regime}** {self.regime_info}", "",
             f"Donnees : comptant OK | derives {self.derivs_src()} | OKX {'OK' if self.okx_ok else 'indisponible'} "
             f"| donnees aberrantes rejetees : {self.risk.health['bad_data']}", "",
             "## Strategies (avantage mesure sur tous les signaux, net de frais et slippage)", "",
             f"Une strategie ne trade que si : au moins {CFG['min_n']} resultats ET borne basse de l'esperance > {CFG['ev_margin'] * 100:.2f} %.", "",
             "| Strategie | Statut | Resultats | Esperance | Borne basse | Gagnants | Profit factor |",
             "|---|---|---|---|---|---|---|"] + self.strategies_table() + ["",
             "## Positions reelles (fictives)", "", "| Strategie | Crypto | Entree | Prix | Latent | Pourquoi |", "|---|---|---|---|---|---|"]
        for p in st["pos"].values():
            px = pf.prices.get(p["sym"], p["entry"])
            L.append(f"| {p['strat']} | {p['sym']} | {p['entry']:.6g} | {px:.6g} | {(px / p['entry'] - 1) * 100:+.2f} % | {p['why']} |")
        L += ["", f"Signaux suivis en fantome en cours : {len(st['shadow'])} | Portages en cours : {len(st['carry'])}",
              "", "## Risque", "",
              f"Refus du gestionnaire de risque : {st['refused'] or 'aucun'}",
              f"Monte-Carlo (trades reels) : {mc if mc else 'pas assez de trades reels (min ' + str(CFG['min_n']) + ')'}"]
        open(os.path.join(DATA, "README.md"), "w").write("\n".join(L) + "\n")

    def publish(self):
        self.write_status()
        if not os.path.isdir(os.path.join(DATA, ".git")):
            return
        env = dict(os.environ, GIT_SSH_COMMAND="ssh -i ~/.ssh/deploy_key -o StrictHostKeyChecking=accept-new")
        run = lambda *a: subprocess.run(["git", "-C", DATA, *a], env=env, capture_output=True, text=True, timeout=90)
        run("add", "-A")
        run("commit", "-q", "-m", f"qa {time.strftime('%Y-%m-%d %H:%M', time.gmtime())}")
        r = run("push", "-q", "origin", "live")
        if r.returncode:
            log(f"push impossible: {r.stderr.strip()[:200]}")

    async def housekeeping(self):
        nxt = time.time() + 120
        while True:
            await asyncio.sleep(30)
            try:
                self.on_minute()
                self.risk.update()
                self.pf.reconcile()
                self.pf.save()
                if time.time() >= nxt:
                    await asyncio.to_thread(self.publish)
                    nxt = time.time() + CFG["publish"]
            except Exception as e:
                log(f"boucle: {e!r}")

    async def run(self, seconds=None):
        end = time.time() + seconds if seconds else None
        names = await asyncio.to_thread(self.universe)
        for n in names:
            await asyncio.to_thread(self.backfill, n)
        log(f"historique pret : {len(names)} cryptos, capital {self.pf.equity():.2f}")
        tasks = [asyncio.create_task(self.housekeeping()), asyncio.create_task(self.futures_stream()),
                 asyncio.create_task(self.oi_poller()), asyncio.create_task(self.okx_stream(names[:CFG["okx_n"]])),
                 asyncio.create_task(self.okx_derivs_stream(names))]
        while True:
            try:
                left = end - time.time() if end else 6 * 3600
                if left <= 0:
                    break
                await asyncio.wait_for(self.spot_stream(names), timeout=left)
            except asyncio.TimeoutError:
                if end:
                    break
            except Exception as e:
                self.risk.health["ws_errors"] += 1
                log(f"flux comptant coupe: {e!r} -> reconnexion 15 s")
                await asyncio.sleep(15)
        for t in tasks:
            t.cancel()
        self.on_minute()
        self.pf.save()
        self.write_status()


def main():
    asyncio.run(Engine().run())


if __name__ == "__main__":
    main()
