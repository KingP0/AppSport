"""Chair : articulation anatomique des bras et déformation de la peau.
- le coude plie dans son vrai plan (charnière), le biceps reste du côté du pli ;
- la rotation du bras se répartit sur le deltoïde, celle de l'avant-bras du coude au poignet ;
- le poignet et l'avant-bras restent dans les limites réelles ;
- la peau est ensuite relâchée localement pour garder la forme et le volume des muscles."""

from chemins import donnee, image, essai, source
from poses import *

LIMB = dict(
    pron=(-90, 85), flex=(-72, 78), dev=(-30, 24)
)  # supination < 0 < pronation ; extension < 0 < flexion ; vers l'auriculaire < 0 < vers le pouce


def _b3(d, n):
    d = np.asarray(d, float)
    d = d / np.linalg.norm(d)
    n = np.asarray(n, float)
    n = n - d * (n @ d)
    n /= np.linalg.norm(n)
    return np.stack([d, n, np.cross(d, n)], 1)


def rot(ax, a):
    return np.array(Matrix.Rotation(a, 3, Vector(ax)))


def arc(a, b):
    return np.array(Vector(a).rotation_difference(Vector(b)).to_matrix())


def tors(R, ax):
    q = Matrix(R.tolist()).to_quaternion()
    a = 2 * math.atan2(np.array([q.x, q.y, q.z]) @ ax, q.w)
    return (a + math.pi) % (2 * math.pi) - math.pi


def _monde(A, n):
    p = A.pose.bones[n]
    return np.array(p.matrix.to_3x3()) @ np.array(p.bone.matrix_local.to_3x3()).T


def _pose(A, n, R, tete):
    p = A.pose.bones[n]
    M = np.eye(4)
    M[:3, :3] = R @ np.array(p.bone.matrix_local.to_3x3())
    M[:3, 3] = tete
    p.matrix = Matrix(M.tolist())
    bpy.context.view_layer.update()


def bras_anat(A, s, P, dire=False):
    """réoriente bras, avant-bras et main de façon anatomique ; renvoie les paramètres pour la peau"""
    q = 1 if s == "l" else -1
    p = A.pose.bones
    D = A.data.bones
    bpy.context.view_layer.update()
    H, K, C = [np.array(p[n + s].head) for n in ("upperarm_", "lowerarm_", "hand_")]
    H0, K0, C0 = [np.array(D[n + s].head_local) for n in ("upperarm_", "lowerarm_", "hand_")]
    d = (K - H) / np.linalg.norm(K - H)
    e = (C - K) / np.linalg.norm(C - K)
    d0 = (K0 - H0) / np.linalg.norm(K0 - H0)
    f0 = (C0 - K0) / np.linalg.norm(C0 - K0)
    th = math.acos(np.clip(d @ e, -1, 1))
    Rc = _monde(A, "clavicle_" + s)
    h0 = np.cross(d0, [0, -1.0, 0])
    h0 /= np.linalg.norm(h0)
    Rs = arc(Rc @ d0, d) @ Rc
    if th > math.radians(12):
        h = np.cross(d, e)
        h /= np.linalg.norm(h)
        Rf = np.stack([d, h, np.cross(d, h)], 1) @ np.stack([d0, h0, np.cross(d0, h0)], 1).T
        if "rot_" + s in P:
            pass
    else:
        Rf = Rs @ rot(d0, math.radians(P.get("rot_" + s, 0.0)) * (-q))  # bras tendu : rotation choisie (+ = externe)
    tau = tors(Rs.T @ Rf, d0)
    h = Rf @ h0
    Ro = _b3(e, h) @ _b3(f0, h0).T
    _pose(A, "upperarm_" + s, Rf, H)
    K1 = np.array(p["lowerarm_" + s].head)
    _pose(A, "lowerarm_" + s, Ro, K1)
    C1 = np.array(p["hand_" + s].head)
    pal0 = np.array([0, 0, -1.0])
    pal0 = pal0 - f0 * (pal0 @ f0)
    pal0 /= np.linalg.norm(pal0)
    po0 = np.array([0, -1.0, 0])
    po0 = po0 - f0 * (po0 @ f0) - pal0 * (po0 @ pal0)
    po0 /= np.linalg.norm(po0)
    sg = -q  # supination = rotation -q autour de l'axe
    if "poing_" + s in P:
        R = _b3(e + np.array([0, 0.02, -0.12]), P["poing_" + s]) @ _b3((q, 0, 0), (0, 0, -1.0)).T
    elif "main_" + s in P:
        R = _b3(*P["main_" + s]) @ _b3((q, 0, 0), (0, 0, -1.0)).T
    else:
        R = _monde(A, "hand_" + s) if P.get("hand_" + s) else Ro
    L = Ro.T @ R
    a = tors(L, f0)
    W = rot(f0, -a) @ L
    f = W @ f0
    fl = math.atan2(f @ pal0, f @ f0)
    dv = math.asin(np.clip(f @ po0, -1, 1))
    v = dict(pron=math.degrees(a) * q, flex=math.degrees(fl), dev=math.degrees(dv))
    w = {k: float(np.clip(x, *LIMB[k])) for k, x in v.items()}
    a = math.radians(w["pron"]) * q
    fl, dv = math.radians(w["flex"]), math.radians(w["dev"])
    g = f0 * math.cos(fl) * math.cos(dv) + pal0 * math.sin(fl) * math.cos(dv) + po0 * math.sin(dv)
    Rh = Ro @ rot(f0, a) @ arc(f0, g)
    _pose(A, "hand_" + s, Rh, C1)
    ext = -math.degrees(tau) * q
    Rt = _monde(A, "spine_03")
    dt = Rt.T @ d
    elv = math.degrees(math.acos(np.clip(-dt[2], -1, 1)))
    pla = math.degrees(math.atan2(-dt[1], q * dt[0]))
    if dire:
        print(
            f"  {s} élévation {elv:.0f} plan {pla:.0f}{' <- trop en arrière' if (elv>100 and pla<-22) or pla<-62 else ''} |",
            end="",
        )
    if dire:
        print(
            f"  {s} coude {math.degrees(th):.0f} rotation {'ext' if ext>0 else 'int'} {abs(ext):.0f} | avant-bras {'pron' if v['pron']>0 else 'sup'} {abs(v['pron']):.0f} poignet {'fl' if v['flex']>0 else 'ext'} {abs(v['flex']):.0f} dev {v['dev']:.0f}"
            + (
                " <- ramené à " + str({k: round(w[k]) for k in w if abs(w[k] - v[k]) > 1})
                if any(abs(w[k] - v[k]) > 1 for k in w)
                else ""
            )
        )
    return dict(
        H0=H0,
        K0=K0,
        C0=C0,
        H=H,
        K=K1,
        C=C1,
        d0=d0,
        f0=f0,
        h0=h0,
        Rs=Rs,
        Rf=Rf,
        Ro=Ro,
        tau=tau,
        th=th,
        a=a,
        ext=ext,
        v=v,
        w=w,
    )


def jambe_anat(A, s, P):
    """le genou plie vers l'avant, la rotation de la hanche se répartit sur la cuisse, celle du pied sur le mollet"""
    q = 1 if s == "l" else -1
    p = A.pose.bones
    D = A.data.bones
    bpy.context.view_layer.update()
    H, K, C = [np.array(p[n + s].head) for n in ("thigh_", "calf_", "foot_")]
    H0, K0, C0 = [np.array(D[n + s].head_local) for n in ("thigh_", "calf_", "foot_")]
    Rp = _monde(A, "foot_" + s)
    Pf = np.array(p["foot_" + s].matrix)
    d = (K - H) / np.linalg.norm(K - H)
    e = (C - K) / np.linalg.norm(C - K)
    d0 = (K0 - H0) / np.linalg.norm(K0 - H0)
    f0 = (C0 - K0) / np.linalg.norm(C0 - K0)
    k_ = K - H
    gn = np.array(P["genou_" + s] if "genou_" + s in P else (k_[0] * 0.4 + 0.25 * q, -1, 0.0), float)
    gn = gn - d * (gn @ d)
    gn /= np.linalg.norm(gn)
    h = np.cross(d, -gn)
    th = math.atan2(np.cross(d, e) @ h, d @ e)
    h0 = np.cross(d0, [0, 1.0, 0])
    h0 /= np.linalg.norm(h0)
    th0 = math.atan2(np.cross(d0, f0) @ h0, d0 @ f0)
    Rb = _monde(A, "pelvis")
    Rs = arc(Rb @ d0, d) @ Rb
    Rf = np.stack([d, h, np.cross(d, h)], 1) @ np.stack([d0, h0, np.cross(d0, h0)], 1).T
    tau = tors(Rs.T @ Rf, d0)
    Ro = Rf @ rot(h0, th - th0)
    _pose(A, "thigh_" + s, Rf, H)
    K1 = np.array(p["calf_" + s].head)
    _pose(A, "calf_" + s, Ro, K1)
    C1 = np.array(p["foot_" + s].head)
    Pf[:3, 3] = C1
    p["foot_" + s].matrix = Matrix(Pf.tolist())
    bpy.context.view_layer.update()
    a = tors(Ro.T @ Rp, f0)
    return dict(
        H0=H0,
        K0=K0,
        C0=C0,
        H=H,
        K=K1,
        C=C1,
        d0=d0,
        f0=f0,
        h0=h0,
        Rs=Rs,
        Rf=Rf,
        Ro=Ro,
        tau=tau,
        th=th - th0,
        a=a,
        haut="thigh_" + s,
        bas="calf_" + s,
        prof=(-0.05, 0.75),
        dist=(0.15, 1.0),
    )


def bras_tous(A, P, dire=False):
    K = {s: bras_anat(A, s, P, dire) for s in "lr"}
    if P.get("_sol"):
        K.update({"j" + s: jambe_anat(A, s, P) for s in "lr"})
    return K


def tourne_axe(v, c, ax, a):
    """rotation de chaque point v d'un angle a (par point) autour de l'axe (c,ax)"""
    r = v - c
    co, si = np.cos(a)[:, None], np.sin(a)[:, None]
    return c + r * co + np.cross(ax[None], r) * si + ax[None] * (r @ ax)[:, None] * (1 - co)


def matrice(A, n):
    return np.array(A.pose.bones[n].matrix @ A.data.bones[n].matrix_local.inverted())


def peau(v, W, G, A, K, prof=(-0.12, 0.46), dist=(0.10, 1.0)):
    """déformation : torsions réparties, coude, genou et poignet en charnière (transition lisse mesurée sur l'os), le reste en mélange linéaire"""
    G = list(G)
    n = len(v)
    X = np.zeros((n, 3))
    hv = np.c_[v, np.ones(n)]
    faits = set()
    for s, k in K.items():
        nh, nb = k.get("haut", "upperarm_" + s), k.get("bas", "lowerarm_" + s)
        if nh not in G or nb not in G:
            continue
        faits |= {nh, nb}
        bras = nh[:5] == "upper"
        ih = G.index("hand_" + s) if bras and "hand_" + s in G else None
        wh = W[:, ih] if ih is not None else np.zeros(n)
        wt = W[:, G.index(nh)] + W[:, G.index(nb)] + wh
        m = wt > 1e-4
        if ih is not None:
            faits.add("hand_" + s)
        if not m.any():
            continue
        x = v[m]
        d0, f0, h0 = k["d0"], k["f0"], k["h0"]
        Lu = np.linalg.norm(k["K0"] - k["H0"])
        Lf = np.linalg.norm(k["C0"] - k["K0"])
        u = ((x - k["H0"]) @ d0) / Lu
        t = ((x - k["K0"]) @ f0) / Lf
        e0 = np.cross(h0, d0)  # sens du pli
        se = (x - k["K0"]) @ d0
        ry = x - k["K0"]
        ry = ry - d0 * (ry @ d0)[:, None] - h0 * (ry @ h0)[:, None]
        ca = (ry @ e0) / np.maximum(np.linalg.norm(x - k["K0"] - d0 * se[:, None], axis=1), 0.012)
        re = np.interp(ca, [-1, -0.2, 0.6, 1], [0.034, 0.046, 0.052, 0.052]) * (1 if bras else 1.5)
        be = pas(se, -re, re)
        if ih is not None:
            R = (
                np.array(A.pose.bones["hand_" + s].matrix.to_3x3())
                @ np.array(A.data.bones["hand_" + s].matrix_local.to_3x3()).T
            )
            L = rot(f0, -k["a"]) @ k["Ro"].T @ R
            g = Matrix(L.tolist()).to_quaternion()
            ax, an = g.to_axis_angle()
            an = an if an <= math.pi else an - 2 * math.pi
            ga = pas((x - k["C0"]) @ f0, -0.030, 0.034)
            sg = x - k["C0"]
            x = tourne_axe(x, k["C0"], np.array(ax), an * ga) if abs(an) > 1e-3 else x
        x = tourne_axe(x, k["H0"], d0, k["tau"] * (pas(u, *k.get("prof", prof)) - 1))
        x = tourne_axe(x, k["K0"], f0, k["a"] * pas(t, *k.get("dist", dist)))
        g = Matrix((k["Rf"].T @ k["Ro"]).tolist()).to_quaternion()
        ax, an = g.to_axis_angle()
        an = an if an <= math.pi else an - 2 * math.pi
        x = tourne_axe(x, k["K0"], np.array(ax), an * be) if abs(an) > 1e-4 else x
        x = k["H"] + (x - k["H0"]) @ k["Rf"].T
        X[m] += x * wt[m][:, None]
    for i, g in enumerate(G):
        if g in faits:
            continue
        w = W[:, i]
        m = w > 1e-5
        if m.any():
            X[m] += w[m, None] * (hv[m] @ matrice(A, g)[:3].T) if g in A.data.bones else w[m, None] * v[m]
    return X


class Relache:
    """garde la forme de repos de la peau : lisse la pose, puis remet les reliefs dans le repère local"""

    def __init__(s, v, t, r):
        s.t = t
        s.L = Lisse(v, t, r)
        s.v0 = s.L(v)
        s.d = s.rep(s.v0).transpose(0, 2, 1) @ (v - s.v0)[:, :, None]

    def rep(s, v):
        N = normals(v, s.t)
        t = s.t
        if not hasattr(s, "vo"):
            vo = np.zeros(len(v), np.int64)
            vo[t[:, 0]] = t[:, 1]
            vo[t[:, 1]] = t[:, 2]
            vo[t[:, 2]] = t[:, 0]
            s.vo = vo
        e = v[s.vo] - v
        e = e - N * (e * N).sum(1, keepdims=True)
        e = unit(e)
        return np.stack([N, e, np.cross(N, e)], 2)

    def __call__(s, x, m=1.0):
        b = s.L(x)
        y = b + (s.rep(b) @ s.d)[:, :, 0]
        return x + (y - x) * (np.asarray(m).reshape(-1, 1) if np.ndim(m) else m)


_w = {}


def poids(sexe):
    if sexe not in _w:
        d = np.load(donnee(f"poids_{sexe}.npz"))
        _w[sexe] = (d["W"], [str(x) for x in d["G"]])
    return _w[sexe]


class Souple:
    """peau élastique : chaque zone garde sa forme (rotation locale rigide), les zones pures suivent l'os ; l'effort se répartit autour des articulations"""

    def __init__(s, v, t, m, A_=60.0, mini=0.02, alpha=0.0, z0=1.0):
        """m : 0 = suit l'os, 1 = libre"""
        k = v[:, 2] > z0
        s.k = k
        ix = -np.ones(len(v), np.int64)
        ix[k] = np.arange(k.sum())
        tk = t[k[t].all(1)]
        s.t = ix[tk]
        s.v = v[k]
        L, ma = lap(s.v, s.t)
        L = L.tocoo()
        o = L.row != L.col
        s.i, s.j = L.row[o], L.col[o]
        s.w = np.maximum(-L.data[o], 1e-3)
        n = len(s.v)
        D = sp.coo_matrix((-s.w, (s.i, s.j)), (n, n)).tocsr()
        D = D + sp.diags(-np.asarray(D.sum(1)).ravel())
        h = np.median(np.linalg.norm(s.v[s.i] - s.v[s.j], axis=1))
        m = m[k]
        s.a = (A_ * (1 - m) ** 2 + mini) * ma * 0 + (A_ * (1 - m) ** 2 + mini) * np.median(ma) / h**2 * 0.02
        s.M = (D + sp.diags(s.a)).tocsc()
        s.F = sl.splu(s.M, permc_spec="MMD_AT_PLUS_A", options=dict(SymmetricMode=True))
        s.e = s.v[s.i] - s.v[s.j]
        s.n = n
        s.al = alpha
        o = np.argsort(s.i, kind="stable")
        s.i, s.j, s.w, s.e = s.i[o], s.j[o], s.w[o], s.e[o]
        s.deb = np.searchsorted(s.i, np.arange(n))
        s.Pm = sp.csr_matrix((s.w, (s.i, s.j)), (n, n))
        s.Pm = sp.diags(1 / np.asarray(s.Pm.sum(1)).ravel()) @ s.Pm

    def __call__(s, x, it=12):
        x0 = x[s.k]
        y = x0.copy()
        R = None
        for q in range(it):
            f = y[s.i] - y[s.j]
            C = np.add.reduceat((s.w[:, None, None] * f[:, :, None] * s.e[:, None, :]).reshape(-1, 9), s.deb).reshape(
                -1, 3, 3
            )
            if s.al and R is not None:
                tr = np.add.reduceat(s.w * (s.e**2).sum(1), s.deb)[:, None, None]
                C = C + s.al * tr * (s.Pm @ R.reshape(-1, 9)).reshape(-1, 3, 3)
            U, S_, Vt = np.linalg.svd(C)
            d = np.sign(np.linalg.det(U @ Vt))
            U[:, :, 2] *= d[:, None]
            R = U @ Vt
            b = 0.5 * s.w[:, None] * (np.einsum("nij,nj->ni", R[s.i] + R[s.j], s.e))
            B = np.add.reduceat(b, s.deb) + s.a[:, None] * x0
            y = s.F.solve(B)
        r = x.copy()
        r[s.k] = y
        return r


def souplesse(v, t, W, G, K, sexe):
    """zones libres : épaules, aisselles, coudes, poignets"""
    m = np.zeros(len(v))
    for s, k in K.items():
        Lu = np.linalg.norm(k["K0"] - k["H0"])
        for c, r in ((k["H0"], 0.150), (k["K0"], 0.085), (k["C0"], 0.045)):
            m = np.maximum(m, np.exp(-((np.linalg.norm(v - c, axis=1) / r) ** 4)))
    return Lisse(v, t, 0.02)(m).clip(0, 1)


def poids_epaule(v, t, W, G, sexe, lev):
    """bras levé : transition plus large entre épaule et bras (pas de pli près du cou)"""
    if max(lev) < 0.05:
        return W
    W = W.copy()
    G = list(G)
    L = Lisse(v, t, 0.034)
    for s, l in zip("lr", lev):
        if l < 0.05:
            continue
        a = W[:, G.index("upperarm_" + s)]
        b = L(a)
        b = a + (b - a) * l * (v[:, 2] > 1.25)
        b = np.clip(b, 0, 1)
        q = (np.abs(v[:, 0]) < (0.40 if sexe == "Male" else 0.33)) & (np.sign(v[:, 0]) == (1 if s == "l" else -1))
        b = np.where(q, b, a)
        r = (1 - b) / np.maximum(1 - a, 1e-6)
        k = a < 0.999
        W2 = W * np.where(k, r, 0)[:, None]
        i = G.index("upperarm_" + s)
        W2[:, i] = b
        nk = (~k) & (b < 0.999)  # l'os voisin prend le relais
        W2[nk, G.index("clavicle_" + s)] += 1 - b[nk]
        W = W2
    return W / W.sum(1, keepdims=True)


def largeur_hanche(w, W, G, A):
    """demi-largeur du corps au repos à la hauteur où se pose le poing"""
    z = A.data.bones["spine_01"].head_local[2] + 0.015
    m = (
        (W[:, [i for i, g in enumerate(G) if g[:5] in ("pelvi", "spine")]].sum(1) > 0.6)
        & (np.abs(w[:, 2] - z) < 0.015)
        & (np.abs(w[:, 1]) < 0.10)
    )
    return float(np.percentile(np.abs(w[m][:, 0]), 99))
