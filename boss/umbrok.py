"""UMBROK, la Couronne noire. Base : le « Tyrant » d'Unvanquished (DandoomBuggy, d'après Gregstein, animation gavlig), CC BY-SA 4.0."""

from creature import *
from anatomie import *

SRC = monstre("umbrok", "")
TEINTES = [
    M("#6a56b2", "#40327a", "#211745", "#bcaef5"),  # carapace
    M("#5873c2", "#33468a", "#192350", "#b6ccfa"),  # pattes
    M("#cc3f8c", "#7c2066", "#3c0f3e", "#ffa3d8"),  # chair
    M("#8a49b2", "#512a72", "#26133e", "#d9aaf8"),  # lames
]


def modele(cote=0.09):
    r = rig_iqe(SRC + "level4.iqe", "gesture", 45)
    r.tourne("claw.r", (0, 0, 1), 0)
    poids_os(r, [["claw.l", "claw.r"], ["leg*", "foot*"], ["jaw"], ["forearm*"], ["head", "neck"]])
    A = prepare(r.peau(), r.m, [SRC + "level4b_n.webp", SRC + "level4h_n.webp"], 16.0, cote, 0.6, 0.035, 1.15, 0.8, tourne=-112)
    A["rig"] = r
    return A


TEX, GROS, LUM = {}, {}, {}


def textures():
    if not TEX:
        for k, f in ((0, "level4b.webp"), (1, "level4h.webp")):
            a = cv2.imread(SRC + f).astype(np.float32)
            TEX[k], GROS[k] = flou(a, 0.8), flou(a, 9)
        LUM.update({0: np.zeros((8, 8, 3), np.float32), 1: cv2.imread(SRC + "level4h_a.webp").astype(np.float32)})


def zones(z):
    textures()
    c = z.carte(z.tex(GROS), 5.0)
    b, v, r = c[:, 0], c[:, 1], c[:, 2]
    w = z.carte(z.att(z.q["att"]), 1.0)
    l = np.zeros(len(c), int)
    l[b > r * 0.98] = 1
    l[r > b * 1.42] = 2
    l[w[:, 0] > 0.5] = 3
    return l


def peau(z):
    textures()
    cl = z.details(TEX, "#120b2a", True, 0.56, 1.80, 9.0, 0.9, 0.075, 0.95)
    # tranchant des lames, chair et pustules qui luisent
    w = z.att(z.q["att"])
    c = z.carte(z.tex(GROS), 3.0)
    f = (c[:, 2] / np.maximum(c[:, 0], 1) - 1.7) * (w[:, 0] > 0.5)
    z.brille("#ff3fa8", pas(f, 0.15, 0.45) * 0.85)
    z.brille("#ff8ad8", cl)
    e = z.carte(z.tex(LUM).max(1), 0.4)
    z.brille("#ff4fc0", pas(e, 26, 40))
    z.brille("#fff0fb", pas(e, 80, 110))


CORPS = M("#6a56b2", "#40327a", "#211745", "#bcaef5", "#0a0619", teintes=TEINTES, plis=(18, 36, 11, 1.8, 0.8), loc=1.9, rn=1.7, larg=13, seuil=0.22, eclat=0.962, aire=0.42, azone=0.9, fzone=2.6)


def couronne(c, r=1.95, n=9):
    """cercle de lames noires suspendu au-dessus de la tête"""
    g = np.random.default_rng(5)
    L = []
    R = rot((1, 0, 0), 14) @ rot((0, 0, 1), 9)
    for i in range(n):
        a = 2 * np.pi * i / n + 0.5 * np.pi
        d = np.array([math.cos(a), 0, math.sin(a)])
        l = (4.3 if i % 2 == 0 else 2.7) * g.uniform(0.92, 1.08)
        ax = uni(np.array([0, 1, 0]) + d * 0.34)
        L.append(prisme(c + R @ (d * r - ax * 0.5), R @ ax, 0.56 if i % 2 == 0 else 0.46, l + 0.5, 4, 0.80, haut=R @ d, graine=i, jeu=0.08))
        L.append(prisme(c + R @ (d * r + ax * 0.2), R @ -ax, 0.54 if i % 2 == 0 else 0.44, 1.7 if i % 2 == 0 else 1.2, 4, 0.75, haut=R @ d, graine=i, jeu=0.08))
    for i in range(12):  # éclats en suspension
        a = g.uniform(0, 2 * np.pi)
        p = np.array([math.cos(a) * g.uniform(3.0, 4.6), g.uniform(-0.4, 5.0), math.sin(a) * 2.0])
        s = g.uniform(0.14, 0.30)
        L.append(prisme(c + p, g.normal(size=3), s, s * 4, 4, 0.7, graine=i + 90))
    a = np.linspace(0, 2 * np.pi, 80)
    P = c + (np.stack([np.cos(a) * r * 0.93, 0 * a - 0.1, np.sin(a) * r * 0.93], 1)) @ R.T
    v, t, _ = balaye(P, np.full(80, 0.36), 8, haut=(0, 1, 0))
    return joindre(L), (v, t), c, R


CAM = dict(pos=(1.0, 3.6, 38.0), at=(0.2, 10.6, 0), f=1.44)
OPT = dict(crim="#e05bff", degrade=0.24, cdeg="#3a2a70", halo=0.9, rimf=0.92)


def scene(cote=0.09):
    A = modele(cote)
    P = [corps("corps", A, CORPS, zones=zones, motif=peau)]
    t = A["pt"](A["rig"].ou("head"))
    L, an, c, R = couronne(t + np.array([0.1, 2.9, 0.3]))
    NOIR = M("#332a5e", "#1a133c", "#0a061c", "#a48cf5", "#05030d", facette=True, seuil=0.34, seuil2=-0.1, eclat=0.72, tmin=6, trait=0.9)
    P.append(piece("couronne", L, NOIR, ombre=False))
    P.append(piece("anneau", an, M("#ff4fc0", "#ff4fc0", "#ff4fc0", ln="#4a0f45", plat=True), motif=lambda z: (z.brille("#ff4fc0", np.ones(len(z.idx))), z.brille("#ffd0f2", pas(z.nv, 0.62, 0.68))), ombre=False))
    return P, A


if __name__ == "__main__":
    apercu("umbrok", scene, CAM, OPT, ("#171334", "#3a2358"))
