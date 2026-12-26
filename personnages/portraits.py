"""gros plans pour juger visage, cheveux, épaules, mains : python3 portraits.py"""

from chemins import donnee, image, essai, source
from figure import *
from planches3 import AC, an, it, rgb, fond
from PIL import Image, ImageDraw
import gc

# (sexe, rang, lettre, zoom, décalage du cadre par rapport à la tête en dm, épaisseur du trait)
CAD = [
    ("Male", "A", "A", 8.2, (-0.6, -1.0), 1.7),
    ("Female", "A", "A", 8.2, (0.6, -1.0), 1.7),
    ("Male", "S", "S", 7.6, (0.7, -0.7), 1.7),
    ("Female", "S", "S", 7.6, (-0.7, -0.7), 1.7),
    ("Male", "SSS", "SSS", 6.0, (0, 0.5), 1.6),
    ("Female", "SSS", "SSS", 5.8, (0.1, 0.75), 1.6),
]


def tete_pos(sexe, r):
    k = mesures(sexe, r)
    P = PJ(sexe, r)
    P["HH"] = k["HH"]
    A, b, w, T, uv, f = modele(sexe, **{a: c for a, c in k.items() if a in Forme.D})
    armer(A, b, 2, 0.5, False)
    corps_pose(A, P, mains)
    ancrer(A, P, f)
    h = np.array(A.pose.bones["Head"].head)
    return h[0] * 10, (h[2] + 0.10) * 10


def un(i):
    sx, r, l, z, (dx, dy), tr = CAD[i]
    x, y = tete_pos(sx, r)
    from tenues import OPT

    o = dict(trait=tr)
    w = h = 1100
    im, D = rendre(sx, r, 1.0, 2, (x + dx, y + dy, z), o, W=w, H=h)
    cv2.imwrite(image("portraits", f"portrait_{i}.png"), im)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        un(int(sys.argv[1]))
    else:
        w = h = 890
        g = 14
        S = Image.new("RGB", (2 * w + 3 * g, 130 + 3 * (h + g) + g), "#110E26")
        d = ImageDraw.Draw(S)
        d.text((g + 10, 28), "De près : visages, mains, épaules, bras", font=an(60), fill="#F5F1FF")
        for i, (sx, r, l, *_) in enumerate(CAD):
            a = cv2.imread(image("portraits", f"portrait_{i}.png"), -1)[..., [2, 1, 0, 3]]
            a = Image.fromarray(a).resize((w, h), Image.LANCZOS)
            im = Image.fromarray(np.clip(fond(w, int(h * 1.3), AC[l]), 0, 255).astype(np.uint8)[:h]).convert("RGBA")
            im = Image.alpha_composite(im, a)
            dd = ImageDraw.Draw(im)
            dd.text((24, 18), f"Rang {l}", font=an(46), fill="#F5F1FF")
            S.paste(im.convert("RGB"), (g + (i % 2) * (w + g), 130 + g + (i // 2) * (h + g)))
        S.save(essai("planche-gros-plans.jpg"), quality=90, subsampling=0)
