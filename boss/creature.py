"""Créature existante -> modèle prêt à dessiner : pose, maillage affiné, relief sculpté de la carte de normales changé en vrai volume."""

import os
import scipy.sparse as sp
import scipy.sparse.linalg as sl
from dessin import *
from importe import lire_iqe, lire_ogre, lire_squelette, _quat

ZH = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)  # z en haut -> y en haut, z vers le spectateur


def _mat(q, t):
    M = np.eye(4)
    M[:3, :3] = _quat(np.array([q[1], q[2], q[3], q[0]], float))
    M[:3, 3] = t
    return M


def _slerp(a, b, u):
    d = a @ b
    b = -b if d < 0 else b
    q = a + (b - a) * u
    return q / np.linalg.norm(q)


class Rig:
    """squelette + maillages. pose(anim, t) puis tourne(os, axe, degrés) ; peau() renvoie les sommets"""

    def __init__(s, os_, parent, L, m):
        s.os, s.parent, s.L0, s.m = os_, parent, np.array(L), m
        s.L = s.L0.copy()
        s.inv = np.linalg.inv(s.monde(s.L0))

    def monde(s, L=None):
        L = s.L if L is None else L
        W = [None] * len(L)

        def f(i):
            if W[i] is None:
                p = s.parent[i]
                W[i] = L[i] if p < 0 else f(p) @ L[i]
            return W[i]

        return np.array([f(i) for i in range(len(L))])

    def i(s, n):
        return s.os.index(n)

    def tourne(s, n, axe, deg):
        """fait pivoter un os (et ce qui suit) autour de sa base ; axe en repère du dessin"""
        i = s.i(n)
        W = s.monde()
        P = W[s.parent[i]] if s.parent[i] >= 0 else np.eye(4)
        R = np.eye(4)
        R[:3, :3] = ZH.T @ rot(axe, deg) @ ZH
        o = W[i][:3, 3]
        T, U = np.eye(4), np.eye(4)
        T[:3, 3], U[:3, 3] = o, -o
        s.L[i] = np.linalg.inv(P) @ T @ R @ U @ W[i]
        return s

    def grossit(s, n, k):
        """agrandit (ou étire : k à trois valeurs) un os et sa suite"""
        s.L[s.i(n)][:3, :3] = s.L[s.i(n)][:3, :3] * np.asarray(k, float)
        return s

    def ou(s, n):
        return ZH @ s.monde()[s.i(n)][:3, 3]

    def peau(s):
        M = s.monde() @ s.inv
        R = []
        for m in s.m:
            v = np.c_[m["v"], np.ones(len(m["v"]))]
            q = np.einsum("nj,jab,nb->na", m["W"], M[:, :3], v)
            R.append(q @ ZH.T)
        return R


def rig_iqe(f, anim=None, image=0):
    d = lire_iqe(f)
    L = []
    for i, p in enumerate(d["parent"]):
        L.append(d["T"][i] if p < 0 else np.linalg.inv(d["T"][p]) @ d["T"][i])
    for m in d["m"]:
        m["uvt"] = (m["uv"] * [1, -1] + [0, 1])[m["t"]]
    r = Rig(d["os"], d["parent"], L, [dict(m, t=m["t"][:, ::-1], uvt=m["uvt"][:, ::-1]) for m in d["m"]])
    if anim:
        n, a, k, F = len(L), None, -1, []
        for l in open(f, encoding="utf-8", errors="replace"):
            if l.startswith("animation"):
                a = l.split('"')[1]
                k = -1
            elif a == anim and l.startswith("frame") and not l.startswith("framerate"):
                k += 1
            elif a == anim and k == image and l.startswith("pq"):
                F.append([float(x) for x in l.split()[1:]])
        for i, q in enumerate(F[:n]):
            r.L[i][:3, :3] = _quat(np.array(q[3:7])) * (np.array(q[7:10]) if len(q) >= 10 else 1.0)
            r.L[i][:3, 3] = q[:3]
    return r


def rig_ogre(f, anim=None, t=0.0):
    d = lire_ogre(f + ".mesh")
    O, Par, An = lire_squelette(f + ".skeleton")
    ids = sorted(O)
    ix = {h: k for k, h in enumerate(ids)}
    L = [_mat(O[h][2], O[h][1]) for h in ids]
    P = [ix[Par[h]] if h in Par else -1 for h in ids]
    M = []
    for m in d["m"]:
        W = np.zeros((len(m["v"]), len(ids)), np.float32)
        for v, b, w in m["W"]:
            W[v, ix[b]] += w
        W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
        uv = m["uv"][:, :2] * [1, -1] + [0, 1]
        M.append(dict(nom=m["nom"], v=m["v"], t=m["t"], W=W, uvt=uv[m["t"]], mat=m["nom"]))
    r = Rig([O[h][0] for h in ids], P, L, M)
    if anim:
        for h, K in An[anim][1].items():
            K = sorted(K, key=lambda k: k[0])
            j = max(min(np.searchsorted([k[0] for k in K], t), len(K) - 1), 0)
            a, b = K[max(j - 1, 0)], K[j]
            u = 0 if b[0] <= a[0] else np.clip((t - a[0]) / (b[0] - a[0]), 0, 1)
            q, dp = _slerp(a[1], b[1], u), a[2] + (b[2] - a[2]) * u
            i = ix[h]
            X = _mat(q, [0, 0, 0])
            r.L[i] = r.L0[i] @ X
            r.L[i][:3, 3] = r.L0[i][:3, 3] + dp
    return r


# ---------------------------------------------------------------- maillage fin et relief
def soude(v, t, e=1e-4):
    q, inv = np.unique(np.round(v / e).astype(np.int64), axis=0, return_inverse=True)
    inv = inv.ravel()
    w = np.zeros((len(q), 3))
    np.add.at(w, inv, v)
    w /= np.bincount(inv)[:, None]
    t = inv[t]
    ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    return w, t, ok, inv


def affine(v, t, uvt, cote=0.09, courbe_=0.7, nmax=14, att=None):
    """découpe chaque triangle selon sa taille et arrondit la surface (tessellation de Phong). att : attributs par sommet, interpolés"""
    N = normals(v, t)
    e = np.stack([np.linalg.norm(v[t[:, (k + 1) % 3]] - v[t[:, k]], axis=1) for k in range(3)], 1)
    n = np.clip(np.ceil(np.percentile(e, 85) / cote), 1, nmax).astype(int)
    i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing="ij")
    k = (i + j) <= n
    ix = -np.ones((n + 1, n + 1), int)
    ix[k] = np.arange(k.sum())
    b = np.stack([1 - (i[k] + j[k]) / n, i[k] / n, j[k] / n], 1)
    T = []
    for a in range(n):
        for c in range(n - a):
            T.append((ix[a, c], ix[a + 1, c], ix[a, c + 1]))
            if a + c < n - 1:
                T.append((ix[a + 1, c], ix[a + 1, c + 1], ix[a, c + 1]))
    T = np.array(T)
    P, M = v[t], N[t]
    p = np.einsum("bk,tkc->tbc", b, P)
    pr = 0
    for q in range(3):
        d = ((p - P[:, q : q + 1]) * M[:, q : q + 1]).sum(2, keepdims=True)
        pr = pr + b[None, :, q : q + 1] * (p - d * M[:, q : q + 1])
    p = p * (1 - courbe_) + pr * courbe_
    u = np.einsum("bk,tkc->tbc", b, uvt)
    nb_ = len(b)
    V = p.reshape(-1, 3)
    TT = (T[None] + (np.arange(len(t)) * nb_)[:, None, None]).reshape(-1, 3)
    UT = u.reshape(-1, 2)[TT]
    src = np.repeat(np.arange(len(t)), len(T))
    V, TT, ok, inv = soude(V, TT)
    if att is not None:
        q = np.einsum("bk,tkc->tbc", b, att[t]).reshape(-1, att.shape[1])
        a = np.zeros((len(V), att.shape[1]))
        np.add.at(a, inv, q)
        att = a / np.bincount(inv)[:, None]
    return V, TT[ok], UT[ok], src[ok], att


def _lap(v, t):
    """laplacien (cotangentes) et masses"""
    I, J, K = [], [], []
    m = np.zeros(len(v))
    a = np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1) / 2
    for k in range(3):
        i, j, o = t[:, k], t[:, (k + 1) % 3], t[:, (k + 2) % 3]
        e1, e2 = v[i] - v[o], v[j] - v[o]
        c = np.clip((e1 * e2).sum(1) / np.maximum(np.linalg.norm(np.cross(e1, e2), axis=1), 1e-9), -3, 12) / 2
        I += [i, j, i, j]
        J += [j, i, i, j]
        K += [-c, -c, c, c]
        np.add.at(m, i, a / 3)
    return sp.csr_matrix((np.concatenate(K), (np.concatenate(I), np.concatenate(J))), (len(v), len(v))), np.maximum(m, 1e-9)


def lisse(v, t, r):
    """arrondit les détails plus petits que r"""
    if r <= 0:
        return v
    L, m = _lap(v, t)
    S = (sp.diags(m) + L * r * r).tocsr()
    P = sp.diags(1 / S.diagonal())
    return np.stack([sl.cg(S, v[:, k] * m, x0=v[:, k], rtol=1e-5, maxiter=300, M=P)[0] for k in range(3)], 1)


def relief(v, t, uvt, carte, mi, force=1.0, large=0.9, flou_=1.2, vert=1.0):
    """carte de normales -> hauteur réelle. carte : {numéro de matière : image} ; large : taille maximale des formes reprises"""
    N = normals(v, t)
    inv, Ta, Bi = tangentes(v, t, uvt.astype(float), N)
    G, W = np.zeros((len(t), 3)), 0
    C = {k: np.dstack([flou(a[..., c], flou_) for c in range(3)]) for k, a in carte.items()}
    for bc in ((1 / 3, 1 / 3, 1 / 3), (0.6, 0.2, 0.2), (0.2, 0.6, 0.2), (0.2, 0.2, 0.6)):
        bc = np.array(bc)
        u = (uvt * bc[None, :, None]).sum(1) % 1.0
        q = np.zeros((len(t), 3), np.float32)
        q[:, 2] = 1
        for k, a in C.items():
            z = mi == k
            if z.any():
                q[z] = ech(a, u[z])
        nz = np.maximum(q[:, 2], 0.3)
        T_ = unit((Ta[inv] * bc[None, :, None]).sum(1))
        B_ = unit((Bi[inv] * bc[None, :, None]).sum(1))
        G -= (q[:, :1] * T_ + vert * q[:, 1:2] * B_) / nz[:, None]
        W += 1
    G /= W
    gn = np.linalg.norm(G, axis=1)
    G *= np.minimum(1, 1.8 / np.maximum(gn, 1e-9))[:, None]
    p0, p1, p2 = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    fn = np.cross(p1 - p0, p2 - p0)
    a2 = np.maximum(np.linalg.norm(fn, axis=1), 1e-12)
    fu = fn / a2[:, None]
    gr = [np.cross(fu, p2 - p1) / a2[:, None], np.cross(fu, p0 - p2) / a2[:, None], np.cross(fu, p1 - p0) / a2[:, None]]
    ar = a2 / 2
    b = np.zeros(len(v))
    for i in range(3):
        np.add.at(b, t[:, i], ar * (gr[i] * G).sum(1))
    L, m = _lap(v, t)
    S = (L + sp.diags(m * (2 * np.pi / large) ** 2)).tocsr()
    h, _ = sl.cg(S, b, rtol=1e-5, maxiter=1500, M=sp.diags(1 / S.diagonal()))
    h = np.clip(h, *np.percentile(h, [0.2, 99.8]))
    return v + N * (h * force)[:, None], h


def creux(v, t, r=0.05):
    """creux (positif dans les plis), lissé sur r"""
    L, m = _lap(v, t)
    N = normals(v, t)
    k = (-(L @ v) / m[:, None] * N).sum(1)
    S = (sp.diags(m) + L * r * r).tocsr()
    return sl.cg(S, np.clip(k, -60, 60) * m, rtol=1e-4, maxiter=300, M=sp.diags(1 / S.diagonal()))[0]


def normale(f):
    return cv2.imread(f)[..., ::-1].astype(np.float32) / 255 * 2 - 1


def prepare(V, M, normales, hauteur=16.0, cote=0.09, courbe_=0.7, lis=0.05, force=1.0, large=0.9, tourne=0.0, vert=1.0, flou_=1.2):
    """réunit les maillages d'une créature en une surface fine. normales : une image par maillage (ou None)"""
    o, v, t, u, mi = 0, [], [], [], []
    for k, (a, m) in enumerate(zip(V, M)):
        v.append(a)
        t.append(m["t"] + o)
        u.append(m["uvt"])
        mi.append(m["mi"] if "mi" in m else np.full(len(m["t"]), k))
        o += len(a)
    v, t, u, mi = map(np.concatenate, (v, t, u, mi))
    v = v @ rot((0, 1, 0), tourne).T
    e = hauteur / np.ptp(v[:, 1])
    c = np.array([(v[:, 0].min() + v[:, 0].max()) / 2, v[:, 1].min(), (v[:, 2].min() + v[:, 2].max()) / 2])
    v = (v - c) * e
    A = dict(e=e, c=c, R=rot((0, 1, 0), tourne))
    att = np.concatenate([m["att"] for m in M]) if "att" in M[0] else None
    v, t, ok, inv = soude(v, t, 1e-3)
    t, u, mi = t[ok], u[ok], mi[ok]
    if att is not None:
        a = np.zeros((len(v), att.shape[1]))
        np.add.at(a, inv, att)
        att = a / np.bincount(inv)[:, None]
    v, t, u, src, att = affine(v, t, u, cote, courbe_, att=att)
    mi = mi[src]
    v = lisse(v, t, lis)
    C = {k: normale(f) for k, f in enumerate(normales) if f} if not isinstance(normales, dict) else {k: normale(f) for k, f in normales.items()}
    if C and force:
        v, h = relief(v, t, u, C, mi, force, large, flou_, vert)
    A.update(v=v, t=t, uvt=u, mi=mi, n=normals(v, t), creux=creux(v, t), att=att)
    A["pt"] = lambda p, A=A: ((np.asarray(p) @ A["R"].T) - A["c"]) * A["e"]  # point du squelette -> repère final
    return A


def poids_os(r, groupes):
    """attributs par sommet : somme des poids des os de chaque groupe (noms exacts, ou début de nom avec *)"""
    for m in r.m:
        m["att"] = np.stack([m["W"][:, [i for i, n in enumerate(r.os) if any(n == g or (g.endswith("*") and n.startswith(g[:-1])) for g in G)]].sum(1) for G in groupes], 1)
    return r


def corps(nom, A, mat, **k):
    """pièce de dessin à partir d'une créature préparée"""
    return piece(nom, (A["v"], A["t"], A["n"], A["creux"]), mat, "peau", uvt=A["uvt"], mi=A["mi"], att=A["att"], **k)


class Fige:
    """créature déjà posée par prep_glb.py"""

    def __init__(s, f):
        d = np.load(f + ".npz", allow_pickle=True)
        s.d = os.path.dirname(f) + "/"
        s.v, s.t, s.uvt, s.mi, s.ob = d["v"].astype(float), d["t"].astype(np.int64), d["uv"].astype(float), d["mi"].astype(int), d["ob"]
        s.mat, s.noms, s.fic = list(d["mat"]), list(d["noms"]), eval(str(d["tex"][0]))
        # la coordonnée v de Blender part du bas, comme ici
        s.os = {str(n): m for n, m in zip(d["os"], d["mos"])} if "os" in d.files else {}
        s.m = [dict(t=s.t, uvt=s.uvt, mi=s.mi)]

    def garde(s, q):
        s.t, s.uvt, s.mi, s.ob = s.t[q], s.uvt[q], s.mi[q], s.ob[q]
        s.m = [dict(t=s.t, uvt=s.uvt, mi=s.mi)]
        return s

    def cartes(s, k):
        return {i: s.d + s.fic[f"{i}_{k}"] for i in range(len(s.mat)) if f"{i}_{k}" in s.fic}

    def peau(s):
        return [s.v]
