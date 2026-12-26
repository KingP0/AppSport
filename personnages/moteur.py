"""Moteur léger (numpy + numba) : subdivision, squelette, z-buffer exact, ombres, occlusion.
Repère MakeHuman : x = gauche du personnage, y = haut, z = devant ; unités = dm."""

import numpy as np, numba as nb, scipy.sparse as sp, math


# ---------- maillages ----------
def tris(q):
    q = np.asarray(q)
    return np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) if q.shape[1] == 4 else q


def normals(v, t):
    fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    n = np.zeros_like(v)
    for k in range(3):
        np.add.at(n, t[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def catmull(q, n):
    """Matrice creuse + nouveaux quads (Catmull-Clark, bords gérés)."""
    q = np.asarray(q)
    F = len(q)
    e = np.concatenate([np.sort(q[:, [k, (k + 1) % 4]], 1) for k in range(4)])
    ue, inv, cnt = np.unique(e, axis=0, return_inverse=True, return_counts=True)
    inv = inv.ravel()
    E = len(ue)
    fe = inv.reshape(4, F).T
    A = sp.csr_matrix((np.full(4 * F, 0.25), (np.repeat(np.arange(F), 4), q.ravel())), (F, n))
    fcol = np.tile(np.arange(F), 4)
    EF = sp.csr_matrix((np.ones(4 * F), (inv, fcol)), (E, F))
    EV = sp.csr_matrix((np.ones(2 * E), (np.repeat(np.arange(E), 2), ue.ravel())), (E, n))
    b = cnt != 2
    Emat = sp.diags(np.where(b, 0.5, 0.25)) @ EV + sp.diags(np.where(b, 0, 0.25)) @ (EF @ A)
    val = np.bincount(q.ravel(), minlength=n).astype(float)
    used = val > 0
    bv = np.zeros(n, bool)
    bv[ue[b].ravel()] = True
    VF = sp.csr_matrix((np.ones(4 * F), (q.ravel(), np.repeat(np.arange(F), 4))), (n, F))
    iv = 1 / np.maximum(val, 1)
    VE = EV.T.tocsr()
    mid = 0.5 * EV
    ev = np.bincount(ue.ravel(), minlength=n)
    iev = 1 / np.maximum(ev, 1)
    Vi = sp.diags(iv * iv) @ (VF @ A) + sp.diags(2 * iv * iev) @ (VE @ mid) + sp.diags(np.maximum(1 - 3 * iv, 0))
    Bm = EV[b]
    VB = 0.125 * (Bm.T @ Bm)
    d = np.asarray(VB.sum(1)).ravel()
    Vb = VB + sp.diags(1 - d)
    V = (
        sp.diags(np.where(bv | ~used, 0.0, 1.0)) @ Vi
        + sp.diags(np.where(bv & used, 1.0, 0.0)) @ Vb
        + sp.diags((~used).astype(float))
    )
    M = sp.vstack([V, Emat, A]).tocsr()
    N = []
    for k in range(4):
        N.append(np.stack([q[:, k], n + fe[:, k], n + E + np.arange(F), n + fe[:, (k - 1) % 4]], 1))
    return M, np.concatenate(N), n + E + F


def laplace(q, n):
    e = np.concatenate([q[:, [k, (k + 1) % q.shape[1]]] for k in range(q.shape[1])])
    r = np.concatenate([e[:, 0], e[:, 1]])
    c = np.concatenate([e[:, 1], e[:, 0]])
    W = sp.csr_matrix((np.ones(len(r)), (r, c)), (n, n))
    W.data[:] = 1
    d = np.asarray(W.sum(1)).ravel()
    return sp.diags(1 / np.maximum(d, 1)) @ W + sp.diags((d == 0).astype(float))


# ---------- caméra ----------
def norm(a):
    a = np.asarray(a, float)
    return a / np.linalg.norm(a)


class Cam:
    """pos, cible, focale f (hauteur image = 1 à la distance f), taille en px, décalage."""

    def __init__(s, pos, at, f=2.5, W=1400, H=2000, roll=0, ox=0, oy=0):
        s.pos = np.array(pos, float)
        s.f = f
        s.W = W
        s.H = H
        s.ox = ox
        s.oy = oy
        z = norm(np.array(at, float) - s.pos)
        x = norm(np.cross(z, [0, 1, 0]))
        y = np.cross(x, z)
        c, q = math.cos(roll), math.sin(roll)
        s.R = np.stack([c * x + q * y, -q * x + c * y, z])

    def proj(s, p):
        c = (np.asarray(p) - s.pos) @ s.R.T
        k = s.f * s.H / c[..., 2]
        return np.stack([s.W / 2 + s.ox * s.H + c[..., 0] * k, s.H / 2 - s.oy * s.H - c[..., 1] * k, c[..., 2]], -1)


class Ortho:
    def __init__(s, d, c, r, N):
        z = norm(d)
        u = [0, 1, 0] if abs(z[1]) < 0.95 else [1, 0, 0]
        x = norm(np.cross(z, u))
        y = np.cross(x, z)
        s.R = np.stack([x, y, z])
        s.c = np.array(c, float)
        s.r = r
        s.N = N

    def proj(s, p):
        c = (np.asarray(p) - s.c) @ s.R.T
        k = s.N / 2 / s.r
        return np.stack([s.N / 2 + c[..., 0] * k, s.N / 2 - c[..., 1] * k, c[..., 2]], -1)


@nb.njit(cache=True)
def _rast(P, T, W, H, persp, C):
    Z = np.full((H, W), 1e30)
    I = np.full((H, W), -1, np.int32)
    B = np.zeros((H, W, 2), np.float32)
    for t in range(len(T)):
        a, b, c = T[t]
        x0, y0, z0 = P[a]
        x1, y1, z1 = P[b]
        x2, y2, z2 = P[c]
        if min(z0, z1, z2) <= 0.01 and persp:
            continue
        A = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if A == 0:
            continue
        xa = max(0, int(np.floor(min(x0, x1, x2) - 0.5)))
        xb = min(W - 1, int(np.ceil(max(x0, x1, x2) - 0.5)))
        ya = max(0, int(np.floor(min(y0, y1, y2) - 0.5)))
        yb = min(H - 1, int(np.ceil(max(y0, y1, y2) - 0.5)))
        for y in range(ya, yb + 1):
            py = y + 0.5
            for x in range(xa, xb + 1):
                px = x + 0.5
                w1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / A
                w2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / A
                w0 = 1 - w1 - w2
                if w0 < -1e-9 or w1 < -1e-9 or w2 < -1e-9:
                    continue
                if persp:
                    iz = w0 / z0 + w1 / z1 + w2 / z2
                    z = 1 / iz
                    b1 = w1 / z1 * z
                    b2 = w2 / z2 * z
                else:
                    z = w0 * z0 + w1 * z1 + w2 * z2
                    b1 = w1
                    b2 = w2
                if z < Z[y, x]:
                    if C[a] * (1 - b1 - b2) + C[b] * b1 + C[c] * b2 < 0:
                        continue
                    Z[y, x] = z
                    I[y, x] = t
                    B[y, x, 0] = b1
                    B[y, x, 1] = b2
    return Z, I, B


def raster(cam, v, t, cut=None):
    """cut : champ par sommet ; les pixels où il est négatif sont écartés (découpe nette des vêtements)"""
    o = isinstance(cam, Ortho)
    return _rast(
        cam.proj(v),
        np.asarray(t, np.int64),
        cam.N if o else cam.W,
        cam.N if o else cam.H,
        not o,
        np.zeros(len(v)) if cut is None else np.asarray(cut, float),
    )


def interp(a, t, I, B):
    m = I >= 0
    T = t[I[m]]
    b1 = B[m][:, :1]
    b2 = B[m][:, 1:]
    a = a.reshape(len(a), -1)
    r = np.zeros(I.shape + (a.shape[1],))
    r[m] = a[T[:, 0]] * (1 - b1 - b2) + a[T[:, 1]] * b1 + a[T[:, 2]] * b2
    return r


def shadow(v, t, P, N, d, res=1500, bias=0.05, nb_=0.06, cut=None):
    """visibilité (0..1) des points P (normales N) depuis la direction lumière d (vers la lumière)."""
    d = norm(d)
    c = (v.max(0) + v.min(0)) / 2
    r = np.linalg.norm(v - c, axis=1).max() * 1.02
    o = Ortho(-d, c, r, res)
    Z, _, _ = raster(o, v, t, cut)
    q = o.proj(P + N * nb_)
    x = np.clip(q[:, 0] - 0.5, 0, res - 1.01)
    y = np.clip(q[:, 1] - 0.5, 0, res - 1.01)
    i = x.astype(int)
    j = y.astype(int)
    fx = x - i
    fy = y - j
    s = lambda a, b: (Z[b, a] > q[:, 2] - bias).astype(float)
    return (
        s(i, j) * (1 - fx) * (1 - fy)
        + s(i + 1, j) * fx * (1 - fy)
        + s(i, j + 1) * (1 - fx) * fy
        + s(i + 1, j + 1) * fx * fy
    )


def occlusion(v, t, vp=None, np_=None, n=40, res=500, near=None):
    """occlusion ambiante par sommet."""
    if vp is None:
        vp = v
        np_ = normals(v, t)
    k = np.arange(n) + 0.5
    ph = np.arccos(1 - 2 * k / n)
    th = math.pi * (1 + 5**0.5) * k
    D = np.stack([np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)], 1)
    a = np.zeros(len(vp))
    w = np.zeros(len(vp))
    for d in D:
        c = np.maximum(0, np_ @ d)
        a += c * shadow(v, t, vp, np_, d, res, 0.15, 0.12)
        w += c
    return a / np.maximum(w, 1e-9)
