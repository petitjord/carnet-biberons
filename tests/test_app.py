#!/usr/bin/env python3
"""Tests du Carnet Biberons (Playwright, Chromium, écran d'iPhone).

Lancer depuis la racine du dépôt :  python3 tests/test_app.py
Prérequis : pip install playwright && python -m playwright install chromium
Les tests tournent hors ligne : Firebase et les polices sont bloqués, le carnet reste en mode local.
"""
import json, sys, threading, functools, http.server, socketserver, datetime as dt, os
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TZ = dt.timezone(dt.timedelta(hours=1))
NOW = "2026-12-16T14:30:00+01:00"
H = 3600000
def T(d, h, m=0): return int(dt.datetime(2026, 12, d, h, m, tzinfo=TZ).timestamp() * 1000)

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1
    else: fail += 1; print("ÉCHEC :", name, info)

def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    h = functools.partial(Quiet, directory=ROOT)
    s = socketserver.TCPServer(("127.0.0.1", 0), h); threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, "http://127.0.0.1:%d/index.html" % s.server_address[1]

def seed(**kw):
    d = {"profile": {"name": "Léo", "birthDate": "2026-06-27"}, "feeds": [], "events": [], "sleeps": [], "foods": []}; d.update(kw); return d

def page(br, url, data, extra=None, now=NOW):
    ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="fr-FR", timezone_id="Europe/Paris")
    js = "localStorage.setItem('carnet-biberons:v1',%s);localStorage.setItem('carnet-biberons:fete','5:2026-11-27');localStorage.setItem('carnet-biberons:moi','Jordan');" % json.dumps(json.dumps(data))
    for k, v in (extra or {}).items(): js += "localStorage.setItem('carnet-biberons:%s',%s);" % (k, json.dumps(v))
    ctx.add_init_script(js)
    ctx.route("**/*gstatic.com/**", lambda r: r.abort()); ctx.route("**/fonts.g*/**", lambda r: r.abort())
    p = ctx.new_page(); errs = []; p.on("pageerror", lambda e: errs.append(str(e)))
    p.clock.set_fixed_time(now); p.goto(url); p.wait_for_timeout(900)
    return p, errs

def main():
    srv, url = serve()
    with sync_playwright() as pw:
        br = pw.chromium.launch()

        # 1. Démarrage à vide
        p, errs = page(br, url, seed())
        check("démarre sans erreur JS", not errs, errs)
        check("prénom affiché", p.inner_text("#babyName") == "Léo")
        check("signature présente", "Developed by J.P" in p.inner_text(".jp-sig"))

        # 2. Biberon donné
        p.click("#giveBtn"); p.wait_for_timeout(300)
        stored = json.loads(p.evaluate("localStorage.getItem('carnet-biberons:v1')"))
        check("biberon enregistré", len(stored["feeds"]) == 1, stored["feeds"])
        check("état du biberon dans le sélecteur", "il y a" in p.inner_text("#sgFeeds"))

        # 3. Sommeil : endormi puis réveillé
        p.click('#hmSeg [data-hm="sleep"]'); p.wait_for_timeout(200)
        p.click("#dSleep"); p.wait_for_timeout(300)
        check("barre : « Il se réveille » après endormissement", "réveille" in p.inner_text("#dSleep"))
        p.click("#dSleep"); p.wait_for_timeout(300)
        stored = json.loads(p.evaluate("localStorage.getItem('carnet-biberons:v1')"))
        check("sommeil terminé enregistré", len(stored["sleeps"]) == 1 and stored["sleeps"][0]["end"] is not None, stored["sleeps"])
        check("aucune erreur après les saisies", not errs, errs)

        # 4. Doliprane : délai entre deux prises
        p, errs = page(br, url, seed(events=[{"id": "d1", "ts": T(16, 12, 0), "kind": "dose", "temp": 38.5, "by": "Maman", "local": True}]), {"hm": "care"})
        check("carte Doliprane en attente", "pas avant 18:00" in p.inner_text("#doseCard"), p.inner_text("#doseCard"))
        check("sélecteur : pas avant 18:00", "pas avant 18:00" in p.inner_text("#sgCare"))
        p.click('#dock [data-kind="dose"]'); p.wait_for_timeout(200)
        p.click("#evForm button[type=submit]"); p.wait_for_timeout(200)
        check("prise rapprochée : avertissement d'abord", p.locator("#evSheet").is_visible() and "6 h" in p.inner_text("#evErr"))
        p.click("#evForm button[type=submit]"); p.wait_for_timeout(200)
        check("prise rapprochée : 2e appui enregistre", p.locator("#evSheet").is_hidden())

        # 4b. Quantité proposée = dernier biberon, et fièvre signalée
        p, errs = page(br, url, seed(feeds=[{"id": "f1", "ts": T(16, 11, 0), "ml": 180, "by": "Maman"}], events=[{"id": "t", "ts": T(16, 12, 0), "kind": "temp", "temp": 38.6, "by": "Maman", "local": True}]))
        check("quantité proposée = dernier biberon", "180 ml" in p.inner_text("#gMain"), p.inner_text("#gMain"))
        p.click("#giveBtn"); p.wait_for_timeout(300)
        check("toast « Il en reste ? »", p.locator("#toastAlt").is_visible())
        p.click("#toastAlt"); p.wait_for_timeout(200); p.click("#toast .t-rest button >> nth=1"); p.wait_for_timeout(300)
        stored = json.loads(p.evaluate("localStorage.getItem('carnet-biberons:v1')"))
        check("reste corrigé après coup (180 - 20)", stored["feeds"][0]["ml"] == 160, stored["feeds"][0])
        p.click('#hmSeg [data-hm="care"]'); p.wait_for_timeout(200)
        check("fièvre : renvoi médecin et 15", "médecin" in p.inner_text("#feverNote") and "15" in p.inner_text("#feverNote"))
        check("barre d'action santé visible", p.locator('#dock [data-kind="temp"]').is_visible())

        # 5. Carte Santé = événement le plus récent
        p, errs = page(br, url, seed(events=[{"id": "d", "ts": T(16, 8, 0), "kind": "dose", "temp": 36.7, "by": "Maman", "local": True},
                                            {"id": "c", "ts": T(3, 9, 0), "kind": "poop", "temp": None, "by": "Maman", "local": True}]))
        t = p.inner_text("#sgCare").lower()
        check("carte Santé : dernier Doliprane, pas le vieux caca", "doliprane" in t and "caca" not in t, t)

        # 6. Repas : première fois + allergènes
        p, errs = page(br, url, seed(), {"hm": "food"})
        p.click("#dFood"); p.fill("#fdName", "Œuf"); p.click('[data-like="love"]'); p.click("#fdForm button[type=submit]"); p.wait_for_timeout(300)
        check("repas enregistré", "Œuf" in p.inner_text(".fd-chips"))
        check("allergène œuf coché", "✓ Œuf" in p.inner_text(".fd-all"), p.inner_text(".fd-all"))
        check("délai avant le prochain nouvel aliment", "conseillé à partir de" in p.inner_text("#fdBody"))

        # 7. Bilan : rubriques et historique du sommeil
        sl = [{"id": "s%d" % d, "start": T(d, 13, 0), "end": T(d, 14, 30), "by": "Maman", "local": True} for d in range(10, 16)]
        p, errs = page(br, url, seed(sleeps=sl))
        p.click("#tabbtn-goal"); p.wait_for_timeout(300)
        check("Bilan s'ouvre sur Sommeil", p.locator("#bl-sleep").is_visible())
        p.locator("[data-slday]").nth(2).click(); p.wait_for_timeout(300)
        check("historique d'un jour passé", p.locator("#slDayDetail button[data-sl]").count() == 1)
        p.click('#blSeg [data-bl="feeds"]'); p.wait_for_timeout(200)
        check("rubrique Biberons du Bilan", p.locator("#bl-feeds").is_visible())

        # 8. Mois-anniversaire (27 du mois)
        p, errs = page(br, url, seed(), {"fete": "", "feteStyle": "elegant"}, now="2026-12-27T10:00:00+01:00")
        p.wait_for_timeout(500)
        check("animation du mois-anniversaire", p.locator("#fete3").is_visible())
        check("pas d'erreur JS (anniversaire)", not errs, errs)

        # 8b. Heure bleue : le ciel suit la rubrique et l'heure
        p, errs = page(br, url, seed(feeds=[{"id": "f1", "ts": T(16, 11, 0), "ml": 180, "by": "Maman"}]))
        check("ciel : dernier biberon", "Dernier biberon" in p.inner_text("#skK") and "3 h 30" in p.inner_text("#skV"), (p.inner_text("#skK"), p.inner_text("#skV")))
        check("ciel : arc avec soleil et biberon", p.locator("#skyArc .ak-sun").count() == 1 and p.locator("#skyArc .ak-feed").count() == 1)
        check("ciel : prochain biberon annoncé", "biberon" in p.inner_text("#skNext"))
        p.click('#hmSeg [data-hm="care"]'); p.wait_for_timeout(200)
        check("ciel : suit la rubrique Santé", "Santé" in p.inner_text("#skK") or "Rien" in p.inner_text("#skN"))
        p, errs = page(br, url, seed(), now="2026-12-16T23:10:00+01:00")
        check("ciel de nuit avec la lune", "night" in (p.get_attribute("#sky", "class") or "") and p.locator("#skyArc .ak-moon").count() == 1)
        check("pas d'erreur JS (ciel)", not errs, errs)

        # 9. Mode sombre
        p, errs = page(br, url, seed(), {"theme": json.dumps({"palette": "nuit", "mode": "dark"})})
        check("mode sombre appliqué", p.evaluate("document.documentElement.dataset.theme") == "dark")

        br.close()
    srv.shutdown()
    print("%d / %d tests réussis" % (ok, ok + fail))
    sys.exit(1 if fail else 0)

if __name__ == "__main__": main()
