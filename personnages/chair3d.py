"""Chair en volume : un treillis élastique (volume conservé) entoure les os ; le centre suit le squelette, la chair autour se plie, se comprime et gonfle naturellement."""

from chair import *
from scipy.spatial import cKDTree
from chausse import ancrer
import time


@nb.njit(cache=True, fastmath=True)
def _proj(X, T, G, Q, B, vol, kr, kv):
    """étape locale : rotation la plus proche + volume conservé, par tétraèdre ; accumule le second membre"""
    n = len(T)
    B[:] = 0.0
    for e in range(n):
        F = np.zeros((3, 3))
        for a in range(4):
            p = T[e, a]
            for i in range(3):
                for j in range(3):
                    F[i, j] += X[p, i] * G[e, a, j]
        q0, q1, q2, q3 = Q[e, 0], Q[e, 1], Q[e, 2], Q[e, 3]
        for it in range(12):  # rotation par quaternion (Müller et al. 2016)
            r00 = 1 - 2 * (q2 * q2 + q3 * q3)
            r01 = 2 * (q1 * q2 - q0 * q3)
            r02 = 2 * (q1 * q3 + q0 * q2)
            r10 = 2 * (q1 * q2 + q0 * q3)
            r11 = 1 - 2 * (q1 * q1 + q3 * q3)
            r12 = 2 * (q2 * q3 - q0 * q1)
            r20 = 2 * (q1 * q3 - q0 * q2)
            r21 = 2 * (q2 * q3 + q0 * q1)
            r22 = 1 - 2 * (q1 * q1 + q2 * q2)
            ox = r10 * F[2, 0] - r20 * F[1, 0] + r11 * F[2, 1] - r21 * F[1, 1] + r12 * F[2, 2] - r22 * F[1, 2]
            oy = r20 * F[0, 0] - r00 * F[2, 0] + r21 * F[0, 1] - r01 * F[2, 1] + r22 * F[0, 2] - r02 * F[2, 2]
            oz = r00 * F[1, 0] - r10 * F[0, 0] + r01 * F[1, 1] - r11 * F[0, 1] + r02 * F[1, 2] - r12 * F[0, 2]
            d = (
                abs(
                    r00 * F[0, 0]
                    + r10 * F[1, 0]
                    + r20 * F[2, 0]
                    + r01 * F[0, 1]
                    + r11 * F[1, 1]
                    + r21 * F[2, 1]
                    + r02 * F[0, 2]
                    + r12 * F[1, 2]
                    + r22 * F[2, 2]
                )
                + 1e-9
            )
            ox /= d
            oy /= d
            oz /= d
            w = (ox * ox + oy * oy + oz * oz) ** 0.5
            if w < 1e-6:
                break
            s = np.sin(w / 2) / w
            c = np.cos(w / 2)
            a0, a1, a2, a3 = c, ox * s, oy * s, oz * s
            n0 = a0 * q0 - a1 * q1 - a2 * q2 - a3 * q3
            n1 = a0 * q1 + a1 * q0 + a2 * q3 - a3 * q2
            n2 = a0 * q2 - a1 * q3 + a2 * q0 + a3 * q1
            n3 = a0 * q3 + a1 * q2 - a2 * q1 + a3 * q0
            l = (n0 * n0 + n1 * n1 + n2 * n2 + n3 * n3) ** 0.5
            q0, q1, q2, q3 = n0 / l, n1 / l, n2 / l, n3 / l
        Q[e, 0], Q[e, 1], Q[e, 2], Q[e, 3] = q0, q1, q2, q3
        R = np.empty((3, 3))
        R[0, 0] = 1 - 2 * (q2 * q2 + q3 * q3)
        R[0, 1] = 2 * (q1 * q2 - q0 * q3)
        R[0, 2] = 2 * (q1 * q3 + q0 * q2)
        R[1, 0] = 2 * (q1 * q2 + q0 * q3)
        R[1, 1] = 1 - 2 * (q1 * q1 + q3 * q3)
        R[1, 2] = 2 * (q2 * q3 - q0 * q1)
        R[2, 0] = 2 * (q1 * q3 - q0 * q2)
        R[2, 1] = 2 * (q2 * q3 + q0 * q1)
        R[2, 2] = 1 - 2 * (q1 * q1 + q2 * q2)
        # projection volume : F -> F + pas selon le gradient de det
        P = np.empty((3, 3))
        for i in range(3):
            for j in range(3):
                P[i, j] = F[i, j]
        for it in range(3):
            C00 = P[1, 1] * P[2, 2] - P[1, 2] * P[2, 1]
            C01 = P[1, 2] * P[2, 0] - P[1, 0] * P[2, 2]
            C02 = P[1, 0] * P[2, 1] - P[1, 1] * P[2, 0]
            C10 = P[0, 2] * P[2, 1] - P[0, 1] * P[2, 2]
            C11 = P[0, 0] * P[2, 2] - P[0, 2] * P[2, 0]
            C12 = P[0, 1] * P[2, 0] - P[0, 0] * P[2, 1]
            C20 = P[0, 1] * P[1, 2] - P[0, 2] * P[1, 1]
            C21 = P[0, 2] * P[1, 0] - P[0, 0] * P[1, 2]
            C22 = P[0, 0] * P[1, 1] - P[0, 1] * P[1, 0]
            J = P[0, 0] * C00 + P[0, 1] * C01 + P[0, 2] * C02
            g2 = (
                C00 * C00
                + C01 * C01
                + C02 * C02
                + C10 * C10
                + C11 * C11
                + C12 * C12
                + C20 * C20
                + C21 * C21
                + C22 * C22
                + 0.05
            )
            l = (1.0 - J) / g2
            if l > 1.0:
                l = 1.0
            if l < -1.0:
                l = -1.0
            P[0, 0] += l * C00
            P[0, 1] += l * C01
            P[0, 2] += l * C02
            P[1, 0] += l * C10
            P[1, 1] += l * C11
            P[1, 2] += l * C12
            P[2, 0] += l * C20
            P[2, 1] += l * C21
            P[2, 2] += l * C22
        for a in range(4):
            p = T[e, a]
            for i in range(3):
                s = 0.0
                for j in range(3):
                    s += (kr * R[i, j] + kv * P[i, j]) * G[e, a, j]
                B[p, i] += vol[e] * s


class Volume:
    def __init__(s, v, t, W, G, sexe, z0, pas_=0.0135, kv=2.5):
        """treillis autour de la partie haute du corps au repos ; mains et tête exclues"""
        T0 = time.time()
        s.h = h = pas_
        k = v[:, 2] > z0 - 0.02
        lo = v[k].min(0) - 2 * h
        lo[2] = z0 - h
        hi = v[k].max(0) + 2 * h
        dim = np.ceil((hi - lo) / h).astype(int) + 1
        s.lo, s.dim = lo, dim
        # intérieur : signe par la normale du sommet le plus proche
        g = np.stack(np.meshgrid(*[np.arange(d) for d in dim], indexing="ij"), -1).reshape(-1, 3)
        X = lo + g * h
        N = normals(v, t)
        sub = np.flatnonzero(k)
        ar = cKDTree(v[sub])
        d, i = ar.query(X, workers=2, distance_upper_bound=0.16)
        ok = np.isfinite(d)
        j = sub[np.where(ok, i, 0)]
        di = ((X - v[j]) * N[j]).sum(1)
        sd = np.where(ok, np.where(di < 0, -d, d), 9.0)
        s.sd = sd
        # cellules touchant le corps
        inn = (sd < h * 0.90).reshape(dim)
        c = (
            inn[:-1, :-1, :-1]
            & inn[1:, :-1, :-1]
            & inn[:-1, 1:, :-1]
            & inn[:-1, :-1, 1:]
            & inn[1:, 1:, :-1]
            & inn[1:, :-1, 1:]
            & inn[:-1, 1:, 1:]
            & inn[1:, 1:, 1:]
        )
        C = np.argwhere(c)
        idx = lambda a, b, e: (C[:, 0] + a) * dim[1] * dim[2] + (C[:, 1] + b) * dim[2] + C[:, 2] + e
        H = np.stack(
            [
                idx(0, 0, 0),
                idx(1, 0, 0),
                idx(0, 1, 0),
                idx(1, 1, 0),
                idx(0, 0, 1),
                idx(1, 0, 1),
                idx(0, 1, 1),
                idx(1, 1, 1),
            ],
            1,
        )
        pa = C.sum(1) % 2
        T5 = [
            np.array([[0, 1, 2, 4], [3, 1, 7, 2], [5, 1, 4, 7], [6, 2, 7, 4], [1, 2, 4, 7]]),
            np.array([[1, 0, 5, 3], [2, 0, 3, 6], [4, 0, 6, 5], [7, 3, 5, 6], [0, 3, 6, 5]]),
        ]
        T = np.concatenate([H[pa == q][:, T5[q]].reshape(-1, 4) for q in (0, 1)])
        u, inv = np.unique(T, return_inverse=True)
        s.T = inv.reshape(-1, 4).astype(np.int64)
        s.X = X[u]
        s.sdn = sd[u]
        s.map = -np.ones(dim.prod(), np.int64)
        s.map[u] = np.arange(len(u))
        n = len(u)
        s.n = n
        E = np.stack([s.X[s.T[:, q]] - s.X[s.T[:, 0]] for q in (1, 2, 3)], 2)
        de = np.linalg.det(E)
        fl = de < 0
        s.T[fl] = s.T[fl][:, [0, 2, 1, 3]]
        E = np.stack([s.X[s.T[:, q]] - s.X[s.T[:, 0]] for q in (1, 2, 3)], 2)
        s.vol = np.abs(np.linalg.det(E)) / 6
        Ei = np.linalg.inv(E)
        s.G = np.concatenate([-Ei.sum(1, keepdims=True), Ei], 1)
        s.vn = s.vol / s.vol.mean()
        s.kr, s.kv = 1.0, kv
        I = np.repeat(s.T, 4, 1).ravel()
        J = np.tile(s.T, (1, 4)).ravel()
        V = (np.einsum("eaj,ebj->eab", s.G, s.G) * (s.vn * (s.kr + s.kv))[:, None, None]).ravel()
        s.K = sp.csr_matrix((V, (I, J)), (n, n))
        # poids des os aux noeuds : prolongement harmonique depuis la peau
        d, i = ar.query(s.X, k=6, workers=2)
        wk = 1 / (d + 0.002) ** 2
        wk /= wk.sum(1, keepdims=True)
        W0 = np.einsum("nk,nkb->nb", wk, W[sub][i])
        bo = np.abs(s.sdn) < h * 1.1
        kk = [b for b in range(W.shape[1]) if W0[:, b].max() > 0.01]
        s.kk = kk
        S0 = s.K / (s.kr + s.kv)
        D = sp.diags(np.where(bo, 1e3, 1e-6))
        M = (S0 + D).tocsr()
        pre = sp.diags(1 / M.diagonal())
        Wn = np.zeros((n, W.shape[1]))
        for b in kk:
            Wn[:, b] = sl.cg(
                M, np.where(bo, 1e3, 0) * W0[:, b] + 1e-6 * W0[:, b], x0=W0[:, b], rtol=1e-4, maxiter=300, M=pre
            )[0]
        Wn = np.clip(Wn, 0, 1)
        s.W = Wn / Wn.sum(1, keepdims=True)
        s.v = v
        s._interp(v)
        print("treillis", n, "noeuds", len(s.T), "tétras %.1f s" % (time.time() - T0))

    def _interp(s, v):
        """coordonnées trilinéaires de la peau dans le treillis"""
        q = (v - s.lo) / s.h
        c = np.floor(q).astype(int)
        ok = ((c >= 0) & (c < s.dim - 1)).all(1)
        f = q - c
        I = []
        w = []
        for a in (0, 1):
            for b in (0, 1):
                for e in (0, 1):
                    j = np.where(
                        ok,
                        (np.clip(c[:, 0] + a, 0, s.dim[0] - 1)) * s.dim[1] * s.dim[2]
                        + np.clip(c[:, 1] + b, 0, s.dim[1] - 1) * s.dim[2]
                        + np.clip(c[:, 2] + e, 0, s.dim[2] - 1),
                        0,
                    )
                    m = s.map[j]
                    ww = (
                        (f[:, 0] if a else 1 - f[:, 0])
                        * (f[:, 1] if b else 1 - f[:, 1])
                        * (f[:, 2] if e else 1 - f[:, 2])
                    )
                    I.append(m)
                    w.append(np.where(ok & (m >= 0), ww, 0))
        s.si = np.stack(I, 1)
        s.sw = np.stack(w, 1)
        t = s.sw.sum(1)
        s.sok = t > 0.5
        s.sw = np.where(s.sok[:, None], s.sw / np.maximum(t[:, None], 1e-6), 0)
        s.si = np.maximum(s.si, 0)

    def resout(s, x0, anc, it=25, y0=None):
        """x0 : positions visées des noeuds ; anc : force d'ancrage par noeud"""
        M = (s.K + sp.diags(anc)).tocsr()
        pre = sp.diags(1 / M.diagonal())
        y = (x0 if y0 is None else y0).copy()
        Q = np.zeros((len(s.T), 4))
        Q[:, 0] = 1
        B = np.zeros((s.n, 3))
        for q in range(it):
            _proj(y, s.T, s.G, Q, B, s.vn, s.kr, s.kv)
            R = B + anc[:, None] * x0
            for c in range(3):
                y[:, c] = sl.cg(M, R[:, c], x0=y[:, c], rtol=2e-4, maxiter=60, M=pre)[0]
        return y

    def sur_peau(s, dep):
        return np.einsum("nk,nkc->nc", s.sw, dep[s.si])


COEUR, CHAIR_ = 0.02, 1e-5


def ancre(V, z0, K=None, prof=0.030):
    """coeur : suit les os (le long de l'axe des bras, même minces) ; chair : libre ; bord bas du treillis fixé"""
    D0 = float(np.median(V.K.diagonal()))
    F_ = COEUR * D0
    a = F_ * pas(-V.sdn, prof * 0.55, prof) + CHAIR_ * D0 + F_ * pas(-V.X[:, 2], -(z0 + 0.10), -(z0 + 0.03))
    if K:
        for s in "lr":
            k = K[s]
            for p, q in ((k["H0"], k["K0"]), (k["K0"], k["C0"])):
                d = q - p
                t = np.clip(((V.X - p) @ d) / (d @ d), 0, 1)
                r = np.linalg.norm(V.X - p - t[:, None] * d, axis=1)
                a = np.maximum(a, F_ * (1 - pas(r, 0.011, 0.026)))
            t = ((V.X - k["K0"]) @ (k["C0"] - k["K0"])) / np.sum((k["C0"] - k["K0"]) ** 2)
            a = np.maximum(
                a, F_ * pas(t, 0.86, 1.0) * (np.sign(V.X[:, 0]) == np.sign(k["K0"][0]))
            )  # poignet : suit exactement la main
    return a


def leve_(P):
    return tuple(float(np.interp(eleve(P, s), [0.05, 0.85], [0, 1])) for s in "lr")


def corps_chair(sexe, r, k, P, mains, dire=True, modele_kw=None):
    """corps posé, chair en volume ; renvoie A, sommets de repos, triangles, uv, forme, sommets posés, cinématique, solveur"""
    kk = {a: c for a, c in k.items() if a in Forme.D}
    P = dict(P)
    P2 = (
        P
        if not any(q + s in P for q in ("poignet_", "ptete_", "contact_") for s in "lr")
        else pose_dir(sexe, k, P, mains)
    )
    A, b, w, T, uv, f = modele(
        sexe,
        **dict(
            kk,
            abd=tuple(0.45 * a for a in coef_abd(P2)),
            leve=leve_(P2),
            flex=flexions(P2)["flex"],
            vrille=(0, 0),
            pli=0.42,
            **(modele_kw or {})
        )
    )
    corps_pose(A, P, mains)
    print(sexe[0], r) if dire else 0
    P = dict(P, _sol=True)
    ancrer(A, P, f)
    K = bras_tous(A, P, dire)
    W, G = poids(sexe)
    W = poids_epaule(w, T, W, G, sexe, leve_(P2))
    x = peau(w, W, G, A, K)
    z0 = 1.00 + (f.jambe - 1) * 0.86
    V = Volume(w, T, W, G, sexe, z0)
    xn = peau(V.X, V.W, G, A, K)
    y = V.resout(xn, ancre(V, z0, K), 25)
    dz = V.sur_peau(y - xn)
    (
        print(
            "  chair : déplacement moyen des avant-bras mm",
            [round(1000 * float(np.linalg.norm(dz[W[:, G.index("lowerarm_" + s)] > 0.9].mean(0)))) for s in "lr"],
        )
        if dire
        else 0
    )
    mh = np.zeros(len(w))  # mains et tête : pas de correction
    for i, g_ in enumerate(G):
        if g_[:4] == "hand" or g_[:5] in ("thumb", "index", "middl", "ring_", "pinky") or g_ == "Head":
            mh += W[:, i]
    mn = W[:, G.index("neck_01")] + W[:, G.index("Head")]  # le cou suit la colonne, sans déplacement
    dz *= (pas(w[:, 2], z0 + 0.02, z0 + 0.08) * (1 - pas(mh, 0.15, 0.75)) * (1 - pas(mn, 0.30, 0.80)))[:, None]
    z = relief_vivant(w, epaule_fondue(defroisse(w, x + dz, T), T, K, leve_(P2)), T)
    V.dz = dz
    V.repos = w
    return A, b, w, T, uv, f, z, K, V


def pose_dir(sexe, k, P, mains):
    A, b, w, T, uv, f = modele(sexe, **{a: c for a, c in k.items() if a in Forme.D})
    W, G = poids(sexe)
    P["_hx"] = largeur_hanche(w, W, G, A)
    corps_pose(A, P, mains)
    return resoudre(sexe, A, P, f)


def aires(v, t):
    a = np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1) / 2
    return np.bincount(t.ravel(), np.repeat(a / 3, 3), len(v))


def relief_vivant(w, z, T, r=0.011):
    """muscle étiré : relief adouci ; muscle contracté : relief plus marqué"""
    L = Lisse(z, T, r)
    b = L(z)
    G2 = Lisse(w, T, 0.022)
    J = G2(aires(z, T)) / np.maximum(G2(aires(w, T)), 1e-12)
    phi = np.clip(J, 0.6, 2.6) ** -1.15
    phi = G2(np.clip(phi, 0.32, 1.22))
    return b + (z - b) * phi[:, None]


def defroisse(w, z, T, r=0.026, tours=3):
    """là où la peau est trop comprimée (creux entre cou et bras levé), efface les plis minces"""
    G2 = Lisse(w, T, 0.016)
    for q in range(tours):
        J = G2(aires(z, T)) / np.maximum(G2(aires(w, T)), 1e-12)
        N = normals(z, T)
        S = Lisse(z, T, r)(z)
        m = G2(np.clip((0.62 - J) / 0.22, 0, 1))
        m = np.clip(m * 1.6, 0, 1)
        if m.max() < 0.05:
            break
        z = z + (S - z) * (m * 0.85)[:, None]
    return z


def epaule_fondue(z, T, K, lev):
    """bras levé : le deltoïde coule dans le bras, sans pli fermé devant l'articulation"""
    m = np.zeros(len(z))
    for s, l in zip("lr", lev):
        if l < 0.1:
            continue
        k = K[s]
        d = (k["K"] - k["H"]) / np.linalg.norm(k["K"] - k["H"])
        c = k["H"] + d * 0.035
        m = np.maximum(m, l * np.exp(-((np.linalg.norm(z - c, axis=1) / 0.112) ** 4)))
    if m.max() < 0.05:
        return z
    for r, f in ((0.030, 0.70), (0.018, 0.55)):
        z = z + (Lisse(z, T, r)(z) - z) * (m * f)[:, None]
    return z
