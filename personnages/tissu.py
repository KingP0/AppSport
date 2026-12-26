"""Vêtements : patron tiré de la peau du modèle, agrandi, puis simulé (XPBD) sur le corps posé -> vrais plis, aucun muscle imprimé."""

from chemins import donnee, image, essai, source
from poses import *
from moteur import catmull
from scipy.spatial import cKDTree

_pt = {}


def patron(sexe):
    if sexe not in _pt:
        d = np.load(donnee(f"patron_{sexe}.npz"), allow_pickle=True)
        _pt[sexe] = {k: d[k] for k in d.files}
    return _pt[sexe]


def matrices(A, noms):
    bpy.context.view_layer.update()
    M = np.zeros((len(noms), 3, 4))
    for i, n in enumerate(noms):
        if n in A.data.bones:
            M[i] = np.array(A.pose.bones[n].matrix @ A.data.bones[n].matrix_local.inverted())[:3]
        else:
            M[i, :, :3] = np.eye(3)
    return M


def lbs(v, W, M):
    h = np.c_[v, np.ones(len(v))]
    r = np.zeros((len(v), 3))
    for i in range(W.shape[1]):
        w = W[:, i]
        k = w > 1e-5
        if k.any():
            r[k] += w[k, None] * (h[k] @ M[i].T)
    return r


CINE = {}


def pose_tissu(A, v, W, G):
    """le tissu suit la même articulation que la peau"""
    if CINE.get("K"):
        from chair import peau

        K = CINE["K"]
        if CINE.get("sans_pied"):
            K = {
                k: (dict(z, a=0.0) if k[0] == "j" else z) for k, z in K.items()
            }  # le pantalon ne tourne pas avec le pied
        x = peau(v, W, G, A, K)
        if CINE.get("dz") is not None:  # la chair se déplace un peu : le tissu suit le point de peau le plus proche
            d, i = CINE["arbre"].query(v, k=4, workers=2)
            w = 1 / (d + 0.004) ** 2
            w /= w.sum(1, keepdims=True)
            x = x + (CINE["dz"][i] * w[:, :, None]).sum(1)
        return x
    return lbs(v, W, matrices(A, G))


@nb.njit(cache=True)
def _pas(x, p, v, w, E, L0, ce, B, Lb, cb, it, dt, g, amort, BV, BN, idx, ep, fr, dmin):
    n = len(x)
    for i in range(n):
        if w[i] > 0:
            for k in range(3):
                v[i, k] = v[i, k] * amort + dt * g[k]
        for k in range(3):
            p[i, k] = x[i, k] + (dt * v[i, k] if w[i] > 0 else 0.0)
    ae = ce / (dt * dt)
    ab = cb / (dt * dt)
    for q in range(it):
        for sens in range(2):
            C = E if sens == 0 else B
            L = L0 if sens == 0 else Lb
            a = ae if sens == 0 else ab
            for j in range(len(C)):
                i, k = C[j, 0], C[j, 1]
                s = w[i] + w[k]
                if s == 0:
                    continue
                dx = p[i, 0] - p[k, 0]
                dy = p[i, 1] - p[k, 1]
                dz = p[i, 2] - p[k, 2]
                l = (dx * dx + dy * dy + dz * dz) ** 0.5
                if l < 1e-9:
                    continue
                c = l - L[j]
                if sens == 0 and c < 0:
                    c *= 0.35  # le tissu se comprime facilement -> plis
                f = -c / (s + a) / l
                dx *= f
                dy *= f
                dz *= f
                p[i, 0] += w[i] * dx
                p[i, 1] += w[i] * dy
                p[i, 2] += w[i] * dz
                p[k, 0] -= w[k] * dx
                p[k, 1] -= w[k] * dy
                p[k, 2] -= w[k] * dz
        for i in range(n):
            if w[i] == 0:
                continue
            j = idx[i]
            d = (p[i, 0] - BV[j, 0]) * BN[j, 0] + (p[i, 1] - BV[j, 1]) * BN[j, 1] + (p[i, 2] - BV[j, 2]) * BN[j, 2]
            if d < ep[i] and d > dmin:
                for k in range(3):
                    p[i, k] += (ep[i] - d) * BN[j, k]
                # frottement
                tx = p[i, 0] - x[i, 0]
                ty = p[i, 1] - x[i, 1]
                tz = p[i, 2] - x[i, 2]
                tn = tx * BN[j, 0] + ty * BN[j, 1] + tz * BN[j, 2]
                p[i, 0] -= fr * (tx - tn * BN[j, 0])
                p[i, 1] -= fr * (ty - tn * BN[j, 1])
                p[i, 2] -= fr * (tz - tn * BN[j, 2])
    for i in range(n):
        for k in range(3):
            v[i, k] = (p[i, k] - x[i, k]) / dt
            x[i, k] = p[i, k]


def aretes(q):
    e = np.concatenate([np.sort(q[:, [k, (k + 1) % 4]], 1) for k in range(4)])
    e = np.unique(e, axis=0)
    d = np.concatenate([q[:, [0, 2]], q[:, [1, 3]]])
    return e, d


def flexion(q, n):
    """paires de sommets opposés de part et d'autre d'une arête"""
    F = len(q)
    e = np.concatenate([np.sort(q[:, [k, (k + 1) % 4]], 1) for k in range(4)])
    f = np.tile(np.arange(F), 4)
    k = np.repeat(np.arange(4), F)
    o = np.lexsort((e[:, 1], e[:, 0]))
    e, f, k = e[o], f[o], k[o]
    s = (e[1:] == e[:-1]).all(1)
    a = np.flatnonzero(s)
    r = []
    for i, j in ((3, 2), (2, 3)):
        A_ = q[f[a], (k[a] + i) % 4]
        B_ = q[f[a + 1], (k[a + 1] + j) % 4]
        r.append(np.stack([A_, B_], 1))
    A0 = q[f[a], k[a]]
    # garder l'appariement le plus long (sommets vraiment opposés)
    return r[0], r[1]


class Vetement:
    def __init__(s, sexe, forme, champ, off, ech=1.0, M=None, marge=0.02, raide=False):
        """champ(rest) : >0 dedans ; off(rest) : aisance en m"""
        d = patron(sexe)
        v, q = d["v"], d["q"]
        c = champ(v)
        k = c[q].max(1) > -marge
        u, inv = np.unique(q[k], return_inverse=True)
        s.q = inv.reshape(-1, 4)
        s.r = v[u]
        s.c = c[u]
        s.W = d["W"][u].copy()
        s.G = [str(x) for x in d["G"]]
        for z in "lr":  # le tissu suit la jambe, pas la rotation du pied
            c0 = s.G.index("calf_" + z)
            for n in ("foot_", "ball_"):
                j = s.G.index(n + z)
                s.W[:, c0] += s.W[:, j]
                s.W[:, j] = 0
        if raide:  # haut ajusté : il tient au buste, le bras levé ne l'étire pas
            c0 = s.G.index("spine_03")
            for z in "lr":
                j = s.G.index("upperarm_" + z)
                k_ = s.W[:, j] * 0.85
                s.W[:, c0] += k_
                s.W[:, j] -= k_
        t = np.concatenate([d["q"][:, [0, 1, 2]], d["q"][:, [0, 2, 3]]])
        w = v + Lisse(v, t, 0.03)(forme(v) - v)
        w = Lisse(w, t, 0.018)(w)
        N = normals(w, t)
        N = unit(Lisse(w, t, 0.02)(N))
        s.t0 = (w + N * off(v)[:, None])[u]
        s.sexe = sexe
        s.f = forme
        s.ech = ech

    def simule(
        s,
        A,
        BV,
        BT,
        fixe,
        pas_=70,
        it=14,
        ep=0.006,
        ce=2e-7,
        cb=6e-6,
        g=(0, 0, -9.8),
        fr=0.25,
        etire=None,
        amort=0.965,
        vent=None,
        sol=0.0,
    ):
        """BV,BT : corps posé (repère Blender, avant recalage au sol)"""
        x = pose_tissu(A, s.t0, s.W, s.G)
        n = len(x)
        BN = normals(BV, BT)
        arbre = cKDTree(BV)
        e, di = aretes(s.q)
        E = np.concatenate([e, di]).astype(np.int64)
        R = s.t0 * (np.array(etire) if etire is not None else 1.0)
        L0 = np.linalg.norm(R[E[:, 0]] - R[E[:, 1]], axis=1) * s.ech
        b1, b2 = flexion(s.q, n)
        l1 = np.linalg.norm(R[b1[:, 0]] - R[b1[:, 1]], axis=1)
        l2 = np.linalg.norm(R[b2[:, 0]] - R[b2[:, 1]], axis=1)
        ch = l1 < l2
        B = np.where(ch[:, None], b1, b2).astype(np.int64)
        Lb = np.minimum(l1, l2) * s.ech
        r = np.random.default_rng(0)
        E = E[(o := r.permutation(len(E)))]
        L0 = L0[o]
        B = B[(o := r.permutation(len(B)))]
        Lb = Lb[o]
        w = np.where(fixe(s.r), 0.0, 1.0)
        epv = np.broadcast_to(np.asarray(ep(s.r) if callable(ep) else ep, float), (n,)).copy()
        v = np.zeros_like(x)
        p = x.copy()
        x = x.copy()
        # départ : rien à l'intérieur du corps
        for _ in range(3):
            _, i = arbre.query(x, workers=2)
            d = ((x - BV[i]) * BN[i]).sum(1)
            k = d < epv
            x[k] += (epv - d)[k, None] * BN[i[k]]
        w0 = x[w == 0].copy()
        for t in range(pas_):
            if t % 2 == 0:
                _, i = arbre.query(x, workers=2)
            G = np.array(g, float) + (vent(t) if vent else 0)
            _pas(x, p, v, w, E, L0, ce, B, Lb, cb, it, 1 / 60.0, G, amort, BV, BN, i.astype(np.int64), epv, fr, -0.05)
            x[w == 0] = w0
        s.x = x
        return x

    def piece(s, nom, genre, mat, sol, motif=None, lisse=0.004, niv=1, seuil=0.0):
        x = s.x.copy()
        q = s.q
        t = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
        x = Lisse(x, t, lisse)(x) if lisse else x
        C, q2, n2 = catmull(q, len(x))
        x = C @ x
        r = C @ s.r
        c = C @ s.c
        t = np.concatenate([q2[:, [0, 1, 2]], q2[:, [0, 2, 3]]])
        x[:, 2] -= sol
        return dict(nom=nom, genre=genre, mat=mat, v=Y(x), t=t, rest=r, cut=c - seuil, motif=motif)
