# AppSport

App de sport gratuite, sans serveur, pour iPhone et Android : séances, programmes, endurance, records, rangs E à SSS, boss mensuel, duel contre ton ombre et classement entre amis.

## Mettre en ligne
Settings → Pages → Source « Deploy from a branch » → `main` / `(root)`. L'adresse sera `https://kingp0.github.io/AppSport/`.

## Vie privée
Ce dépôt ne contient que le code. Les données restent sur le téléphone. La sauvegarde optionnelle est chiffrée sur l'appareil (AES-256-GCM, clé dérivée d'une phrase secrète par PBKDF2, 600 000 tours), puis envoyée dans un Gist secret du compte GitHub de chaque joueur. La carte de classement n'est pas chiffrée : pseudo, personnage, rang, niveau, titre, série, points et dégâts du mois.

Ne mets jamais de jeton, de phrase secrète ni de fichier exporté dans ce dépôt ou dans une fiche.

## Où modifier quoi
| Je veux changer | Fichier |
|---|---|
| Seuils des rangs, XP, boss, quêtes, succès, programmes | `js/core.js` |
| Textes et écrans | `js/app.js` |
| Couleurs et mise en page | `css/style.css` |
| Noms et consignes des exercices | `tools/exercices_fr.txt`, puis `tools/build_exercises.py` |
| Personnages et boss | `tools/art/hero.c`, puis `tools/art/render_all.py` |

## Tester
```
node tests/core.test.mjs && node tests/sync.test.mjs
python3 -m http.server      # puis http://localhost:8000
python3 tests/e2e.py 390 844 captures   # parcours complet, Chrome et Playwright requis
```

## Crédits
Exercices et photos : [free-exercise-db](https://github.com/yuhonas/free-exercise-db) (domaine public). Polices Chakra Petch et Barlow (OFL). QR code : Kazuhiko Arase (MIT). Personnages originaux.
