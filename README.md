# Atelier des personnages d'AppSport

Tout ce qu'il faut pour modifier les personnages de l'app : les images en grand format, et le programme qui les fabrique.

Cette branche est à part. L'app en ligne n'utilise que `main` : rien de ce qui est ici ne la change tant que tu ne l'y copies pas.

## Ce qu'il y a dedans

| Dossier | Contenu |
|---|---|
| `images/` | Les 38 personnages en 1300 × 1500 sur fond transparent, et 6 gros plans dans `images/portraits/` |
| `personnages/` | Le programme qui dessine les personnages à partir de modèles 3D |
| `icone/` | La fabrication de l'icône de l'app |
| `carte-muscles/` | Les contours de la carte des muscles |
| `sources/` | Les modèles 3D d'origine, libres de droits |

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
- Carte des muscles : contours redessinés et simplifiés d'après [BodyParts3D](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html), © The Database Center for Life Science, licence [CC Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). Garde cette mention si tu réutilises la carte.

Cette branche est publique, comme le reste du dépôt : n'y mets ni photo personnelle, ni fichier exporté de l'app.
