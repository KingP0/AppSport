# AppSport

App de sport gratuite, sans serveur, pour iPhone et Android : séances, programmes, endurance, records, rangs E à SSS, boss de la semaine, raids du mois, duel contre ton ombre et classement entre amis.

## Mettre en ligne
Settings → Pages → Source « Deploy from a branch » → `main` / `(root)`. L'adresse sera `https://kingp0.github.io/AppSport/`.

## Vie privée
Ce dépôt ne contient que le code. Les données restent sur le téléphone. La sauvegarde optionnelle est chiffrée sur l'appareil (AES-256-GCM, clé dérivée d'un secret par PBKDF2, 600 000 tours), puis envoyée dans un Gist secret du compte GitHub de chaque joueur. La carte de classement n'est pas chiffrée : pseudo, personnage, rang, niveau, titre, série, points, dégâts du mois et participation au raid. Quand quelqu'un ajoute un ami, son app dépose son code ami en commentaire sur la carte de celui-ci, pour que l'ajout marche dans les deux sens. Les amis peuvent donc voir le nom de compte GitHub l'un de l'autre.

Raids à plusieurs : un joueur qui accepte de participer dépose le code de sa carte dans un Gist public du compte KingP0 (`appsport-joueurs.json`). Cette liste et les cartes montrent le compte GitHub, le pseudo, le rang, le niveau, les points et les dégâts, jamais le poids ni les séances. « Tout effacer » retire le joueur de la liste.

Ne mets jamais de jeton, de clé de secours, de phrase secrète ni de fichier exporté dans ce dépôt ou dans une fiche.

## Sauvegarde et remise à zéro
- **Activer** : Profil, Sauvegarde automatique. Il faut seulement un jeton GitHub limité aux Gists, la page est déjà remplie. L'app crée elle-même le secret.
- **Clé de secours** : une seule chaîne, qui commence par `AppSport1.` et réunit le jeton et le secret. Elle rend tout sur un autre téléphone. Sur Android, Chrome peut la garder dans les mots de passe ; sur iPhone, elle se copie.
- **Remettre les stats à zéro** : Profil, Repartir de zéro. La date de la remise à zéro (`zero`) part avec la sauvegarde. Lors d'une fusion, un appareil qui ne la connaît pas perd ses activités plus anciennes (`merge` dans `js/store.js`). Une copie d'avant reste 30 jours sur le téléphone.
- **Tout effacer** : le téléphone seulement, ou le téléphone et la sauvegarde.

## Où modifier quoi
| Je veux changer | Fichier |
|---|---|
| **Équilibrage** : dégâts, XP, vie des boss, raid | `REG`, tout en haut de `js/core.js`, une ligne par réglage |
| Raids du mois : séances demandées, places, XP par rang | `REG.raids` dans `js/core.js` |
| Seuils des rangs, disciplines (`DISC`), barèmes de calisthénie (`REPS`, `CALI`), quêtes (`makeQuests`), succès (`F`), programmes | `js/core.js` |
| Niveaux à gagner pour que le corps évolue dans un rang | `FORM_STEP` dans `js/core.js` |
| Textes et écrans | `js/app.js` |
| Couleurs et mise en page | `css/style.css` |
| Noms et consignes des exercices | `tools/exercices_fr.txt`, puis `tools/build_exercises.py` |
| Images des personnages | Branche [`atelier-personnages`](https://github.com/KingP0/AppSport/tree/atelier-personnages) : originaux en grand format et programme qui les fabrique. Dans l'app, ils sont dans `img/hero/`, et leurs repères (taille, axe, visage, pieds) dans `js/heros.js` |
| Icône de l'app | `img/icon-v2-*.png`, citées dans `manifest.webmanifest` et `index.html`. Change leur nom à chaque nouvelle icône, sinon les téléphones gardent l'ancienne |
| Contours de la carte des muscles | `js/carte.js` ; ses couleurs sont dans `css/style.css` |
| Boss | Noms, couleurs et cadrage : `BOSSES` dans `js/core.js`. Dessins : `img/boss/`, faits dans le dossier `boss/` de la branche [`atelier-personnages`](https://github.com/KingP0/AppSport/tree/atelier-personnages) |

### Les personnages
Chaque image s'appelle `m-` ou `f-`, puis la forme : `e1` et `d1` pour le départ mince, `e2` et `d2` pour le départ en surpoids, puis `c`, `b`, `a`, `s`, `ss`, `sss`. Un `p` à la fin désigne la forme évoluée du même rang, débloquée après quelques niveaux gagnés dans ce rang. Après un changement d'image, augmente le numéro de `V` dans `sw.js` pour que les téléphones la rechargent.

## Tester
```
node tests/core.test.mjs && node tests/regles.test.mjs && node tests/raids.test.mjs && node tests/sync.test.mjs
python3 -m http.server      # puis http://localhost:8000
python3 tests/e2e.py 390 844 captures   # parcours complet, Chrome et Playwright requis
python3 tests/regressions.py            # sauvegarde, remise à zéro, plusieurs téléphones, GitHub simulé
```

## Crédits
Exercices et photos : [free-exercise-db](https://github.com/yuhonas/free-exercise-db) (domaine public). Polices Chakra Petch et Barlow (OFL). QR code : Kazuhiko Arase (MIT).

Carte des muscles : contours redessinés et simplifiés d'après [BodyParts3D](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html), © The Database Center for Life Science, licence [CC Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/).

Personnages originaux, dessinés à partir de modèles 3D sous licence CC0 : [Universal Base Characters](https://quaternius.com/packs/universalbasecharacters.html) de Quaternius (corps) et modèles d'exemple VRoid de pixiv (cheveux, visage, bottes).

Boss, redessinés à partir de modèles 3D existants (pose, formes, ajouts et couleurs modifiés) :

| Boss | Modèle d'origine | Auteurs | Licence du modèle |
|---|---|---|---|
| Ignar | [Mountain Dragon](https://sketchfab.com/3d-models/mountain-dragon-0a0665396f634b0e9d0872720087f52c) | Alexey Zaika | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Roghal | [Forest Monster](https://opengameart.org/content/forest-monster) | CDmir | CC0 |
| Givrax | Dragoon, du jeu [Unvanquished](https://unvanquished.net) | RXMT, Khaos, Enneract, Viech, gavlig | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| Umbrok | Tyrant, du jeu [Unvanquished](https://unvanquished.net) | DandoomBuggy, Gregstein, gavlig | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |

Les images `img/boss/givrax.webp` et `img/boss/umbrok.webp` sont donc elles aussi sous licence [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) : on peut les réutiliser en citant ces auteurs et en gardant la même licence.
