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

        # 1a. Premier lancement, mot de bébé retiré, horloge décalée, À venir
        pe, ee = page(br, url, {"profile": None, "feeds": [], "events": [], "sleeps": [], "foods": []})
        check("premier lancement : carte « Pour commencer »", not pe.locator("#example").is_hidden() and pe.locator("#hmOv").is_hidden())
        check("mot de bébé retiré", pe.locator("#mot").count() == 0)
        pf, ef = page(br, url, seed(feeds=[{"id": "fz", "ts": T(16, 15, 0), "ml": 180, "by": "Maman"}]))
        check("alerte horloge décalée", "même heure" in pf.inner_text("#toastMsg"))
        pf.click("#tabbtn-plan"); pf.wait_for_timeout(300)
        check("onglet À venir : biberon et mois-anniversaire", "Biberon" in pf.inner_text("#nextList") and "Mois-anniversaire" in pf.inner_text("#nextList"))
        check("pas d'erreur JS (premier lancement)", not ee and not ef, ee + ef)

        # 1a-bis. Corrections v5.1 : doublon, Repas au Bilan, chips de modification
        pd, ed = page(br, url, seed(feeds=[{"id": "r1", "ts": T(16, 14, 25), "ml": 180, "by": "Maman"}]))
        pd.click("#giveBtn"); pd.wait_for_timeout(300)
        st = json.loads(pd.evaluate("localStorage.getItem('carnet-biberons:v1')"))
        check("doublon : 2e biberon < 10 min demandé, pas noté", len(st["feeds"]) == 1 and "déjà été noté" in pd.inner_text("#toastMsg"))
        pd.click("#toastAlt"); pd.wait_for_timeout(400)
        st = json.loads(pd.evaluate("localStorage.getItem('carnet-biberons:v1')"))
        check("doublon : « En noter un autre » l'enregistre", len(st["feeds"]) == 2)
        check("chips de modification = mêmes quantités (210, 240)", pd.locator('#feedMlChips [data-v="240"]').count() == 1)
        pd.click("#tabbtn-goal"); pd.wait_for_timeout(200); pd.click('#blSeg [data-bl="food"]'); pd.wait_for_timeout(200)
        check("Bilan : rubrique Repas", not pd.locator("#bl-food").is_hidden())
        check("pas d'erreur JS (v5.1)", not ed, ed)

        # 1a-ter. Prochain biberon ajusté à ce qu'il a bu
        base = [{"id": "u%d" % k, "ts": T(15, 6 + 3 * k, 0), "ml": 180, "by": "Maman"} for k in range(5)]
        pa, ea = page(br, url, seed(feeds=[{"id": "l1", "ts": T(16, 13, 0), "ml": 90, "by": "Maman"}] + base[::-1]))
        check("biberon à moitié : prochain plus tôt (expliqué)", "plus tôt" in pa.inner_text("#hero") and "90 ml sur 180" in pa.inner_text("#hero"), pa.inner_text("#hero"))
        # Cas réel : 180 ml après des biberons plus petits → pas de retard
        mix = [{"id": "m%d" % k, "ts": T(15, 6 + 3 * k, 0), "ml": v, "by": "Maman"} for k, v in enumerate([180, 120, 150, 150, 90, 180])][::-1]
        pm, em = page(br, url, seed(feeds=[{"id": "n1", "ts": T(16, 14, 0), "ml": 180, "by": "Papa"}] + mix))
        check("biberon normal après des petits : heure non repoussée", "plus tard" not in pm.inner_text("#hero"), pm.inner_text("#hero"))
        check("pas d'alerte d'appétit pour un seul biberon", pa.locator("#appetite").is_hidden())
        pc, ec = page(br, url, seed(feeds=[{"id": "l1", "ts": T(16, 10, 0), "ml": 90, "by": "Maman"}] + base[::-1]))
        check("en retard : l'explication reste affichée", "à donner maintenant" in pc.inner_text("#hero").lower() and "90 ml sur 180" in pc.inner_text("#hero") and "Prévu vers" in pc.inner_text("#hero"), pc.inner_text("#hero"))
        pb, eb = page(br, url, seed(feeds=[{"id": "l3", "ts": T(16, 13, 0), "ml": 80, "by": "Maman"}, {"id": "l2", "ts": T(16, 10, 0), "ml": 70, "by": "Maman"}, {"id": "l1", "ts": T(16, 7, 0), "ml": 60, "by": "Maman"}] + base[::-1]))
        check("3 biberons à moins de la moitié : signal prudent", not pb.locator("#appetite").is_hidden() and "médecin" in pb.inner_text("#appetite"))
        check("pas d'erreur JS (ajustement)", not ea and not eb, ea + eb)

        # 1a-quater. Vérification des calculs (v5.7)
        r3 = [{"id": "r%d" % k, "ts": T(15, 6, 0) + k * 3 * 3600000, "ml": 180, "by": "Maman"} for k in range(6)] + \
             [{"id": "q%d" % k, "ts": T(16, 6, 0) + k * 3 * 3600000, "ml": 180, "by": "Maman"} for k in range(3)]
        p1, e1 = page(br, url, seed(feeds=r3[::-1]))
        check("1. rythme réel de 3 h utilisé (12:00 → 15:00)", "Vers 15:00" in p1.inner_text("#hero"), p1.inner_text("#hero"))
        ngt = [{"id": "z%d" % k, "ts": T(16, 8 + 3 * k, 0), "ml": 180, "by": "Maman"} for k in range(5)][::-1]
        p2n, e2 = page(br, url, seed(feeds=ngt, sleeps=[{"id": "sn", "start": T(16, 20, 15), "end": None, "by": "Maman"}]), now="2026-12-17T03:00:00+01:00")
        h2 = p2n.inner_text("#hero")
        check("2. la nuit, pendant qu'il dort : « À son réveil », pas d'alerte", "À son réveil" in h2 and "maintenant" not in h2.lower() and "late" not in (p2n.get_attribute("#hero", "class") or ""), h2)
        base3 = [{"id": "b%d" % k, "ts": T(15, 6 + 3 * k, 0), "ml": 180, "by": "Maman"} for k in range(5)]
        p3a, e3a = page(br, url, seed(feeds=[{"id": "x1", "ts": T(16, 13, 0), "ml": 150, "by": "Maman"}] + base3[::-1]))
        check("3. 150 ml sur 180 : l'heure ne bouge pas", "plus tôt" not in p3a.inner_text("#hero"))
        p3b, e3b = page(br, url, seed(feeds=[{"id": "x2", "ts": T(16, 13, 0), "ml": 120, "by": "Maman"}]))
        check("3. un seul biberon dans le carnet : pas d'ajustement", "plus tôt" not in p3b.inner_text("#hero"))
        p4, e4 = page(br, url, seed(feeds=base3[::-1], sleeps=[{"id": "s4", "start": T(16, 15, 30), "end": T(16, 16, 15), "by": "Maman"}]), now="2026-12-16T19:30:00+01:00")
        t4 = p4.inner_text("#hmOv li.sleep").lower()
        p4.evaluate("document.getElementById('tabbtn-plan').click()"); p4.wait_for_timeout(200)
        check("4. le soir : « coucher » partout (carte et À venir)", "coucher" in t4 and "sieste" not in t4 and "Coucher" in p4.inner_text("#nextList"), t4)
        p5, e5 = page(br, url, seed(feeds=base3[::-1], sleeps=[{"id": "s5", "start": T(16, 9, 0), "end": None, "by": "Maman"}]))
        p5.evaluate("document.querySelector('#hmSeg [data-hm=sleep]').click()"); p5.wait_for_timeout(150)
        check("5. sieste de plus de 4 h : réveil oublié signalé", "oublié" in p5.inner_text("#hmOv li.sleep") and "oublié" in p5.inner_text("#slCard"))
        p6, e6 = page(br, url, seed(feeds=base3[::-1], sleeps=[{"id": "s6", "start": T(16, 11, 0), "end": T(16, 12, 30), "by": "Maman"}]))
        p6.evaluate("document.querySelector('#hmSeg [data-hm=sleep]').click()"); p6.wait_for_timeout(150)
        tt = p6.evaluate("(() => { const e = document.querySelector('.sl-pred'); return e ? getComputedStyle(e).textTransform : 'none'; })()")
        check("6. conseil sommeil sans majuscules forcées", tt == "none", tt)
        p7, e7 = page(br, url, seed(feeds=base3[::-1], sleeps=[{"id": "s7", "start": T(15, 20, 0), "end": T(16, 1, 0), "by": "Maman"}]))
        check("7. dernier sommeil > 12 h : carte « Éveillé », pas « rien de noté »", "rien de noté" not in p7.inner_text("#hmOv li.sleep"), p7.inner_text("#hmOv li.sleep"))
        check("pas d'erreur JS (calculs)", not (e1 or e2 or e3a or e3b or e4 or e5 or e6 or e7))

        # 1a-quinquies. Vitamine D
        pv, ev_ = page(br, url, seed())
        check("vitamine D : rappel visible après 9:00", not pv.locator("#vitBanner").is_hidden())
        pv.click("#vitBanner [data-vit]"); pv.wait_for_timeout(300)
        stv = json.loads(pv.evaluate("localStorage.getItem('carnet-biberons:v1')"))
        check("vitamine D : notée et rappel masqué", len(stv.get("vits", [])) == 1 and pv.locator("#vitBanner").is_hidden())
        check("vitamine D : Annuler dans la confirmation", not pv.locator("#toastUndo").is_hidden())
        pv.click("#toastUndo"); pv.wait_for_timeout(300)
        check("vitamine D : Annuler la retire", len(json.loads(pv.evaluate("localStorage.getItem('carnet-biberons:v1')")).get("vits", [])) == 0)
        pw7, ew7 = page(br, url, seed(), now="2026-12-16T07:30:00+01:00")
        check("vitamine D : pas de rappel avant 9:00", pw7.locator("#vitBanner").is_hidden())
        pv2, ev2 = page(br, url, dict(seed(), vits=[{"id": "v1", "ts": T(16, 8, 40), "by": "Maman"}]))
        pv2.evaluate("document.querySelector('#hmSeg [data-hm=care]').click()"); pv2.wait_for_timeout(150)
        check("vitamine D : « Donnée à 08:40 par Maman » dans Santé", "08:40" in pv2.inner_text("#vitCard") and "Maman" in pv2.inner_text("#vitCard") and pv2.locator("#vitBanner").is_hidden())
        check("pas d'erreur JS (vitamine D)", not (ev_ or ew7 or ev2), ev_ + ew7 + ev2)

        # 1a-sexies. Planning du jour (siestes et coucher), réglages, sons
        def wk(days, pat):
            out = []
            for d in days:
                for a, b in pat:
                    out.append({"id": "w%d_%d" % (d, a), "start": T(d, 0, 0) + a * 60000, "end": T(d, 0, 0) + b * 60000, "by": "Maman"})
            return out
        P3 = [(19 * 60 + 30, 30 * 60 + 30), (8 * 60 + 15, 9 * 60 + 30), (11 * 60 + 45, 13 * 60), (15 * 60 + 30, 16 * 60 + 15)]
        hab = wk(range(9, 15), P3) + [{"id": "n15", "start": T(15, 19, 30), "end": T(16, 6, 30), "by": "Maman"}]
        pp, epp = page(br, url, seed(sleeps=hab[::-1]), now="2026-12-16T07:00:00+01:00")
        pp.evaluate("document.querySelector('#hmSeg [data-hm=sleep]').click()"); pp.wait_for_timeout(200)
        pl = pp.inner_text("#slPlan")
        check("planning : 3 siestes et coucher selon ses habitudes", pl.count("Sieste") == 3 and "Coucher" in pl and "ses habitudes" in pl, pl)
        import re as _re
        hrs = _re.findall(r"(\d\d):(\d\d)\n", pl)
        first = int(hrs[0][0]) * 60 + int(hrs[0][1]) if hrs else 0
        bedm = int(hrs[-1][0]) * 60 + int(hrs[-1][1]) if hrs else 0
        check("planning : 1re sieste vers 08:15 et coucher vers 19:30 (±20 min)", abs(first - (8 * 60 + 15)) <= 20 and abs(bedm - (19 * 60 + 30)) <= 20, hrs)
        pp.evaluate("document.getElementById('editBtn').click()"); pp.wait_for_timeout(400)
        pp.select_option("#fNaps", "2"); pp.fill("#fBed", "20:30"); pp.evaluate("document.querySelector('#profileForm [type=submit]').click()"); pp.wait_for_timeout(400)
        prof = json.loads(pp.evaluate("localStorage.getItem('carnet-biberons:v1')"))["profile"]
        pl2 = pp.inner_text("#slPlan")
        check("réglages : 2 siestes et coucher 20:30 enregistrés et appliqués", prof.get("naps") == 2 and prof.get("bed") == "20:30" and pl2.count("Sieste") == 2 and "ton réglage" in pl2, (prof, pl2))
        pn, epn = page(br, url, seed(sleeps=(hab[:-1] + [{"id": "nw", "start": T(15, 19, 30), "end": T(16, 2, 50), "by": "Maman"}])[::-1]), now="2026-12-16T03:10:00+01:00")
        check("réveil de nuit : pas de « prochaine sieste »", "réveil de nuit" in pn.inner_text("#hmOv li.sleep"), pn.inner_text("#hmOv li.sleep"))
        ps, eps = page(br, url, seed())
        ps.evaluate("document.querySelector('#hmSeg [data-hm=sleep]').click()"); ps.wait_for_timeout(150)
        ps.click('#sndBox [data-snd="pink"]'); ps.wait_for_function("document.getElementById('sndAudio').duration > 10", timeout=15000)
        check("sons : bruit rose lancé (boucle générée) et rappel visible", ps.evaluate("document.getElementById('sndAudio').src.startsWith('blob:')") and not ps.locator("#sndPill").is_hidden())
        check("sons : rubrique compacte (une ligne)", ps.locator("#sndBox .snd-row").count() == 1 and ps.locator("#sndBox .snd-tile").count() == 0)
        ps.click("#sndBox [data-snd-open]"); ps.wait_for_timeout(200)
        check("sons : catalogue de 17 sons en 5 catégories dans une fenêtre", not ps.locator("#sndSheet").is_hidden() and ps.locator("#sndCatalog [data-snd]").count() == 17 and ps.locator("#sndCatalog .snd-cat").count() == 6)
        ps.click('#sndCatalog [data-snd="lune"]')
        ps.wait_for_function("document.getElementById('sndAudio').duration > 40", timeout=15000)
        check("sons : berceuse générée et en lecture", not ps.evaluate("document.getElementById('sndAudio').paused"))
        ps.click("#sndClose"); ps.wait_for_timeout(150)
        ps.click("#sndPill [data-snd-stop]"); ps.wait_for_timeout(200)
        check("sons : Arrêter", ps.locator("#sndPill").is_hidden() and ps.evaluate("document.getElementById('sndAudio').paused"))
        # Nuit qui commence après minuit (sieste du soir avant) : rythme appris
        PK = [(24 * 60 + 10, 27 * 60), (27 * 60 + 30, 31 * 60 + 15), (8 * 60, 9 * 60 + 45), (12 * 60, 12 * 60 + 45), (15 * 60, 17 * 60), (19 * 60 + 45, 20 * 60 + 50)]
        kim = [x for x in wk(range(8, 16), PK) if x["start"] < T(16, 21, 0)] + [{"id": "ke", "start": T(16, 19, 50), "end": T(16, 21, 5), "by": "Maman"}]
        pk, epk = page(br, url, seed(sleeps=sorted(kim, key=lambda x: -x["start"])), now="2026-12-16T21:46:00+01:00")
        pk.evaluate("document.querySelector('#hmSeg [data-hm=sleep]').click()"); pk.wait_for_timeout(200)
        plk = pk.inner_text("#slPlan")
        check("nuit après minuit apprise : coucher vers 00:10, pas « maintenant »", "00:1" in plk and "bon moment" not in pk.inner_text("#slCard").lower(), (pk.inner_text("#slCard"), plk))
        pk3, epk3 = page(br, url, seed(sleeps=sorted([x for x in kim if x["id"] != "ke"] + [{"id": "ke", "start": T(16, 19, 50), "end": None, "by": "Maman"}], key=lambda x: -x["start"])), now="2026-12-16T20:15:00+01:00")
        check("sieste du soir (avant sa vraie nuit) : pas « À son réveil »", "À son réveil" not in pk3.inner_text("#hero"), pk3.inner_text("#hero"))
        epp = epp + epk + epk3
        check("pas d'erreur JS (planning, sons)", not (epp or epn or eps), epp + epn + eps)

        # 1b. Quantité habituelle et barre du bas
        p2, _ = page(br, url, seed(feeds=[{"id": "a", "ts": T(16, 8, 0), "ml": 180, "by": "Maman"}, {"id": "b", "ts": T(16, 4, 0), "ml": 180, "by": "Maman"}]))
        check("quantité proposée = repère pour son âge (210 ml)", "210 ml" in p2.inner_text("#gSub") and "210 ml" in p2.inner_text("#hero"), p2.inner_text("#gSub"))
        p2.click("#qtyPlus"); p2.wait_for_timeout(100)
        check("+ dans la barre du bas", "220 ml" in p2.inner_text("#gSub"))
        p2.click('#hmSeg [data-hm="care"]'); p2.wait_for_timeout(200)
        check("barre du bas Santé : 3 boutons", p2.locator("#dCare [data-dk-kind]:visible").count() == 3)
        p2.click('#dCare [data-dk-kind="dose"]'); p2.wait_for_timeout(500)
        check("Doliprane depuis la barre du bas", not p2.locator("#evSheet").is_hidden())

        # 1c. Relais : ce que Maman a noté pendant l'absence de Jordan
        p3, e3 = page(br, url, seed(feeds=[{"id": "m1", "ts": T(16, 11, 0), "ml": 180, "by": "Maman"}, {"id": "j1", "ts": T(16, 7, 0), "ml": 180, "by": "Jordan"}],
                                    events=[{"id": "e1", "kind": "dose", "ts": T(16, 12, 0), "temp": None, "by": "Maman"}]), extra={"vu": str(T(16, 9, 0))})
        check("relais : carte « Pendant ton absence »", not p3.locator("#since").is_hidden() and "Biberon de 180 ml" in p3.inner_text("#sinceList") and "Doliprane" in p3.inner_text("#sinceList"), p3.inner_text("#since") if p3.locator("#since").count() else "")
        check("relais : n'affiche pas ses propres entrées", "07:00" not in p3.inner_text("#sinceList"))
        check("relais : 2 lignes exactement", p3.locator("#sinceList li").count() == 2, p3.inner_text("#sinceList"))
        p3.click("#sinceOk"); p3.wait_for_timeout(100)
        check("relais : « Vu » masque la carte", p3.locator("#since").is_hidden())
        # 1d. Nuit : biberon pendant qu'il dort → proposer le réveil
        p4, e4 = page(br, url, seed(sleeps=[{"id": "s1", "start": T(16, 12, 0), "end": None, "by": "Jordan"}], feeds=[{"id": "f0", "ts": T(16, 9, 0), "ml": 180, "by": "Jordan"}]))
        p4.click("#giveBtn"); p4.wait_for_timeout(300)
        check("biberon pendant le sommeil : propose le réveil", not p4.locator("#toastAlt").is_hidden() and "Réveil" in p4.inner_text("#toastAlt"))
        p4.click("#toastAlt"); p4.wait_for_timeout(400)
        st4 = json.loads(p4.evaluate("localStorage.getItem('carnet-biberons:v1')"))
        check("réveil noté depuis le toast", st4["sleeps"][0]["end"] is not None)
        check("pas d'erreur JS (relais/nuit)", not e3 and not e4, e3 + e4)

        # 2. Biberon donné
        p.click("#giveBtn"); p.wait_for_timeout(300)
        stored = json.loads(p.evaluate("localStorage.getItem('carnet-biberons:v1')"))
        check("biberon enregistré", len(stored["feeds"]) == 1, stored["feeds"])
        check("tuile Biberon fixe (pas d'onglet en double)", "biberon" in p.inner_text("#hmOv li.feeds").lower() and p.locator("#hmOv [role=tab]").count() == 0)
        check("animation : le bouton se remplit", p.locator("#giveBtn.filling .milk").count() == 1)
        check("animation : nouveau biberon mis en avant", p.locator(".entry.fresh").count() == 1)
        check("anneau du dernier biberon", p.locator("#hero .ring svg .ring-fg").count() == 1 and p.locator("#hero canvas").count() == 0)
        check("temps écoulé toujours lisible (lecteur d'écran)", "il y a" in (p.get_attribute("#hero .ring", "aria-label") or ""))

        # 3. Sommeil : endormi puis réveillé
        p.click('#hmSeg [data-hm="sleep"]'); p.wait_for_timeout(200)
        check("barre du bas : Il s'endort", "endort" in p.inner_text("#dSleep"))
        p.click("#dSleep"); p.wait_for_timeout(300)
        check("bouton réveil après endormissement", p.locator("#slWake").count() == 1 and "réveille" in p.inner_text("#dSleep"))
        p.click("#dSleep"); p.wait_for_timeout(300)
        stored = json.loads(p.evaluate("localStorage.getItem('carnet-biberons:v1')"))
        check("sommeil terminé enregistré", len(stored["sleeps"]) == 1 and stored["sleeps"][0]["end"] is not None, stored["sleeps"])
        check("aucune erreur après les saisies", not errs, errs)

        # 4. Doliprane : délai entre deux prises
        p, errs = page(br, url, seed(events=[{"id": "d1", "ts": T(16, 12, 0), "kind": "dose", "temp": 38.5, "by": "Maman", "local": True}]), {"hm": "care"})
        check("carte Doliprane en attente", "pas avant 18:00" in p.inner_text("#doseCard").replace("\xa0", " "), p.inner_text("#doseCard"))
        check("accueil : heure de la prochaine prise", "18:00" in p.inner_text('#hmOv li.care'))
        p.click('#dCare [data-dk-kind="dose"]'); p.wait_for_timeout(200)
        p.click("#evForm button[type=submit]"); p.wait_for_timeout(200)
        check("prise rapprochée : avertissement d'abord", p.locator("#evSheet").is_visible() and "6 h" in p.inner_text("#evErr"))
        p.click("#evForm button[type=submit]"); p.wait_for_timeout(200)
        check("prise rapprochée : 2e appui enregistre", p.locator("#evSheet").is_hidden())

        # 5. Carte Santé = événement le plus récent
        p, errs = page(br, url, seed(events=[{"id": "d", "ts": T(16, 8, 0), "kind": "dose", "temp": 36.7, "by": "Maman", "local": True},
                                            {"id": "c", "ts": T(3, 9, 0), "kind": "poop", "temp": None, "by": "Maman", "local": True}]))
        t = p.inner_text('#hmOv li.care').lower()
        check("carte Santé : dernier Doliprane, pas le vieux caca", "doliprane" in t and "caca" not in t, t)

        # 6. Repas : première fois + allergènes
        p, errs = page(br, url, seed(), {"hm": "food"})
        p.click("#dFood"); p.fill("#fdName", "Œuf"); p.click('[data-like="love"]'); p.click("#fdForm button[type=submit]"); p.wait_for_timeout(300)
        check("repas enregistré dans ses premières fois", "Œuf" in p.inner_text(".pf-grid") and "n°1" in p.inner_text(".pf-grid"))
        p.click("#editBtn"); p.wait_for_timeout(500); p.click("#recapPreview"); p.wait_for_timeout(1200)
        check("récap du mois : image générée", p.evaluate("(()=>{const i=document.getElementById('recapImg');return i.naturalWidth===1080 && !document.getElementById('recapSheet').hidden})()"))
        p.click("#recapClose"); p.wait_for_timeout(200)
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

        # 9. Mode sombre
        p, errs = page(br, url, seed(), {"theme": json.dumps({"palette": "nuit", "mode": "dark"})})
        check("mode sombre appliqué", p.evaluate("document.documentElement.dataset.theme") == "dark")

        # 10. Rythme standard (fiche) : écart fixe pour son âge, sans habitudes
        fz = [{"id": "z%d" % k, "ts": T(16, 7, 0) - k * 150 * 60000, "ml": 180, "by": "Papa", "local": True} for k in range(12)]
        d10 = seed(feeds=fz)
        d10["profile"] = dict(d10["profile"], std=True)
        p, errs = page(br, url, d10, now="2026-12-16T08:00:00+01:00")
        check("rythme standard : biberon prévu 3 h 30 après", "10:30" in p.inner_text("#hero"), p.inner_text("#hero"))
        p.click("#editBtn"); p.wait_for_timeout(300)
        check("réglage Rythme standard affiché", p.locator("#fStd").input_value() == "1" and "Repères fixes" in p.inner_text("#fAuto"), p.inner_text("#fAuto"))
        p.select_option("#fStd", ""); p.wait_for_timeout(100)
        check("note des habitudes quand on repasse en auto", "habitudes" in p.inner_text("#fAuto"))
        check("pas d'erreur JS (rythme standard)", not errs, errs)

        br.close()
    srv.shutdown()
    print("%d / %d tests réussis" % (ok, ok + fail))
    sys.exit(1 if fail else 0)

if __name__ == "__main__": main()
