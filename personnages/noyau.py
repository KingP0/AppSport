"""Outils de rendu : tampons sur les seuls pixels utiles, relief (carte de normales), lignes d'encre."""

from chemins import donnee, image, essai, source
import numpy as np, cv2, math, numba as nb
from moteur import Cam, Ortho, raster, normals, norm, shadow, laplace

B_ = source("")
Y = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1) * 10  # Blender (m, z haut) -> moteur (dm, y haut)


def flou(a, s):
    return cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), s) if s > 0 else np.asarray(a, np.float32)


def pas(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def hexa(h):
    h = h.lstrip("#")
    return np.array([int(h[i : i + 2], 16) for i in (4, 2, 0)], np.float32)  # BGR


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def carte_relief(sexe, s=1.6):
    """carte de normales d'origine, légèrement filtrée (formes nettes, pas de grain)"""
    a = cv2.imread(B_ + f"T_Superhero_{sexe}_Normal.png")[..., ::-1].astype(np.float32) / 255 * 2 - 1
    return np.dstack([flou(a[..., 0], s), flou(a[..., 1], s)])


def ech(img, uv):
    m = (uv[:, 0] * img.shape[1] - 0.5).astype(np.float32)
    n = ((1 - uv[:, 1]) * img.shape[0] - 0.5).astype(np.float32)
    k = len(m)
    w = 4096
    h = -(-k // w)
    p = h * w - k
    m = np.pad(m, (0, p)).reshape(h, w)
    n = np.pad(n, (0, p)).reshape(h, w)
    r = cv2.remap(img, m, n, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return r.reshape(h * w, *r.shape[2:])[:k]


class Tampon:
    """une ou plusieurs pièces -> z-buffer ; attributs interpolés sur les pixels couverts seulement"""

    def __init__(s, cam, pieces):
        s.cam = cam
        s.p = pieces
        o = 0
        V = []
        T = []
        C = []
        s.deb = []
        s.dt = []
        nt = 0
        for i, p in enumerate(pieces):
            V.append(p["v"])
            T.append(p["t"] + o)
            C.append(p["cut"] if p.get("cut") is not None else np.ones(len(p["v"])))
            s.deb.append(o)
            s.dt.append(nt)
            o += len(p["v"])
            nt += len(p["t"])
        s.V = np.concatenate(V)
        s.T = np.concatenate(T)
        s.C = np.concatenate(C)
        s.dt.append(nt)
        Z, I, B = raster(cam, s.V, s.T, s.C)
        s.H, s.W = I.shape
        s.m = I >= 0
        s.idx = np.flatnonzero(s.m)
        s.tri = I.ravel()[s.idx]
        s.b = B.reshape(-1, 2)[s.idx]
        s.z = Z.ravel()[s.idx].astype(np.float32)
        s.Z = np.where(s.m, Z, 1e3).astype(np.float32)
        s.pid = (np.searchsorted(np.array(s.dt), s.tri, side="right") - 1).astype(np.int16)

    def att(s, a, t=None):
        """attribut par sommet"""
        t = s.T if t is None else t
        T = t[s.tri]
        a = np.asarray(a)
        a = a.reshape(len(a), -1)
        b1 = s.b[:, :1]
        b2 = s.b[:, 1:]
        return (a[T[:, 0]] * (1 - b1 - b2) + a[T[:, 1]] * b1 + a[T[:, 2]] * b2).astype(np.float32)

    def coin(s, a):
        """attribut par coin de triangle (n,3,k)"""
        q = a[s.tri]
        b1 = s.b[:, :1]
        b2 = s.b[:, 1:]
        return (q[:, 0] * (1 - b1 - b2) + q[:, 1] * b1 + q[:, 2] * b2).astype(np.float32)

    def im(s, a, fond=0):
        a = np.asarray(a)
        r = np.full((s.H * s.W,) + a.shape[1:], fond, np.float32)
        r[s.idx] = a
        return r.reshape((s.H, s.W) + a.shape[1:])

    def de(s, img):
        return img.reshape((s.H * s.W,) + img.shape[2:])[s.idx]


def tangentes(v, t, uv, n):
    """repère tangent par (sommet, uv) ; renvoie indices de coin, T, B"""
    k = np.round(uv.reshape(-1, 2) * 16384).astype(np.int64)
    key = t.reshape(-1).astype(np.int64) * (1 << 40) + (k[:, 0] + (1 << 18)) * (1 << 20) + (k[:, 1] + (1 << 18))
    _, i, inv = np.unique(key, return_index=True, return_inverse=True)
    inv = inv.reshape(-1, 3)
    p0, p1, p2 = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    e1, e2 = p1 - p0, p2 - p0
    d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    r = np.where(np.abs(r) < 1e-12, 1e-12, r)[:, None]
    Tt = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) / r
    Bt = (e2 * d1[:, :1] - e1 * d2[:, :1]) / r
    ar = np.linalg.norm(np.cross(e1, e2), axis=1)[:, None]
    Tt = unit(Tt) * ar
    Bt = unit(Bt) * ar
    m = len(i)
    A = np.zeros((m, 3))
    C = np.zeros((m, 3))
    for c in range(3):
        np.add.at(A, inv[:, c], Tt)
        np.add.at(C, inv[:, c], Bt)
    nv = n[t.reshape(-1)[i]]
    A -= nv * (A * nv).sum(1, keepdims=True)
    C -= nv * (C * nv).sum(1, keepdims=True)
    return inv, unit(A), unit(C)
