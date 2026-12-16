# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
Deux parents, le père et la mère d'un même bébé, qui se relaient pour s'en occuper. Chacun a l'appli installée sur son iPhone (écran d'accueil), et ils partagent le même carnet. Pas d'autres utilisateurs (pas de nounou, pas de grands-parents).

## Product Purpose
Noter en quelques secondes ce que vit le bébé (biberons, sommeil, Doliprane, température, couches, premiers aliments) et savoir d'un coup d'œil ce qui s'est passé et ce qui arrive : prochain biberon, prochaine sieste, prochaine prise de Doliprane possible. Réussi quand aucun des deux parents n'a besoin de demander à l'autre « il a mangé quand ? ».

## Positioning
Un carnet fait pour cette famille et ce bébé : sa photo, son prénom, des petits mots écrits comme si le bébé parlait à sa maman, ses particularités (pleurs, coliques, têtes rigolotes). Pas une appli générique de suivi.

## Operating Context
Surtout en journée, mais très souvent d'une seule main parce que l'autre porte le bébé. Utilisé aussi la nuit. Saisie rapide, lecture en un coup d'œil, entre deux soins. Les données servent aussi à préparer les rendez-vous chez le pédiatre.

## Capabilities and Constraints
- Biberons (quantité, intervalle, reste du biberon, prévisions), sommeil (endormi / réveillé, prévision de la prochaine sieste, conseils), santé (Doliprane avec délai entre prises, température, couches), diversification (aliments, avis, réactions, allergènes), bilans hebdomadaires, mois-anniversaire animé, widget d'écran verrouillé via Scriptable.
- Une seule page HTML (vanilla JS), PWA hors ligne sur GitHub Pages, synchronisation Firebase Firestore par code famille. Fonctionne aussi sans partage (mode local).
- Santé : repères tirés des notices officielles, jamais de dose conseillée, toujours un renvoi vers le médecin.
- Terminologie : « biberon donné », « code famille », « Bilan », « Prévisions », « mot de bébé ».
- Non confirmé par l'utilisateur : quels éléments existants (photo et mots de bébé, palettes, ton) sont intouchables. À demander avant de les remplacer.

## Brand Commitments
- Signature discrète en bas de page avec le numéro de version : « vX.Y — Developed by J.P » (préférence de l'utilisateur pour toutes ses applis).
- Interface en français, tutoiement.
- Éléments existants non confirmés comme engagements : photo détourée du bébé, mots de bébé, palettes menthe / rose / nuit en clair et sombre. Un « mode nuit » spécial a été essayé et refusé.

## Evidence on Hand
Photos détourées du bébé (`baby-head.webp`, `baby-full.webp`, `baby-sleep.webp`). Aucune donnée réelle dans le dépôt : les tests utilisent des données d'exemple.

## Product Principles
1. Une main suffit : chaque action fréquente se fait d'un pouce, sans viser.
2. Un coup d'œil suffit : l'état actuel (dernier biberon, sommeil, santé) se lit sans défiler.
3. Les deux parents voient la même chose, au même moment.
4. Prudent sur la santé : repères officiels, jamais de conseil médical à la place du médecin.
5. Personnel et chaleureux, sans gêner l'efficacité.

## Accessibility & Inclusion
Usage à une main, souvent en marchant ou en berçant : grandes zones tactiles en bas d'écran. Lisible en plein jour comme dans la pénombre (clair et sombre).
