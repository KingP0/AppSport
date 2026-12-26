"""angles anatomiques avant bornage + meilleures orientations de paume possibles pour la direction de doigts voulue"""

from chemins import donnee, image, essai, source
from poses_rangs import *
from mains import mains
from rangs import forme as mesures
from chair import *


def essai(sexe, r, P=None, prop=True):
    k = mesures(sexe, r)
    P = dict(P or PJ(sexe, r))
    P["HH"] = k["HH"]
    A, b, w, T, uv, f = modele(sexe, **{a: c for a, c in k.items() if a in Forme.D})
    W, G = poids(sexe)
    P["_hx"] = largeur_hanche(w, W, G, A)
    corps_pose(A, P, mains)
    print(sexe[0], r, "hanche", round(P["_hx"], 3))
    K = bras_tous(A, P, True)
    for s in "lr":
        q = 1 if s == "l" else -1
        k_ = K[s]
        Ro, f0 = k_["Ro"], k_["f0"]
        print(
            "   ",
            s,
            "bras",
            np.round(k_["Rf"] @ k_["d0"], 2),
            "avant-bras",
            np.round(Ro @ f0, 2),
            "charnière",
            np.round(k_["Rf"] @ k_["h0"], 2),
            "poignet",
            np.round(k_["C"], 2),
        )
        if prop and "main_" + s in P:
            d = np.array(P["main_" + s][0], float)
            d /= np.linalg.norm(d)
            n0 = np.cross(d, [0.3, 0.2, 0.9])
            n0 /= np.linalg.norm(n0)
            res = []
            for a in range(0, 360, 10):
                n = rot(d, math.radians(a)) @ n0
                R = _b3_(d, n) @ _b3_((q, 0, 0), (0, 0, -1.0)).T
                L = Ro.T @ R
                v = decomp(L, f0, q)
                res.append(
                    (
                        sum(max(0, x - LIMB[c][1], LIMB[c][0] - x) for c, x in v.items()),
                        a,
                        np.round(n, 2),
                        {c: round(x) for c, x in v.items()},
                    )
                )
            res.sort(key=lambda z: z[0])
            [print("      paume possible", z[2], z[3], "dépassement", round(z[0])) for z in res[:4]]


from chair import _b3 as _b3_


def decomp(L, f0, q):
    pal0 = np.array([0, 0, -1.0])
    pal0 = pal0 - f0 * (pal0 @ f0)
    pal0 /= np.linalg.norm(pal0)
    po0 = np.array([0, -1.0, 0])
    po0 = po0 - f0 * (po0 @ f0) - pal0 * (po0 @ pal0)
    po0 /= np.linalg.norm(po0)
    a = tors(L, f0)
    W = rot(f0, -a) @ L
    f = W @ f0
    return dict(
        pron=math.degrees(a) * q,
        flex=math.degrees(math.atan2(f @ pal0, f @ f0)),
        dev=math.degrees(math.asin(np.clip(f @ po0, -1, 1))),
    )


if __name__ == "__main__":
    for r in sys.argv[2].split(","):
        essai(sys.argv[1], r)
