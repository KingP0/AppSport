"""Mains : angles articulaires réalistes (poing fermé avec pouce par-dessus, main détendue, griffe, main ouverte). À appeler en pose T."""

from chemins import donnee, image, essai, source
from poses import *


def _mat(d, p):
    d = np.asarray(d, float)
    d = d / np.linalg.norm(d)
    p = np.asarray(p, float)
    p = p - d * (p @ d)
    p /= np.linalg.norm(p)
    return np.stack([d, p, np.cross(d, p)], 1)


def oriente(A, bone, d0, p0, d1, p1):
    pb = A.pose.bones[bone]
    bpy.context.view_layer.update()
    R = _mat(d1, p1) @ _mat(d0, p0).T
    h = np.array(pb.head)
    R0 = np.array(pb.bone.matrix_local)[:3, :3]
    M = np.eye(4)
    M[:3, :3] = R @ R0
    M[:3, 3] = h
    pb.matrix = Matrix(M)
    bpy.context.view_layer.update()


FI = ("index", "middle", "ring", "pinky")


def doigts_(A, s, mcp, pip, dip, ecart=(0, 0, 0, 0)):
    q = 1 if s == "l" else -1
    g = lambda v, i: v[i] if isinstance(v, (tuple, list)) else v
    for i, f in enumerate(FI):
        if g(ecart, i):
            tourne(A, f"{f}_01_{s}", (0, 0, 1), q * math.radians(g(ecart, i)))
        # axe de flexion : perpendiculaire au doigt, dans le plan de la paume
        for k, a in ((1, g(mcp, i)), (2, g(pip, i)), (3, g(dip, i))):
            b = A.pose.bones
            bpy.context.view_layer.update()
            h = np.array(b[f"{f}_01_{s}"].bone.head_local)
            e = np.array(b[f"{f}_04_leaf_{s}"].bone.head_local)
            d = (e - h) / np.linalg.norm(e - h)
            c, sn = math.cos(math.radians(g(ecart, i)) * q), math.sin(math.radians(g(ecart, i)) * q)
            d = np.array([c * d[0] - sn * d[1], sn * d[0] + c * d[1], d[2]])
            ax = np.cross(np.array([0, 0, 1.0]), d)
            ax /= np.linalg.norm(ax)
            tourne(A, f"{f}_0{k}_{s}", tuple(ax), math.radians(a))


def pouce_(A, s, J2, J3, T3, pad):
    """place les articulations du pouce (repère main gauche en pose T ; miroir pour la droite)"""
    q = 1 if s == "l" else -1
    m = np.array([q, 1, 1.0])
    b = A.data.bones
    P = [np.array(b[f"thumb_0{i}_{s}"].head_local) for i in (1, 2, 3)] + [
        np.array(b[f"thumb_04_leaf_{s}"].head_local)
    ]
    p0 = np.array([0.558, 0.77, 0.312]) * m
    X = [P[0]] + [np.array(x) * m for x in (J2, J3, T3)]
    pads = [np.asarray(x, float) * m for x in pad]
    for i in range(3):
        oriente(A, f"thumb_0{i+1}_{s}", P[i + 1] - P[i], p0, X[i + 1] - X[i], pads[i])


def chaine(A, s, but, L=None, coude=(-0.3, -0.9, -0.3)):
    """J1 fixe, J3 visé : renvoie J2 (repère gauche)"""
    q = 1 if s == "l" else -1
    m = np.array([q, 1, 1.0])
    b = A.data.bones
    P = [np.array(b[f"thumb_0{i}_{s}"].head_local) * m for i in (1, 2, 3)] + [
        np.array(b[f"thumb_04_leaf_{s}"].head_local) * m
    ]
    l1, l2, l3 = [np.linalg.norm(P[i + 1] - P[i]) for i in range(3)]
    a = P[0]
    c = np.array(but, float)
    D = np.linalg.norm(c - a)
    D2 = min(D, (l1 + l2) * 0.995)
    c = a + (c - a) / D * D2
    x = (D2 * D2 + l1 * l1 - l2 * l2) / (2 * D2)
    h = math.sqrt(max(l1 * l1 - x * x, 0))
    u = (c - a) / D2
    n = np.array(coude, float)
    n -= u * (n @ u)
    n /= np.linalg.norm(n)
    return a + u * x + n * h, c, l3, P


def mains(A, s, nom):
    q = 1 if s == "l" else -1
    m = np.array([q, 1, 1.0])
    pos = lambda k: np.array(A.pose.bones[f"{k}_{s}"].head) * m
    ec = np.linalg.norm(pos("middle_02") - pos("middle_01")) / 0.037
    if nom == "poing":
        doigts_(A, s, (84, 86, 87, 88), (100, 103, 104, 104), (62, 62, 62, 60), (-2, 0, 2, 4))
        bpy.context.view_layer.update()
        i1 = (pos("index_02") + pos("index_03")) / 2
        m1 = (pos("middle_02") + pos("middle_03")) / 2
        o = np.array([0.25, 0, -1.0])
        o /= np.linalg.norm(o)
        r = 0.0185 * ec
        J3 = i1 + o * r * 0.95 + np.array([-0.004, -0.017, 0]) * ec
        J2, J3, l3, P = chaine(A, s, J3, coude=(0.1, -1, -0.35))
        T = m1 + o * r * 0.86 + np.array([0.000, -0.003, 0]) * ec
        T = J3 + (T - J3) / np.linalg.norm(T - J3) * l3
        pouce_(A, s, J2, J3, T, [(0.35, 0.85, 0.35), (0.1, 0.75, 0.7), (-0.15, 0.2, 1)])
    elif nom == "detendu":
        doigts_(A, s, (14, 20, 27, 34), (24, 30, 36, 42), (10, 12, 14, 16), (-4, -1, 3, 6))
        J2, J3, l3, P = chaine(
            A, s, np.array(pos("thumb_01")) + np.array([0.069, -0.001, -0.014]) * ec, coude=(0, -1, -0.2)
        )
        T = J3 + np.array([0.96, 0.10, -0.22]) * l3 / np.linalg.norm([0.96, 0.10, -0.22])
        pouce_(A, s, J2, J3, T, [(0.4, 0.85, 0.3), (0.3, 0.9, 0.2), (0.2, 0.95, 0.1)])
    elif nom == "griffe":
        doigts_(A, s, (-4, 2, 8, 14), (50, 54, 56, 58), (34, 36, 36, 36), (-15, -4, 7, 17))
        J2, J3, l3, P = chaine(
            A, s, np.array(pos("thumb_01")) + np.array([0.044, -0.043, -0.030]) * ec, coude=(-0.3, -1, 0.2)
        )
        T = J3 + np.array([0.86, 0.10, -0.50]) * l3
        pouce_(A, s, J2, J3, T, [(0.6, 0.7, 0.1), (0.6, 0.75, -0.1), (0.45, 0.85, -0.2)])
    elif nom == "ouvert":
        doigts_(A, s, (-6, 2, 6, 2), (10, 16, 20, 16), (6, 10, 12, 10), (-14, -4, 6, 17))
        J2, J3, l3, P = chaine(
            A, s, np.array(pos("thumb_01")) + np.array([0.045, -0.046, -0.026]) * ec, coude=(-0.2, -1, 0.1)
        )
        T = J3 + np.array([0.78, -0.50, -0.36]) * l3
        pouce_(A, s, J2, J3, T, [(0.6, 0.7, 0.1), (0.6, 0.75, 0.1), (0.6, 0.78, 0.1)])
    elif nom == "pointe":  # index tendu, les autres doigts repliés sous le pouce
        doigts_(A, s, (2, 84, 87, 88), (4, 100, 104, 104), (2, 62, 62, 60), (-3, 0, 2, 4))
        bpy.context.view_layer.update()
        i1 = (pos("middle_02") + pos("middle_03")) / 2
        m1 = (pos("ring_02") + pos("ring_03")) / 2
        o = np.array([0.25, 0, -1.0])
        o /= np.linalg.norm(o)
        r = 0.0185 * ec
        J3 = i1 + o * r * 0.95 + np.array([-0.006, -0.022, 0]) * ec
        J2, J3, l3, P = chaine(A, s, J3, coude=(0.1, -1, -0.35))
        T = i1 + o * r * 0.90 + np.array([0.000, 0.006, 0]) * ec
        T = J3 + (T - J3) / np.linalg.norm(T - J3) * l3
        pouce_(A, s, J2, J3, T, [(0.35, 0.85, 0.35), (0.1, 0.75, 0.7), (-0.15, 0.2, 1)])
    elif nom == "eventail":  # doigts tendus et écartés, légèrement cambrés
        doigts_(A, s, (-10, -6, -6, -8), (6, 4, 6, 10), (2, 2, 3, 6), (-21, -6, 9, 25))
        J2, J3, l3, P = chaine(
            A, s, np.array(pos("thumb_01")) + np.array([0.036, -0.056, -0.018]) * ec, coude=(-0.2, -1, 0.1)
        )
        T = J3 + np.array([0.55, -0.80, -0.20]) * l3 / np.linalg.norm([0.55, -0.80, -0.20])
        pouce_(A, s, J2, J3, T, [(0.6, 0.7, 0.1), (0.7, 0.6, 0.1), (0.75, 0.55, 0.1)])
    elif nom == "face":  # doigts écartés à peine courbés, posés devant le visage
        doigts_(A, s, (4, 2, 4, 8), (20, 18, 22, 28), (12, 10, 12, 16), (-19, -6, 8, 22))
        J2, J3, l3, P = chaine(
            A, s, np.array(pos("thumb_01")) + np.array([0.040, -0.050, -0.026]) * ec, coude=(-0.2, -1, 0.1)
        )
        T = J3 + np.array([0.72, -0.58, -0.36]) * l3 / np.linalg.norm([0.72, -0.58, -0.36])
        pouce_(A, s, J2, J3, T, [(0.6, 0.7, 0.1), (0.6, 0.75, 0.1), (0.6, 0.78, 0.1)])
    elif nom == "grace":  # index presque droit, les autres de plus en plus pliés
        doigts_(A, s, (2, 18, 32, 42), (8, 24, 34, 40), (4, 12, 16, 18), (-9, -2, 4, 10))
        J2, J3, l3, P = chaine(
            A, s, np.array(pos("thumb_01")) + np.array([0.060, -0.018, -0.030]) * ec, coude=(-0.1, -1, -0.1)
        )
        T = J3 + np.array([0.90, 0.12, -0.42]) * l3 / np.linalg.norm([0.90, 0.12, -0.42])
        pouce_(A, s, J2, J3, T, [(0.5, 0.8, 0.2), (0.4, 0.85, 0.1), (0.3, 0.9, 0)])


if __name__ == "__main__":
    from verif_mains import vue_main

    R = []
    for nom in (sys.argv[1].split(",") if len(sys.argv) > 1 else ("poing", "detendu", "griffe", "ouvert")):
        A, b, w, t, uv, f = modele("Male", greffe=False, rel=1)
        armer(A, b, 4, 0.5, False)
        mains(A, "l", nom)
        mains(A, "r", nom)
        v = lire(b)
        R.append(
            vue_main(
                A,
                v,
                t,
                "l",
                vues_=(
                    ("dos", (0, 0, 1)),
                    ("paume", (0, 0, -1)),
                    ("pouce", (0, -1, 0)),
                    ("bout", (1, 0, 0)),
                    ("34", (0.8, -1, -0.5)),
                    ("34b", (0.8, -1, 0.6)),
                ),
                W=380,
                taille=0.24,
            )[..., :]
        )
    cv2.imwrite(essai("mains.png"), np.vstack(R))
