"""Rend les boss en grand : python rendre.py [ignar roghal givrax umbrok]  -> images/boss/*.png (fond transparent, recadrées)
Un programme par boss : chaque rendu prend environ 5 Go de mémoire."""

import importlib
import subprocess
import sys
import time

TOUS = ["ignar", "roghal", "givrax", "umbrok"]


def un(nom):
    from dessin import Cam, cv2, dessiner, image, recadre

    t = time.time()
    m = importlib.import_module(nom)
    P, _ = m.scene(0.075)
    C = m.CAM
    im = dessiner(Cam(C["pos"], C["at"], C["f"], 1700, 1700), P, m.OPT, 2)[0]
    im = recadre(im, 34)
    cv2.imwrite(image("boss", nom + ".png"), im)
    print(nom, im.shape[1], "x", im.shape[0], f"{time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    noms = sys.argv[1:] or TOUS
    if len(noms) == 1:
        un(noms[0])
    else:
        for n in noms:
            subprocess.run([sys.executable, __file__, n], check=True)
