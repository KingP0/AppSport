"""Poses gardées de la première version ; clavicules et deltoïdes suivent maintenant la hauteur des bras."""

from morpho import *

bas = lambda a, b=None: {
    "upperarm_l": (a, -0.05, -1),
    "lowerarm_l": (b or a * 0.4, -0.28, -1),
    "upperarm_r": (-a, -0.05, -1),
    "lowerarm_r": (-(b or a * 0.4), -0.28, -1),
}


def jam(l, r, fl=0.25, fr=0.25, yl=0, yr=0, cl=0.6, cr=0.6):
    return dict(
        thigh_l=(l, yl - 0.03, -1),
        calf_l=(l * cl, 0.10, -1),
        foot_l=(fl, -1, -0.45),
        thigh_r=(-r, yr - 0.03, -1),
        calf_r=(-r * cr, 0.10, -1),
        foot_r=(-fr, -1, -0.45),
    )


PO = dict(
    E1=dict(
        dl="detendu",
        dr="detendu",
        spine_02=(0, -0.16, 1),
        spine_03=(0, -0.30, 1),
        neck_01=(0, -0.62, 1),
        tete=(0.12, 0.06, -0.18),
        **bas(0.20, 0.02),
        **jam(0.03, 0.05, 0.15, 0.3),
    ),
    E2=dict(
        dl="detendu",
        dr="detendu",
        spine_03=(0, -0.14, 1),
        neck_01=(0, -0.5, 1),
        tete=(0.10, -0.05, 0.16),
        **bas(0.42, 0.12),
        **jam(0.07, 0.08, 0.3, 0.35),
    ),
    D1=dict(
        dl="poing",
        dr="poing",
        spine_03=(0, -0.18, 1, 0.15),
        neck_01=(0, -0.45, 1),
        tete=(0.02, 0, 0.1),
        upperarm_l=(0.45, -0.30, -0.85),
        lowerarm_l=(-0.10, -0.75, 0.55),
        upperarm_r=(-0.40, -0.15, -0.9),
        lowerarm_r=(0.20, -0.75, 0.35),
        **jam(0.12, 0.14, 0.2, 0.5, -0.12, 0.06),
    ),
    D2=dict(
        dl="poing",
        dr="poing",
        spine_03=(0, -0.10, 1, -0.12),
        neck_01=(0, -0.40, 1),
        tete=(0.02, 0, -0.1),
        upperarm_l=(0.50, -0.15, -0.85),
        lowerarm_l=(-0.05, -0.75, 0.30),
        upperarm_r=(-0.55, -0.35, -0.8),
        lowerarm_r=(0.05, -0.70, 0.60),
        **jam(0.13, 0.12, 0.4, 0.25, 0.06, -0.12),
    ),
    C=dict(
        dl="poing",
        dr="poing",
        spine_02=(0.04, 0, 1),
        neck_01=(0, -0.32, 1),
        tete=(0, 0.05, 0.18),
        upperarm_l=(0.80, 0.22, -0.75),
        lowerarm_l=(-0.78, -0.30, -0.42),
        hand_l=(-0.9, -0.1, -0.2),
        upperarm_r=(-0.80, 0.22, -0.75),
        lowerarm_r=(0.78, -0.30, -0.42),
        hand_r=(0.9, -0.1, -0.2),
        **jam(0.16, 0.10, 0.5, 0.2),
    ),
    B=dict(
        dl="poing",
        dr="poing",
        spine_03=(0, -0.06, 1, -0.12),
        neck_01=(0, -0.32, 1),
        tete=(0.03, 0, -0.12),
        upperarm_l=(0.62, 0.05, -0.80),
        lowerarm_l=(0.10, -0.80, -0.42),
        upperarm_r=(-0.62, 0.05, -0.80),
        lowerarm_r=(-0.10, -0.80, -0.42),
        **jam(0.30, 0.30, 0.5, 0.5, cl=0.35, cr=0.35),
    ),
    A=dict(
        dl="poing",
        dr="poing",
        spine_01=(-0.05, 0, 1),
        spine_02=(-0.02, -0.05, 1, -0.18),
        spine_03=(0.04, -0.08, 1, -0.35),
        neck_01=(0, -0.35, 1),
        tete=(0.02, 0.05, 0.42),
        upperarm_r=(-0.74, -0.62, 0.03),
        lowerarm_r=(-0.58, -0.80, 0.10),
        upperarm_l=(0.82, 0.42, -0.40),
        lowerarm_l=(0.10, -0.75, 0.45),
        **jam(0.40, 0.24, 0.8, 0.35, 0.08, -0.25, 0.4, 0.3),
    ),
    S=dict(
        dl="poing",
        dr="griffe",
        spine_01=(0.10, 0.02, 1),
        spine_02=(0.06, 0.06, 1),
        spine_03=(-0.10, 0.10, 1, 0.25),
        neck_01=(-0.05, -0.25, 1),
        tete=(0.06, 0.05, 0.22),
        upperarm_l=(0.95, -0.10, 0.30),
        lowerarm_l=(-0.35, -0.25, 0.95),
        upperarm_r=(-0.72, -0.25, -0.62),
        lowerarm_r=(0.35, -0.80, -0.25),
        hand_r=(0.75, -0.55, 0.15),
        thigh_l=(0.42, -0.22, -1),
        calf_l=(0.10, 0.30, -1),
        foot_l=(0.55, -1, -0.45),
        thigh_r=(-0.22, -0.05, -1),
        calf_r=(-0.10, 0.12, -1),
        foot_r=(-0.7, -1, -0.45),
    ),
    SS=dict(
        dl="griffe",
        dr="ouvert",
        spine_01=(-0.12, 0.03, 1),
        spine_02=(-0.06, 0.08, 1, 0.15),
        spine_03=(0.14, 0.12, 1, 0.30),
        neck_01=(0.10, -0.25, 1),
        tete=(0.10, -0.12, -0.40),
        upperarm_r=(-0.82, -0.48, 0.12),
        lowerarm_r=(0.34, -0.30, 0.86),
        hand_r=(0.16, -0.22, 1),
        upperarm_l=(0.88, 0.25, -0.42),
        lowerarm_l=(0.62, -0.35, -0.70),
        hand_l=(0.95, -0.25, -0.1),
        thigh_l=(0.10, -0.28, -1),
        calf_l=(-0.22, 0.38, -1),
        foot_l=(0.25, -1, -0.45),
        thigh_r=(-0.26, -0.02, -1),
        calf_r=(-0.12, 0.10, -1),
        foot_r=(-0.8, -1, -0.45),
    ),
    SSS=dict(
        dl="poing",
        dr="poing",
        spine_01=(0, 0.02, 1),
        spine_02=(0, 0.08, 1),
        spine_03=(0, 0.12, 1),
        neck_01=(0, -0.28, 1),
        tete=(0.12, 0, 0.0),
        upperarm_l=(1, -0.10, 0.10),
        lowerarm_l=(-0.18, -0.22, 1),
        upperarm_r=(-1, -0.10, 0.10),
        lowerarm_r=(0.18, -0.22, 1),
        **jam(0.34, 0.34, 0.7, 0.7, cl=0.45, cr=0.45),
    ),
)


def eleve(P, s):
    d = np.array(P["upperarm_" + s][:3], float)
    return math.asin(d[2] / np.linalg.norm(d))  # hauteur du bras (rad)


def coef_abd(P):
    return tuple(float(np.interp(eleve(P, s), [-1.35, -0.6, 0, 0.5], [0.30, 0.22, 0.06, 0])) for s in "lr")


def corps_pose(A, P, mains=None, clav=1.0):
    """dos -> clavicules -> bras -> jambes"""
    if mains:
        for s in "lr":
            mains(A, s, P["d" + s])
    if "bassin" in P:
        for ax, an in zip(((1, 0, 0), (0, 1, 0), (0, 0, 1)), P["bassin"]):
            tourne(A, "pelvis", ax, an)
    for k in ("pelvis", "spine_01", "spine_02", "spine_03", "neck_01"):
        if k in P:
            vise(A, k, P[k][:3], P[k][3] if len(P[k]) == 4 else 0)
    if "tete" in P:
        for ax, a in zip(((1, 0, 0), (0, 1, 0), (0, 0, 1)), P["tete"]):
            tourne(A, "Head", ax, a)
    for s, q in (("l", 1), ("r", -1)):
        e = eleve(P, s)
        d = np.array(P["upperarm_" + s][:3], float)
        d /= np.linalg.norm(d)
        av = -d[1]  # l'épaule suit le bras vers l'avant
        rz = float(np.interp(e, [-1.35, -0.6, 0, 0.4, 0.8, 1.2], [-0.20, -0.13, 0.02, 0.20, 0.44, 0.56])) * clav
        tourne(A, "clavicle_" + s, (0, 1, 0), -q * rz)
        ra = float(np.clip(av, -0.4, 1)) * 0.28 * float(np.interp(e, [-1.3, -0.4, 0.4], [0.35, 1, 1]))
        tourne(A, "clavicle_" + s, (0, 0, 1), -q * ra)
        ik = None
        if "poignet_" + s in P:
            bpy.context.view_layer.update()
            o = np.array(A.pose.bones["spine_01"].head)
            ik = bras_ik(A, s, o + np.array(P["poignet_" + s]), P.get("coude_" + s, (q, 0.35, 0)))
        if (
            "contact_" + s in P
        ):  # poing sur la hanche : on cherche le poignet pour que les phalanges touchent le corps, main dans l'axe de l'avant-bras
            bpy.context.view_layer.update()
            b = A.pose.bones["spine_01"]
            jx, yc, zc = P["contact_" + s]
            h0 = np.array(b.bone.head_local)
            M = np.array(b.matrix @ b.bone.matrix_local.inverted())
            X = np.array([q * (P.get("_hx", 0.165) + jx), h0[1] + yc, h0[2] + zc, 1.0])
            X = (M @ X)[:3]
            Lh = (
                np.linalg.norm(
                    np.array(A.data.bones["middle_01_" + s].head_local)
                    - np.array(A.data.bones["hand_" + s].head_local)
                )
                + 0.012
            )
            e = np.array([-0.80 * q, -0.25, -0.50])
            e /= np.linalg.norm(e)
            for _ in range(6):
                ik = bras_ik(A, s, X - e * Lh, P.get("coude_" + s, (q, 0.3, 0)))
                e = ik[1] / np.linalg.norm(ik[1])
                e = e + np.array([0, 0.02, -0.12])
                e /= np.linalg.norm(e)
        if (
            "ptete_" + s in P
        ):  # poignet placé par rapport à la tête (unités : hauteur de tête, depuis le menton ; x droite image, y arrière, z haut)
            bpy.context.view_layer.update()
            b = A.pose.bones["Head"]
            M = np.array((A.matrix_world @ b.matrix @ b.bone.matrix_local.inverted()).to_3x3())
            ik = bras_ik(
                A,
                s,
                np.array(b.head) + M @ (np.array(P["ptete_" + s], float) * P.get("HH", 0.225)),
                P.get("coude_" + s, (q, 0.35, 0)),
            )
        for k in ("upperarm", "lowerarm", "hand", "thigh", "calf", "foot"):
            z = P.get(f"{k}_{s}")
            if ik is not None and k in ("upperarm", "lowerarm"):
                z = tuple(ik[0 if k == "upperarm" else 1])
            if z:
                vise(A, f"{k}_{s}", z[:3], z[3] if len(z) > 3 else 0)
        if "main_" + s in P:
            P.setdefault("_tw", {})[s] = main_vers(A, s, *P["main_" + s], part=0.0)


def tete_monde(A, f, ech, dz=0.0, dy=-0.012):
    """fonction : repère de l'os de tête (avatar) -> monde moteur (dm)"""
    bpy.context.view_layer.update()
    b = A.data.bones["Head"]
    M = np.array(A.matrix_world @ A.pose.bones["Head"].matrix @ b.matrix_local.inverted())
    h = np.array(b.head_local)

    def m(P):
        sh = P.shape
        p = P.reshape(-1, 3) * ech + h + [0, dy, dz]
        q = p @ M[:3, :3].T + M[:3, 3]
        q = q - [0, 0, m.sol]
        return Y(q).reshape(sh)

    m.ech = ech
    m.sol = 0.0
    m.R = M[:3, :3]
    return m


def main_vers(A, s, dir_, pau, part=0.62):
    """oriente complètement la main (direction des doigts, normale de la paume) ; l'avant-bras suit une partie de la rotation"""
    q = 1 if s == "l" else -1
    p = A.pose.bones
    bpy.context.view_layer.update()
    fr = p["lowerarm_" + s]
    ha = p["hand_" + s]

    def base(d, n):
        d = np.asarray(d, float)
        d = d / np.linalg.norm(d)
        n = np.asarray(n, float)
        n = n - d * (n @ d)
        n /= np.linalg.norm(n)
        return np.stack([d, n, np.cross(d, n)], 1)

    B0 = base((q, 0, 0), (0, 0, -1))
    R1 = base(dir_, pau) @ B0.T  # rotation monde voulue pour la main
    F = (
        np.array(fr.matrix.to_3x3()) @ np.array(fr.bone.matrix_local.to_3x3()).T
    )  # rotation monde actuelle de l'avant-bras
    ax = np.array(p["hand_" + s].head) - np.array(fr.head)
    ax /= np.linalg.norm(ax)
    n0 = F @ np.array([0, 0, -1.0])
    n1 = R1 @ np.array([0, 0, -1.0])
    d1 = R1 @ np.array([q, 0, 0.0])
    # normale de paume ramenée dans le plan de l'avant-bras (déplie le poignet)
    c = np.clip(d1 @ ax, -1, 1)
    k = np.cross(d1, ax)
    sn = np.linalg.norm(k)
    if sn > 1e-4:
        k /= sn
        an = math.acos(c)
        n1 = n1 * math.cos(an) + np.cross(k, n1) * math.sin(an) + k * (k @ n1) * (1 - math.cos(an))
    n0 = n0 - ax * (n0 @ ax)
    n1 = n1 - ax * (n1 @ ax)
    n0 /= np.linalg.norm(n0)
    n1 /= np.linalg.norm(n1)
    a = math.atan2(np.dot(np.cross(n0, n1), ax), n0 @ n1)
    tourne(A, "lowerarm_" + s, tuple(ax), a * part)
    bpy.context.view_layer.update()
    h = np.array(ha.head)
    M = np.eye(4)
    M[:3, :3] = R1 @ np.array(ha.bone.matrix_local.to_3x3())
    M[:3, 3] = h
    ha.matrix = Matrix(M.tolist())
    bpy.context.view_layer.update()
    return math.degrees(a)


def resoudre(sexe, A, P, f):
    """remplace les cibles de main par les directions réelles des bras (pour calculer muscles et épaules)"""
    Q = dict(P)
    for s in "lr":
        if "poignet_" + s in P or "ptete_" + s in P or "contact_" + s in P:
            p = A.pose.bones
            bpy.context.view_layer.update()
            H, K, C = [np.array(p[n + s].head) for n in ("upperarm_", "lowerarm_", "hand_")]
            Q["upperarm_" + s] = tuple(K - H)
            Q["lowerarm_" + s] = tuple(C - K)
    tw = P.get("_tw", {})
    Q["pron"] = tuple(float(np.clip(tw.get(s, 0), -115, 115)) for s in "lr")
    return Q


def miroir(P):
    """la même pose, côtés échangés"""
    Q = {}
    for k, v in P.items():
        n = k[:-1] + {"l": "r", "r": "l"}[k[-1]] if k[-2:] in ("_l", "_r") else {"dl": "dr", "dr": "dl"}.get(k, k)
        if k in ("tete", "bassin"):
            v = (v[0], -v[1], -v[2])
        elif k[:4] == "rot_" or k[:8] == "contact_":
            pass
        elif k[:5] == "main_":
            v = tuple((-a[0],) + tuple(a[1:]) for a in v)
        elif k[:5] == "pied_":
            v = (-v[0], v[1])
        elif k == "leve":
            v = {{"l": "r", "r": "l"}[a]: b for a, b in v.items()}
        elif k[0] == "_" or k in ("HH", "pron"):
            continue
        elif isinstance(v, (tuple, list)):
            v = (-v[0],) + tuple(v[1:3]) + ((-v[3],) if len(v) > 3 else ())
        Q[n] = v
    return Q


def paume(A, s, but, part=0.55):
    """tourne l'avant-bras et la main autour de leur axe pour orienter la paume vers « but »"""
    q = A.pose.bones
    bpy.context.view_layer.update()
    E = np.array(q["lowerarm_" + s].head)
    H = np.array(q["hand_" + s].head)
    d = (H - E) / np.linalg.norm(H - E)
    b = q["hand_" + s]
    R = np.array(b.matrix)[:3, :3] @ np.array(b.bone.matrix_local)[:3, :3].T
    n = R @ np.array([0, 0, -1.0])
    g = np.array(but, float)
    n = n - d * (n @ d)
    g = g - d * (g @ d)
    n /= np.linalg.norm(n)
    g /= np.linalg.norm(g)
    a = math.atan2(np.dot(np.cross(n, g), d), n @ g)
    tourne(A, "lowerarm_" + s, tuple(d), a * part)
    bpy.context.view_layer.update()
    h = np.array(q["middle_01_" + s].head) - np.array(q["hand_" + s].head)
    tourne(A, "hand_" + s, tuple(d), a * (1 - part))
    return math.degrees(a)


def flexions(P):
    """angle du coude et direction de flexion, ramenés en pose T : (contraction 0..1, vrille en degrés) par bras"""
    F = []
    V = []
    for s, q in (("l", 1.0), ("r", -1.0)):
        d = np.array(P["upperarm_" + s][:3], float)
        d /= np.linalg.norm(d)
        l = np.array(P["lowerarm_" + s][:3], float)
        l /= np.linalg.norm(l)
        R = np.array(Vector((q, 0, 0)).rotation_difference(Vector(d)).to_matrix())
        e = R.T @ l
        th = math.degrees(math.acos(np.clip(d @ l, -1, 1)))
        F.append(float(np.interp(th, [15, 60, 110, 140], [0, 0.35, 1, 1])))
        a = math.degrees(math.atan2(e[2], -e[1]))
        V.append(float(np.clip(a, -60, 85)) * float(np.interp(th, [10, 45], [0, 1])))
    return dict(flex=tuple(F), vrille=tuple(V))


def bras_ik(A, s, T, coude):
    """amène le poignet en T (monde), coude orienté vers « coude » ; longueurs respectées"""
    p = A.pose.bones
    bpy.context.view_layer.update()
    H = np.array(p["upperarm_" + s].head)
    K = np.array(p["lowerarm_" + s].head)
    C = np.array(p["hand_" + s].head)
    l1 = np.linalg.norm(K - H)
    l2 = np.linalg.norm(C - K)
    T = np.array(T, float)
    D = np.linalg.norm(T - H)
    D2 = np.clip(D, abs(l1 - l2) * 1.05, (l1 + l2) * 0.999)
    u = (T - H) / D
    x = (D2 * D2 + l1 * l1 - l2 * l2) / (2 * D2)
    h = math.sqrt(max(l1 * l1 - x * x, 0))
    n = np.array(coude, float)
    n -= u * (n @ u)
    n /= np.linalg.norm(n)
    K2 = H + u * x + n * h
    return K2 - H, (H + u * D2) - K2


def trap_leve(P, force):
    """le trapèze comble le creux entre cou et épaule quand le bras monte"""
    return tuple(
        float(np.interp(eleve(P, s), [-1.0, -0.45, -0.1, 0.15, 0.5], [0, 0.008, 0.036, 0.053, 0.060])) * force
        for s in "lr"
    )


def comble_trapezes(v0, v, t, f, P, mont=0.030, larg=0.075, part=1.0, fleche=0.017):
    """ligne cou-épaule continue quand le bras est levé : le trapèze descend du cou vers le deltoïde sans creux au pied du cou"""
    zn = float(f.zn + (f.jambe - 1) * 0.86) if hasattr(f, "zn") else 1.48
    v = v.copy()
    m0 = np.zeros(len(v))
    for s, q in (("l", 1), ("r", -1)):
        k = float(np.interp(eleve(P, s), [-0.45, 0.05], [0, 1]))
        if k <= 0:
            continue
        co = (np.abs(v0[:, 0]) < 0.025) & (np.abs(v0[:, 2] - zn) < 0.03)
        c = v[co][:, 0].mean()
        zo = (v0[:, 0] * q > 0.02) & (np.abs(v0[:, 0]) < 0.30) & (v0[:, 2] > zn - 0.17) & (v0[:, 2] < zn + 0.16)
        a = q * (v[:, 0] - c)
        B = np.arange(-0.02, 0.262, 0.004)
        i = np.digitize(a, B) - 1
        ri = np.full(len(B), np.nan)
        for j in range(len(B)):
            w = zo & (i == j)
            if w.any():
                ri[j] = v[w][:, 2].max()
        ok = ~np.isnan(ri)
        ri = np.interp(B, B[ok], ri[ok])
        J = B > 0.13
        jd = np.flatnonzero(J)[np.argmax(ri[J])]
        zb_ = v[co][:, 2].mean()
        zd = min(ri[jd], zb_ + 0.055)
        h = np.flatnonzero((ri < zd + mont) & (B < B[jd]))
        if not len(h):
            continue
        jn = h[0]
        u = np.clip((B[jd] - B) / max(B[jd] - B[jn], 1e-3), 0, 1)
        ta = zd + mont * u**2 - fleche * 4 * u * (1 - u)
        d = np.where((B >= B[jn]) & (B <= B[jd]), np.clip(ta - ri, 0, 0.06), 0)
        d = (
            part
            * np.convolve(
                np.pad((d[:, None] - 0.5 * np.abs(B[:, None] - B[None])).max(0).clip(0), 5, mode="edge"),
                [1, 2, 4, 6, 7, 8, 7, 6, 4, 2, 1],
                "valid",
            )
            / 48.0
        )  # montée douce côté cou

        D = np.interp(a, B, d, left=0, right=0) * zo
        R = np.interp(a, B, ri)
        cy = v[co][:, 1].mean()
        w = np.exp(-((np.clip(R - v[:, 2], 0, None) / larg) ** 2)) * np.interp(
            v[:, 1] - cy, [-0.075, -0.015], [0.25, 1]
        )
        v[:, 2] += D * w * k
        m0 = np.maximum(m0, np.clip(D * w / 0.012, 0, 1))
        print("trapèze", s, "creux comblé de %.0f mm" % (d.max() * 1000 * k))
    if m0.max() > 0:
        from corps import Lisse

        g = Lisse(v, t, 0.022)(v)
        v = v + (g - v) * (m0 * 0.85)[:, None]
    return v
