"""Icône de l'app à partir d'un gros plan : python icone.py /chemin/vers/AppSport
Écrit les quatre tailles sous un nouveau numéro (icon-v2, icon-v3…) et met à jour les fichiers qui les citent :
un téléphone ne voit une nouvelle icône que si son nom change."""

import os, re, sys
import cv2, numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(ICI), "personnages"))
from chemins import image
from maj_app import dossier_app, nouvelle_version

PORTRAIT = "portrait_0.png"  # héros de rang A, main devant le visage (portraits.py en fait d'autres)
CADRE = (318, 8, 664)  # x, y, côté du carré découpé dans le gros plan
CADRE_MASQUE = (262, -52, 790)  # plus large : Android rogne les bords de cette version
FOND = ("#c9b2ff", "#5f38d6", "#17123a")  # centre, milieu, bords
HALO = "#efe2ff"

hx = lambda h: np.array([int(h[i : i + 2], 16) for i in (5, 3, 1)], np.float32)


def fond(n, cy=0.44):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    d = np.hypot(x - 0.5, y - cy)
    t = np.clip(d / 0.72, 0, 1)[..., None]
    a, b, c = map(hx, FOND)
    im = a * (1 - t) ** 2 + b * 2 * t * (1 - t) + c * t**2
    r = (np.sin(np.arctan2(y - cy, x - 0.5) * 22) > 0.55).astype(np.float32)  # rayons
    r = cv2.GaussianBlur(r, (0, 0), 1.2) * np.clip((d - 0.20) / 0.35, 0, 1)
    return im * (1 + 0.16 * r[..., None])


def poser(cadre, n=1024, force=0.85):
    a = cv2.imread(image("portraits", PORTRAIT), -1).astype(np.float32)
    x0, y0, w = cadre
    P = np.zeros((w, w, 4), np.float32)
    xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + w, a.shape[1]), min(y0 + w, a.shape[0])
    P[ya - y0 : yb - y0, xa - x0 : xb - x0] = a[ya:yb, xa:xb]
    al = P[..., 3:] / 255
    mode = cv2.INTER_LANCZOS4 if n > w else cv2.INTER_AREA
    pm = np.clip(cv2.resize(P[..., :3] * al, (n, n), interpolation=mode), 0, 255)
    al = np.clip(cv2.resize(al[..., 0], (n, n), interpolation=cv2.INTER_LINEAR if n > w else cv2.INTER_AREA), 0, 1)
    h = (cv2.GaussianBlur(al, (0, 0), n * 0.030) * force * (1 - al))[..., None]
    im = fond(n) * (1 - h) + hx(HALO) * h
    return np.clip(im * (1 - al[..., None]) + pm, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    app = dossier_app()
    dos = os.path.join(app, "img")
    cites = [os.path.join(app, f) for f in ("manifest.webmanifest", "index.html", "sw.js")]
    vus = [int(m) for f in cites for m in re.findall(r"icon-v(\d+)", open(f, encoding="utf-8").read())]
    if not vus:
        sys.exit("aucune icône icon-v… citée dans manifest.webmanifest")
    avant, v = max(vus), max(vus) + 1
    A, M = poser(CADRE), poser(CADRE_MASQUE)
    for nom, im, t in (("512", A, 512), ("192", A, 192), ("180", A, 180), ("masque-512", M, 512)):
        ok = cv2.imencode(
            ".png", cv2.resize(im, (t, t), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_PNG_COMPRESSION, 9]
        )[1]
        ok.tofile(os.path.join(dos, f"icon-v{v}-{nom}.png"))
        vieux = os.path.join(dos, f"icon-v{avant}-{nom}.png")
        if os.path.exists(vieux):
            os.remove(vieux)
    for f in cites:
        c = open(f, encoding="utf-8").read()
        open(f, "w", encoding="utf-8", newline="\n").write(c.replace(f"icon-v{avant}-", f"icon-v{v}-"))
    print(f"icônes icon-v{v} écrites, manifest.webmanifest, index.html et sw.js mis à jour")
    nouvelle_version(app)
