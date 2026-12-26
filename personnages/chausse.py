"""Pieds : ancrage au sol (cinématique inverse) et bottines greffées."""

from chemins import donnee, image, essai, source
from poses import *

_b = {}


def _ik(A, s, T, genou):
    """place la cheville en T (monde), genou orienté"""
    p = A.pose.bones
    bpy.context.view_layer.update()
    H = np.array(p["thigh_" + s].head)
    K = np.array(p["calf_" + s].head)
    C = np.array(p["foot_" + s].head)
    l1 = np.linalg.norm(K - H)
    l2 = np.linalg.norm(C - K)
    T = np.array(T, float)
    D = np.linalg.norm(T - H)
    D2 = min(D, (l1 + l2) * 0.9995)
    u = (T - H) / D
    x = (D2 * D2 + l1 * l1 - l2 * l2) / (2 * D2)
    h = math.sqrt(max(l1 * l1 - x * x, 0))
    n = np.array(genou, float)
    n -= u * (n @ u)
    n /= np.linalg.norm(n)
    K2 = H + u * x + n * h
    vise(A, "thigh_" + s, tuple(K2 - H))
    K2 = np.array(p["calf_" + s].head)
    vise(A, "calf_" + s, tuple(H + u * D2 - K2))


def ancrer(A, P, f, semelle=0.020, leve=None, souple=0.992):
    """les deux semelles sur un même sol ; leve : {'l':hauteur talon} pour un pied sur la pointe"""
    bpy.context.view_layer.update()
    p = A.pose.bones
    hc = (0.086 if not f.f else 0.071) * f.pied**0.5 + semelle
    leve = leve or {}
    R = {}
    q = {
        s: (np.array(p["thigh_" + s].head), np.array(p["foot_" + s].head), np.array(p["calf_" + s].head))
        for s in "lr"
    }
    leve = dict(leve)
    leve.update(P.get("leve", {}))
    B = np.array(p["pelvis"].head)
    LJ = {s: np.linalg.norm(q[s][2] - q[s][0]) + np.linalg.norm(q[s][1] - q[s][2]) for s in "lr"}
    for s in "lr":  # pied posé à un endroit précis par rapport au bassin
        if "pied_" + s in P:
            H, C, K = q[s]
            C = C.copy()
            C[:2] = B[:2] + np.array(P["pied_" + s]) * f.jambe
            q[s] = (H, C, K)
    # hauteur du bassin : jambe la plus tendue presque droite
    dz = 1e9
    for s in "lr":
        H, C, K = q[s]
        L = LJ[s] * souple
        r = np.hypot(*(C - H)[:2])
        dz = min(dz, hc + leve.get(s, 0) + math.sqrt(max(L * L - r * r, 1e-4)) - H[2])
    b = p["pelvis"]
    M = b.matrix.copy()
    M.translation.z += dz
    b.matrix = M
    bpy.context.view_layer.update()
    for s in "lr":
        H, C, K = q[s]
        k = K - H
        c = C - K
        g = np.array(P["genou_" + s] if "genou_" + s in P else [k[0] * 0.4 + (0.25 if s == "l" else -0.25), -1, 0.0])
        _ik(A, s, (C[0], C[1], hc + leve.get(s, 0)), g)
    for s in "lr":
        z = P.get("foot_" + s)
        if z:
            vise(A, "foot_" + s, z[:3])
    return hc


def botte():
    if "b" not in _b:
        d = np.load(donnee("botte.npz"))
        _b["b"] = (d["v"], d["t"])
    return _b["b"]


def chausses(A, P, f, mat, sol=0.0, leve=None, semelle=0.020, haut=None, motif=None, large=1.0):
    """bottines rigides orientées par l'os du pied, à plat (ou talon levé)"""
    v, t = botte()
    L = []
    bpy.context.view_layer.update()
    lg = (0.262 if not f.f else 0.243) * 1.08
    k = lg / 0.204
    leve = dict(P.get("leve", {}), **(leve or {}))
    for s, q in (("l", 1), ("r", -1)):
        w = v.copy()
        w[:, 0] *= -q if False else 1
        w[:, 0] *= q
        tt = t if q == 1 else t[:, ::-1]
        b = A.pose.bones["foot_" + s]
        C = np.array(b.head)
        d = np.array(P.get("foot_" + s, (0.2 * q, -1, -0.45))[:3], float)
        yaw = math.atan2(d[0], -d[1])
        h_ = pas(w[:, 2], 0.040, 0.095)
        x = w * [k * 1.02 * large, k, k * 1.0]
        x[:, 0] *= 1 + 0.16 * h_
        x[:, 1] = 0.034 * k + (x[:, 1] - 0.034 * k) * (1 + 0.30 * h_) + 0.006 * h_
        x[:, 1] += 0.012  # cheville au-dessus du talon
        an = leve.get(s, 0) / (0.15)
        an = math.asin(min(an, 0.95)) if an > 0 else 0
        if an:  # talon levé : pivote autour de la pointe du pied
            y0 = -0.075
            yy = x[:, 1] - y0
            zz = x[:, 2].copy()
            m = pas(x[:, 1], -0.115, -0.055)
            a = an * m
            x[:, 1] = y0 + yy * np.cos(a) - zz * np.sin(a) * 0
            x[:, 2] = zz * np.cos(a) + np.clip(yy, 0, None) * np.sin(a)
        R = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1.0]])
        x = x @ R.T
        # l'axe de cheville du patron est à y≈.030*k
        o = np.array([0, 0.034 * k + 0.012, 0]) @ R.T
        x = x - o * [1, 1, 0] + [C[0], C[1], 0]
        L.append((x, tt, w))
    V = np.concatenate([a[0] for a in L])
    T = np.concatenate([L[0][1], L[1][1] + len(v)])
    r = np.concatenate([np.c_[a[2][:, 0] * (1 if i == 0 else -1), a[2][:, 1:]] for i, a in enumerate(L)])
    c = np.ones(len(V)) if haut is None else (haut - r[:, 2]) * 30
    return dict(nom="bottes", genre="cuir", mat=mat, v=Y(V - [0, 0, 0]), t=T, rest=r, cut=c, motif=motif)
