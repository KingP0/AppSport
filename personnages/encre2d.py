"""Passe de dessin : à partir de la scène 3D (tampons exacts), lignes d'encre d'épaisseur variable, lavis, hachures, papier."""

from moteur import *
import cv2
from skimage.morphology import skeletonize, remove_small_objects

rng = np.random.default_rng(7)


def lissepoly(p, s, ferme=False):
    n = len(p)
    r = max(1, int(3 * s))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2)
    k /= k.sum()
    if ferme:
        q = np.concatenate([p[-r:], p, p[:r]]) if n > r else np.pad(p, ((r, r), (0, 0)), "wrap")
    else:
        r2 = min(r, n - 1)
        q = np.concatenate([2 * p[0] - p[r2:0:-1], p, 2 * p[-1] - p[-2 : -r2 - 2 : -1]])
        if r2 < r:
            q = np.pad(q, ((r - r2, r - r2), (0, 0)), "edge")
    return np.stack([np.convolve(q[:, i], k, "valid") for i in range(p.shape[1])], 1)


_N8 = [(0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)]


def tracer(sk, minlen=8):
    """squelette binaire -> polylignes (x,y), continuées à travers les croisements dans la direction la plus droite"""
    ys, xs = np.nonzero(sk)
    S = set(zip(ys.tolist(), xs.tolist()))

    def nb(p):
        o = [(p[0] + a, p[1] + b) for a, b in _N8 if (p[0] + a, p[1] + b) in S]
        c = [q for q in o if abs(q[0] - p[0]) + abs(q[1] - p[1]) == 1]  # évite les triangles diagonaux
        return c + [q for q in o if q not in c and not any(abs(q[0] - r[0]) + abs(q[1] - r[1]) == 1 for r in c)]

    N = {p: nb(p) for p in S}
    J = {p for p in S if len(N[p]) != 2}
    done = set()
    segs = []
    for j in J:
        for q in N[j]:
            if (j, q) in done:
                continue
            path = [j, q]
            done.add((j, q))
            prev, cur = j, q
            while cur not in J:
                nx = [r for r in N[cur] if r != prev]
                if not nx:
                    break
                prev, cur = cur, nx[0]
                path.append(cur)
                if len(path) > 20000:
                    break
            done.add((path[-1], path[-2]))
            segs.append(path)
    seen = {p for s in segs for p in s} | J
    for p in S:
        if p in seen:
            continue
        path = [p]
        seen.add(p)
        cur = p
        while True:
            nx = [r for r in N[cur] if r not in seen]
            if not nx:
                break
            cur = nx[0]
            path.append(cur)
            seen.add(cur)
        segs.append(path + [p] if len(path) > 6 else path)
    segs = [np.array(s, float)[:, ::-1] for s in segs if len(s) >= 3]
    # raccord aux jonctions
    ends = {}
    for i, s in enumerate(segs):
        for e in (0, 1):
            p = s[0] if e == 0 else s[-1]
            ends.setdefault((round(p[0] / 3), round(p[1] / 3)), []).append((i, e))
    link = {}

    def dr(i, e):
        s = segs[i]
        k = min(9, len(s) - 1)
        return norm((s[0] - s[k]) if e == 0 else (s[-1] - s[-1 - k]) + 1e-9)

    for k, l in ends.items():
        c = []
        for a in range(len(l)):
            for b in range(a + 1, len(l)):
                if l[a][0] != l[b][0]:
                    c.append((dr(*l[a]) @ dr(*l[b]), l[a], l[b]))
        for d, a, b in sorted(c, key=lambda x: x[0]):
            if d < -0.55 and a not in link and b not in link:
                link[a] = b
                link[b] = a
    out = []
    us = set()
    for i in range(len(segs)):
        if i in us:
            continue
        i0, e0 = i, 0
        v = {i}
        while (i0, e0) in link:
            j, e = link[(i0, e0)]
            if j in v:
                break
            v.add(j)
            i0, e0 = j, 1 - e
        path = []
        cur, e = i0, e0
        while True:
            us.add(cur)
            s = segs[cur]
            path.append(s if e == 0 else s[::-1])
            nx = link.get((cur, 1 - e))
            if nx is None or nx[0] in us:
                break
            cur, e = nx
        p = np.concatenate(path)
        if len(p) >= minlen:
            out.append(p)
    return out


def trait(img, p, w, val=255):
    """trait plein : p (n,2), w largeur par point ; img uint8, fusion max"""
    p = np.asarray(p, float)
    w = np.broadcast_to(np.asarray(w, float), (len(p),)).copy()
    if len(p) < 2:
        return
    d = np.gradient(p, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    n = np.stack([-d[:, 1], d[:, 0]], 1) * (w / 2)[:, None]
    q = np.concatenate([p + n, (p - n)[::-1]])
    x0, y0 = np.floor(q.min(0) - 3).astype(int)
    x1, y1 = np.ceil(q.max(0) + 3).astype(int)
    x0, y0 = max(x0, 0), max(y0, 0)
    x1, y1 = min(x1, img.shape[1]), min(y1, img.shape[0])
    if x1 <= x0 or y1 <= y0:
        return
    t = np.zeros((y1 - y0, x1 - x0), np.uint8)
    a = p + n
    b = p - n
    quad = np.stack([a[:-1], a[1:], b[1:], b[:-1]], 1) - [x0, y0]
    for c in np.round(quad * 16).astype(np.int32):
        cv2.fillConvexPoly(t, c, int(val), cv2.LINE_AA, 4)
    for i in (0, -1):
        if w[i] > 1.6:
            cv2.circle(
                t,
                tuple(np.round((p[i] - [x0, y0]) * 16).astype(int).tolist()),
                int(w[i] * 8),
                int(val),
                -1,
                cv2.LINE_AA,
                4,
            )
    r = img[y0:y1, x0:x1]
    np.maximum(r, t, out=r)


def fuseau(n, a=0.18, b=0.18, m=0.15):
    """profil de pression : fin aux extrémités"""
    t = np.linspace(0, 1, n)
    return m + (1 - m) * np.clip(t / max(a, 1e-6), 0, 1) ** 0.7 * np.clip((1 - t) / max(b, 1e-6), 0, 1) ** 0.7


def bruit1(n, s=25, amp=1):
    k = max(4, int(n / s) + 4)
    return amp * np.interp(np.linspace(0, k - 1, n), np.arange(k), rng.normal(size=k))


def bruit2(H, W, s):
    r = rng.normal(size=(int(H / s) + 3, int(W / s) + 3)).astype(np.float32)
    return cv2.resize(r, (W, H), interpolation=cv2.INTER_CUBIC)


def flou(a, s):
    return cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)


class Scene:
    """pièces : dict(v,t,mat,id?,ombre=True). mat : clé dans la palette."""

    def __init__(s):
        s.p = []
        s.traits = []

    def add(s, v, t, mat, nom="", lisse=0, ligne=1.0, n=None, creux=None, seuil=None, cut=None):
        s.p.append(
            dict(
                v=np.asarray(v, float),
                t=np.asarray(t, int),
                mat=mat,
                nom=nom,
                ligne=ligne,
                n=n,
                creux=creux,
                seuil=seuil,
                cut=cut,
            )
        )
        return s

    def rendre(s, cam, lum=(-0.5, 0.75, 0.6), ao=26):
        o = 0
        V = []
        T = []
        N = []
        M = []
        I = []
        K = []
        CU = []
        for i, p in enumerate(s.p):
            n = p["n"] if p["n"] is not None else normals(p["v"], p["t"])
            V.append(p["v"])
            T.append(p["t"] + o)
            N.append(n)
            I.append(np.full(len(p["t"]), i))
            o += len(p["v"])
            CU.append(p["cut"] if p["cut"] is not None else np.ones(len(p["v"])))
            K.append(p["creux"] if p["creux"] is not None else np.zeros((len(p["v"]), 3)) + [0, 1, 0])
        V = np.concatenate(V)
        T = np.concatenate(T)
        N = np.concatenate(N)
        I = np.concatenate(I)
        K = np.concatenate(K)
        CU = np.concatenate(CU)
        Z, F, B = raster(cam, V, T, CU)
        m = F >= 0
        s.cam = cam
        s.Z = Z
        s.F = F
        s.m = m
        pid = np.full(F.shape, -1)
        pid[m] = I[F[m]]
        s.pid = pid
        n = interp(N, T, F, B)
        ln = np.linalg.norm(n, axis=2, keepdims=True)
        n = n / np.maximum(ln, 1e-9)
        P = interp(V, T, F, B)
        s.P = P
        vue = cam.pos - P
        vue /= np.maximum(np.linalg.norm(vue, axis=2, keepdims=True), 1e-9)
        nv = (n * vue).sum(2)
        fl = (nv < 0) & m
        n[fl] *= -1
        s.n = n
        s.nv = np.abs(nv)
        s.dos = fl
        l = norm(lum)
        s.dif = np.where(m, n @ l, 0)
        sh = np.ones(F.shape)
        pp = P[m] + n[m] * 0
        sh[m] = shadow(V, T, pp, n[m], l, 2000, 0.09, 0.07, CU)
        s.sh = sh
        # occlusion en espace image (rapide) : directions sur l'hémisphère
        a = np.zeros(m.sum())
        w = np.zeros(m.sum())
        k = np.arange(ao) + 0.5
        ph = np.arccos(1 - 2 * k / ao)
        th = math.pi * (1 + 5**0.5) * k
        for d in np.stack([np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)], 1):
            c = np.maximum(0, n[m] @ d)
            a += c * shadow(V, T, pp, n[m], d, 600, 0.12, 0.1, CU)
            w += c
        s.ao = np.ones(F.shape)
        s.ao[m] = a / np.maximum(w, 1e-9)
        KK = interp(K, T, F, B)
        s.creux = KK[..., 0]
        s.se = np.where(m, KK[..., 1], 1)
        s.sb = KK[..., 2]
        s.V = V
        s.T = T
        return s

    def lignes(s, ech=1.0, creux_min=0.35):
        """renvoie liste (polyligne, largeur, type)"""
        H, W = s.F.shape
        Z = np.where(s.m, s.Z, 1e3)
        pid = s.pid
        iz = 1 / Z
        sil = np.zeros((H, W), bool)
        dep = np.zeros((H, W), bool)
        bor = np.zeros((H, W), bool)
        for ax in (0, 1):
            a = [slice(None)] * 2
            b = [slice(None)] * 2
            a[ax] = slice(0, -1)
            b[ax] = slice(1, None)
            a = tuple(a)
            b = tuple(b)
            za, zb = Z[a], Z[b]
            near = za <= zb
            dz = np.abs(za - zb)
            ma = s.m[a] != s.m[b]
            r = sil[a]
            r |= ma & s.m[a]
            r = sil[b]
            r |= ma & s.m[b]
            both = s.m[a] & s.m[b]
            di = both & (pid[a] != pid[b])
            # rupture de profondeur par rapport à la pente locale
            sl = np.minimum(s.nv[a], s.nv[b])
            px = 0.5 * (za + zb) / (s.cam.f * H)
            pred = px * (1 / np.maximum(sl, 0.12)) * 2.2
            dd = both & (dz > np.maximum(pred, 0.05 * ech))
            for M_, X in ((dep, dd), (bor, di & ~dd)):
                r = M_[a]
                r |= X & near
                r = M_[b]
                r |= X & ~near
        out = []
        tot = sil | dep | bor
        lw = np.array([p["ligne"] for p in s.p] + [1.0])
        tk = cv2.morphologyEx((tot * 255).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
        sk = skeletonize(tk)
        ty = flou(sil * 1.0, 1.5) * 3 + flou(dep * 1.0, 1.5) * 2 + flou(bor * 1.0, 1.5)
        so = flou((s.dif < 0.1) | (s.sh < 0.5) | (~s.m), 6)
        dmask = flou(sil | dep, 2) > 0.12
        for p in tracer(sk, int(12 * ech)):
            fer = np.linalg.norm(p[0] - p[-1]) < 3 and len(p) > 30
            q = lissepoly(p, 2.6 * ech if len(p) > 20 else 1.5, fer)
            i = np.clip(p.astype(int), 0, [W - 1, H - 1])
            f = dmask[i[:, 1], i[:, 0]].astype(float)
            f = np.convolve(np.pad(f, 20, "edge"), np.ones(41) / 41, "valid")
            l = so[i[:, 1], i[:, 0]]
            l = np.convolve(np.pad(l, 20, "edge"), np.ones(41) / 41, "valid")
            g = lw[pid[i[:, 1], i[:, 0]]]
            g = np.convolve(np.pad(g, 8, "edge"), np.ones(17) / 17, "valid")
            w = (1.1 + 1.1 * f + 3.0 * l * f + 0.7 * l) * g * ech * (1 + bruit1(len(p), 40, 0.13))
            out.append(
                (
                    q,
                    w * (1 if fer else fuseau(len(p), min(0.3, 30 * ech / len(p)), min(0.3, 30 * ech / len(p)), 0.2)),
                    "contour",
                )
            )
        # creux (plis, séparations musculaires)
        k = np.where(s.m, s.creux, 0)
        loin = cv2.distanceTransform((~tot).astype(np.uint8), cv2.DIST_L2, 3)
        kk = flou(k, 1.2 * ech)
        b = (kk > creux_min) & (loin > 4 * ech)
        b = remove_small_objects(b, max_size=int(90 * ech * ech))
        sk = skeletonize(b)
        for p in tracer(sk, int(26 * ech)):
            q = lissepoly(p, 5 * ech)
            i = np.clip(p.astype(int), 0, [W - 1, H - 1])
            v = kk[i[:, 1], i[:, 0]]
            v = np.convolve(np.pad(v, 10, "edge"), np.ones(21) / 21, "valid")
            g = lw[pid[i[:, 1], i[:, 0]]]
            w = np.clip(1.0 + 2.2 * (v - creux_min), 0.8, 3.4) * ech * g * fuseau(len(p), 0.38, 0.38, 0.12)
            out.append((q, w, "creux"))
        return out


def traits3d(S, cam, liste, img, biais=0.05, ech=1.0):
    """liste : (points monde, largeur dm, val) ; seulement les parties visibles"""
    H, W = S.F.shape
    for p, l, val in liste:
        q = cam.proj(p)
        i = q[:, :2].astype(int)
        ok = (i[:, 0] >= 0) & (i[:, 1] >= 0) & (i[:, 0] < W) & (i[:, 1] < H)
        v = np.zeros(len(q), bool)
        v[ok] = S.Z[i[ok, 1], i[ok, 0]] > q[ok, 2] - biais
        e = np.flatnonzero(np.diff(np.concatenate([[0], v.astype(int), [0]])))
        for a, b in zip(e[::2], e[1::2]):
            if b - a >= 4:
                r = q[a:b, :2]
                t = np.linspace(0, 1, (b - a) * 4)
                r = np.stack([np.interp(t, np.linspace(0, 1, b - a), r[:, k]) for k in (0, 1)], 1)
                trait(img, r, np.maximum(l * cam.f * H / q[a:b, 2].mean(), 0.9) * fuseau(len(r), 0.4, 0.5, 0.1), val)


def plumes(D, seuil, img, mask, bas=0.55, pas=6.0, ech=1.0, l=2.0, maxl=52, porte=None, court=None):
    """hachures plumées : par paquets, depuis le bord des aplats noirs, traits effilés le long de -grad(D) jusqu'à D=bas*seuil"""
    H, W = D.shape
    G = flou(D, 2.0 * ech)
    gx = cv2.Sobel(G, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(G, cv2.CV_32F, 0, 1, ksize=3)
    n = np.hypot(gx, gy) + 1e-9
    cs, _ = cv2.findContours(((G > seuil) & mask).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    for c in cs:
        c = c[:, 0, :]
        if len(c) < 22 * ech:
            continue
        d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
        x = rng.uniform(0, pas * ech)
        ks = []
        while x < d[-1]:
            ks.append(np.searchsorted(d, x))
            x += pas * ech * rng.uniform(0.7, 1.35)
        ks = np.clip(ks, 0, len(c) - 1).astype(int)
        ph = rng.uniform(0, 6.28)
        on = np.sin(d[ks] / (34 * ech) + ph) + 0.5 * np.sin(d[ks] / (13 * ech) + ph * 2)
        lon = np.clip(0.35 + 0.55 * on, 0, 1.1)
        for q, lo in zip(c[ks], lon):
            if lo < 0.12 or (porte is not None and porte[q[1], q[0]] < 0.3):
                continue
            x, y = float(q[0]), float(q[1])
            P = [(x + gx[q[1], q[0]] / n[q[1], q[0]] * 4 * ech, y + gy[q[1], q[0]] / n[q[1], q[0]] * 4 * ech), (x, y)]
            L = 0
            dx = dy = None
            pt_ = 1 - 0.45 * min(1, max(0, court[q[1], q[0]] - 1) / 0.4) if court is not None else 1
            while L < maxl * ech * lo * pt_:
                i, j = int(x), int(y)
                if not (2 <= i < W - 2 and 2 <= j < H - 2) or not mask[j, i] or G[j, i] < seuil * bas:
                    break
                a, b = -gx[j, i] / n[j, i], -gy[j, i] / n[j, i]
                a, b = a * 0.84 - b * 0.54, b * 0.84 + a * 0.54
                if dx is not None:
                    a, b = dx + 0.03 * dy, dy - 0.03 * dx
                dx, dy = a, b
                x += a * 2
                y += b * 2
                L += 2
                P.append((x, y))
            if L > 6 * ech:
                P = np.array(P)
                trait(img, P, l * ech * np.linspace(1.2, 0.1, len(P)))


def hachures(mask, pas=11, ang=-52, ech=1.0, l=1.2, courbe=0.06):
    """hachures inclinées, légèrement courbes, limitées à mask (bool) ; renvoie une couche uint8"""
    H, W = mask.shape
    im = np.zeros((H, W), np.uint8)
    a = math.radians(ang)
    d = np.array([math.cos(a), math.sin(a)])
    n = np.array([-d[1], d[0]])
    R = math.hypot(H, W) / 2
    c = np.array([W / 2, H / 2])
    t = np.arange(-R, R, 2.0)
    for o in np.arange(-R, R, pas * ech):
        o2 = o + rng.normal() * pas * 0.14
        p = c + n * o2 + t[:, None] * d + n * (courbe * np.sin(t / 170 / ech + o * 0.004) * 60 * ech)[:, None]
        i = p.astype(int)
        ok = (i[:, 0] >= 0) & (i[:, 1] >= 0) & (i[:, 0] < W) & (i[:, 1] < H)
        v = np.zeros(len(t), bool)
        v[ok] = mask[i[ok, 1], i[ok, 0]]
        e = np.flatnonzero(np.diff(np.concatenate([[0], v.astype(int), [0]])))
        for x, y in zip(e[::2], e[1::2]):
            if (y - x) * 2 < 14 * ech:
                continue
            x = max(0, x - int(rng.integers(0, 4) * ech))
            y = min(len(t), y + int(rng.integers(0, 4) * ech))
            q = p[x:y]
            trait(im, q, l * ech * fuseau(len(q), 0.12, 0.5, 0.2), int(200 + rng.integers(0, 55)))
    return im


def papier(H, W, base=(236, 238, 243), g=5):
    """BGR : papier légèrement chaud, grain"""
    b = np.ones((H, W, 3), np.float32) * np.array(base, np.float32)
    b += (flou(rng.normal(size=(H, W)), 0.8) * g + bruit2(H, W, 90) * 1.6)[..., None]
    return b


def hexa(h):
    h = h.lstrip("#")
    return np.array([int(h[i : i + 2], 16) for i in (4, 2, 0)], np.float32)


def poser(img, couche, coul, op=1.0):
    a = (couche.astype(np.float32) / 255 if couche.dtype == np.uint8 else couche.astype(np.float32))[..., None] * op
    img[:] = img * (1 - a) + np.asarray(coul, np.float32) * a


def creux(v, q, t, n=None, ref=0.02, it=3, L=None):
    """concavité par sommet (0..1+) : creux positifs"""
    n = normals(v, t) if n is None else n
    L = laplace(q, len(v)) if L is None else L
    s = v
    for _ in range(it):
        s = L @ s
    return ((s - v) * n).sum(1) / ref
