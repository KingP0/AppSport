"""carte.json -> js/carte.js de l'app : un tracé par muscle et par vue, coordonnées relatives en dixièmes.
python vers_app.py /chemin/vers/AppSport"""

import json, os, re, sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(ICI), "personnages"))
from maj_app import dossier_app, nouvelle_version

APPLI = dossier_app()
R = json.load(open(os.path.join(ICI, "carte.json"), encoding="utf-8"))
APP = [
    "pecs",
    "dos",
    "epaules",
    "trapezes",
    "biceps",
    "triceps",
    "avantbras",
    "abdos",
    "lombaires",
    "quadriceps",
    "ischios",
    "fessiers",
    "adducteurs",
    "mollets",
]


def rel(p):
    o = ""
    x = y = 0
    sx = sy = 0
    for c, a in re.findall(r"([MQZ])([^MQZ]*)", p):
        n = [round(float(v) * 10) for v in re.findall(r"-?\d+\.?\d*", a)]
        if c == "M":
            o += f"M{n[0]} {n[1]}"
            x, y = n[0], n[1]
            sx, sy = x, y
        elif c == "Q":
            assert len(n) == 4
            d = [n[0] - x, n[1] - y, n[2] - x, n[3] - y]
            o += "q" + "".join((str(v) if v < 0 or i == 0 else " " + str(v)) for i, v in enumerate(d))
            x, y = n[2], n[3]
        else:
            o += "z"
            x, y = sx, sy
    o = re.sub(r"z?$", "z", o)
    # lettres répétées inutiles
    out = ""
    last = ""
    for c, a in re.findall(r"([Mqz])([^Mqz]*)", o):
        if c == last and c == "q":
            out += a if a[0] == "-" else " " + a
        else:
            out += c + a
        last = c
    return out


S = {}
for v in R:
    g = {}
    for k, p in R[v]["m"].items():
        n = re.sub(r"[0-9A-Z]+$", "", k)
        n = "n" if n in ("n", "corps") else n
        assert n == "n" or n in APP, (k, n)
        g.setdefault(n, []).append(rel(p))
    S[v] = dict(sil=rel(R[v]["sil"]), m={k: "".join(a) for k, a in g.items()})
    print(v, sorted(S[v]["m"]))
print("manquants", set(APP) - set(S["face"]["m"]) - set(S["dos"]["m"]))
q = lambda s: "'" + s + "'"
js = (
    """// Carte des muscles, face et dos (repère 2000 × 3800, un tracé par muscle ; "n" : parties neutres).
// Contours redessinés et simplifiés à partir de BodyParts3D, © The Database Center for Life Science, licence CC Attribution 4.0 International.
// https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html
export const CARTE = {
"""
    + "".join(
        f"  {v}: {{ sil: {q(S[v]['sil'])}, m: {{\n"
        + "".join(f"    {k}: {q(p)},\n" for k, p in S[v]["m"].items())
        + "  } },\n"
        for v in S
    )
    + "};\n"
)
open(os.path.join(APPLI, "js", "carte.js"), "w", encoding="utf-8", newline="\n").write(js)
print(len(js), "caractères")
nouvelle_version(APPLI)
