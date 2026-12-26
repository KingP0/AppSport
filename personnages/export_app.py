"""Rendus -> app : images recadrées au plus près (webp) et leurs repères (axe du corps, visage, pieds) dans js/heros.js"""

import json, os
from PIL import Image
from chemins import image
from maj_app import dossier_app, nouvelle_version

APP = dossier_app()
O = image(".")
E = 0.8  # taille dans l'app par rapport au rendu
NOM = dict(E1="e1", E2="e2", D1="d1", D2="d2", C="c", B="b", A="a", S="s", SS="ss", SSS="sss")
ORD = [
    a + p
    for a in ("E1", "E2", "D1", "D2", "C", "B", "A", "S", "SS", "SSS")
    for p in ("", "+")
    if not (a == "SSS" and p)
]
R = {}
tot = 0
manque = []
for s in "MF":
    for r in ORD:
        f = f"{O}/{s}_{r}.png"
        j = f"{O}/{s}_{r}.json"
        n = s.lower() + "-" + NOM[r.rstrip("+")] + ("p" if r[-1] == "+" else "")
        if not os.path.exists(f):
            manque.append(n)
            f = f"{O}/{s}_{r[:-1]}.png"
            j = f"{O}/{s}_{r[:-1]}.json"  # provisoire : la forme du rang
        a = Image.open(f)
        x0, y0, x1, y1 = a.getchannel("A").point(lambda v: 255 if v > 10 else 0).getbbox()
        if os.path.exists(j):
            J = json.load(open(j))
        else:  # repères provisoires
            manque.append(n + " (repères)")
            J = dict(visage=[600, 300, 720, 430], bassin=[560, 800, 760, 840], pieds=[x0 + 40, 1250, x1 - 40, y1])
        c = a.crop((x0, y0, x1, y1)).resize((round((x1 - x0) * E), round((y1 - y0) * E)), Image.LANCZOS)
        p = f"{APP}/img/hero/{n}.webp"
        c.save(p, "WEBP", quality=82, alpha_quality=88, method=6)
        tot += os.path.getsize(p)
        q = lambda v, o: round((v - o) * E)
        v = J["visage"]
        b = J["bassin"]
        pd = J["pieds"]
        R[n] = [
            c.width,
            c.height,
            q((b[0] + b[2]) / 2, x0),
            q((v[0] + v[2]) / 2, x0),
            q((v[1] + v[3]) / 2, y0),
            q(pd[0], x0),
            q(pd[2], x0),
        ]
open(APP + "/js/heros.js", "w", encoding="utf-8", newline="\n").write(
    """// Repères de chaque image de personnage, en pixels : largeur, hauteur, axe du corps, visage (x, y), pieds (de, à).
// Fichier généré en même temps que img/hero. Nom : m ou f, puis le rang (e1 et d1 : départ mince, e2 et d2 : en surpoids, p : forme évoluée du rang).
export const FIG = {
"""
    + "".join(f"  '{k}': {json.dumps(v)},\n" for k, v in R.items())
    + "};\n"
)
print(len(R), "images", round(tot / 1024), "Ko", "manque", manque)
nouvelle_version(APP)
