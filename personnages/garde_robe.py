"""Tenues par rang : tissus simulés, bandes, ceintures nouées, bottines."""

from tissu import *
from tissu import CINE
from chausse import *
from cheveux import *
from rendu import bgr

RA_ = dict(E="#9AA8CF", D="#4FD18B", C="#35C9FF", B="#6F98FF", A="#B57BFF", S="#FFB52E", SS="#FF6B86", SSS="#F0D9A0")
SO = lambda c, k=0.60, t="#1a1236": mel(
    mel(c, "#000000", 1 - k), t, 0.25
)  # ombre dérivée : plus sombre et tirée vers le violet


def M3(base, om=None, pr=None, **k):
    return dict(c=(base, om or SO(base, 0.68), pr or SO(base, 0.42)), **k)


def ligne_(x, l):
    return np.clip(1 - np.abs(x) / l, 0, 1)


def m_bandes(haut=True):
    """tours de bande : fines lignes obliques"""

    def f(c, r, nl, C):
        a = np.abs(r[:, 0])
        q = a * 62 + r[:, 2] * 16 + np.sin(a * 160) * 0.10
        d = np.abs(((q) % 1) - 0.5) * 2
        l = pas(d, 0.80, 0.93)
        return c + (C[2] * 0.9 - c) * (l * 0.85)[:, None]

    return f


def m_pantalon(col=None, zc=1.045, cuff=None, bas=None):
    """bande latérale, ceinture"""
    k = bgr(col) if col else None

    def f(c, r, nl, C):
        a, y, z = np.abs(r[:, 0]), r[:, 1], r[:, 2]
        if k is not None:
            cx = 0.114
            ang = np.degrees(
                np.arctan2(y - np.interp(z, [0.09, 0.30, 0.55], [0.078, 0.052, 0.036]), np.maximum(a - cx, 1e-4))
            )
            am, la = -36.0, np.interp(z, [0.1, 0.5, 0.9], [12.5, 10.5, 8.5])
            m = (
                (a > cx - 0.02)
                * pas(la - np.abs(ang - am), 0, 1.6)
                * pas(zc - 0.04 - z, 0, 0.004)
                * (1 if cuff is None else pas(z - cuff, 0, 0.004))
            )
            o = np.clip((nl - 0.10) / 0.05 + 0.5, 0, 1)
            s = k * (0.62 + 0.38 * o)[:, None]
            c = c + (s - c) * m[:, None]  # bande visible de face, continue de la taille à la cheville
            e = (
                (a > cx - 0.02)
                * ligne_(np.abs(ang - am) - la, 1.5)
                * pas(zc - 0.04 - z, 0, 0.004)
                * (1 if cuff is None else pas(z - cuff, 0, 0.004))
            )
            c = c + (C[2] - c) * (e * 0.8)[:, None]
        l = ligne_(z - (zc - 0.040), 0.0022)
        c = c + (C[2] - c) * (l * 0.9)[:, None]
        for (xa, za), (xb, zb), sg in (
            ((0.020, 0.905), (0.098, 0.952), 1),
            ((0.016, 0.915), (0.070, 0.985), -1),
            ((0.026, 0.893), (0.110, 0.905), -1),
        ):  # plis qui rayonnent de l'entrejambe
            X_ = r[:, 0] * sg
            ux, uz = xb - xa, zb - za
            L_ = ux * ux + uz * uz
            t_ = np.clip(((X_ - xa) * ux + (z - za) * uz) / L_, 0, 1)
            bo = 0.006 * np.sin(t_ * np.pi)
            dd = np.hypot(X_ - xa - ux * t_ + uz * bo / L_**0.5, z - za - uz * t_ - ux * bo / L_**0.5)
            w_ = 0.0030 * np.sin(np.pi * np.clip(t_ * 0.92 + 0.06, 0, 1)) ** 0.6
            l = np.clip((w_ - dd) / 0.0012 + 0.5, 0, 1) * (y < 0.05) * (w_ > 0.0004)
            c = c + (C[2] - c) * (l * 0.9)[:, None]
        if cuff is None and bas is not None:
            l = ligne_(z - (bas + 0.018), 0.0018)
            c = c + (C[2] - c) * (l * 0.75)[:, None]
        if cuff is not None:
            l = ligne_(z - cuff, 0.0022)
            c = c + (C[2] - c) * (l * 0.9)[:, None]
            cote = (z < cuff) * pas(np.sin(np.arctan2(y - 0.05, a - 0.114) * 22), 0.55, 0.95)
            c = c + (C[1] - c) * (cote * 0.55)[:, None]
        return c

    return f


def trait_pli(c, r, C, segs, larg=0.0026, force=0.85):
    """plis dessinés à la main, attachés au tissu : fuseaux effilés (devant seulement)"""
    for (xa, za), (xb, zb), cb in segs:
        ux, uz = xb - xa, zb - za
        L_ = ux * ux + uz * uz
        t_ = np.clip(((r[:, 0] - xa) * ux + (r[:, 2] - za) * uz) / L_, 0, 1)
        bo = cb * np.sin(t_ * np.pi)
        dd = np.hypot(r[:, 0] - xa - ux * t_ + uz * bo / L_**0.5, r[:, 2] - za - uz * t_ - ux * bo / L_**0.5)
        w_ = larg * np.sin(np.pi * np.clip(t_ * 0.86 + 0.12, 0, 1)) ** 0.7
        l = np.clip((w_ - dd) / 0.0011 + 0.5, 0, 1) * (r[:, 1] < 0.05) * (w_ > 0.0003)
        c = c + (C[2] - c) * (l * force)[:, None]
    return c


def m_ourlet(bords, plis=()):
    def f(c, r, nl, C):
        c = trait_pli(c, r, C, plis)
        for g in bords:
            l = ligne_(g(r), 0.0018)
            c = c + (C[2] - c) * (l * 0.8)[:, None]
        return c

    return f


def m_botte(col_semelle="#F2F0F6", bout=True, lacet="#F2F0F6"):
    k = bgr(col_semelle)
    kl = bgr(lacet or "#ffffff")

    def f(c, r, nl, C):
        x, y, z = r[:, 0], r[:, 1], r[:, 2]
        s = np.clip((y + 0.123) / 0.204, 0, 1)
        zs = np.interp(s, [0, 0.35, 0.7, 1], [0.019, 0.017, 0.019, 0.022])
        o = np.clip((nl - 0.05) / 0.06 + 0.5, 0, 1)
        m = pas(zs - z, -0.0006, 0.0006)
        c = c + (k * (0.66 + 0.34 * o)[:, None] - c) * m[:, None]
        l = ligne_(z - zs, 0.0011)
        c = c + (C[2] * 0.6 - c) * l[:, None]
        if bout:  # bout renforcé
            l = ligne_(y + 0.083 + 0.10 * x * x * 9, 0.0011) * (z > zs)
            c = c + (C[2] * 0.7 - c) * (l * 0.9)[:, None]
        if lacet:
            d = (y + 0.072) / 0.085
            q = (np.abs(x) < 0.013) * (y > -0.074) * (y < 0.02) * (z > zs + 0.012)
            p = q * pas(np.sin(d * 30), 0.35, 0.7)
            c = c + (kl * (0.7 + 0.3 * o)[:, None] - c) * p[:, None]
            e = ligne_(np.abs(x) - 0.0145, 0.0011) * (y > -0.078) * (y < 0.03) * (z > zs + 0.010)
            c = c + (C[2] * 0.7 - c) * (e * 0.9)[:, None]
        return c

    return f


def distance_bord(x, t, f):
    """distance signée au bord f=0, mesurée sur le corps posé (liserés et coutures d'épaisseur constante)"""
    P = []
    s = f[t] > 0
    for a, b, c_ in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):  # le sommet a est seul de son côté
        m = (s[:, a] != s[:, b]) & (s[:, a] != s[:, c_])
        A, B, C_ = x[t[m, a]], x[t[m, b]], x[t[m, c_]]
        fa, fb, fc = f[t[m, a]], f[t[m, b]], f[t[m, c_]]
        p = A + (B - A) * (fa / (fa - fb))[:, None]
        q = A + (C_ - A) * (fa / (fa - fc))[:, None]
        for u in np.linspace(0, 1, 7):
            P.append(p + (q - p) * u)
    d = cKDTree(np.concatenate(P)).query(x, workers=2)[0]
    return np.clip(d, 0, 0.05) * np.sign(f)


def champ_bord(ch, r):
    return ch(r) * (1 - r[:, 3]) + r[:, 4] if r.shape[1] > 4 else ch(r)


class Tenue:
    def __init__(s, sexe, A, f, BV, BT, P):
        s.sexe, s.A, s.f, s.BV, s.BT, s.P = sexe, A, f, BV, BT, P
        s.F = sexe == "Female"
        s.R = []
        s.zn, s.sh, s.el, s.wr = (1.485, 0.152, 0.392, 0.641) if s.F else (1.52, 0.212, 0.463, 0.706)
        s.cx = 0.111 if s.F else 0.114
        s.zc = 1.035 if s.F else 1.045

    def pantalon(s, mat, bas=0.13, ample=0.6, poignet=True, bande=None, long=1.03, haut=None):
        zc = haut or s.zc
        cf = bas + 0.045 if poignet else None
        F = s.F
        s.cache = getattr(s, "cache", []) + [
            (bas + (0.004 if bas < 0.45 else 0.055), zc - 0.030)
        ]  # peau invisible sous le pantalon
        off = lambda q: 0.008 + ample * (
            0.020 * pas(-q[:, 2], -0.98, -0.80) + 0.026 * pas(-q[:, 2], -0.62, -0.30)
        ) * (1 - (pas(-q[:, 2], -(cf + (0.26 if bas < 0.2 else 0.05)), -(cf + 0.004)) if poignet else 0))
        v = Vetement(
            s.sexe, s.f, lambda q: np.minimum.reduce([zc - q[:, 2], q[:, 2] - bas, 0.42 - np.abs(q[:, 0])]), off, 1.0
        )
        fx = lambda q: (q[:, 2] > zc - 0.035) | ((q[:, 2] < cf) if poignet else False)
        CINE["sans_pied"] = True
        v.simule(
            s.A,
            s.BV,
            s.BT,
            fx,
            etire=(1, 1, long),
            ep=lambda q: 0.006 + 0.004 * (q[:, 2] < 0.3),
            pas_=80,
            cb=9e-5 if bas > 0.2 else 2.2e-4,
        )
        CINE["sans_pied"] = False
        d = v.piece("pantalon", "tissu", mat, 0.0, m_pantalon(bande, zc, cf, bas), lisse=0.009)
        d["cut"] = np.minimum(d["cut"], d["rest"][:, 2] - (bas + 0.022)) if 0.25 < bas < 0.40 else d["cut"]
        s.R.append(d)
        return s

    def haut_(s, mat, genre="tshirt", ample=0.6, bas=0.955, bord=None, serre=0.0):
        zn, el, sh, F = s.zn, s.el, s.sh, s.F
        if genre == "tshirt":
            cou = lambda q: np.hypot(q[:, 0], (q[:, 2] - (zn + 0.034)) * 1.18) - 0.078
            ch = lambda q: np.minimum.reduce(
                [
                    q[:, 2] - bas,
                    np.where(q[:, 2] > 1.18, (sh + (el - sh) * 0.62) - np.abs(q[:, 0]), 9),
                    cou(q),
                    zn + 0.05 - q[:, 2],
                ]
            )
            off = lambda q: 0.008 + ample * (
                0.030 * pas(-q[:, 2], -1.36, -1.05) + 0.022 * pas(np.abs(q[:, 0]), sh - 0.03, sh + 0.12)
            )
        elif genre == "debardeur":
            cou = lambda q: np.hypot(q[:, 0] * 0.92, (q[:, 2] - (zn + 0.012)) * 0.88) - 0.108
            man = lambda q: np.where(
                q[:, 2] > 1.20, (sh - 0.030) - np.abs(q[:, 0]) + np.clip(1.36 - q[:, 2], 0, 0.12) * 0.55, 9
            )
            ch = lambda q: np.minimum.reduce([q[:, 2] - bas, man(q), cou(q), zn + 0.03 - q[:, 2]])
            off = lambda q: 0.006 + ample * (0.020 * pas(-q[:, 2], -1.32, -1.05))
        else:  # brassière de sport
            cou = lambda q: np.where(
                q[:, 1] < 0.03,
                np.hypot(q[:, 0] * 1.0, (q[:, 2] - (zn - 0.010)) * 0.92) - 0.100,
                np.hypot(q[:, 0] * 1.0, (q[:, 2] - (zn - 0.010)) * 0.92) - 0.105,
            )
            man = (
                lambda q: (sh - 0.030)
                + 0.050 * (1 - pas(q[:, 2], 1.245, 1.340))
                + 0.16 * (1 - pas(q[:, 2], 1.200, 1.292)) ** 1.5
                - 0.040 * pas(q[:, 1], 0.095, 0.150) * pas(q[:, 2], 1.240, 1.320)
                - np.abs(q[:, 0])
            )
            ch = lambda q: np.minimum.reduce([q[:, 2] - 1.172, man(q), cou(q), zn + 0.03 - q[:, 2]])
            off = lambda q: 0.006 + 0 * q[:, 0]
        v = Vetement(s.sexe, s.f, ch, off, 1.0 if genre != "brassiere" else 0.985, raide=genre == "brassiere")
        ser = genre == "brassiere"
        if genre == "tshirt":
            s.couvre = ch  # peau cachée sous le t-shirt : retirée pour ne pas percer aux aisselles
        fx = (
            (lambda q: cou(q) < 0.010)
            if genre == "tshirt"
            else (
                (lambda q: (q[:, 2] > zn - 0.06) & (np.minimum(cou(q), man(q)) < 0.05))
                if genre == "debardeur"
                else (lambda q: q[:, 2] > 9)
            )
        )
        z1 = s.zc
        BV, BT = s.BV, s.BT
        pa = [q for q in s.R if q["nom"] == "pantalon"]
        if pa and not ser:  # le haut tombe par-dessus le pantalon
            q = pa[0]
            pv = np.stack([q["v"][:, 0], -q["v"][:, 2], q["v"][:, 1]], 1) / 10
            ok = (q["cut"][q["t"]].min(1) > 0) & (q["rest"][q["t"]][:, :, 2].min(1) > 0.70)
            BV = np.concatenate([BV, pv])
            BT = np.concatenate([BT, q["t"][ok] + len(s.BV)])
            hs = np.zeros(len(BV), bool)
            hs[np.unique(BT)] = True
            BV = np.where(hs[:, None], BV, 1e3)
        v.simule(
            s.A,
            BV,
            BT,
            fx,
            etire=(1, 1, 1.05 if not ser else 1.0),
            ep=lambda q: 0.007 + (0.005 * (q[:, 2] < z1 + 0.01) if not ser else 0),
            pas_=80 if not ser else 40,
            cb=2e-5 if not ser else 1e-6,
            ce=2e-7 if not ser else 2e-8,
            g=(0, 0, -9.8) if not ser else (0, 0, -1.0),
            amort=0.965,
        )
        if genre == "tshirt":  # manches : l'ourlet ne se replie pas sur lui-même
            tm = np.concatenate([v.q[:, [0, 1, 2]], v.q[:, [0, 2, 3]]])
            wm = pas(np.abs(v.r[:, 0]), sh - 0.01, sh + 0.06)[:, None] * (v.r[:, 2] > 1.15)[:, None]
            LS = Lisse(v.x, tm, 0.018)
            BNs = normals(s.BV, s.BT)
            ab = cKDTree(s.BV)
            xs = v.x.copy()
            for k_ in range(3):
                xs = xs + wm * (LS(xs) - xs)
                js = ab.query(xs, workers=2)[1]
                dm = ((xs - s.BV[js]) * BNs[js]).sum(1)
                xs = (
                    xs
                    + (
                        (
                            np.clip(0.011 - dm, 0, 0.04) * (dm > -0.05)
                            - (
                                np.clip(dm - 0.015, 0, 0.06)
                                * serre
                                * pas(np.abs(v.r[:, 0]), sh + (el - sh) * 0.18, sh + (el - sh) * 0.45)
                                if serre
                                else 0
                            )
                        )
                        * (wm[:, 0] > 0)
                    )[:, None]
                    * BNs[js]
                )
            v.x = xs
        bo = (
            [lambda q: ch(q) - 0.011]
            if genre != "brassiere"
            else [
                lambda q: champ_bord(ch, q) - 0.007 + 0.02 * pas(q[:, 2], zn - 0.055, zn - 0.030),
                lambda q: q[:, 2] - 1.200,
            ]
        )
        k_ = 0.80 if F else 1.0
        dz_ = -0.035 if F else 0.0
        PL = dict(
            tshirt=[
                ((0.138 * k_, 1.052), (0.080 * k_, 0.992), 0.005),
                ((0.140 * k_, 1.012), (0.108 * k_, 0.975), 0.003),
                ((-0.140 * k_, 1.030), (-0.096 * k_, 0.985), -0.004),
            ],
            debardeur=[
                ((0.140, 1.070), (0.078, 1.018), 0.005),
                ((0.142, 1.040), (0.100, 0.990), 0.004),
                ((-0.142, 1.056), (-0.090, 1.000), -0.005),
            ],
        ).get(genre, ())
        mo = m_ourlet(bo, PL)
        if bord:
            kb = bgr(bord)
            mo0 = mo

            def mo(c, r, nl, C):
                c = mo0(c, r, nl, C)
                m = pas(0.010 - champ_bord(ch, r), 0, 0.001)
                o = np.clip((nl - 0.10) / 0.05 + 0.5, 0, 1)
                return c + (kb * (0.62 + 0.38 * o)[:, None] - c) * m[:, None]

        d = v.piece(genre, "tissu", mat, 0.0, mo, lisse=0.008 if not ser else 0.011)
        if ser:  # emmanchures : le bord est redessiné sur le corps posé, sans vagues à l'aisselle
            L_ = Lisse(d["v"] / 10, d["t"], 0.028)
            c0 = np.clip(d["cut"], -0.03, 0.03)
            c1 = L_(L_(c0[:, None]))[:, 0]
            rx, rz = np.abs(d["rest"][:, 0]), d["rest"][:, 2]
            w_ = pas(rx, 0.080, 0.105) * (1 - pas(rz, 1.325, 1.365)) * pas(rz, 1.195, 1.225)
            cf = c0 + (c1 - c0) * w_
            F_ = distance_bord(d["v"] / 10, d["t"], cf)
            d["cut"] = c0 + (F_ - c0) * w_
            d["rest"] = np.c_[d["rest"], w_, F_ * w_]
            nz = normals(d["v"], d["t"])[:, 2]
            d["cut"] = np.minimum(
                d["cut"], np.where(rz > 1.37, nz * 0.03, 9.0)
            )  # la bretelle s'arrête sur la crête de l'épaule
        s.R.append(d)
        return s

    def anneau(s, nom, mat, ch, off, motif=None, genre="tissu", lisse=0.003):
        """pièce ajustée, sans simulation : bandes, bracelets, ceinture"""
        v = Vetement(s.sexe, s.f, ch, lambda q: np.zeros(len(q)), 1.0)
        x = pose_tissu(s.A, v.t0, v.W, v.G)
        BV, BT = s.BV, s.BT
        pa = [q for q in s.R if q["nom"] == "pantalon"]
        if nom == "ceinture" and pa:  # la ceinture serre par-dessus le pantalon
            q = pa[0]
            pv = np.stack([q["v"][:, 0], -q["v"][:, 2], q["v"][:, 1]], 1) / 10
            ok = (q["cut"][q["t"]].min(1) > 0) & (q["rest"][q["t"]][:, :, 2].min(1) > 0.80)
            BT = np.concatenate([BT, q["t"][ok] + len(BV)])
            BV = np.concatenate([BV, pv])
            hs = np.zeros(len(BV), bool)
            hs[np.unique(BT)] = True
            BV = np.where(hs[:, None], BV, 1e3)
        BN = normals(BV, BT)
        T = cKDTree(BV)
        o = off(v.r) * (1.0 if not (nom == "ceinture" and pa) else 0.62)
        t = np.concatenate([v.q[:, [0, 1, 2]], v.q[:, [0, 2, 3]]])
        L = Lisse(x, t, 0.012)
        for j in range(4):
            i = T.query(x)[1]
            d = ((x - BV[i]) * BN[i]).sum(1)
            x = x + np.clip(o - d, 0, None)[:, None] * BN[i]
            x = L(x) if j < 3 else x
        v.x = x
        s.R.append(v.piece(nom, genre, mat, 0.0, motif, lisse=lisse))
        return s

    def manchon(
        s,
        nom,
        mat,
        K,
        C,
        P,
        e1,
        t0,
        t1,
        ep,
        motif,
        genre="tissu",
        profil=None,
        nt=24,
        na=112,
        harm=4,
        pas_=0.010,
        marge=0.8,
        garder=None,
        effile=False,
    ):
        """bande nette autour d'un membre : sections mesurées sur les points P, lissées, bords droits perpendiculaires à l'axe K -> C"""
        from scipy.ndimage import gaussian_filter1d

        ax = C - K
        L = np.linalg.norm(ax)
        ax = ax / L
        e1 = np.array([0, -1.0, 0.0]) if abs(ax[1]) < 0.93 else np.array([0, 0, 1.0])
        e1 = e1 - ax * (e1 @ ax)
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(ax, e1)
        q = P - K
        a = q @ ax
        th = np.arctan2(q @ e2, q @ e1)
        r = np.hypot(q @ e1, q @ e2)
        ts = np.linspace(t0, t1, nt)
        R = np.zeros((nt, na))
        B = np.linspace(-np.pi, np.pi, 73)
        bc = (B[:-1] + B[1:]) / 2
        tb = np.linspace(-np.pi, np.pi, na)
        M = []
        for n_, t in enumerate(ts):
            m = np.abs(a - t * L) < pas_
            ib = np.clip(np.digitize(th[m], B) - 1, 0, 71)
            v = np.full(72, np.nan)
            rm = r[m]
            if m.sum() < 30:
                M.append(None)
                continue
            for b in range(72):
                z = rm[ib == b]
                if len(z):
                    v[b] = np.percentile(z, 92)
            ok = ~np.isnan(v)
            v = np.interp(bc, np.r_[bc[ok] - 2 * np.pi, bc[ok], bc[ok] + 2 * np.pi], np.tile(v[ok], 3))
            F = np.fft.rfft(v)
            F[harm + 1 :] = 0
            w = np.fft.irfft(F, 72)
            w = w + marge * max(0.0, np.percentile(v - w, 98))
            M.append(np.interp(tb, np.r_[bc - 2 * np.pi, bc, bc + 2 * np.pi], np.tile(w, 3)))
        ok = [n_ for n_ in range(nt) if M[n_] is not None]
        R = np.stack([M[min(ok, key=lambda z: abs(z - n_))] for n_ in range(nt)])
        R = gaussian_filter1d(R, 2.2, axis=0, mode="nearest")
        if effile:
            rm_ = R.mean(1)
            R = R * (np.minimum.accumulate(rm_) / rm_)[:, None]  # se resserre vers le poignet
        u = np.linspace(0, 1, nt)
        pr = np.ones((nt, na)) if profil is None else profil(u[:, None], (tb / (2 * np.pi) + 0.5)[None])
        R2 = R + ep * pr
        St = [(ts[0], R[0] - 0.004)] + [(ts[n_], R2[n_]) for n_ in range(nt)] + [(ts[-1], R[-1] - 0.004)]
        us = np.r_[0, u, 1]
        V = np.concatenate(
            [
                K + ax * (t * L) + (e1[None] * np.cos(tb)[:, None] + e2[None] * np.sin(tb)[:, None]) * rr[:, None]
                for t, rr in St
            ]
        )
        m = len(St)
        x = np.arange(m * na).reshape(m, na)
        f = np.stack([x[:-1, :-1], x[:-1, 1:], x[1:, 1:], x[1:, :-1]], -1).reshape(-1, 4)
        T = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])
        n1 = normals(V, T)
        c = V - K
        c = c - ax * (c @ ax)[:, None]
        if (n1 * c).sum() < 0:
            T = T[:, ::-1]
        rest = np.stack([np.repeat(us, na), np.tile(tb / (2 * np.pi) + 0.5, m), np.repeat([z[0] for z in St], na)], 1)
        d = dict(nom=nom, genre=genre, mat=mat, v=Y(V), t=T, rest=rest, cut=None, motif=motif)
        s.R.append(d)
        return (
            V,
            rest,
            dict(e1=e1, e2=e2, ax=ax, L=L, tb=tb, ts=np.array([z[0] for z in St]), R=np.array([z[1] for z in St])),
        )

    def _avant(s, z):
        """points de peau de l'avant-bras et repère du membre"""
        from chair import poids

        k = CINE["K"][z]
        W, G = poids(s.sexe)
        m = (W[:, G.index("lowerarm_" + z)] > 0.5) & (
            ((s.BV - k["K"]) @ (k["C"] - k["K"])) / np.sum((k["C"] - k["K"]) ** 2) < 0.965
        )
        return k["K"], k["C"], s.BV[m], k["Rf"] @ k["h0"]

    def bandes(s, mat, de=0.35, a=0.965, cote=0, main=False):
        for z, q in (("l", 1), ("r", -1)):
            if cote and q != cote:
                continue
            K, C, P, e1 = s._avant(z)
            a_ = a
            a = float(np.interp(abs(CINE["K"][z]["w"]["flex"]), [28, 60], [a_, 0.835]))
            n = max(3.0, round(np.linalg.norm(C - K) * (a - de) / 0.0150))

            def mo(c, r, nl, C_, n=n):
                f = (r[:, 0] * n + r[:, 1] + 0.06 * np.sin(r[:, 1] * 12.6)) % 1
                l = pas(np.abs(f - 0.5) * 2, 0.86, 0.96) * (r[:, 0] > 0.015) * (r[:, 0] < 0.985)
                o = pas(f, 0.70, 0.88)
                c = c + (C_[1] - c) * (o * 0.40)[:, None]
                return c + (C_[2] * 0.9 - c) * (l * 0.85)[:, None]

            s.manchon(
                "bandes",
                mat,
                K,
                C,
                P,
                e1,
                de,
                a,
                0.0050,
                mo,
                profil=lambda u, t, n=n: 1 + 0.30 * (((u * n + t) % 1) - 0.5),
                nt=30,
                effile=True,
                marge=0.45,
            )
            a = a_
        return s

    def bracelet(s, mat, cote=0, l=0.045, ep=0.012, de=None):
        for z, q in (("l", 1), ("r", -1)):
            if cote and q != cote:
                continue
            K, C, P, e1 = s._avant(z)
            L = np.linalg.norm(C - K)
            t1 = (
                float(np.interp(abs(CINE["K"][z]["w"]["flex"]), [28, 60], [0.985, 0.870]))
                if de is None
                else (de - s.el) / (s.wr - s.el) + l / L * 0.5
            )
            t0 = t1 - l / L

            def mo(c, r, nl, C_):
                e = np.maximum(ligne_(r[:, 0] - 0.16, 0.030), ligne_(r[:, 0] - 0.84, 0.030))
                return c + (C_[2] - c) * (e * 0.85)[:, None]

            s.manchon(
                "bracelets",
                mat,
                K,
                C,
                P,
                e1,
                t0,
                t1,
                ep,
                mo,
                genre="metal",
                effile=True,
                marge=0.6,
                profil=lambda u, t: 0.45 + 0.55 * np.sqrt(np.clip(1 - (2 * u - 1) ** 2, 0, 1)),
                nt=12,
            )
        return s

    def ceinture(s, mat, larg=0.075, ep=0.012, pans=True, long=1.0, vent=1.0):
        """ceinture de tissu : tour net par-dessus le pantalon, plis horizontaux, nœud et pans"""
        pa = [q for q in s.R if q["nom"] == "pantalon"][0]
        pv = np.stack([pa["v"][:, 0], -pa["v"][:, 2], pa["v"][:, 1]], 1) / 10
        m = (pa["cut"] > 0) & (pa["rest"][:, 2] > s.zc - 0.030)
        c = pv[m].mean(0)
        n = np.linalg.svd(pv[m] - c, full_matrices=False)[2][2]
        n *= np.sign(n[2])
        D = s.A.data.bones
        p = s.A.pose.bones
        M = np.array(p["pelvis"].matrix @ D["pelvis"].matrix_local.inverted())
        hi = c + n * 0.026
        lo = hi - n * larg  # plan de la taille du pantalon
        from chair import poids

        W, G = poids(s.sexe)
        tr = W[:, [i for i, x in enumerate(G) if x[:5] in ("pelvi", "spine", "thigh")]].sum(1) > 0.8
        pts = s.BV[
            tr & (np.linalg.norm(np.cross(s.BV - lo, n), axis=1) < 0.30) & (np.abs((s.BV - lo) @ n - larg / 2) < larg)
        ]

        def mo(c, r, nl, C):
            z, a = r[:, 0], r[:, 1] * 2 * np.pi
            q = z * 3.1 + 0.30 * np.sin(a * 3 + 0.6) + 0.10 * np.sin(a * 8)
            d = np.abs((q % 1) - 0.5) * 2
            l = pas(d, 0.87, 0.97) * (z > 0.07) * (z < 0.93)
            o = pas((q % 1), 0.62, 0.9)
            c = c + (C[1] - c) * (o * 0.28)[:, None]
            return c + (C[2] - c) * (l * 0.72)[:, None]

        V, r, MA = s.manchon(
            "ceinture",
            mat,
            lo,
            hi,
            pts,
            M[:3, :3] @ np.array([1.0, 0, 0]),
            0.0,
            1.0,
            ep,
            mo,
            profil=lambda u, t: 0.62 + 0.38 * np.sqrt(np.clip(1 - (2 * u - 1) ** 4, 0, 1)),
            nt=16,
            harm=7,
            pas_=0.012,
            marge=0.5,
        )
        # le pantalon passe sous la ceinture et ressort en dessous
        from scipy.interpolate import RegularGridInterpolator as RGI

        e1, e2 = MA["e1"], MA["e2"]
        zs = MA["ts"][1:-1] * larg
        RI = RGI((zs, MA["tb"]), MA["R"][1:-1], bounds_error=False, fill_value=None)
        q = pv - lo
        a = q @ n
        t = np.arctan2(q @ e2, q @ e1)
        rr = np.hypot(q @ e1, q @ e2)
        rm = (
            RI(np.stack([np.clip(a, zs[0], zs[-1]), np.clip(t, -np.pi, np.pi)], 1))
            - 0.0045
            + 0.9 * np.clip(-a, 0, 0.12)
        )
        k = (a > -0.10) & (a < larg + 0.05) & (rr < 0.30) & (rr > rm)
        f_ = np.where(k, rm / np.maximum(rr, 1e-6), 1.0)
        w = pas(a, -0.10, -0.05)
        f_ = 1 + (f_ - 1) * w
        pv = lo + n * a[:, None] + (e1 * np.cos(t)[:, None] + e2 * np.sin(t)[:, None]) * (rr * f_)[:, None]
        BN = normals(s.BV, s.BT)
        z = k & (a < -0.012)
        i = cKDTree(s.BV).query(pv[z])[1]
        dd = ((pv[z] - s.BV[i]) * BN[i]).sum(1)
        pv[z] += np.clip(0.0045 - dd, 0, 0.03)[:, None] * BN[i]
        pt = pa["t"]
        Lp = Lisse(pv, pt, 0.010)
        sv = Lp(pv)
        w = pas(a, -0.13, -0.09) * (1 - pas(a, -0.012, -0.002))
        pv = pv + (sv - pv) * w[:, None]
        pa["v"] = Y(pv)
        if pans:
            c = (lo + hi) / 2
            loc = V - c
            k = np.argmin(np.hypot(loc[:, 0] - 0.075, (loc @ n)) + (loc[:, 1] > 0.0) * 9)
            o = Y(V[k][None])[0] + np.array([0, 0, 0.12])
            s.noeud(o, mat, long, vent)
        return s

    def noeud(s, o, mat, long, vent):
        """nœud plat et deux longs pans soulevés par le vent, ondulés et effilés"""
        V = []
        T_ = []
        Rr = []
        n0 = 0
        for i, (L, am, ph, d, wd, tw0) in enumerate(
            ((9.6, 1.0, 0.2, (1.0, -0.30, -0.30), 1.02, 0.5), (7.6, 1.15, 2.1, (0.72, -0.95, 0.25), 0.92, -0.4))
        ):
            n, m = 90, 15
            u = np.linspace(0, 1, n)
            d = np.array(d, float) * [vent, 1, 1]
            d /= np.linalg.norm(d)
            up = np.array([-d[1], d[0], 0.0]) * np.sign(d[0] or 1)
            up /= np.linalg.norm(up)
            C = (
                o
                + L * long * d * (u * (1 - 0.08 * u))[:, None]
                + up
                * (am * np.sin(u * 8.2 + ph) * u**0.8 * 0.62 - am * np.sin(ph) * 0.0 - 1.5 * u * (1 - u))[:, None]
                + np.array([0, 0, 1.0]) * (am * 0.8 * np.cos(u * 7.0 + ph) * u)[:, None]
            )
            if s.R and any(
                q["nom"] == "pantalon" for q in s.R
            ):  # les pans passent devant la jambe, jamais au travers
                q = [q for q in s.R if q["nom"] == "pantalon"][0]
                NV = normals(q["v"], q["t"])
                K = cKDTree(q["v"])
                C0 = C.copy()
                for _k in range(6):
                    j = K.query(C)[1]
                    dd = ((C - q["v"][j]) * NV[j]).sum(1)
                    ou = np.clip(0.45 * pas(u, 0.04, 0.2) - dd, 0, 1.2) * (
                        np.linalg.norm(C - q["v"][j], axis=1) < 1.6
                    )
                    C = C + NV[j] * ou[:, None] * np.array([0.25, 0.1, 1.0])
                    k9 = np.exp(-0.5 * (np.arange(-9, 10) / 4.0) ** 2)
                    k9 /= k9.sum()
                    P9 = np.pad(C - C0, ((9, 9), (0, 0)), "edge")
                    C = (
                        C0
                        + np.stack([np.convolve(P9[:, z], k9, "valid") for z in range(3)], 1)
                        * pas(u, 0, 0.06)[:, None]
                    )
            tg = unit(np.gradient(C, axis=0))
            la = unit(np.cross(tg, np.array([0.30, 0.10, 1.0])))
            nn = np.cross(tg, la)
            tw = (tw0 + 1.05 * np.sin(u * 7.2 + ph * 1.7) * (0.25 + u)) * (1 - pas(u, 0.80, 0.97))
            la2 = la * np.cos(tw)[:, None] + nn * np.sin(tw)[:, None]
            w = wd * (0.34 + 0.66 * pas(u, 0, 0.30)) * (1 + 0.10 * np.sin(u * 9 + ph))
            t = np.linspace(-0.5, 0.5, m)
            bo = 0.10 * np.sin(t * 7.5 + ph)[None, :] * (0.3 + u[:, None]) + 0.05 * np.cos(t * 15)[None, :] * (
                1 - u[:, None]
            )
            N_ = np.cross(tg, la2)
            X = C[:, None] + la2[:, None] * t[None, :, None] * w[:, None, None] + N_[:, None] * bo[..., None]
            e = (t + 0.5) * 0.9
            X[-14:] += (
                tg[-14:, None] * ((e - 0.45) * np.linspace(0, 1, 14)[:, None])[..., None] * wd * 1.1
            )  # bout coupé en biais
            V.append(X.reshape(-1, 3))
            a = np.arange(n * m).reshape(n, m)
            q = np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], -1).reshape(-1, 4)
            T_.append(np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) + n0)
            Rr.append(np.stack([np.tile(t, n), u.repeat(m), np.full(n * m, i)], 1))
            n0 += n * m

        def mo(c, r, nl, C):
            e = ligne_(np.abs(r[:, 0]) - 0.405, 0.020)
            return c + (C[2] - c) * (e * 0.75)[:, None]

        s.R.append(
            dict(
                nom="pans",
                genre="tissu",
                mat=dict(mat, rn=3.0, loc=0, seuil=0.22),
                v=np.concatenate(V),
                t=np.concatenate(T_),
                rest=(R_ := np.concatenate(Rr)),
                cut=1
                - np.hypot(
                    np.clip((np.abs(R_[:, 0]) - 0.27) / 0.23, 0, None), np.clip((R_[:, 1] - 0.968) / 0.032, 0, None)
                ),
                motif=mo,
            )
        )  # coins arrondis

        # nœud : bande serrée en travers de la ceinture + deux petites coques
        def coque(R0, ax, ay, az, rot, cx, cy, cz, k=0.0):
            a, b = np.meshgrid(np.linspace(0, 2 * np.pi, 41), np.linspace(0, np.pi, 21))
            sp_ = lambda v, p: np.sign(v) * np.abs(v) ** p
            x = sp_(np.cos(a), 0.8) * np.sin(b) ** 0.7 * ax
            y = np.cos(b) * ay * (1 + k * np.cos(a))
            z = sp_(np.sin(a), 0.9) * np.sin(b) ** 0.7 * az
            c, q = math.cos(rot), math.sin(rot)
            X = np.stack([x * c - y * q, x * q + y * c, z], -1) + R0 + [cx, cy, cz]
            g = np.arange(a.size).reshape(a.shape)
            f = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4)
            return (
                X.reshape(-1, 3),
                np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]),
                np.stack([(x / ax).ravel(), (y / ay).ravel(), (z / az).ravel()], 1),
            )

        for nm, ar in (
            ("coque1", (0.60, 0.27, 0.17, 0.42, -0.44, 0.10, -0.02, 0.0)),
            ("coque2", (0.50, 0.24, 0.16, -0.50, 0.42, 0.12, -0.02, 0.0)),
            ("noeud", (0.25, 0.44, 0.24, 0.20, 0, 0, 0.10, 0)),
        ):
            X, t, r = coque(o, *ar[:3], ar[3], *ar[4:7])

            def mo2(c, r, nl, C, nm=nm):
                l = (
                    ligne_(np.abs(((r[:, 1] * 1.1 + 0.25 * r[:, 0] * r[:, 0]) * 2.2) % 1 - 0.5) - 0.0, 0.07)
                    * (np.abs(r[:, 1]) < 0.8)
                    if nm == "noeud"
                    else ligne_(r[:, 1] - 0.25 * np.sin(r[:, 0] * 2), 0.05) * (np.abs(r[:, 0]) < 0.75)
                )
                return c + (C[2] - c) * (l * 0.7)[:, None]

            s.R.append(
                dict(nom="noeud", genre="tissu", mat=dict(mat, rn=2.0, loc=0), v=X, t=t, rest=r, cut=None, motif=mo2)
            )

    def bottines(s, mat, leve=None, semelle="#F2F0F6", lacet="#F2F0F6", tige=None, bout=True, revers=None):
        s.R.append(
            chausses(s.A, s.P, s.f, mat, leve=leve, motif=m_botte(semelle, bout, lacet), haut=0.103 if tige else None)
        )
        if tige:  # tige de botte : cuir souple, deux ou trois plis
            s.cache = getattr(s, "cache", []) + [(-9.0, tige + 0.035)]
            v = Vetement(
                s.sexe,
                s.f,
                lambda q: np.minimum(
                    tige - q[:, 2] + 0.012 * np.sin(np.arctan2(q[:, 1] - 0.04, np.abs(q[:, 0]) - s.cx)),
                    q[:, 2] - 0.070,
                ),
                lambda q: 0.010
                + 0.010 * pas(q[:, 2], tige - 0.10, tige)
                + 0.016 * pas(-q[:, 2], -0.17, -0.12)
                - 0.036 * pas(-q[:, 2], -0.112, -0.080),
                1.0,
            )
            v.simule(
                s.A,
                s.BV,
                s.BT,
                lambda q: q[:, 2] < 0.135,
                etire=(1, 1, 1.10),
                ep=lambda q: 0.011 + 0.016 * pas(-q[:, 2], -0.17, -0.12) - 0.036 * pas(-q[:, 2], -0.112, -0.080),
                pas_=50,
                cb=1e-6,
                g=(0, 0, -14.0),
            )

            def mo(c, r, nl, C):
                z = r[:, 2]
                l = ligne_(z - (tige - 0.022), 0.0022)
                return c + (C[2] - c) * (l * 0.9)[:, None]

            s.R.append(v.piece("tige", "cuir", mat, 0.0, mo, lisse=0.004))
            if revers:
                tg = s.R[-1]
                tv = np.stack([tg["v"][:, 0], -tg["v"][:, 2], tg["v"][:, 1]], 1) / 10
                k0 = CINE["K"]
                for z, q in (("l", 1), ("r", -1)):
                    m = (tg["rest"][:, 0] * q > 0) & (tg["cut"] > 0)
                    k = k0["j" + z]
                    L = np.linalg.norm(k["C"] - k["K"])
                    zK, zC = k["K0"][2], k["C0"][2]
                    h_ = lambda z_: (zK - (z_ + (s.f.jambe - 1) * 0.86 * pas(np.array(z_), 0.05, 0.93))) / (zK - zC)
                    t0, t1 = float(h_(tige + 0.006)), float(h_(tige - 0.026))

                    def m2(c, r, nl, C):
                        l = np.maximum(ligne_(r[:, 0] - 0.14, 0.028), ligne_(r[:, 0] - 0.86, 0.028))
                        return c + (C[2] - c) * (l * 0.8)[:, None]

                    s.manchon(
                        "bride",
                        revers,
                        k["K"],
                        k["C"],
                        tv[m],
                        k["Rf"] @ k["h0"],
                        t0,
                        t1,
                        0.0075,
                        m2,
                        genre="metal",
                        profil=lambda u, t: 0.5 + 0.5 * np.sqrt(np.clip(1 - (2 * u - 1) ** 2, 0, 1)),
                        nt=10,
                        marge=0.9,
                        pas_=0.012,
                    )
        return s
