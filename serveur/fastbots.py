#!/usr/bin/env python3
"""Fait tourner les bots rapides (memecoins + Zero Lag 1h) en continu sur le serveur,
et pousse leurs fichiers d'etat sur GitHub pour le classement."""
import subprocess, time, json, os, logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.info
REPO = os.path.expanduser("~/fastbots")
PY = os.path.expanduser("~/venv/bin/python")
ENV = dict(os.environ, GIT_SSH_COMMAND="ssh -i ~/.ssh/deploy_key -o StrictHostKeyChecking=accept-new")
JOBS = [(["bot_memes.py"], 120), (["bot_memes_v2.py"], 120), (["bot_memes_safe.py"], 120), (["bot_zl_tf.py", "1h"], 300)]
STATES = ["state_memes.json", "state_memes_v2.json", "state_memes_safe.json", "state_zl1h.json"]


def git(*a, t=120):
    return subprocess.run(["git", "-C", REPO, *a], env=ENV, capture_output=True, text=True, timeout=t)


def trim():
    for f in STATES:
        p = os.path.join(REPO, f)
        try:
            st = json.load(open(p))
            if len(st.get("history", [])) > 1500:
                st["history"] = st["history"][-1500:]
                json.dump(st, open(p, "w"), indent=1)
        except Exception:
            pass


def sync():
    trim()
    git("add", *[f for f in STATES if os.path.exists(os.path.join(REPO, f))])
    git("commit", "-q", "-m", "bots rapides (serveur)")
    r = git("pull", "-q", "--rebase", "-X", "theirs")
    if r.returncode:
        git("rebase", "--abort")
        log(f"pull impossible: {r.stderr.strip()[:200]}")
        return
    r = git("push", "-q")
    log("synchro GitHub OK" if r.returncode == 0 else f"push impossible: {r.stderr.strip()[:200]}")


def main():
    me = os.path.abspath(__file__)
    born = os.path.getmtime(me)
    nxt = {}
    last_sync = 0
    while True:
        for cmd, every in JOBS:
            k = " ".join(cmd)
            if time.time() < nxt.get(k, 0):
                continue
            nxt[k] = time.time() + every
            try:
                r = subprocess.run([PY, *cmd], cwd=REPO, capture_output=True, text=True, timeout=110)
                out = (r.stdout.strip().splitlines() or [""])[-1]
                log(f"{k}: {out[:160]}" + (f" | ERREUR {r.stderr.strip().splitlines()[-1][:160]}" if r.returncode else ""))
            except Exception as e:
                log(f"{k}: {e!r}")
        if time.time() - last_sync > 600:
            last_sync = time.time()
            try:
                sync()
            except Exception as e:
                log(f"synchro: {e!r}")
            if os.path.getmtime(me) != born:
                log("nouvelle version du programme : redemarrage")
                raise SystemExit(0)
        time.sleep(15)


if __name__ == "__main__":
    main()
