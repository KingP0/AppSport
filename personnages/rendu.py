"""Rendu « celluloïd » : aplats nets, traits fins effilés et colorés, reflets, contre-jour. Tout est calculé en grand puis réduit."""

from noyau import *
from skimage.morphology import skeletonize
from skimage.measure import label
import sys
from encre2d import tracer, lissepoly, trait


def bgr(h):
    return hexa(h)


def melc(a, b, t):
    return a + (b - a) * t


def marche(x, a, l):
    """seuil adouci sur l pixels environ"""
    return np.clip((x - a) / l + 0.5, 0, 1)


def propre(m, amin, zone=None):
    """retire îlots et trous plus petits que amin pixels (zone : les trous s'arrêtent au bord de la pièce)"""
    b = (m > 0.5).astype(np.uint8)
    for v in (1, 0):
        n, L, st, _ = cv2.connectedComponentsWithStats(
            ((b == v) & (zone if zone is not None else True)).astype(np.uint8), connectivity=4
        )
        pt = np.flatnonzero(st[:, cv2.CC_STAT_AREA] < amin)
        pt = pt[pt > 0]
        if len(pt):
            b[np.isin(L, pt)] = 1 - v
    return b


def lisse_masque(m, s, zone=None):
    """arrondit un masque binaire et l'antialiase ; zone : ne pas baver hors de la pièce"""
    f = flou(m.astype(np.float32), s)
    if zone is not None:
        f = f / np.maximum(flou(zone.astype(np.float32), s), 0.25)
    return np.clip((f - 0.5) * max(2.2, 1.6 * s) + 0.5, 0, 1)


def aux_points(im, x, y, w=4096):
    """valeurs de l'image aux points (x, y), par paquets : OpenCV limite la largeur des listes"""
    n = len(x)
    h = -(-n // w)
    p = h * w - n
    x = np.pad(np.asarray(x, np.float32), (0, p)).reshape(h, w)
    y = np.pad(np.asarray(y, np.float32), (0, p)).reshape(h, w)
    return cv2.remap(im, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).ravel()[:n]


class Dessin:
    def __init__(s, cam, pieces, lum=(-0.55, 0.80, 0.62), W=None):
        s.cam = cam
        s.P = pieces
        s.b = Tampon(cam, pieces)
        b = s.b
        s.H, s.W = b.H, b.W
        s.ech = cam.H / 1500.0
        s.mm = cam.f * cam.H / np.median(b.z) / 100.0
        N = np.concatenate([p["n"] if p.get("n") is not None else normals(p["v"], p["t"]) for p in pieces])
        s.N = N
        n = unit(b.att(N))
        P = b.att(b.V)
        v = unit(cam.pos.astype(np.float32) - P)
        nv = (n * v).sum(1)
        dos = nv < 0
        n[dos] *= -1
        s.n = n
        s.pos = P
        s.vue = v
        s.nv = np.abs(nv)
        s.dos = dos
        s.L = norm(lum).astype(np.float32)
        s.seuilp = 0.14
        s.pid = np.full(s.H * s.W, -1, np.int16)
        s.pid[b.idx] = b.pid
        s.pid = s.pid.reshape(s.H, s.W)
        gr = np.array([0 if p["genre"] in ("peau", "visage") else i + 1 for i, p in enumerate(pieces)] + [-1])
        nm = [p["nom"] for p in pieces]
        s.botte = np.zeros(len(pieces) + 1, bool)
        if "tige" in nm and "bottes" in nm:
            gr[nm.index("tige")] = gr[nm.index("bottes")]
            s.botte[[nm.index("tige"), nm.index("bottes")]] = True  # botte : tige et pied d'un seul tenant
        s.grp = gr[s.pid]  # peau du corps et de la tête : une seule surface
        s.lock = np.zeros(s.H * s.W, np.int32)
        for i, p in enumerate(pieces):
            if p.get("lock") is not None:
                m = b.pid == i
                s.lock[b.idx[m]] = p["lock"][p["t"][b.tri[m] - b.dt[i], 0]] + 1
        s.lock = s.lock.reshape(s.H, s.W)
        tr = (s.pid < 0).astype(np.uint8)
        n_, Lb, st, _ = cv2.connectedComponentsWithStats(tr, connectivity=4)
        pt = np.flatnonzero(st[:, cv2.CC_STAT_AREA] < int(95 * s.ech * s.ech))
        pt = pt[pt > 0]
        if len(pt):
            hb = np.isin(Lb, pt) & (tr > 0)
            k = [i for i, p in enumerate(pieces) if p["genre"] == "peau"]
            nz = (
                cv2.dilate(np.where(s.pid == (k[0] if k else -5), 1, 0).astype(np.uint8), np.ones((5, 5), np.uint8))
                > 0
            )
            hb &= cv2.dilate((hb & nz).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
            if k and hb.any():
                s.pid[hb] = k[0]
                zz = cv2.dilate(np.where(s.b.Z < 900, s.b.Z, 0).astype(np.float32), np.ones((15, 15), np.uint8))
                s.b.Z = np.where(hb, zz, s.b.Z).astype(np.float32)
                s.grp = gr[s.pid]
        s.sh = shadow(b.V, b.T, P.astype(float), n.astype(float), s.L.astype(float), 2600, 0.10, 0.06, b.C).astype(
            np.float32
        )
        s._ao()

    def _ao(s, q=4, k=26, r=700):
        """occlusion : calculée au quart de la taille, suffisante pour des aplats"""
        b = s.b
        ii = np.zeros((s.H, s.W), np.int64) - 1
        ii.ravel()[b.idx] = np.arange(len(b.idx))
        sub = ii[q // 2 :: q, q // 2 :: q]
        ok = sub >= 0
        j = sub[ok]
        P = s.pos[j].astype(float)
        N = s.n[j].astype(float)
        a = np.zeros(len(j))
        w = np.zeros(len(j))
        K = np.arange(k) + 0.5
        ph = np.arccos(1 - 2 * K / k)
        th = math.pi * (1 + 5**0.5) * K
        for d in np.stack([np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)], 1):
            c = np.maximum(0, N @ d)
            if c.max() <= 0:
                continue
            a += c * shadow(b.V, b.T, P, N, d, r, 0.14, 0.12, b.C)
            w += c
        A = np.zeros(sub.shape, np.float32)
        A[ok] = a / np.maximum(w, 1e-9)
        M = ok.astype(np.float32)
        A = flou(A, 1.2) / np.maximum(flou(M, 1.2), 1e-3)
        s.ao = cv2.resize(A, (s.W, s.H), interpolation=cv2.INTER_LINEAR)

    def im(s, a, f=0):
        return s.b.im(a, f)

    def masque(s, *genres):
        m = np.zeros((s.H, s.W), bool)
        for i, p in enumerate(s.P):
            if p["genre"] in genres:
                m |= s.pid == i
        return m

    # ----- traits
    def bords(s, seuil=0.05):
        """bords orientés : (carte d'écart de profondeur, type) sur le pixel le plus proche"""
        H, W = s.H, s.W
        Z = s.b.Z
        m = s.pid >= 0
        nv = np.ones(H * W, np.float32)
        nv[s.b.idx] = s.nv
        nv = nv.reshape(H, W)
        gap = np.zeros((H, W), np.float32)
        typ = np.zeros((H, W), np.uint8)  # 1 mèche, 2 pièce, 3 relief, 4 silhouette
        for ax in (0, 1):
            a = (slice(0, -1), slice(None)) if ax == 0 else (slice(None), slice(0, -1))
            b = (slice(1, None), slice(None)) if ax == 0 else (slice(None), slice(1, None))
            za, zb = Z[a], Z[b]
            pr = za <= zb
            dz = np.abs(za - zb)
            ma, mb = m[a], m[b]
            both = ma & mb
            px = 0.5 * (np.minimum(za, 60) + np.minimum(zb, 60)) / (s.cam.f * H)
            sl = np.minimum(nv[a], nv[b])
            pred = px / np.maximum(sl, 0.10) * 2.4
            pe = np.array([p["genre"] in ("peau", "visage") for p in s.P] + [False])
            jn = pe[s.pid[a]] & pe[s.pid[b]] & (s.pid[a] != s.pid[b]) & (dz < 0.22) | (
                s.botte[s.pid[a]] & s.botte[s.pid[b]] & (s.pid[a] != s.pid[b]) & (dz < 0.20)
            )  # raccords du cou et de la cheville : pas de trait
            sil = ma != mb
            rel = both & (dz > np.maximum(pred, np.where((s.grp[a] == 0) & (s.grp[b] == 0), s.seuilp, seuil))) & ~jn
            pie = both & (s.grp[a] != s.grp[b])
            pk = np.array([p["genre"] == "peau" for p in s.P] + [False])
            mec = (
                both
                & (s.pid[a] == s.pid[b])
                & (s.lock[a] != s.lock[b])
                & (~pk[s.pid[a]] | ((s.lock[a] > 1) & (s.lock[b] > 1)))
            )  # mèches, et doigts entre eux
            for cond, t in ((mec, 1), (pie, 2), (rel, 3), (sil, 4)):
                g = np.where(sil, 9.0, dz)
                for sel, vu in ((a, cond & pr), (b, cond & ~pr)):
                    T_ = typ[sel]
                    G = gap[sel]
                    u = vu & (t >= T_)
                    T_[u] = t
                    G[u] = np.maximum(G[u], g[u])
        s.gap, s.typ = gap, typ
        return gap, typ

    def encre(s, larg):
        """larg : carte des largeurs (px) aux pixels de bord ; renvoie la couverture 0..1"""
        cov = np.zeros((s.H, s.W), np.float32)
        mx = float(larg.max())
        if mx <= 0:
            return cov
        nivs = np.linspace(0.8, mx, 10)
        for w in nivs:
            e = larg >= w
            if not e.any():
                continue
            d = cv2.distanceTransform((~e).astype(np.uint8), cv2.DIST_L2, 5)
            cov = np.maximum(cov, np.clip(w / 2 + 0.5 - d, 0, 1))
        f = flou(cov, 0.9 * max(1, s.ech * 0.8))
        return np.clip((f - 0.5) * 2.4 + 0.5, 0, 1)

    def nervures(s, champ, bas, haut, lmin, wmax, sig, evite=None, zone=None):
        """lignes de crête d'un champ -> traits lissés et effilés"""
        f = flou(champ, sig)
        gy, gx = np.gradient(f)
        gyy, gyx = np.gradient(gy)
        gxy, gxx = np.gradient(gx)
        tr = gxx + gyy
        de = np.sqrt(((gxx - gyy) / 2) ** 2 + gxy**2)
        l1 = tr / 2 - de  # courbure la plus négative
        th = 0.5 * np.arctan2(2 * gxy, gxx - gyy)
        # direction propre de l'autre valeur ; normale = direction de l1
        nx, ny = -np.sin(th), np.cos(th)
        d1 = gx * nx + gy * ny
        t = -d1 / np.where(np.abs(l1) < 1e-9, -1e-9, l1)
        cr = (l1 < 0) & (np.abs(t * nx) <= 0.6) & (np.abs(t * ny) <= 0.6) & (f > bas)
        # contraste latéral : vraie rainure, pas un simple bord
        r = sig * 2.2
        yy, xx = np.nonzero(cr)
        if len(xx) == 0:
            return np.zeros((s.H, s.W), np.float32), 0
        q = lambda k: aux_points(f, xx + nx[yy, xx] * k, yy + ny[yy, xx] * k)
        ctr = f[yy, xx] - np.maximum(q(r), q(-r))
        ok = ctr > 0.18 * bas
        cr[:] = False
        cr[yy[ok], xx[ok]] = True
        if zone is not None:
            cr &= zone
        if evite is not None:
            cr &= ~evite
        cr = cv2.morphologyEx(cr.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        sk = skeletonize(cr > 0)
        out = np.zeros((s.H, s.W), np.uint8)
        n = 0
        for p in tracer(sk, int(lmin)):
            i = np.clip(p.astype(int), 0, [s.W - 1, s.H - 1])
            val = f[i[:, 1], i[:, 0]]
            pk = np.percentile(val, 85)
            if pk < haut:
                continue
            u = np.clip((val - bas) / (1.6 * haut - bas), 0, 1)
            k = max(5, int(len(p) * 0.12))
            u = np.convolve(np.pad(u, k, "edge"), np.ones(2 * k + 1) / (2 * k + 1), "valid")
            T = np.linspace(0, 1, len(p))
            e = np.clip(np.minimum(T, 1 - T) / 0.32, 0, 1) ** 0.8
            trait(out, lissepoly(p, max(3.0, 5.5 * s.mm)), wmax * (0.35 + 0.65 * u) * (0.12 + 0.88 * e))
            n += 1
        return out.astype(np.float32) / 255, n

    def rim(s, dx, dy, saut=0.35):
        """liseré de contre-jour : pixels dont le voisin décalé est hors du personnage ou nettement plus loin"""
        H, W = s.H, s.W
        M = np.float32([[1, 0, -dx], [0, 1, -dy]])
        Z = cv2.warpAffine(s.b.Z, M, (W, H), flags=cv2.INTER_NEAREST, borderValue=1e3)
        m = s.pid >= 0
        return m & (Z - s.b.Z > saut)
