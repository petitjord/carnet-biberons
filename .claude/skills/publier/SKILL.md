---
name: publier
description: Publie une nouvelle version du Carnet Biberons sur GitHub Pages, de la version à la vérification en ligne.
disable-model-invocation: true
---

# Publier le carnet

Suis ces étapes dans l'ordre. Arrête-toi et explique le problème si une étape échoue.

1. **Version.** Lis la version actuelle dans le pied de page (`vX.Y — Developed by J.P`). Augmente le chiffre après le point (v3.8 → v3.9), ou le premier chiffre si l'utilisateur le demande. Mets la même version dans `sw.js` : `carnet-biberons-v39`.
2. **Vérifications.** Lance `node scripts/check.mjs`. Il doit afficher OK.
3. **Tests.** Lance `python3 tests/test_app.py`. Tous les tests doivent passer. Ajoute un test pour toute nouvelle fonctionnalité.
4. **Captures.** Pour chaque écran modifié, prends une capture à 390×844 (Playwright ou le serveur MCP Playwright) et montre-la à l'utilisateur.
5. **Règles Firestore.** Si `firestore.rules` a changé, publie-les avec le serveur MCP Firebase (ou `firebase deploy --only firestore:rules`). Si ce n'est pas possible, donne à l'utilisateur le fichier complet à coller dans la console Firebase, onglet Règles, bouton Publier.
6. **Commit et push** sur `main`, avec un message qui commence par la version (`v3.9 : …`).
7. **Vérification en ligne.** `git ls-remote origin refs/heads/main` doit donner le même commit que `git rev-parse HEAD`.
8. **Message final.** En une ou deux phrases : ce qui a changé, puis « Ferme complètement l'appli et rouvre-la pour voir la mise à jour ».
