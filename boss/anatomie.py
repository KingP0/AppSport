"""Morceaux de corps réutilisables : mains griffues, griffes, cornes, dents."""

from sculpture import *


def main(A, W, d, n, s, cote=1, plie=(20, 30, 25), ecart=11, nd=4, pouce=(38, 25, 20), fin=1.0, long=1.0, k=0.14, paume=(0.52, 0.30), jeu=0, bout=0.72, evente=None):
    """main au bout du bras. W : poignet ; d : direction ; n : vers où regarde la paume ; s : longueur de la paume ; cote : côté du pouce
    plie : flexion des trois phalanges (une liste par doigt possible) ; renvoie [(pointe, direction, rayon, normale)] pour les griffes"""
    W = np.asarray(W, float)
    d = uni(d)
    n = uni(np.asarray(n, float) - d * (np.asarray(n, float) @ d))
    c = np.cross(n, d) * cote  # vers le pouce
    g = np.random.default_rng(jeu)
    R = np.stack([d, c, n])
    A.ell(W + d * s * 0.52, (s * 0.62, s * paume[0], s * paume[1]), R, k)
    A.ell(W + d * s * 0.42 + c * s * 0.34 + n * s * 0.10, (s * 0.38, s * 0.22, s * 0.20), R @ rot(n, 0), k)  # base du pouce
    G = []
    pl = np.array(plie, float)
    pl = np.tile(pl, (nd, 1)) if pl.ndim == 1 else pl
    for i in range(nd):
        u = (i - (nd - 1) / 2) / max((nd - 1) / 2, 1)  # -1 côté pouce … 1
        L = s * long * np.array([0.52, 0.40, 0.30]) * (1 - 0.10 * u * u - 0.06 * (u > 0.5))
        r = s * fin * np.array([0.150, 0.135, 0.118, 0.095])
        p = W + d * s * (0.98 - 0.10 * u * u) - c * u * s * paume[0] * 0.80
        ev = (evente[i] if evente is not None else u * ecart) + g.uniform(-2, 2) * bool(jeu)
        dd = rot(n, 0) @ d
        dd = uni(d * math.cos(math.radians(ev)) - c * math.sin(math.radians(ev)))
        lat = uni(np.cross(dd, n))
        P = [p - dd * s * 0.22]
        rr = [r[0] * 1.05]
        P.append(p)
        rr.append(r[0] * 1.12)
        for j in range(3):
            dd = rot(lat, pl[i, j]) @ dd
            p = p + dd * L[j]
            P.append(p)
            rr.append(r[j + 1] * (1.10 if j < 2 else 1.0))
        P, rr = np.array(P), np.array(rr)
        A.tube(P, rr * 0.93, k * 0.8)
        for q in (1, 2, 3):  # jointures marquées
            A.boule(P[q] - uni(np.cross(lat, P[q] - P[q - 1])) * 0, rr[q] * 1.06, k * 0.5)
        G.append((p, dd, r[3], uni(np.cross(dd, lat))))
    # pouce
    dd = uni(d * 0.55 + c * 0.85 + n * 0.30)
    p = W + d * s * 0.42 + c * s * paume[0] * 0.72
    lat = uni(np.cross(dd, n) + d * 0.2)
    P, rr = [p], [s * fin * 0.19]
    for j, (l, a) in enumerate(zip((0.42, 0.36, 0.26), pouce)):
        dd = uni(rot(lat, a * 0.6) @ dd * 1.0 - c * math.sin(math.radians(a)) * 0.35)
        p = p + dd * l * s * long
        P.append(p)
        rr.append(s * fin * (0.170, 0.145, 0.105)[j])
    A.tube(P, rr, k * 0.8)
    G.append((p, dd, s * fin * 0.105, uni(np.cross(dd, lat))))
    return G


def griffes(G, l=2.6, r=1.0, courb=0.55, m=14):
    """griffes au bout des doigts, courbées vers la paume"""
    S = []
    for p, d, q, n in G:
        L = q * l * 2
        P = courbe([p - d * q * 0.7, p + d * L * 0.35 - n * 0, p + d * L * 0.75 + n * L * courb * 0.18, p + d * L + n * L * courb * 0.5], 16)
        S.append(balaye(P, q * r * profil(16, (0, 0.95), (0.25, 1.0), (0.7, 0.55), (1, 0.03)), m, haut=n, plat=0.85))
    return S


def corne(P, r, n=70, m=30, anneaux=0, creux=0.10, haut=(0, 0, 1), plat=1.0, bout=0.02, vrille=0.0):
    """corne annelée le long d'une courbe ; r : rayon à la base, au milieu, etc."""
    C = courbe(P, n)
    s = np.linspace(0, 1, len(r))
    R = profil(n, *[(a, b) for a, b in zip(s, r)])
    f = None
    if anneaux:

        def f(S, A):
            t = (S * anneaux) % 1
            amp = creux * np.clip(1.15 - S, 0, 1)
            return 1 + amp * (t**1.6 - 0.45) * np.where(S < 0.96, 1, 0)

    return balaye(C, R, m, haut, f, vrille, plat)


def dent(p, d, l, r, courbure=(0, 0, 0), m=10):
    d = uni(d)
    P = courbe([np.asarray(p, float) - d * l * 0.25, np.asarray(p, float) + d * l * 0.35, np.asarray(p, float) + d * l + np.asarray(courbure, float) * l], 12)
    return balaye(P, r * profil(12, (0, 0.8), (0.3, 1), (0.75, 0.5), (1, 0.03)), m)
