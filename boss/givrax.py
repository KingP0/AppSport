"""GIVRAX, le Colosse de glace. Base : le « Dragoon » d'Unvanquished (RXMT, d'après Khaos, textures RXMT et Enneract, animation gavlig), CC BY-SA 3.0.
Ajouts : montagne de cristaux, armure de glace, lames et lueurs de givre, couleurs."""

from creature import *
from anatomie import *

SRC = monstre("givrax", "")
TEINTES = [
    M("#c4e6fa", "#6f9fda", "#2d458c", "#ffffff"),  # armure de glace
    M("#8fecff", "#3aa2dc", "#1d5199", "#f6ffff"),  # lames
    M("#3f5cb4", "#22347c", "#101a48", "#86a8f0"),  # gueule
    M("#86a9e2", "#4560ac", "#212f6a", "#e6f4ff"),  # articulations
    M("#f4fbff", "#a9c4ea", "#5a74b4", "#ffffff"),  # crocs
]
FX = {}


def modele(cote=0.09):
    r = rig_iqe(SRC + "level3.iqe", "attack2", 16)
    r.grossit("head", 1.38)
    poids_os(r, [["head", "jaw", "mandible*", "tongue*", "eye*"], ["claw*"], ["jaw", "tongue*"], ["mandible*"]])
    A = prepare(r.peau(), r.m, [SRC + "level3_n.webp"], 13.0, cote, 0.6, 0.03, 1.2, 0.8, tourne=-112)
    A["yeux"] = [A["pt"](r.ou(f"eye_{a}.{b}")) for a in ("front", "mid", "back") for b in "LR"]
    A["gorge"] = A["pt"](r.ou("tongue"))
    A["rig"] = r
    a = cv2.imread(SRC + "level3.webp").astype(np.float32)
    FX.update(fin={0: flou(a, 0.7)}, gros={0: flou(a, 5)}, lum={0: cv2.imread(SRC + "level3_a.webp").astype(np.float32)})
    return A


def zones(z):
    c = z.carte(z.tex(FX["gros"]), 1.2)
    w = z.carte(z.att(z.q["att"]), 0.8)
    b, v, r = c[:, 0], c[:, 1], c[:, 2]
    l = np.zeros(len(c), int)
    l[(r > b * 1.12) & (r < 118) & (w[:, 0] < 0.5)] = 3
    l[(r > v * 1.45) & (r > 52)] = 2
    j = (r > b * 1.40) & (v > b * 1.12) & (r > 92)
    l[j] = 1
    l[j & (w[:, 0] > 0.5) & (w[:, 3] < 0.5)] = 4
    return l


def peau(z):
    w = z.att(z.q["att"])
    z.details(FX["fin"], "#2b3f78", None, 0.60, 9, 7.0, 0.7, 0.05, 0.75)
    t = z.carte(z.tex(FX["fin"]), 0.5)
    b, v, r = t[:, 0], t[:, 1], t[:, 2]
    s = (r - np.maximum(b, v)) * (v < b * 1.12) * (w[:, 0] < 0.5)
    z.brille("#37b9f2", pas(s, 12, 18))
    z.brille("#a8f6ff", pas(s, 26, 34))
    k = z.att(z.q["creux"]) * 10
    m = pas(bruit(z.P, 0.35, 5, 2), 0.0, 0.35) * (w[:, 0] < 0.5)
    z.brille("#37b9f2", pas(k, 62, 80) * m)
    # fond de la gorge
    d = np.linalg.norm(z.P - z.q["gorge"], axis=1)
    g = (w[:, 0] > 0.5) * (t[:, 2] > t[:, 1] * 1.35)
    z.brille("#2aa0e8", pas(-d, -1.7, -1.5) * g)
    z.brille("#8df0ff", pas(-d, -1.05, -0.9) * g)
    # yeux : six braises de givre
    for o in z.q["yeux"]:
        q = z.P - o
        d = np.linalg.norm(q, axis=1)
        haut = q[:, 1] - 0.05  # paupière lourde
        z.peint("#0d1534", z.bord(d, 0.42) * (w[:, 0] > 0.5))
        z.brille("#4fdcff", z.bord(np.maximum(d - 0.345, haut), 0))
        z.brille("#f2ffff", z.bord(np.maximum(d - 0.335, haut + 0.05), 0) * pas(z.nv, 0.74, 0.80))
    # pointe des lames
    c = z.carte(z.tex(FX["gros"]), 1.6)
    g = (c[:, 2] > c[:, 0] * 1.45) & (c[:, 1] > c[:, 0] * 1.15) & (c[:, 2] > 95) & (w[:, 0] < 0.5)
    z.brille("#c9fbff", g * pas(-z.P[:, 1], -1.8, -1.0) * 0.8)


CORPS = M("#c4e6fa", "#6f9fda", "#2d458c", "#ffffff", "#0d1534", teintes=TEINTES, plis=(18, 36, 10, 1.8, 0.8), loc=1.9, rn=1.7, larg=13, seuil=0.24, eclat=0.962, aire=0.42, azone=0.25, fzone=1.6)
GLACE = M("#bdefff", "#66aee4", "#2c5aa6", "#ffffff", "#0d1a40", facette=True, seuil=0.36, seuil2=-0.12, eclat=0.80, tmin=6, trait=0.9)

CAM = dict(pos=(1.0, 2.6, 38.0), at=(0.2, 9.4, 0), f=1.50)
OPT = dict(crim="#b8f6ff", degrade=0.22, cdeg="#3a4aa8", halo=0.85, rimf=0.92, lum=(-0.55, 0.66, 0.66))


def cristaux(A, graine=3):
    """aiguilles de glace plantées sur le dos"""
    g = np.random.default_rng(graine)
    v, n = A["v"], A["n"]
    c = np.flatnonzero((n[:, 1] > 0.25) & (v[:, 1] > 7.2) & (A["att"][:, 0] < 0.05) & (np.abs(v[:, 0] - 0.6) < 5.4))
    c = c[g.permutation(len(c))[:9000]]
    ctr = np.array([1.2, 10.5, -2.0])
    L, pris = [], []
    # trois aiguilles maîtresses en éventail
    for x, y, z_, r, l, a in ((0.9, 9.6, -1.8, 1.05, 9.6, 6), (-1.0, 9.6, -2.2, 0.80, 7.2, 20), (3.0, 9.2, -2.0, 0.85, 7.6, -20)):
        L.append(prisme((x, y, z_), rot((0, 0, 1), a) @ np.array([0, 1.0, 0.05]), r, l, 6, 0.48, graine=int(x * 10 + 40), jeu=0.14))
    for i in c:
        if len(pris) > 46:
            break
        if any(np.linalg.norm(v[i] - v[j]) < 1.05 for j in pris):
            continue
        pris.append(i)
        e = np.linalg.norm((v[i] - ctr) * [1, 0.5, 0.7]) / 6.0
        l = max(0.9, (5.6 - 4.6 * min(e, 1)) * g.choice([0.45, 0.7, 1.0, 1.25]) * g.uniform(0.9, 1.1))
        d = uni(n[i] * 0.55 + [0, 0.80, 0] + (v[i] - ctr) * [0.20, 0, 0.10] + g.normal(0, 0.14, 3))
        L.append(prisme(v[i] - d * 0.6, d, 0.13 * l + 0.17, l + 0.6, int(g.choice([5, 6])), g.uniform(0.35, 0.62), graine=int(g.integers(1e6)), jeu=0.18))
        for _ in range(g.integers(0, 3)):
            q = v[i] + g.normal(0, 0.5, 3)
            d2 = uni(d + g.normal(0, 0.45, 3))
            s = l * g.uniform(0.22, 0.42)
            L.append(prisme(q - d2 * 0.4, d2, 0.14 * s + 0.10, s + 0.4, 5, 0.5, graine=int(g.integers(1e6)), jeu=0.16))
    return joindre(L)


def scene(cote=0.09):
    A = modele(cote)
    P = [corps("corps", A, CORPS, zones=zones, motif=peau, yeux=A["yeux"], gorge=A["gorge"])]
    P.append(piece("cristaux", fige("givrax_cristaux", lambda: cristaux(A)), GLACE))
    g = np.random.default_rng(6)
    top = A["v"].max(0)
    L = []
    for i in range(20):
        p = np.array([g.uniform(-9, 9), g.uniform(3, 17), g.uniform(-3, 6)])
        s = g.uniform(0.07, 0.17)
        L.append(prisme(p, g.normal(size=3), s, s * 4, 5, 0.6, graine=i))
    P.append(piece("givre", joindre(L), dict(GLACE, trait=0.7), ombre=False))
    return P, A


if __name__ == "__main__":
    apercu("givrax", scene, CAM, OPT, ("#141b3a", "#24406e"))
