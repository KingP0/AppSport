"""Mèches : guides 3D de l'expert (racine sur le crâne, pointe, soulèvement) -> rubans face caméra, avec coordonnées (u travers, v longueur) pour l'encrage."""

from visage import *

C_ = np.array([0, -318, -30.0])
RA = np.array([172, 186, 200.0])


def _dir(az, e):
    a, e = math.radians(az), math.radians(e)
    return np.array([math.cos(e) * math.sin(a), -math.sin(e), math.cos(e) * math.cos(a)])


def guides(L, vol=1.0, long=1.0, sexe="Male", seed=1, miroir=False, kw=1.0, recul=0.0):
    """repère dessin -> courbes (n,3) + largeur"""
    G = []
    for i, l in enumerate(L):
        az, e, t, lift, w = l[:5]
        o = l[5] if len(l) > 5 else {}
        n = _dir(az, e)
        r = C_ + RA * o.get("k", 1.03) * n
        if recul and e >= 78:
            q = (r - C_ - [0, 0, recul]) / RA
            n = q / np.linalg.norm(q)
            r = C_ + RA * o.get("k", 1.03) * n  # épi derrière le sommet du crâne
        t = np.array(t, float)
        t = C_ + (t - C_) * np.where(np.array([1, 1, 1]) > 0, vol, 1)
        D = np.linalg.norm(t - r)
        if long != 1 and t[1] > -150:
            t[1] = -150 + (t[1] + 150) * long
        d = np.array(o["d"], float) if "d" in o else t - r
        d /= np.linalg.norm(d)
        c1 = r + n * lift * 1.25 * vol + (t - r) * 0.18
        c2 = t - d * D * o.get("e", 0.38)
        u = np.linspace(0, 1, 25)[:, None]
        P = (1 - u) ** 3 * r + 3 * u * (1 - u) ** 2 * c1 + 3 * u * u * (1 - u) * c2 + u**3 * t
        if o.get("t"):  # part de l'épi : la mèche suit le crâne avant de tomber
            q = (P - C_) / RA
            m = np.linalg.norm(q, axis=1)
            k = np.where(m < 1.05, 1.05 / np.maximum(m, 1e-6), 1)
            P = C_ + (P - C_) * k[:, None]
        else:
            q = (P - C_) / RA
            m = np.linalg.norm(q, axis=1)
            k = np.where(m < 1.0, 1.0 / np.maximum(m, 1e-6), 1)
            P = C_ + (P - C_) * k[:, None]
        if miroir:
            P = P * [-1, 1, 1]
        G.append(dict(P=P, w=w * kw * o.get("kw", 1), r0=o.get("r0", 1), hl=o.get("hl"), nu=o.get("nu", 0), o=o))
    return G


def vers_tete(P, sexe):
    u = U[sexe]
    return np.stack([P[..., 0] * u, -(P[..., 2] + 42) * u, -P[..., 1] * u + ZM[sexe]], -1)


def rubans(G, sexe, monde, cam, nu_=9):
    """monde : fonction tête (repère os de tête) -> moteur ; rubans perpendiculaires à la vue"""
    V = []
    T = []
    UV = []
    LK = []
    MT = []
    o = 0
    for i, g in enumerate(G):
        X = monde(vers_tete(g["P"], sexe))
        n = len(X)
        tg = np.gradient(X, axis=0)
        vu = unit(cam.pos - X)
        la = unit(np.cross(tg, vu))
        s = np.linspace(0, 1, n)
        pr = 1 - s**2.1
        # base : arrondie si la mèche sort de la masse, sinon pleine largeur
        pr = np.where(s < 0.18, g["r0"] + (pr - g["r0"]) * (s / 0.18) ** 0.8, pr) if g["r0"] < 1 else pr
        ech = U[sexe] * 10 * monde.ech
        w = g["w"] * ech * pr / 2
        t = np.linspace(-1, 1, nu_)
        # sens : u=1 du côté opposé à la lumière (droite, bas)
        c = np.array([0.75, -0.65])
        R = cam.R
        d2 = la @ R.T
        sg = np.sign((d2[:, 0] * c[0] + d2[:, 1] * c[1]).mean()) or 1
        P = (
            X[:, None]
            + la[:, None] * (t * sg)[None, :, None] * w[:, None, None]
            + vu[:, None] * ((1 - t**2) * 0.30)[None, :, None] * w[:, None, None]
        )
        V.append(P.reshape(-1, 3))
        a = np.arange(n * nu_).reshape(n, nu_)
        q = np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], -1).reshape(-1, 4)
        T.append(np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) + o)
        uv = np.stack(np.meshgrid(s, (t + 1) / 2, indexing="ij"), -1).reshape(-1, 2)
        UV.append(uv)
        LK.append(np.full(n * nu_, i))
        h = g["hl"] or (-1, -1)
        MT.append(np.tile([h[0], h[1], g["w"], g["nu"]], (n * nu_, 1)))
        o += n * nu_
    return dict(
        v=np.concatenate(V),
        t=np.concatenate(T),
        uvl=np.concatenate(UV).astype(np.float32),
        lock=np.concatenate(LK),
        meta=np.concatenate(MT).astype(np.float32),
    )
