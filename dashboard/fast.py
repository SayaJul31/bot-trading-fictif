"""Accélération : les pages de Mon QG sont préparées en arrière-plan toutes les 90 s,
pour s'ouvrir instantanément. Après une action (cocher, ajouter…), elles sont reconstruites tout de suite."""
import time, threading

PAGES = {}
_busy = set()
_lock = threading.Lock()
ORDER = ["today", "marche", "pf", "memes", "pepites", "plus", "biz", "perso", "sante", "bp", "avant", "todo"]


def build(t):
    import qg, qg2
    if t == "pf":
        return qg.pf_page()
    if t == "biz":
        return qg2.biz_page()
    if t == "sante":
        return qg2.sante_page()
    if t == "perso":
        return qg2.perso_page()
    if t == "memes":
        return __import__("memes").page()
    if t == "bp":
        return __import__("bonsplans").page()
    if t == "todo":
        return __import__("todo").page()
    if t == "avant":
        return __import__("avantnews").page()
    if t == "marche":
        return qg.marche_page()
    if t == "plus":
        return qg.plus_page()
    if t == "pepites":
        return __import__("pepites").page()
    return qg.today_page()


def _rebuild(t):
    with _lock:
        if t in _busy:
            return
        _busy.add(t)
    try:
        PAGES[t] = (build(t), time.time())
    except Exception:
        pass
    finally:
        _busy.discard(t)


def kick(t=None):
    for x in ([t] if t else ORDER):
        threading.Thread(target=_rebuild, args=(x,), daemon=True).start()


def get(t):
    if t not in ORDER:
        t = "today"
    c = PAGES.get(t)
    if c:
        if time.time() - c[1] > 90:
            kick(t)
        return c[0]
    _rebuild(t)
    c = PAGES.get(t)
    return c[0] if c else build(t)


def invalidate():
    kick()


def loop():
    time.sleep(3)
    while True:
        for t in ORDER:
            _rebuild(t)
        time.sleep(90)
