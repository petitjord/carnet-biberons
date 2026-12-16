# Carnet Biberons — notes pour Claude

Application web (PWA) en français pour deux parents qui suivent leur bébé : biberons, sommeil, santé (Doliprane, température, couches) et diversification. Installée sur l'écran d'accueil de leurs iPhone, partagée entre eux par un « code famille » secret.

- Site : https://petitjord.github.io/carnet-biberons/ (GitHub Pages, branche `main`)
- Propriétaire : J. PETIT. Le prénom du bébé vient de sa fiche (profil), jamais en dur dans le code.

## Structure

| Fichier | Rôle |
| --- | --- |
| `index.html` | Toute l'appli : HTML, CSS et JavaScript (vanilla, sans build), environ 3 500 lignes |
| `sw.js` | Service worker : cache hors ligne, nom `carnet-biberons-vNN`, pages en `network-first` |
| `firestore.rules` | Règles Firestore (à publier dans Firebase, voir plus bas) |
| `widget-scriptable.js` | Widget d'écran verrouillé pour l'appli Scriptable. `__CODE__` et `__APP__` sont remplacés par l'appli au moment de la copie |
| `baby-*.webp` | Photos détourées du bébé (fond transparent) |
| `scripts/check.mjs` | Vérifie la syntaxe JS et la cohérence des versions (utilisé par les hooks) |
| `tests/test_app.py` | Tests Playwright hors ligne (écran iPhone 390×844, fr-FR, Europe/Paris) |

Onglets : Biberons (accueil, avec les rubriques Biberons, Sommeil, Santé, Repas), Bilan (rubriques Sommeil, Biberons, Santé), Prévisions.

## Données

- Firebase Firestore (SDK modulaire 10.14.1 chargé dynamiquement, cache local persistant), projet `carnet-biberons`.
- Collections sous `families/{code}/` : `feeds` (ts, ml, by), `events` (ts, kind dose|temp|poop, temp, by), `sleeps` (start, end, by), `foods` (ts, name, like love|ok|no, react, by), et le document `baby/profile` (name, birthDate).
- Écriture locale d'abord : si une règle Firestore refuse, l'élément reste sur le téléphone (`local: true`) avec un message, puis il est renvoyé à la reconnexion.
- `localStorage`, préfixe `carnet-biberons:` : `v1` (état), `famille` (code), `moi`, `defaultMl`, `theme`, `mot`, `fete`, `feteStyle`, `hm`, `bl2`, `noBy`.
- Ajouter une collection = modifier `firestore.rules` ET publier les règles (Firebase MCP ou `firebase deploy --only firestore:rules`). Sinon, donner à l'utilisateur le fichier complet à coller dans la console Firebase, onglet Règles.

## Conventions

- **Version à chaque mise à jour, aux deux endroits** : la signature du pied de page `vX.Y — Developed by J.P` et `CACHE = "carnet-biberons-vXY"` dans `sw.js` (v3.8 ↔ v38). Sans ça, les iPhone gardent l'ancienne version. `scripts/check.mjs` le vérifie.
- Signature discrète « Developed by J.P », comme dans ses autres applis.
- Interface en français, tutoiement, ton chaleureux. Les « mots de bébé » sont écrits comme si le bébé parlait à sa maman.
- Santé : prudence. Repères tirés des notices officielles (Doliprane nourrisson : 6 h entre deux prises, 4 prises max par 24 h), toujours avec un renvoi vers le médecin, et le 15 en cas d'urgence. Ne jamais donner de dose. Faire relire par l'agent `relecteur-sante`.
- Chaque fonctionnalité doit marcher hors ligne et en mode local (sans code famille).
- Thèmes : palettes `menthe`, `rose`, `nuit`, modes clair, sombre ou auto, via des variables CSS. Le « mode nuit » spécial a été essayé et refusé : ne pas le reproposer.

## Travailler sur le projet

1. Modifier `index.html` (et `sw.js` si besoin).
2. `node scripts/check.mjs` puis `python3 tests/test_app.py` : tout doit passer.
3. Montrer une capture d'écran de chaque changement visuel (préférence de l'utilisateur).
4. Publier avec `/publier` : l'utilisateur veut qu'on publie sur GitHub sans redemander confirmation.
5. Rappeler de fermer complètement l'appli puis de la rouvrir pour voir la mise à jour.

Commits : terminer le message par les lignes d'attribution demandées par la session.
