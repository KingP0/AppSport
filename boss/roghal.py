"""ROGHAL, le Golem fendu. Base : « Forest Monster » de CDmir (OpenGameArt, version OpenDungeons), CC0. Ajouts : corps fendu, or en fusion, bras géants, arbre, éclats, couleurs."""

from creature import *
from anatomie import *

SRC = monstre("roghal", "")
TEINTES = [
    M("#c79a63", "#7f5a4c", "#3b2538", "#ffe3a8"),  # bras et jambes de grès
    M("#e4ddca", "#948aa2", "#4a4264", "#ffffff"),  # rochers
    M("#93c247", "#4b7f45", "#20443c", "#e0f58a"),  # mousse
    M("#98694f", "#5a3b45", "#2b1c30", "#e0ad82"),  # torse
]
FX = {}
G_ = np.random.default_rng(21)
YK = np.linspace(3.0, 18.5, 15)
XK = np.cumsum(G_.uniform(-0.1, 0.1, 15)) + np.where(np.arange(15) % 2, 0.42, -0.42) * G_.uniform(0.5, 1.2, 15)


def faille(P):
    """écart à la grande fissure, en zigzag du sommet au ventre"""
    x = np.interp(P[:, 1], YK, XK) + 0.55 + 0.10 * (P[:, 1] - 10)
    return P[:, 0] - x


def modele(cote=0.09):
    r = rig_ogre(SRC + "NatureMonster", "Walk", 1.2)
    for c in "LR":
        r.grossit("Forearm_" + c, 1.30)
        r.grossit("Hand_" + c, 1.10)
        r.grossit("Arm_" + c, 1.12)
    r.tourne("Neck", (1, 0, 0), -30)
    r.tourne("Head", (1, 0, 0), -20)
    r.tourne("Head", (0, 1, 0), -14)
    poids_os(r, [["Forearm*", "Hand*", "Toe*", "Finger*"], ["Head", "Mouth", "IK-Mouth"], ["Thigh*", "Leg*", "Foot*"]])
    A = prepare(r.peau(), r.m, [SRC + "forest-monster-norm.png"], 16.0, cote, 0.45, 0.03, 1.3, 0.9, tourne=22)
    A["rig"] = r
    v = A["v"]
    # les deux moitiés s'écartent
    d = faille(v)
    a = pas(v[:, 1], 5.5, 11.0) * (1 - np.clip(1.4 * A["att"][:, 1], 0, 1))
    v[:, 0] += np.sign(d) * a * 0.30 * np.exp(-np.abs(d) / 6)
    v[:, 1] += np.sign(d) * a * -0.22
    A["n"], A["creux"] = normals(v, A["t"]), creux(v, A["t"])
    A["d"] = d
    a = cv2.imread(SRC + "forest-monster-skin1.png").astype(np.float32)
    FX.update(fin={0: flou(a, 0.5)}, gros={0: flou(a, 3)})
    return A


YEUX = np.array([[0.77, 10.16, 5.11], [1.78, 10.18, 5.03]])


def zones(z):
    c = z.carte(z.tex(FX["gros"]), 1.6)
    g = z.carte(z.tex(FX["gros"]), 5.0)
    w = z.carte(z.att(z.q["att"]), 1.5)
    b, v, r = c[:, 0], c[:, 1], c[:, 2]
    l = np.zeros(len(c), int)
    l[(g[:, 2] < 96) & (w[:, 0] < 0.5) & (w[:, 2] < 0.5)] = 3
    l[(b > r * 0.70) & (r > 100) & (w[:, 0] < 0.5)] = 1
    l[(v > r * 0.985) & (b < v * 0.64) & (w[:, 0] < 0.5)] = 2
    return l


def or_(z, d, w, bord=0.05):
    z.peint("#1c1022", z.bord(d, w + bord) * (w > 0.01))
    z.brille("#ff9a1c", z.bord(d, w) * (w > 0.004))
    z.brille("#ffc83a", z.bord(d, w * 0.72) * (w > 0.01))
    z.brille("#fff4b8", z.bord(d, w * 0.36) * (w > 0.03))


def peau(z):
    z.details(FX["fin"], "#2a1c2c", None, 0.66, 9, 6.0, 0.6, 0.04, 0.8)
    P = z.P
    w = z.att(z.q["att"])
    # veines d'or sur les bras et les rochers
    d = cellules(P, 0.34, 6)[:, 0]
    d = np.abs(d + 0.07 * bruit(P, 2.4, 3, 3))
    m = pas(bruit(P, 0.28, 17, 2), 0.05, 0.40)
    or_(z, d, 0.065 * m * (1 - 0.9 * (w[:, 1] > 0.4)))
    # grande fissure
    f = np.abs(z.att(z.q["d"]))
    a = pas(P[:, 1], 5.2, 8.0) * (1 - (w[:, 1] > 0.5))
    or_(z, f, a * (0.13 + 0.12 * pas(P[:, 1], 9, 15)), 0.07)
    for o, i in zip(YEUX, (-1, 1)):  # yeux : deux fentes sous l'arcade
        q = P - o
        pr = np.linalg.norm(q, axis=1) < 0.8
        x, y = q[:, 0], q[:, 1] - 0.42 * i * q[:, 0] + 0.02
        r = np.hypot(x / 2.6, y)
        haut = y - 0.085  # arcade froncée
        z.peint("#1c1022", z.bord(np.maximum(r - 0.150, haut - 0.035), 0) * pr)
        z.brille("#ffa51e", z.bord(np.maximum(r - 0.105, haut), 0) * pr)
        z.brille("#fff2b0", z.bord(np.maximum(r - 0.055, haut), 0) * pr)


CORPS = M("#a07a58", "#614549", "#30212f", "#e6c08a", "#150c1a", teintes=TEINTES, plis=(22, 44, 10, 1.9, 0.9), loc=1.8, rn=1.8, larg=13, seuil=0.24, eclat=0.965, aire=0.45, azone=0.18, fzone=1.4)

CAM = dict(pos=(-3.0, 3.0, 33.0), at=(0.1, 9.6, 0), f=1.40)
OPT = dict(crim="#ffc23d", degrade=0.28, cdeg="#4a3468", halo=0.9, rimf=0.92, lum=(-0.58, 0.62, 0.70))


def pierres(A):
    """dalles de pierre sur les avant-bras, éclats qui flottent autour de la fissure, et sommet du dos (pour l'arbre)"""
    g = np.random.default_rng(4)
    v, n, w = A["v"], A["n"], A["att"]
    S, E = [], []

    def caillou(p, n, r, h):
        R = repere(n, g.normal(size=3))
        q = uni(g.normal(size=(13, 3))) * [h, r, r * g.uniform(0.6, 0.95)]
        return facettes(p + q @ R)

    for bras in (-1, 1):
        c = np.flatnonzero((w[:, 0] > 0.9) & (np.sign(v[:, 0]) == bras) & (v[:, 1] > 3.6) & (v[:, 1] < 7.6) & (n[:, 0] * bras > 0.45) & (n[:, 2] > -0.5))
        pris = []
        for i in g.permutation(c):
            if len(pris) >= 9:
                break
            if all(np.linalg.norm(v[i] - v[j]) > 1.25 for j in pris):
                pris.append(i)
                S.append(caillou(v[i] - n[i] * 0.05, n[i], g.uniform(0.75, 1.15), g.uniform(0.42, 0.62)))
    top = v[np.argmax(v[:, 1])]
    for i in range(11):
        a = g.uniform(0, 2 * np.pi)
        p = top + [math.cos(a) * g.uniform(2.2, 5.4), g.uniform(-3.5, 1.8), math.sin(a) * 1.5 + 1.0]
        s = g.choice([0.2, 0.3, 0.42, 0.62])
        E.append(caillou(p, g.normal(size=3), s, s * g.uniform(0.6, 1.1)))
    return [*joindre(S), *joindre(E), top]


def scene(cote=0.09):
    A = modele(cote)
    P = [corps("corps", A, CORPS, zones=zones, motif=peau, d=A["d"])]
    *F, top = fige("roghal_pierres", lambda: pierres(A))
    ROCHE = M("#e4ddca", "#948aa2", "#4a4264", "#ffffff", "#150c1a", facette=True, seuil=0.40, seuil2=-0.10, eclat=0.88, tmin=6, trait=0.8)
    P.append(piece("dalles", F[:3], ROCHE))
    P.append(piece("eclats", F[3:], dict(ROCHE, c=("#c9b48e", "#7f6a72", "#3c3048")), ombre=False))
    P += arbre(top + [-0.85, -0.45, 0.2], 0.72)
    return P, A


def arbre(o, e=1.0):
    """petit pin tordu, planté au sommet"""
    TR = M("#8a5a42", "#55343c", "#2a1a28", "#c98f66", "#150c1a", rn=1.4, loc=1.2)
    FE = M("#8fc447", "#467d49", "#1f463f", "#dcf58a", "#10221f", rn=2.2, loc=1.6, larg=10, plis=(26, 50, 7, 1.7, 1.0), seuil=0.18, eclat=0.95)
    o = np.asarray(o, float)
    k = lambda *q: o + np.array(q, float) * e
    C = [k(0.25, -1.0, 0), k(0.15, 0.4, 0), k(-0.75, 1.3, 0.1), k(-0.35, 2.3, 0.2), k(-1.45, 3.1, 0.1)]
    B1 = [C[2], C[2] + np.array([0.9, 0.35, 0.2]) * e, C[2] + np.array([1.9, 0.95, 0.2]) * e]
    B2 = [C[3], C[3] + np.array([0.6, 0.6, 0]) * e, C[3] + np.array([0.8, 1.35, 0]) * e]
    T = [balaye(courbe(C, 40), e * profil(40, (0, 0.62), (0.3, 0.38), (0.7, 0.26), (1, 0.10)), 14), balaye(courbe(B1, 24), e * profil(24, (0, 0.22), (1, 0.08)), 10), balaye(courbe(B2, 24), e * profil(24, (0, 0.20), (1, 0.07)), 10)]
    A = Argile(k(-4.4, 0.4, -2.2), k(3.8, 5.8, 2.6), 0.07)
    g = np.random.default_rng(2)
    for c, r in ((C[4] + np.array([-0.1, 0.35, 0]) * e, 1.15), (B1[-1] + np.array([0.2, 0.3, 0]) * e, 0.95), (B2[-1] + np.array([0.1, 0.45, 0]) * e, 0.95)):
        for i in range(15):
            d = uni(g.normal(size=3)) * [1.35, 0.32, 0.85]
            A.boule(c + d * r * 0.78 * e, r * e * g.uniform(0.28, 0.42), 0.07)
        A.ell(c, np.array([r * 1.1, r * 0.34, r * 0.8]) * e, k=0.10)
    return [piece("tronc", joindre([(a, b) for a, b, _ in T]), TR), piece("feuillage", A.maille(), FE, "peau")]


if __name__ == "__main__":
    apercu("roghal", scene, CAM, OPT, ("#1a1632", "#40305a"))
