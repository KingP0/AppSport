"""Morphologie v2 (en pose T) : champs doux par zone, lissés sur la peau. Unités : mètres."""

from corps import *

sm = pas


def lerp_(x, xs, ys):
    """interpolation douce (cubique monotone)"""
    from scipy.interpolate import PchipInterpolator

    return PchipInterpolator(xs, ys, extrapolate=True)(np.clip(x, xs[0], xs[-1]))


class Forme:
    D = dict(
        carr=0,
        delt=1,
        bras=1,
        coude=1,
        avant=1,
        poignet=1,
        main=1,
        pec=0,
        dos=0,
        trap=0,
        cou=1,
        cage=1,
        taille=1,
        prof=1,
        hanche=1,
        fesse=0,
        cuisse=1,
        genou=1,
        mollet=1,
        cheville=1,
        pied=1,
        jambe=1,
        ventre=0,
        gras=0,
        rel=1,
        abd=0,
        deltv=0.010,
        buste=0.55,
        musc=0,
        greffe=True,
        hum=1.24,
        rad=1.08,
        flex=(0, 0),
        vrille=(0, 0),
        pic=0.019,
        trapup=(0, 0),
        tric=0,
        creuxb=0,
        pron=(0, 0),
        leve=(0, 0),
        pli=0,
    )

    def __init__(s, sexe, **k):
        d = dict(s.D)
        d.update(k)
        s.__dict__.update(d)
        s.f = sexe == "Female"
        F = s.f
        s.ya, s.za = (0.055, 1.418) if F else (0.067, 1.456)
        s.sh = 0.152 if F else 0.212
        s.el = 0.392 if F else 0.463
        s.wr = 0.641 if F else 0.706
        s.zp = 0.944 if F else 0.971
        s.zk = 0.535 if F else 0.542
        s.zc = 1.29 if F else 1.34
        s.zw = 1.09 if F else 1.11
        s.zn = 1.485 if F else 1.52
        s.zh = 1.55 if F else 1.60
        s.cx = 0.111 if F else 0.114

    def __call__(s, P):
        P = np.asarray(P, float).reshape(-1, 3)
        x, y, z = P.T.copy()
        sg = np.where(x < 0, -1.0, 1.0)
        a = np.abs(x)
        G = s.gras
        F = s.f
        # parts
        A = sm(a, s.sh - 0.055, s.sh + 0.035) * sm(z, s.zn - 0.40, s.zn - 0.26)  # bras
        J = sm(-z, -s.zp + 0.01, -s.zp + 0.17) * (1 - A)  # jambes
        H = sm(z, s.zh - 0.01, s.zh + 0.06) * (a < 0.14)  # tête
        T = (1 - A) * (1 - J)
        # --- torse
        zz = [0.90, 0.98, s.zw, 1.20, s.zc, s.zn - 0.07, s.zn + 0.01, s.zh, s.zh + 0.2]
        kx = lerp_(
            z,
            zz,
            [s.hanche, s.hanche, s.taille, (s.taille + s.cage) / 2, s.cage, s.cage, 1 + (s.cou - 1) * 0.9, s.cou, 1],
        )
        ky = lerp_(
            z,
            zz,
            [
                s.hanche,
                1 + (s.hanche - 1) * 0.6,
                s.prof * (1 + (s.taille - 1) * 0.6),
                s.prof,
                s.prof,
                1 + (s.prof - 1) * 0.6,
                s.cou,
                s.cou,
                1,
            ],
        )
        xt = a * kx
        yt = 0.03 + (y - 0.03) * ky
        zt = z.copy()
        av = np.clip(-(y - 0.02) / 0.10, 0, 1.2)
        gl = float(np.clip((s.delt - 1.15) / 0.95, 0, 1))  # l'effet dépend de la masse musculaire
        lv = np.where(
            x > 0, s.leve[0], s.leve[1]
        )  # bras levé : trapèze, deltoïde, pectoral et dorsal s'allongent ou se tassent d'eux-mêmes
        xt += s.carr * sm(a, 0.02, s.sh) * sm(z, s.zc - 0.13, s.zc + 0.03)  # carrure : écarte sans marche
        yt -= (
            s.pec * (1 - 0.50 * lv) * av * g(z, s.zc + 0.045 + 0.030 * lv, 0.055 + 0.012 * lv) * g(a, 0.085, 0.062)
        )  # pectoraux
        xt += s.dos * (1 - 0.45 * lv) * sm(a, 0.05, 0.15) * g(z, s.zc - 0.05 + 0.03 * lv, 0.105 + 0.03 * lv)
        yt += (
            s.dos
            * (1 - 0.45 * lv)
            * 0.7
            * np.clip((y - 0.05) / 0.08, 0, 1)
            * g(z, s.zc - 0.02, 0.12)
            * g(a, 0.09, 0.07)
        )  # dorsaux
        ar = np.clip((y + 0.03) / 0.08, 0, 1)
        zt += s.trap * (1 - 0.75 * lv * gl) * g(a, 0.095, 0.055) * g(z, s.zn - 0.005, 0.055) * ar
        yt += s.trap * 0.7 * g(a, 0.06, 0.05) * g(z, s.zn - 0.04, 0.08) * np.clip((y - 0.05) / 0.05, 0, 1)
        tu = np.where(x > 0, s.trapup[0], s.trapup[1])
        zt += (
            tu
            * np.exp(-0.5 * ((a - 0.100) / 0.062) ** 2)
            * g(z, s.zn - 0.010, 0.054)
            * np.clip((y + 0.05) / 0.07, 0, 1)
        )
        yt -= (
            tu
            * 0.18
            * np.exp(-0.5 * ((a - 0.100) / 0.06) ** 2)
            * g(z, s.zn - 0.012, 0.045)
            * np.clip((0.05 - y) / 0.06, 0, 1)
        )
        # ventre, graisse
        b = s.ventre
        yt -= b * av * (0.135 * g(z, 1.075, 0.095) + 0.05 * g(z, 1.22, 0.09)) * g(a, 0, 0.13)
        xt += b * (0.050 * g(z, 1.05, 0.085) + 0.026 * g(z, 1.21, 0.11)) * sm(a, 0.03, 0.14)
        yt += b * 0.022 * np.clip((y - 0.03) / 0.1, 0, 1) * g(z, 1.1, 0.12)
        xt += G * 0.022 * sm(a, 0.03, 0.14) * g(z, s.zc - 0.02, 0.13)
        yt -= G * 0.030 * av * g(z, s.zc - 0.01, 0.05) * g(a, 0.09, 0.05)
        yt += G * 0.015 * np.clip((y - 0.03) / 0.1, 0, 1) * g(z, 1.3, 0.15)
        # --- bras : rayon autour de l'axe
        kb = lerp_(
            a,
            [
                s.sh - 0.06,
                s.sh + 0.02,
                s.sh + 0.075,
                s.sh + 0.15,
                s.el - 0.05,
                s.el + 0.005,
                s.el + 0.07,
                s.el + 0.14,
                s.wr - 0.03,
                s.wr + 0.01,
                s.wr + 0.06,
            ],
            [
                1 + (s.delt - 1) * 0.6,
                s.delt,
                s.delt * 0.55 + s.bras * 0.45,
                s.bras,
                1 + (s.bras - 1) * 0.6,
                s.coude,
                s.avant,
                1 + (s.avant - 1) * 0.75,
                s.poignet,
                s.poignet,
                s.main,
            ],
        )
        kb = kb + G * lerp_(a, [s.sh, s.el, s.wr, s.wr + 0.08], [0.24, 0.20, 0.08, 0.08])
        ku = lerp_(
            a,
            [s.sh - 0.06, s.sh + 0.02, s.sh + 0.075, s.sh + 0.15, s.el - 0.05, s.el + 0.005, s.el + 0.07],
            [1, 1.02, 1.04, 1 + (s.bras - 1) * 0.45, 1 + (s.bras - 1) * 0.5, s.coude, s.avant],
        )
        an_ = np.arctan2(z - s.za, -(y - s.ya))
        mu = np.clip(-np.sin(an_) * 1.15 + 0.10, 0, 1) ** 0.8 * s.creuxb
        kb = np.where(a < s.el + 0.07, kb + (np.minimum(ku, kb) - kb) * mu, kb)
        fx = np.where(x > 0, s.flex[0], s.flex[1])
        vr = np.where(x > 0, s.vrille[0], s.vrille[1])
        uu = (a - s.sh) / (s.el - s.sh)
        dy_ = y - s.ya
        dz_ = z - s.za
        an = np.arctan2(dz_, -dy_)  # 0 = devant (biceps), 90° = dessus
        ah = np.interp(
            a,
            [0, s.sh, s.el, s.wr, s.wr + 0.3],
            [
                0,
                s.sh,
                s.sh + (s.el - s.sh) * s.hum,
                s.sh + (s.el - s.sh) * s.hum + (s.wr - s.el) * s.rad,
                s.sh + (s.el - s.sh) * s.hum + (s.wr - s.el) * s.rad + 0.3,
            ],
        )
        wr2 = s.sh + (s.el - s.sh) * s.hum + (s.wr - s.el) * s.rad
        xb = ah + s.carr
        yb = s.ya + (y - s.ya) * kb
        dz = z - s.za
        c = s.abd if np.isscalar(s.abd) else np.where(x > 0, s.abd[0], s.abd[1])
        c = c + 0.42 * lv * gl
        kz = kb * (
            1 - c * np.clip(dz / 0.03, 0, 1) * g(a, s.sh + 0.01, 0.075)
        )  # deltoïde moins haut quand le bras pend
        zb = (
            s.za + dz * kz + s.deltv * (0.6 + 0.4 * c / 0.28) * np.clip(dz / 0.03, 0, 1) * g(a, s.sh + 0.125, 0.040)
        )  # attache du deltoïde en V, sans creux
        ry, rz = yb - s.ya, zb - s.za
        rr = np.hypot(ry, rz) + 1e-9
        bi = np.exp(-0.5 * ((uu - 0.60) / 0.17) ** 2) * np.exp(-0.5 * ((an + 0.10) / 0.75) ** 2)
        tr = np.exp(-0.5 * ((uu - 0.45) / 0.20) ** 2) * np.clip(-np.cos(an + 0.35), 0, 1) ** 1.5
        ti = (
            lerp_(uu, [-0.10, 0.08, 0.30, 0.62, 0.92, 1.05], [0, 0.55, 1, 1, 0.45, 0])
            * np.clip(0.18 - np.cos(an + 0.35), 0, 1) ** 0.8
        )  # triceps : face arrière du bras
        gr = 1 + (fx * s.pic * s.bras * bi + fx * 0.005 * s.bras * tr) / rr
        gr = gr + 0.0075 * fx * np.exp(-0.5 * ((uu - 1.005) / 0.050) ** 2) * np.clip(-np.cos(an), 0, 1) ** 3 / rr
        gr = (
            gr
            * (1 - s.tric * ti)
            * (1 - s.pli * fx * np.exp(-0.5 * ((uu - 0.965) / 0.095) ** 2) * np.clip(np.cos(an), 0, 1) ** 1.1)
            * (1 - 0.10 * s.pli / 0.3 * fx * np.exp(-0.5 * ((uu - 0.62) / 0.20) ** 2) * np.clip(-np.cos(an), 0, 1))
        )
        ry = ry * gr
        rz = rz * gr
        q = np.radians(vr) * np.clip(sm(uu, -0.05, 0.50) * (1 - sm(uu, 0.80, 1.06)), 0, 1)
        c_, s_ = np.cos(q), np.sin(q)
        yb = s.ya + ry * c_ + rz * s_
        zb = s.za - ry * s_ + rz * c_
        pr_ = np.where(x > 0, s.pron[0], -np.asarray(s.pron[1]))
        tp = sm((a - s.el) / (s.wr - s.el), 0.12, 0.92) * (1 - sm(a, s.wr - 0.022, s.wr + 0.012))
        qp = np.radians(pr_) * tp
        c_, s_ = np.cos(qp), np.sin(qp)
        ry_, rz_ = yb - s.ya, zb - s.za
        yb = s.ya + ry_ * c_ - rz_ * s_
        zb = s.za + ry_ * s_ + rz_ * c_
        w = sm(a, s.wr - 0.005, s.wr + 0.03)
        xb = xb * (1 - w) + (wr2 + s.carr + (a - s.wr) * s.main) * w
        # --- jambes
        kj = lerp_(
            z,
            [0, 0.07, 0.11, 0.20, 0.33, 0.43, s.zk, 0.63, 0.76, 0.90, 1.0],
            [
                s.pied,
                s.pied,
                s.cheville,
                1 + (s.mollet - 1) * 0.55,
                s.mollet,
                1 + (s.mollet - 1) * 0.6,
                s.genou,
                1 + (s.cuisse - 1) * 0.7,
                s.cuisse,
                s.cuisse,
                s.cuisse,
            ],
        ) + G * lerp_(z, [0, 0.1, 0.35, 0.75, 1], [0, 0.03, 0.20, 0.28, 0.20])
        ec = 0.060 * np.clip(kj - 1, -0.3, 1.0) * sm(z, 0.02, 0.75) + 0.025 * np.clip(s.cuisse - 1, 0, 1)
        xj = (
            s.cx
            + (a - s.cx) * np.where(a < s.cx, 1 + (kj - 1) * 0.60, kj)
            + ec
            + (s.hanche - 1) * 0.10 * sm(z, 0.3, 0.9)
        )
        yj = 0.036 + (y - 0.036) * kj
        yj += s.fesse * np.clip((y - 0.06) / 0.06, 0, 1) * g(z, 0.90, 0.07)
        pz = sm(-z, -0.10, -0.06)
        yj = yj * (1 - pz) + (0.05 + (y - 0.05) * s.pied) * pz
        X = xt * T + xb * A + xj * J
        Y_ = yt * T + yb * A + yj * J
        Z_ = zt * T + zb * A + z * J
        # jambes plus longues : étire sous le bassin, remonte tout le reste
        L = (s.jambe - 1) * 0.86
        Z_ += L * sm(z, 0.05, 0.93) * 1.0
        X = X * (1 - H) + a * H
        Y_ = Y_ * (1 - H) + y * H
        if s.greffe:  # l'ancienne tête se replie dans la nouvelle
            q = sm(z, s.zh - 0.035, s.zh + 0.045) * (a < 0.16)
            z0 = s.zh + (s.jambe - 1) * 0.86
            X = X * (1 - q) + a * 0.50 * q
            Y_ = Y_ * (1 - q) + (0.030 + (y - 0.030) * 0.42) * q
            Z_ = np.where(z > s.zh + 0.02, z0 + 0.02 + (Z_ - z0 - 0.02) * 0.55, Z_)
        return np.stack([sg * X, Y_, Z_], 1)


_c = {}


def modele(sexe, rayon=0.022, **k):
    """ouvre le modèle, applique la morphologie ; renvoie A, objet, sommets au repos, triangles, uv, forme"""
    A, b, d = ouvrir(sexe)
    v, t, h = d["v"], d["t"], d["h"]
    f = Forme(sexe, **k)
    if sexe not in _c:
        L0 = Lisse(v, t, 0.008)
        m0 = (
            (1 - sm(np.abs(v[:, 0]), f.wr - 0.04, f.wr + 0.0))
            * (1 - sm(v[:, 2], f.zh - 0.02, f.zh + 0.02) * (np.abs(v[:, 0]) < 0.14))
            * sm(v[:, 2], 0.05, 0.11)
        )  # efface les facettes du maillage d'origine
        vl = v + (L0(v) - v) * m0[:, None] * 0.9
        if f.f:  # buste d'athlète, moins volumineux
            a, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
            p = Lisse(v, t, 0.012)(
                sm(-y, 0.0, 0.05) * sm(z, 1.17, 1.21) * (1 - sm(z, 1.37, 1.43)) * (1 - sm(a, 0.135, 0.165))
            )
            vl = vl + (Lisse(v, t, 0.055)(vl) - vl) * (p * (1 - f.buste))[:, None]
        _c[sexe] = (Lisse(v, t, rayon), Lisse(v, t, 0.004), vl)
    L, Lh, vl = _c[sexe]
    D = L(f(v) - v)
    w = vl + D
    if f.f and f.musc:
        h = h + d["hm"] * f.musc
    ma = (
        (1 - sm(v[:, 2], f.zh - 0.03, f.zh + 0.01) * (np.abs(v[:, 0]) < 0.14))
        * (1 - sm(np.abs(v[:, 0]), f.wr - 0.05, f.wr) * 0.6)
        * (sm(v[:, 2], 0.06, 0.14) * 0.7 + 0.3)
    )
    N2 = normals(w, t)
    kr = 1 + (f.rel - 1) * ma
    hh = h if f.rel <= 1 else h + (Lh(h) * 0.9 + h * 0.1) * (kr - 1)
    hh = h * kr if f.rel <= 1 else hh
    co = (1 - sm(np.abs(v[:, 0]), 0.07, 0.11)) * sm(v[:, 2], f.zn - 0.022, f.zn + 0.012)
    w = w + N2 * (hh * (1 - co))[:, None]
    if "cou" not in _c.setdefault("L", {}).get(sexe, {}):
        _c["L"][sexe] = {"cou": 1}
    q = Lisse(w, t, 0.022)(w)
    w = w + (q - w) * (co * 0.95)[:, None]
    setco(b.data, w)
    os_(A, lambda p: f(p))
    return A, b, w, t, d["uv"], f


def aisselles(v0, v, t, f, r=0.016):
    """referme les creux de peau sous le bras après la pose (v0 : repos, v : posé)"""
    a = np.abs(v0[:, 0])
    d = np.sqrt(
        ((a - (f.sh + f.carr - 0.022)) / 0.050) ** 2
        + ((v0[:, 2] - (f.za - 0.045 + (f.jambe - 1) * 0.86)) / 0.050) ** 2
    )
    m = np.exp(-0.5 * d**4)
    if m.max() < 0.01:
        return v
    q = Lisse(v, t, r)(v)
    return v + (q - v) * (m * 0.85)[:, None]
