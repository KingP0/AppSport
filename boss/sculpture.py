"""Sculpture par le code : on ajoute, on creuse et on grave des volumes dans une grille, puis on en tire une surface lisse.
Repère : x vers la droite de l'image, y vers le haut, z vers le spectateur. Unité : 1 = 10 cm, comme les personnages."""

import math
import numba as nb
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from skimage.measure import marching_cubes


def uni(a):
    a = np.asarray(a, float)
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def pas(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def repere(axe, haut=(0, 1, 0)):
    """trois axes orthogonaux en lignes : axe, côté, haut (haut redressé)"""
    a = uni(axe)
    h = np.asarray(haut, float)
    if abs(uni(h) @ a) > 0.97:
        h = np.array([0.0, 0, 1]) if abs(a[2]) < 0.9 else np.array([1.0, 0, 0])
    c = uni(np.cross(h, a))
    return np.stack([a, c, np.cross(a, c)])


def rot(axe, deg):
    a = uni(axe)
    t = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


# ---------------------------------------------------------------- volumes
@nb.njit(fastmath=True, inline="always")
def _comb(f, d, k, op):
    if op == 0:  # ajoute, raccord doux sur k
        if k <= 0:
            return min(f, d)
        h = max(k - abs(f - d), 0.0) / k
        return min(f, d) - h * h * h * k / 6
    g = -d if op == 1 else d  # creuse, ou garde seulement l'intérieur
    if k <= 0:
        return max(f, g)
    h = max(k - abs(f - g), 0.0) / k
    return max(f, g) + h * h * h * k / 6


@nb.njit(fastmath=True, inline="always")
def _dcone(px, py, pz, ax, ay, az, bx, by, bz, ra, rb):
    bax, bay, baz = bx - ax, by - ay, bz - az
    l2 = bax * bax + bay * bay + baz * baz + 1e-12
    rr = ra - rb
    a2 = l2 - rr * rr
    pax, pay, paz = px - ax, py - ay, pz - az
    if a2 <= 0:  # une boule contient l'autre
        da = math.sqrt(pax * pax + pay * pay + paz * paz) - ra
        db = math.sqrt((px - bx) ** 2 + (py - by) ** 2 + (pz - bz) ** 2) - rb
        return min(da, db)
    y = pax * bax + pay * bay + paz * baz
    z = y - l2
    x2 = (pax * l2 - bax * y) ** 2 + (pay * l2 - bay * y) ** 2 + (paz * l2 - baz * y) ** 2
    y2 = y * y * l2
    z2 = z * z * l2
    s = 1.0 if rr > 0 else -1.0 if rr < 0 else 0.0
    k = s * rr * rr * x2
    il2 = 1 / l2
    if (1.0 if z > 0 else -1.0) * a2 * z2 > k:
        return math.sqrt(x2 + z2) * il2 - rb
    if (1.0 if y > 0 else -1.0) * a2 * y2 < k:
        return math.sqrt(x2 + y2) * il2 - ra
    return (math.sqrt(x2 * a2 * il2) + y * rr) * il2 - ra


@nb.njit(parallel=True, fastmath=True, cache=True)
def _tube(F, lo, h, i0, i1, P, r, k, op):
    n = len(P)
    for i in nb.prange(i0[0], i1[0]):
        x = lo[0] + i * h
        for j in range(i0[1], i1[1]):
            y = lo[1] + j * h
            for l in range(i0[2], i1[2]):
                z = lo[2] + l * h
                d = 1e9
                for s in range(n - 1):
                    d = min(d, _dcone(x, y, z, P[s, 0], P[s, 1], P[s, 2], P[s + 1, 0], P[s + 1, 1], P[s + 1, 2], r[s], r[s + 1]))
                F[i, j, l] = _comb(F[i, j, l], d, k, op)


@nb.njit(parallel=True, fastmath=True, cache=True)
def _ell(F, lo, h, i0, i1, c, R, r, k, op):
    for i in nb.prange(i0[0], i1[0]):
        x = lo[0] + i * h - c[0]
        for j in range(i0[1], i1[1]):
            y = lo[1] + j * h - c[1]
            for l in range(i0[2], i1[2]):
                z = lo[2] + l * h - c[2]
                a = (R[0, 0] * x + R[0, 1] * y + R[0, 2] * z) / r[0]
                b = (R[1, 0] * x + R[1, 1] * y + R[1, 2] * z) / r[1]
                q = (R[2, 0] * x + R[2, 1] * y + R[2, 2] * z) / r[2]
                k0 = math.sqrt(a * a + b * b + q * q)
                k1 = math.sqrt((a / r[0]) ** 2 + (b / r[1]) ** 2 + (q / r[2]) ** 2)
                d = k0 * (k0 - 1) / (k1 + 1e-9) if k1 > 1e-9 else -min(r[0], r[1], r[2])
                F[i, j, l] = _comb(F[i, j, l], d, k, op)


@nb.njit(parallel=True, fastmath=True, cache=True)
def _boite(F, lo, h, i0, i1, c, R, b, ar, k, op, gal):
    """gal : resserrement du haut (1 = pavé droit)"""
    for i in nb.prange(i0[0], i1[0]):
        x = lo[0] + i * h - c[0]
        for j in range(i0[1], i1[1]):
            y = lo[1] + j * h - c[1]
            for l in range(i0[2], i1[2]):
                z = lo[2] + l * h - c[2]
                u = R[0, 0] * x + R[0, 1] * y + R[0, 2] * z
                v = R[1, 0] * x + R[1, 1] * y + R[1, 2] * z
                w = R[2, 0] * x + R[2, 1] * y + R[2, 2] * z
                t = 1 + (gal - 1) * min(max((u / b[0] + 1) / 2, 0.0), 1.0)
                qx = abs(u) - b[0] + ar
                qy = abs(v) - b[1] * t + ar
                qz = abs(w) - b[2] * t + ar
                e = math.sqrt(max(qx, 0.0) ** 2 + max(qy, 0.0) ** 2 + max(qz, 0.0) ** 2) + min(max(qx, qy, qz), 0.0) - ar
                F[i, j, l] = _comb(F[i, j, l], e, k, op)


@nb.njit(parallel=True, fastmath=True, cache=True)
def _sillon(F, lo, h, i0, i1, P, w, p):
    """grave (p > 0) ou relève (p < 0) le long d'une ligne ; largeur et profondeur par point"""
    n = len(P)
    for i in nb.prange(i0[0], i1[0]):
        x = lo[0] + i * h
        for j in range(i0[1], i1[1]):
            y = lo[1] + j * h
            for l in range(i0[2], i1[2]):
                z = lo[2] + l * h
                m = 1e9
                q = 0.0
                for s in range(n - 1):
                    bx, by, bz = P[s + 1, 0] - P[s, 0], P[s + 1, 1] - P[s, 1], P[s + 1, 2] - P[s, 2]
                    ax, ay, az = x - P[s, 0], y - P[s, 1], z - P[s, 2]
                    t = min(max((ax * bx + ay * by + az * bz) / (bx * bx + by * by + bz * bz + 1e-12), 0.0), 1.0)
                    d2 = (ax - t * bx) ** 2 + (ay - t * by) ** 2 + (az - t * bz) ** 2
                    ww = w[s] + (w[s + 1] - w[s]) * t
                    e = d2 / (ww * ww)
                    if e < m:
                        m = e
                        q = p[s] + (p[s + 1] - p[s]) * t
                if m < 9:
                    F[i, j, l] += q * math.exp(-m)


@nb.njit(fastmath=True, inline="always")
def _hash(i, j, k, s):
    n = (i * 73856093) ^ (j * 19349663) ^ (k * 83492791) ^ (s * 2654435)
    n = (n ^ (n >> 13)) * 1274126177
    return ((n ^ (n >> 16)) & 0xFFFFFF) / 16777215.0


@nb.njit(fastmath=True, inline="always")
def _val(x, y, z, s):
    i, j, k = int(math.floor(x)), int(math.floor(y)), int(math.floor(z))
    u, v, w = x - i, y - j, z - k
    u, v, w = u * u * (3 - 2 * u), v * v * (3 - 2 * v), w * w * (3 - 2 * w)
    r = 0.0
    for a in range(2):
        for b in range(2):
            for c in range(2):
                r += _hash(i + a, j + b, k + c, s) * (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w)
    return r * 2 - 1


@nb.njit(parallel=True, fastmath=True, cache=True)
def bruit(P, f, s=1, oct_=3):
    """bruit doux de -1 à 1 aux points P"""
    o = np.empty(len(P), np.float32)
    for i in nb.prange(len(P)):
        a, r, g, t = 1.0, 0.0, f, 0.0
        for q in range(oct_):
            r += a * _val(P[i, 0] * g + 17.3 * q, P[i, 1] * g - 9.1 * q, P[i, 2] * g + 4.7 * q, s + q)
            t += a
            a *= 0.5
            g *= 2.03
        o[i] = r / t
    return o


@nb.njit(parallel=True, fastmath=True, cache=True)
def cellules(P, f, s=1, jeu=0.85):
    """pavage irrégulier : distance au bord de la cellule (en unités du modèle), numéro de cellule, distance au centre"""
    n = len(P)
    D = np.empty((n, 3), np.float32)
    for q in nb.prange(n):
        x, y, z = P[q, 0] * f, P[q, 1] * f, P[q, 2] * f
        i, j, k = int(math.floor(x)), int(math.floor(y)), int(math.floor(z))
        b, bx, by, bz, bid = 1e9, 0.0, 0.0, 0.0, 0.0
        for a in range(-1, 2):
            for c in range(-1, 2):
                for e in range(-1, 2):
                    u = i + a + 0.5 + jeu * (_hash(i + a, j + c, k + e, s) - 0.5)
                    v = j + c + 0.5 + jeu * (_hash(i + a, j + c, k + e, s + 1) - 0.5)
                    w = k + e + 0.5 + jeu * (_hash(i + a, j + c, k + e, s + 2) - 0.5)
                    d = (u - x) ** 2 + (v - y) ** 2 + (w - z) ** 2
                    if d < b:
                        b, bx, by, bz, bid = d, u, v, w, _hash(i + a, j + c, k + e, s + 5)
        m = 1e9
        for a in range(-2, 3):
            for c in range(-2, 3):
                for e in range(-2, 3):
                    u = i + a + 0.5 + jeu * (_hash(i + a, j + c, k + e, s) - 0.5)
                    v = j + c + 0.5 + jeu * (_hash(i + a, j + c, k + e, s + 1) - 0.5)
                    w = k + e + 0.5 + jeu * (_hash(i + a, j + c, k + e, s + 2) - 0.5)
                    dx, dy, dz = u - bx, v - by, w - bz
                    l = math.sqrt(dx * dx + dy * dy + dz * dz)
                    if l > 1e-5:
                        m = min(m, ((u + bx) / 2 - x) * dx / l + ((v + by) / 2 - y) * dy / l + ((w + bz) / 2 - z) * dz / l)
        D[q, 0] = m / f
        D[q, 1] = bid
        D[q, 2] = math.sqrt(b) / f
    return D


class Argile:
    """un bloc à sculpter. k : rayon du raccord ; op 0 ajoute, 1 creuse, 2 garde l'intérieur ; sym : aussi en miroir (x)"""

    def __init__(s, lo, hi, h=0.07):
        s.lo = np.array(lo, float)
        s.h = float(h)
        s.F = np.full(np.ceil((np.array(hi, float) - s.lo) / h).astype(int) + 1, 4.0, np.float32)

    def _zone(s, a, b, m):
        i0 = np.maximum(np.floor((np.asarray(a) - m - s.lo) / s.h).astype(np.int64), 0)
        i1 = np.minimum(np.ceil((np.asarray(b) + m - s.lo) / s.h).astype(np.int64) + 1, s.F.shape)
        return i0, np.maximum(i1, i0)

    def tube(s, P, r, k=0.3, op=0, sym=False):
        P = np.atleast_2d(np.asarray(P, float))
        r = np.broadcast_to(np.asarray(r, float), (len(P),)).copy()
        if len(P) == 1:
            P = np.concatenate([P, P + 1e-4])
            r = np.repeat(r, 2)
        a, b = s._zone((P - r[:, None]).min(0), (P + r[:, None]).max(0), max(k, 0) + 0.35)
        if op == 2:
            a, b = np.zeros(3, np.int64), np.array(s.F.shape)
        _tube(s.F, s.lo, s.h, a, b, P, r, float(k), op)
        if sym:
            s.tube(P * [-1, 1, 1], r, k, op)
        return s

    def boule(s, c, r, k=0.3, op=0, sym=False):
        return s.tube([c], [r], k, op, sym)

    def ell(s, c, r, R=None, k=0.3, op=0, sym=False):
        """ellipsoïde : centre, trois rayons, axes en lignes"""
        c = np.asarray(c, float)
        r = np.asarray(r, float)
        R = np.eye(3) if R is None else np.asarray(R, float)
        e = np.sqrt(((R * r[:, None]) ** 2).sum(0))
        a, b = s._zone(c - e, c + e, max(k, 0) + 0.35)
        _ell(s.F, s.lo, s.h, a, b, c, R, r, float(k), op)
        if sym:
            M = np.diag([-1.0, 1, 1])
            s.ell(M @ c, r, R @ M, k, op)
        return s

    def muscle(s, a, b, l, e, haut=(0, 0, 1), k=0.18, sym=False, d=0.5):
        """fuseau de a à b, largeur l, épaisseur e dans la direction haut"""
        a, b = np.asarray(a, float), np.asarray(b, float)
        return s.ell(a + (b - a) * d, (np.linalg.norm(b - a) * 0.54, l, e), repere(b - a, haut), k, 0, sym)

    def boite(s, c, b, R=None, ar=0.1, k=0.0, op=0, gal=1.0, sym=False):
        c = np.asarray(c, float)
        b = np.asarray(b, float)
        R = np.eye(3) if R is None else np.asarray(R, float)
        e = np.abs(R.T) @ b * max(1, gal)
        a_, b_ = s._zone(c - e, c + e, max(k, 0) + 0.35)
        _boite(s.F, s.lo, s.h, a_, b_, c, R, b, float(ar), float(k), op, float(gal))
        if sym:
            M = np.diag([-1.0, 1, 1])
            s.boite(M @ c, b, R @ M, ar, k, op, gal)
        return s

    def sillon(s, P, w, p, sym=False, effile=True):
        """gorge (p > 0) ou arête (p < 0) le long d'une ligne, effilée aux deux bouts"""
        P = np.asarray(P, float)
        n = len(P)
        t = np.linspace(0, 1, n)
        w = np.broadcast_to(np.asarray(w, float), (n,)).copy()
        p = np.broadcast_to(np.asarray(p, float), (n,)) * (np.clip(np.minimum(t, 1 - t) / 0.2, 0, 1) if effile else 1)
        a, b = s._zone(P.min(0), P.max(0), 3 * w.max() + s.h)
        _sillon(s.F, s.lo, s.h, a, b, P, w, np.asarray(p, float).copy())
        if sym:
            s.sillon(P * [-1, 1, 1], w, p, effile=False)
        return s

    def grain(s, amp, f, graine=1, zone=None, oct_=3):
        """bosselle la surface"""
        m = np.abs(s.F) < 0.6
        P = np.argwhere(m) * s.h + s.lo
        g = bruit(P, f, graine, oct_) * amp
        if zone is not None:
            g = g * zone(P)
        s.F[m] += g.astype(np.float32)
        return s

    def lit(s, P):
        """valeur du champ aux points P (négatif : dedans)"""
        return map_coordinates(s.F, ((np.atleast_2d(P) - s.lo) / s.h).T, order=1, mode="nearest")

    def pose(s, p, d, l=12.0):
        """premier point de la surface en partant de p dans la direction d ; renvoie point et normale (ou None)"""
        d = uni(d)
        u = np.arange(0, l, s.h * 0.5)
        X = np.asarray(p, float) + u[:, None] * d
        f = s.lit(X)
        i = np.flatnonzero(f < 0)
        if not len(i):
            return None
        i = i[0]
        x = X[i] if i == 0 else X[i - 1] + (X[i] - X[i - 1]) * f[i - 1] / (f[i - 1] - f[i] + 1e-9)
        e = np.eye(3) * s.h * 1.6
        n = np.array([(s.lit(x + q) - s.lit(x - q))[0] for q in e])
        return x, uni(n)

    def copie(s):
        B = Argile.__new__(Argile)
        B.lo, B.h, B.F = s.lo.copy(), s.h, s.F.copy()
        return B

    def maille(s, lis=0.8, ech=0.11):
        """surface : sommets, triangles, normales, creux (positif dans les plis)"""
        F = gaussian_filter(s.F, lis) if lis else s.F
        v, t, _, _ = marching_cubes(F, 0.0)
        g = lambda A, d: map_coordinates(A, (v + d).T, order=1, mode="nearest")
        e = np.eye(3)
        n = uni(np.stack([g(F, 0.8 * e[i]) - g(F, -0.8 * e[i]) for i in range(3)], 1))
        q = ech / s.h
        G = gaussian_filter(s.F, max(lis, 0.55 * q))
        lap = sum(g(G, q * e[i]) + g(G, -q * e[i]) for i in range(3)) - 6 * g(G, 0 * e[0])
        v = v * s.h + s.lo
        fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
        if (fn * n[t[:, 0]]).sum(1).mean() < 0:
            t = t[:, ::-1]
        return v, t.astype(np.int64), n, (-lap / ech**2).astype(np.float32)


# ---------------------------------------------------------------- courbes et surfaces tirées d'une courbe
def courbe(P, n=40):
    """courbe souple passant par les points (Catmull-Rom centripète)"""
    P = np.asarray(P, float)
    if len(P) == 2:
        return P[0] + (P[1] - P[0]) * np.linspace(0, 1, n)[:, None]
    Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]])
    d = np.maximum(np.linalg.norm(np.diff(Q, axis=0), axis=1) ** 0.5, 1e-6)
    t = np.r_[0, np.cumsum(d)]
    u = np.linspace(t[1], t[-2], n)
    R = np.empty((n, P.shape[1]))
    for m, x in enumerate(u):
        i = min(max(np.searchsorted(t, x, "right") - 1, 1), len(Q) - 3)
        A = [((t[i + j] - x) * Q[i + j - 1] + (x - t[i + j - 1]) * Q[i + j]) / (t[i + j] - t[i + j - 1]) for j in (0, 1, 2)]
        B = [((t[i + 1 + j] - x) * A[j] + (x - t[i - 1 + j]) * A[j + 1]) / (t[i + 1 + j] - t[i - 1 + j]) for j in (0, 1)]
        R[m] = ((t[i + 1] - x) * B[0] + (x - t[i]) * B[1]) / (t[i + 1] - t[i])
    return R


def profil(n, *pts):
    """valeurs interpolées en douceur : profil(40, (0, 1), (.5, .8), (1, 0))"""
    a = np.array(pts, float)
    from scipy.interpolate import PchipInterpolator

    return PchipInterpolator(a[:, 0], a[:, 1])(np.linspace(0, 1, n))


def cadres(P, haut=(0, 1, 0)):
    """repères transportés le long d'une courbe, sans vrille"""
    T = uni(np.gradient(P, axis=0))
    N = np.empty_like(P)
    h = np.asarray(haut, float)
    n = h - T[0] * (h @ T[0])
    if np.linalg.norm(n) < 1e-3:
        n = np.cross(T[0], [1, 0.3, 0.2])
    n = uni(n)
    for i in range(len(P)):
        n = uni(n - T[i] * (n @ T[i]))
        N[i] = n
    return T, N, np.cross(T, N)


def balaye(P, r, m=28, haut=(0, 1, 0), forme=None, vrille=0.0, plat=1.0):
    """surface balayée le long de P : cornes, griffes, tentacules. r : rayon par point ; forme(s, angle) : facteur ; plat : épaisseur / largeur"""
    P = np.asarray(P, float)
    n = len(P)
    r = np.broadcast_to(np.asarray(r, float), (n,))
    T, N, B = cadres(P, haut)
    a = np.linspace(0, 2 * np.pi, m, endpoint=False)
    s = np.linspace(0, 1, n)
    S, A = np.meshgrid(s, a, indexing="ij")
    k = np.ones((n, m)) if forme is None else forme(S, A)
    A = A + vrille * S
    x = np.cos(A) * k * r[:, None]
    y = np.sin(A) * k * r[:, None] * plat
    V = P[:, None] + B[:, None] * x[..., None] + N[:, None] * y[..., None]
    v = np.concatenate([V.reshape(-1, 3), P[:1], P[-1:] + T[-1:] * r[-1]])
    i = np.arange(n * m).reshape(n, m)
    j = np.roll(i, -1, 1)
    q = np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4)
    t = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]], np.stack([np.full(m, n * m), i[0], j[0]], 1), np.stack([np.full(m, n * m + 1), j[-1], i[-1]], 1)])
    c = v[t].mean(1) - P[np.minimum(t[:, 0] // m, n - 1)]
    fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    if (fn * c).sum() < 0:
        t = t[:, ::-1]
    uv = np.concatenate([np.stack([S, A], -1).reshape(-1, 2), [[0, 0]], [[1, 0]]])
    return v, t.astype(np.int64), uv


def facettes(P, biseau=0.0):
    """enveloppe convexe d'un nuage de points, à facettes nettes : sommets dédoublés, triangles, numéro de facette"""
    from scipy.spatial import ConvexHull

    P = np.asarray(P, float)
    H = ConvexHull(P)
    c = P[H.vertices].mean(0)
    V, T, L = [], [], []
    e = np.round(H.equations, 3)
    _, g = np.unique(e, axis=0, return_inverse=True)
    for f, k in zip(H.simplices, g.ravel()):
        a = P[f]
        n = np.cross(a[1] - a[0], a[2] - a[0])
        if n @ (a.mean(0) - c) < 0:
            a = a[::-1]
        T.append(np.arange(3) + len(V) * 3)
        V.append(a)
        L.append(np.full(3, k))
    return np.concatenate(V), np.array(T, np.int64), np.concatenate(L)


def prisme(base, axe, r, l, n=6, pointe=0.35, haut=(0, 0, 1), graine=0, jeu=0.12, pied=1.0):
    """cristal ou colonne : base, direction, rayon, longueur ; pointe : part taillée en pointe (0 = coupé net)"""
    g = np.random.default_rng(graine)
    R = repere(axe, haut)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False) + g.uniform(0, 1)
    rr = r * (1 + jeu * g.uniform(-1, 1, n))
    c = np.stack([np.zeros(n), np.cos(a) * rr, np.sin(a) * rr], 1)
    Q = [c * [1, pied, pied]]
    if pointe > 0:
        z = l * (1 - pointe * (1 + 0.5 * jeu * g.uniform(-1, 1, n)))
        Q += [c + np.stack([z, 0 * z, 0 * z], 1), [[l, r * 0.25 * g.uniform(-1, 1), r * 0.25 * g.uniform(-1, 1)]]]
    else:
        z = l * (1 + 0.08 * g.uniform(-1, 1, n)) if jeu else np.full(n, l)
        p = np.linalg.lstsq(np.c_[c[:, 1:], np.ones(n)], z, rcond=None)[0]  # dessus plan, un peu penché
        z = np.c_[c[:, 1:], np.ones(n)] @ p
        b = 0.14 * r
        Q += [c + np.stack([z - b, 0 * z, 0 * z], 1), c * 0.86 + np.stack([z, 0 * z, 0 * z], 1)]
    return facettes(np.concatenate(Q) @ R + np.asarray(base, float))


def joindre(L):
    """réunit des surfaces (v, t, numéros…) ; les numéros de facettes ou de mèches restent distincts"""
    V, T, K, o, k = [], [], [], 0, 0
    for a in L:
        v, t = a[0], a[1]
        l = np.asarray(a[2]) if len(a) > 2 and np.ndim(a[2]) == 1 else np.zeros(len(v), int)
        V.append(v)
        T.append(t + o)
        K.append(l + k)
        o += len(v)
        k += int(l.max()) + 1
    return np.concatenate(V), np.concatenate(T), np.concatenate(K)
