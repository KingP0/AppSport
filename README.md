# Atelier des personnages et des boss d'AppSport

Tout ce qu'il faut pour modifier les personnages et les boss de l'app : les images en grand format, et le programme qui les fabrique.

Cette branche est à part. L'app en ligne n'utilise que `main` : rien de ce qui est ici ne la change tant que tu ne l'y copies pas.

## Ce qu'il y a dedans

| Dossier | Contenu |
|---|---|
| `images/` | Les 38 personnages en 1300 × 1500 sur fond transparent, et 6 gros plans dans `images/portraits/` |
| `images/boss/` | Les 4 boss en grand sur fond transparent |
| `personnages/` | Le programme qui dessine les personnages à partir de modèles 3D |
| `boss/` | Le programme qui dessine les boss à partir de modèles 3D existants |
| `icone/` | La fabrication de l'icône de l'app |
| `carte-muscles/` | Les contours de la carte des muscles |
| `sources/quaternius/` | Les modèles 3D d'origine des personnages, libres de droits |
| `sources/monstres/` | Les modèles 3D d'origine des boss, avec leurs auteurs et leurs licences dans `LICENCES.md` |

Nom des images : `M` (héros) ou `F` (héroïne), puis le rang. `E1` et `D1` sont le départ mince, `E2` et `D2` le départ en surpoids. Un `+` désigne la forme évoluée du rang. Le fichier `.json` du même nom donne la place du visage, du bassin et des pieds.

## Récupérer l'atelier

```
git clone --single-branch -b atelier-personnages https://github.com/KingP0/AppSport.git atelier
git clone --single-branch -b main https://github.com/KingP0/AppSport.git app
```

## Retoucher une image à la main

1. Ouvre par exemple `images/M_A.png` dans un logiciel de dessin. Garde la taille et le fond transparent.
2. Enregistre sous le même nom. Si tu as déplacé la tête ou les pieds, corrige aussi `images/M_A.json`.
3. Envoie-la dans ta copie de l'app (il faut Python et `pip install Pillow`) :

```
cd atelier/personnages
python export_app.py ../../app
```

Cette commande recadre les images, met à jour `js/heros.js` et change le numéro de version dans `sw.js`, sans quoi les téléphones gardent les anciennes. Il reste à envoyer `app` sur GitHub.

## Changer les personnages par le programme

Il faut Python 3.13 précisément, 3,5 Go de mémoire libre et 2 Go de place. Une image prend à peu près une minute.

```
cd atelier
python3.13 -m venv .venv
. .venv/bin/activate            # Windows : .venv\Scripts\activate
pip install -r requirements.txt
cd personnages

python rapide.py Male A         # essai réduit, dans essais/
python figure.py Male A         # image finale, dans images/
python serie.py Male "A A+ S"   # plusieurs à la suite (sans rien : les 38)
python portraits.py 0           # gros plan numéro 0 à 5
python export_app.py ../../app  # tout envoyer dans l'app
```

| Je veux changer | Fichier dans `personnages/` | Où |
|---|---|---|
| Taille des muscles par rang | `rangs.py` | `FIX` : `bras`, `pec`, `dos`, `mollet`… |
| Largeur d'épaules, taille, hanches | `rangs.py` | `CIB` |
| Départs mince et en surpoids | `rangs.py` | `MAIN_` (héros), `MAINF` (héroïne) |
| Forme évoluée | `rangs.py` | `forme` : mélange avec le rang suivant (0,15 et 0,85) |
| Poses | `poses_rangs.py` | `J`, une entrée par rang ; l'héroïne prend la pose en miroir |
| Tenue de chaque rang | `tenues.py` | Une fonction par rang, `E` à `SSS` |
| Couleurs des vêtements | `tenues.py` | `G_` : couleur, ombre, ombre profonde |
| Coupe des vêtements | `garde_robe.py` | Classe `Tenue` |
| Volume et longueur des cheveux | `tenues.py` | `CH` |
| Mèches | `visages_fiches.py` | `H` |
| Yeux, sourcils, contour du visage | `visages_fiches.py` | `OEIL`, `SOURC`, `VIS` |
| Couleur de peau et de cheveux | `perso.py` | `PAL` |
| Ombres et traits des muscles | `perso.py` | `TR` |

Après un changement dans `FIX` ou `CIB`, relance `python rangs.py Male A` pour recalculer le corps, puis `figure.py`. Le recalcul prend environ une minute par rang.

Pour vérifier un corps sous plusieurs angles : `python verif_angles.py Male A`, image dans `essais/`.

Tu peux aussi demander le changement à Claude, en lui donnant l'adresse du dépôt et le nom de cette branche.

## Changer les boss

Chaque boss part d'un modèle 3D existant : le programme prend une pose de ses animations, ajoute des pièces (cornes, couronne, cristaux, arbre), change les couleurs, puis dessine le tout dans le style des personnages.

L'installation est la même que pour les personnages, avec 6 Go de mémoire libre. Depuis `boss/` :

```
python ignar.py                 # essai réduit en 15 secondes, dans essais/
python rendre.py ignar          # image finale en une minute, dans images/boss/ (sans rien : les 4)
python export_app.py ../../app  # envoyer les 4 dans l'app
```

Pour retoucher un boss à la main, ouvre `images/boss/ignar.png` dans un logiciel de dessin, garde le fond transparent, enregistre, puis lance `export_app.py`.

| Je veux changer | Où, dans `ignar.py`, `roghal.py`, `givrax.py` ou `umbrok.py` |
|---|---|
| Couleurs | `TEINTES` : couleur, ombre, ombre profonde, reflet |
| Pose | `modele` : nom de l'animation et numéro d'image, puis `tourne` pour bouger un os |
| Angle de vue | `CAM`, et `tourne=` dans `prepare` |
| Taches, fissures, lueurs, yeux | `peau` |
| Pièces ajoutées, éclats qui volent | `scene`, `cristaux` (Givrax), `pierres` (Roghal), `couronne` (Umbrok) |
| Lumière et halo | `OPT` |

La place des cristaux de Givrax et des pierres de Roghal est gardée dans `boss/donnees/`. Pour en tirer une autre, efface le fichier et change la graine (le nombre dans `default_rng`).

La pose d'Ignar se choisit à part, depuis `boss/`. Le premier nombre est l'animation, le second l'image de cette animation :

```
python prep_glb.py ../sources/monstres/ignar/mountain_dragon.glb ../sources/monstres/ignar/ignar 0 350
```

Le nom, le titre, la couleur et le cadrage d'un boss sont dans l'app, `BOSSES` dans `js/core.js`. Pour en ajouter un, il faut aussi son image dans `img/boss/` et son nom dans `SHELL`, au début de `sw.js`.

## Icône et carte des muscles

Depuis le dossier `atelier` :

```
python icone/icone.py ../app             # nouvelle icône, sous un nouveau nom
python carte-muscles/vers_app.py ../app  # carte des muscles, après avoir modifié carte.json
```

## Reconstruire les corps depuis les modèles d'origine

Inutile en temps normal, les fichiers préparés sont dans `personnages/donnees/`. Dans l'ordre, depuis `personnages/` :

```
python prep_patron.py
python prep_corps.py Male
python prep_corps.py Female
python prep_relief.py
python prep_poids.py
python prep_botte.py
python prep_tete.py HairSample_Male Sendagaya_Shino
python rangs.py                 # environ un quart d'heure
```

## Droits et crédits

- Corps : [Universal Base Characters](https://quaternius.com/packs/universalbasecharacters.html) de Quaternius, licence CC0.
- Tête, base des cheveux et bottes : modèles d'exemple VRoid de pixiv (HairSample_Male, HairSample_Female, Sendagaya_Shino), licence CC0 inscrite dans les fichiers.
- Boss : modèles d'Alexey Zaika (Ignar, CC BY 4.0), de CDmir (Roghal, CC0) et du jeu Unvanquished (Givrax, CC BY-SA 3.0, et Umbrok, CC BY-SA 4.0). Les images de Givrax et d'Umbrok restent sous [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Détails et liens dans `sources/monstres/LICENCES.md` ; garde ces mentions si tu réutilises les images.
- Carte des muscles : contours redessinés et simplifiés d'après [BodyParts3D](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html), © The Database Center for Life Science, licence [CC Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). Garde cette mention si tu réutilises la carte.

Cette branche est publique, comme le reste du dépôt : n'y mets ni photo personnelle, ni fichier exporté de l'app.
