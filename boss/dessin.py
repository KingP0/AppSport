"""Dessin des boss : mêmes aplats, même trait et même contre-jour que les personnages, avec en plus des matières qui brillent."""

import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(ICI), "personnages"))
from rendu import *
from moteur import Cam, norm, normals
from chemins import essai, image, monstre
from sculpture import *


def M(base, om, pr, lu=None, ln="#160f24", **k):
    """matière : couleur, ombre, ombre profonde, reflet, trait"""
    return dict(c=(base, om, pr), lu=lu, ln=ln, **k)


def piece(nom, forme, mat, genre="matiere", **k):
    """forme : (v, t), (v, t, facettes) ou (v, t, normales, creux)"""
    p = dict(nom=nom, genre=genre, v=np.asarray(forme[0], float), t=np.asarray(forme[1], np.int64), mat=mat, n=None, creux=None, lock=None)
    if len(forme) > 2:
        a = np.asarray(forme[2])
        if a.ndim == 1:
            p["lock"] = a.astype(int)
        elif a.shape[1] == 3:
            p["n"] = a
        else:
            p["uv"] = a
    if len(forme) > 3:
        p["creux"] = np.asarray(forme[3])
    p.update(k)
    return p


class Zone:
    """les pixels d'une pièce, pour peindre dessus"""

    def __init__(s, D, k, om, c, em):
        b = D.b
        s.D, s.k, s.q = D, k, D.P[k]
        s.i = b.pid == k
        s.idx = b.idx[s.i]
        s.P = D.pos[s.i].astype(np.float64)
        s.N = D.n[s.i]
        s.nv = D.nv[s.i]
        s.om = om.ravel()[s.idx]
        s.c = c[s.idx]
        s.em = em[s.idx]
        s.px = b.z[s.i] / (D.cam.f * D.H)  # taille d'un pixel, en unités du modèle
        s.tr = b.tri[s.i] - b.dt[k]
        s.bb = b.b[s.i]

    def att(s, a):
        t = s.q["t"][s.tr]
        a = np.asarray(a)
        x, y = s.bb[:, 0], s.bb[:, 1]
        if a.ndim > 1:
            x, y = x[:, None], y[:, None]
        return a[t[:, 0]] * (1 - x - y) + a[t[:, 1]] * x + a[t[:, 2]] * y

    def lock(s):
        return s.q["lock"][s.q["t"][s.tr, 0]]

    def details(s, images, sombre, clair=None, fs=0.62, fc=1.55, large=9.0, fin=0.7, amin=0.05, ks=0.9):
        """motifs de la texture d'origine redessinés en aplats : taches sombres, points clairs. renvoie le masque des points clairs"""
        D, e = s.D, s.D.ech
        t = s.carte(s.tex(images), fin)
        l = t @ np.array([0.114, 0.587, 0.299], np.float32) + 3
        r = l / np.maximum(s.carte(l, large), 1)
        am = amin * (D.mm * 22) ** 2

        def net(m, a):
            g = np.zeros(D.H * D.W, np.float32)
            g[s.idx] = m
            z = D.pid == s.k
            return lisse_masque(propre(lisse_masque(g.reshape(D.H, D.W), 0.8 * D.mm, z) > 0.5, a, z), 0.9 * D.mm, z).ravel()[s.idx]

        if sombre is not None:
            s.peint(sombre, net((r < fs).astype(np.float32), am) * ks)
        return net((r > fc).astype(np.float32), am * 0.5) if clair else None

    def tex(s, images):
        """couleur (b, v, r) de la texture d'origine, par matière"""
        u = s.q["uvt"][s.tr]
        x, y = s.bb[:, :1], s.bb[:, 1:]
        u = (u[:, 0] * (1 - x - y) + u[:, 1] * x + u[:, 2] * y) % 1.0
        r = np.full((len(u), 3), 128, np.float32)
        for k, im in images.items():
            z = s.q["mi"][s.tr] == k
            if z.any():
                r[z] = ech(im, u[z])
        return r

    def carte(s, a, f=0.0):
        """champ par pixel -> lissé dans l'image sans déborder de la pièce (f en mm)"""
        D = s.D
        a = np.asarray(a, np.float32)
        g = np.zeros((D.H * D.W,) + a.shape[1:], np.float32)
        g[s.idx] = a
        if f <= 0:
            return a
        g = g.reshape((D.H, D.W) + a.shape[1:])
        z = (D.pid == s.k).astype(np.float32)
        w = np.maximum(flou(z, f * D.mm), 0.05)
        g = flou(g, f * D.mm) / (w[..., None] if a.ndim > 1 else w)
        return g.reshape((D.H * D.W,) + a.shape[1:])[s.idx]

    def peint(s, coul, a):
        a = np.clip(np.asarray(a, np.float32), 0, 1)[:, None]
        s.c += (bgr(coul) - s.c if isinstance(coul, str) else coul - s.c) * a

    def brille(s, coul, a):
        """couleur qui éclaire autour d'elle"""
        a = np.clip(np.asarray(a, np.float32), 0, 1)[:, None]
        k = bgr(coul) if isinstance(coul, str) else coul
        s.c += (k - s.c) * a
        s.em += (k - s.em) * a

    def bord(s, d, w, flou_=1.2):
        """1 à moins de w de la ligne d = 0, bord net"""
        return np.clip((w - d) / (flou_ * s.px) + 0.5, 0, 1)


def composer(D, opts):
    H, W, e, mm, b, L = D.H, D.W, D.ech, D.mm, D.b, D.L
    nl = b.im(D.n @ L)
    shm = flou(b.im(D.sh), 1.0)
    D.nl, D.shm = nl, shm
    hv = unit(D.vue + L[None])
    spec = b.im((D.n * hv).sum(1))
    N1 = np.ones((H, W, 1), np.float32)
    out = np.zeros((H, W, 3), np.float32)
    em = np.zeros((H * W, 3), np.float32)
    omt = np.zeros((H, W), np.float32)
    fam = [q["mat"].get("fam", f"_{k}") for k, q in enumerate(D.P)]

    def doux(f, z, s):
        return flou(f * z, s) / np.maximum(flou(z.astype(np.float32), s), 0.2)

    fait = {}
    for k, q in enumerate(D.P):
        z = D.pid == k
        if not z.any():
            continue
        m = q["mat"]
        if fam[k] in fait:
            c, om = fait[fam[k]]
        else:
            zz = np.isin(D.pid, [j for j, f in enumerate(fam) if f == fam[k]])
            cb, co, cp = [bgr(x) for x in m["c"]]
            clu = bgr(m["lu"]) if m.get("lu") else None
            if q.get("zones"):  # plusieurs teintes sur la même pièce : q["zones"](zone) -> numéro par pixel, m["teintes"] -> matières
                zo = Zone(D, k, np.zeros((H, W), np.float32), np.zeros((H * W, 3), np.float32), np.zeros((H * W, 3), np.float32))
                lab = np.full(H * W, -1, np.int32)
                lab[zo.idx] = q["zones"](zo)
                lab = lab.reshape(H, W)
                am = opts.get("aire", 1.0) * m.get("azone", 0.35) * (mm * 22) ** 2
                S_, X = np.zeros((H, W), np.float32) + 1e-4, [np.zeros((H, W, 3), np.float32) for _ in range(4)]
                for j, u in enumerate(m["teintes"]):
                    w = lisse_masque(propre(lisse_masque((lab == j).astype(np.float32), m.get("fzone", 1.6) * mm, z) > 0.5, am, z), 1.3 * mm, z)
                    S_ += w
                    for x, h_ in zip(X, (*u["c"], u.get("lu") or u["c"][0])):
                        x += bgr(h_) * w[..., None]
                cb, co, cp, clu = [x / S_[..., None] for x in X]
            aire = opts.get("aire", 1.0) * m.get("aire", 1.8) * (mm * 22) ** 2
            if m.get("plat"):  # matière lumineuse : pas d'ombre
                c, om = cb * N1, np.zeros((H, W), np.float32)
            elif m.get("facette"):  # une teinte par facette
                r = m.get("rn", 0)
                d = doux(nl, zz, r * mm) if r else nl
                sh = shm < 0.5
                om = marche(m.get("seuil", 0.30) - d, 0, 0.04) if not r else (d < m.get("seuil", 0.30)).astype(np.float32)
                som = lisse_masque(propre(sh & zz, aire * 0.6), 1.6 * mm, zz) * m.get("portee", 1.0)
                om = np.maximum(om, som)
                pr = np.maximum(marche(m.get("seuil2", -0.22) - d, 0, 0.04), lisse_masque(propre((D.ao < m.get("ao", 0.30)) & zz, aire * 0.6), 1.6 * mm, zz))
                pr = np.maximum(pr, som * (d < 0.05))
                c = cb * N1
                if clu is not None:
                    c = c + (clu - c) * (marche(d, m.get("eclat", 0.86), 0.03) * (1 - om))[..., None]
                c = c + (co - c) * om[..., None]
                c = c + (cp - c) * (pr * m.get("pf", 0.9))[..., None]
            else:
                rn = m.get("rn", 3.0)
                d = doux(nl, zz, rn * mm)
                if m.get("loc", 1.8):
                    g_ = doux(nl, zz, m.get("larg", 14.0) * mm)
                    d = g_ + m.get("loc", 1.8) * (d - g_)
                sh = doux(shm, zz, m.get("flo", 0) * mm) if m.get("flo") else shm
                om = ((d < m.get("seuil", 0.26)) | (sh < 0.5)) & zz
                om = lisse_masque(propre(lisse_masque(om, 2.6 * mm, zz) > 0.5, aire), max(1.2, 2.2 * mm), zz)
                pr = (((d < m.get("seuil2", -0.38)) & (D.ao < 0.55)) | (D.ao < m.get("ao", 0.30)) | ((d < -0.05) & (sh < 0.5) & (D.ao < 0.45))) & zz
                pr = lisse_masque(propre(pr, aire * 1.3), max(1.2, 2 * mm), zz)
                c = cb * N1
                c = c + (co - c) * om[..., None]
                c = c + (cp - c) * (pr * m.get("pf", 0.88))[..., None]
                if clu is not None:
                    S = doux(spec, zz, m.get("rl", 3.0) * mm)
                    lu = lisse_masque((S > m.get("eclat", 0.965)) & (om < 0.5) & zz, 1.8 * mm, zz) > 0.5
                    if m.get("lame", True):  # lame fine sur le bord éclairé plutôt qu'une tache
                        dx_, dy_ = max(1, int(round(9 * mm))), max(1, int(round(8 * mm)))
                        de = np.zeros_like(lu)
                        de[dy_:, dx_:] = lu[:-dy_, :-dx_]
                        lu = lu & ~(cv2.erode(de.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
                    lu = lisse_masque(propre(lu, aire * 0.12), 1.5 * mm, zz)
                    c = c + (clu - c) * (lu * m.get("lf", 0.85))[..., None]
            fait[fam[k]] = (c, om)
        omt[z] = om[z]
        cc = c.reshape(-1, 3).copy() if q.get("motif") else None
        if cc is not None:
            zo = Zone(D, k, om, cc, em)
            q["motif"](zo)
            cc[zo.idx] = zo.c
            em[zo.idx] = zo.em
            c = cc.reshape(H, W, 3)
        if m.get("brille"):
            i = b.idx[b.pid == k]
            em[i] = np.maximum(em[i], c.reshape(-1, 3)[i] * m["brille"])
        out[z] = c[z]
    # contre-jour
    lr = opts.get("rim", 3.2) * e
    if lr > 0:
        r = D.rim(int(round(lr + 1.7 * e)), -int(round(lr * 0.45)), opts.get("saut", 1.0)) & (D.pid >= 0)
        sans = [j for j, q in enumerate(D.P) if q["mat"].get("sansrim") or q["mat"].get("plat")]
        r &= ~np.isin(D.pid, sans)
        n_, L_, st_, _ = cv2.connectedComponentsWithStats(r.astype(np.uint8), connectivity=8)
        ga = st_[:, cv2.CC_STAT_HEIGHT] >= opts.get("rimmin", 22) * e
        ga[0] = False
        r = lisse_masque(ga[L_], 0.8 * e)
        out = out + (bgr(opts["crim"]) - out) * (r * opts.get("rimf", 0.9))[..., None]
    D.om = omt
    return out, em.reshape(H, W, 3)


def encrer(D, out, opts):
    e, H, W = D.ech, D.H, D.W
    f = opts.get("trait", 1.0)
    gap, typ = D.bords()
    g = np.clip(pas(gap, 0.04, 0.9), 0, 1)
    so = np.clip(0.45 - flou(D.nl, 3 * e), 0, 1)
    lw = np.zeros((H, W), np.float32)
    lw = np.where(typ == 4, 3.6 + 1.9 * so, lw)
    lw = np.where(typ == 3, 1.2 + 1.9 * g + 0.7 * so, lw)
    lw = np.where(typ == 2, 1.7 + 1.3 * g, lw)
    lw = np.where(typ == 1, 1.2 + 0.7 * g, lw)
    lw *= e * f
    fin = np.array([q["mat"].get("trait", 1.0) for q in D.P] + [1.0], np.float32)
    lw = lw * fin[D.pid]
    for k, q in enumerate(D.P):  # petits traits parasites
        mk = ((typ == 2) | (typ == 3)) & (D.pid == k)
        n_, L_, st_, _ = cv2.connectedComponentsWithStats(mk.astype(np.uint8), connectivity=8)
        if n_ > 1:
            pt = np.maximum(st_[:, cv2.CC_STAT_WIDTH], st_[:, cv2.CC_STAT_HEIGHT]) < q["mat"].get("tmin", 18) * e
            pt[0] = False
            lw = np.where(pt[L_], 0, lw)
    # recouvrements des volumes souples : retracés d'un seul geste
    lis = np.zeros((H, W), np.uint8)
    kp = [k for k, q in enumerate(D.P) if q["genre"] == "peau"]
    if kp:
        mk = (typ == 3) & np.isin(D.pid, kp) & (lw > 0)
        if mk.any():
            sk = skeletonize(cv2.morphologyEx(mk.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0)
            for p_ in tracer(sk, int(max(16 * e, 22 * D.mm))):
                i_ = np.clip(p_.astype(int), 0, [W - 1, H - 1])
                w_ = lw[i_[:, 1], i_[:, 0]]
                w_ = np.where(w_ > 0, w_, np.median(w_))
                k_ = max(5, min(int(16 * e), len(w_) // 3))
                w_ = np.convolve(np.pad(w_, k_, "edge"), np.ones(2 * k_ + 1) / (2 * k_ + 1), "valid")
                T_ = np.linspace(0, 1, len(w_))
                trait(lis, lissepoly(p_, max(6.0 * e, 8.0 * D.mm)), w_ * (0.35 + 0.65 * np.clip(np.minimum(T_, 1 - T_) / 0.14, 0, 1)))
            lw = np.where(mk, 0, lw)
    cov = np.maximum(D.encre(lw.astype(np.float32)), lis.astype(np.float32) / 255)
    # plis et sillons
    contour = cv2.dilate((typ >= 2).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(max(6 * e, 8 * D.mm)) | 1,) * 2)) > 0
    lig = np.zeros((H, W), np.float32)
    for k, q in enumerate(D.P):
        R = q["mat"].get("plis")
        if R is None or q["creux"] is None:
            continue
        z = D.pid == k
        if not z.any():
            continue
        ch = np.zeros(H * W, np.float32)
        i = D.b.pid == k
        zo = Zone(D, k, D.om, np.zeros((H * W, 3), np.float32), np.zeros((H * W, 3), np.float32))
        ch[D.b.idx[i]] = zo.att(q["creux"]) * 10
        bas, haut, lmin, lar, sig = R
        l, _ = D.nervures(ch.reshape(H, W), bas, haut, lmin * D.mm, lar * e * f, sig * D.mm, evite=contour, zone=z)
        lig = np.maximum(lig, l)
    ink = np.stack([bgr(q["mat"]["ln"]) for q in D.P])
    G = D.pid.astype(int)
    if (G < 0).any():
        d, lab = cv2.distanceTransformWithLabels((G < 0).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)
        src = np.flatnonzero(G.ravel() >= 0)
        mp = np.zeros(lab.max() + 1, np.int64)
        mp[lab.ravel()[src]] = src
        G = G.ravel()[mp[lab]].reshape(H, W)
    cl = ink[G]
    out = out * (1 - lig[..., None]) + cl * lig[..., None]
    out = out * (1 - cov[..., None]) + cl * cov[..., None]
    return out, np.maximum(cov, 0), lig


class DessinB(Dessin):
    """comme Dessin, mais une pièce marquée ombre=False (cornes, flammes, éclats…) ne projette pas d'ombre"""

    def __init__(s, cam, pieces, lum):
        super().__init__(cam, pieces, lum=lum)
        if any(p.get("ombre") is False for p in pieces):
            b = s.b
            g = np.concatenate([b.T[b.dt[k] : b.dt[k + 1]] for k, p in enumerate(pieces) if p.get("ombre") is not False])
            s.sh = shadow(b.V, g, s.pos.astype(float), s.n.astype(float), s.L.astype(float), 2600, 0.10, 0.06, b.C).astype(np.float32)


def dessiner(cam, pieces, opts, ss=2):
    """rend l'image finale (h, l, 4), fond transparent"""
    W, H = cam.W, cam.H
    C = Cam(cam.pos, cam.pos + cam.R[2], f=cam.f, W=int(W * ss), H=int(H * ss), ox=cam.ox, oy=cam.oy)
    C.R = cam.R
    D = DessinB(C, pieces, opts.get("lum", (-0.50, 0.66, 0.76)))
    out, em = composer(D, opts)
    out, cov, lig = encrer(D, out, opts)
    e = D.ech
    al = np.maximum((D.pid >= 0).astype(np.float32), cov)
    if opts.get("degrade"):
        y0, y1 = opts.get("sol", (D.H * 0.2, D.H * 0.98))
        ys = np.flatnonzero(al.any(1))
        g = np.clip((np.arange(D.H) - ys[0]) / max(ys[-1] - ys[0], 1), 0, 1)[:, None, None] ** 1.5 * opts["degrade"]
        out = out * (1 - g) + out * (bgr(opts.get("cdeg", "#3a3370")) / 255.0) * g
    pm = out * al[..., None]
    S = (W, H)
    pm = cv2.resize(pm, S, interpolation=cv2.INTER_AREA)
    a = cv2.resize(al, S, interpolation=cv2.INTER_AREA)
    # lueur : déborde sur le dessin et tout autour
    E_ = cv2.resize(em * (1 - cov[..., None]), S, interpolation=cv2.INTER_AREA)
    if E_.max() > 0 and opts.get("halo", 1.0) > 0:
        u = H / 1500.0
        G = sum(k * flou(E_, r * u) for r, k in ((5, 0.35), (16, 0.45), (46, 0.55))) * opts.get("halo", 1.0)
        n = G.max(2, keepdims=True) / 255.0
        ga = 1 - np.exp(-1.5 * n)
        gc = G / np.maximum(G.max(2, keepdims=True), 1e-3) * 255
        di = 255 - (255 - np.clip(pm, 0, 255)) * (1 - gc / 255 * ga * opts.get("halo_dedans", 0.55))  # éclaircit le dessin
        pm = di * a[..., None] + gc * ga * (1 - a[..., None]) * 0.9
        a = a + ga[..., 0] * (1 - a) * 0.9
    rgb = np.clip(pm / np.maximum(a[..., None], 1e-3), 0, 255)
    return np.dstack([rgb, np.clip(a, 0, 1) * 255]).astype(np.uint8), D


def sur_fond(im, c="#262238", c2=None, w=None):
    """aperçu sur un fond sombre légèrement éclairé"""
    H, W = im.shape[:2]
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.clip(np.hypot((x - W / 2) / (0.62 * W), (y - H * 0.42) / (0.62 * H)), 0, 1)[..., None]
    f = bgr(c2 or c) * (1 - d) + bgr(c) * d
    a = im[..., 3:].astype(np.float32) / 255
    r = im[..., :3] * a + f * (1 - a)
    if w:
        r = cv2.resize(r, (w, int(H * w / W)), interpolation=cv2.INTER_AREA)
    return np.clip(r, 0, 255).astype(np.uint8)


def recadre(im, marge=14):
    """coupe le vide autour de la partie opaque ; la lueur s'éteint en douceur avant le bord"""
    m = im[..., 3] > 128
    ys, xs = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0))
    y0, y1 = max(ys[0] - marge, 0), min(ys[-1] + marge + 1, im.shape[0])
    x0, x1 = max(xs[0] - marge, 0), min(xs[-1] + marge + 1, im.shape[1])
    im = im[y0:y1, x0:x1].copy()
    fondu = lambda n, a, b: pas(np.arange(n), 0, max(a, 1)) * pas(np.arange(n)[::-1], 0, max(b, 1))
    k = fondu(y1 - y0, ys[0] - y0, y1 - 1 - ys[-1])[:, None] * fondu(x1 - x0, xs[0] - x0, x1 - 1 - xs[-1])
    im[..., 3] = np.round(im[..., 3] * k)
    return im


def argile_vues(pieces, cible, taille, angles=(0, 40, 90, 180), W=520, haut=6):
    """contrôle des volumes sous plusieurs angles, en teinte unie"""
    R = []
    for a in angles:
        t = math.radians(a)
        c = np.array(cible, float)
        cam = Cam(c + np.array([math.sin(t) * 60, haut, math.cos(t) * 60]), c, f=60 / taille, W=W, H=W)
        T = Tampon(cam, pieces)
        N = np.concatenate([p["n"] if p.get("n") is not None else normals(p["v"], p["t"]) for p in pieces])
        n = unit(T.att(N))
        l = norm(cam.R[0] * -0.5 + np.array([0, 0.7, 0]) - cam.R[2] * 0.6)
        base = np.stack([bgr(p["mat"]["c"][0]) for p in pieces])[T.pid]
        s = np.clip(0.42 + 0.62 * (n @ l), 0.1, 1.1)
        im = T.im(np.clip(base * 0.45 + 120, 0, 255) * s[:, None], 40)
        R.append(im)
    return np.hstack(R).astype(np.uint8)


def fige(nom, fabrique):
    """formes placées au hasard, gardées dans boss/donnees/ : l'essai et l'image finale montrent ainsi les mêmes.
    Pour un nouveau tirage, efface le fichier (et change la graine)."""
    f = os.path.join(ICI, "donnees", nom + ".npz")
    if not os.path.exists(f):
        os.makedirs(os.path.dirname(f), exist_ok=True)
        np.savez_compressed(f, *[np.asarray(x) for x in fabrique()])
    d = np.load(f)
    return [d[f"arr_{i}"] for i in range(len(d.files))]


def apercu(nom, scene, CAM, OPT, fond):
    """essai : python ignar.py [taille, 0.6 par défaut] -> essais/ignar.png et essais/ignar_fond.png"""
    import time

    k, t = float(sys.argv[1]) if len(sys.argv) > 1 else 0.6, time.time()
    P, _ = scene(0.12 if k < 0.8 else 0.08)
    im = dessiner(Cam(CAM["pos"], CAM["at"], CAM["f"], int(1500 * k), int(1500 * k)), P, OPT, 2 if k >= 0.8 else 1.6)[0]
    cv2.imwrite(essai(nom + ".png"), im)
    cv2.imwrite(essai(nom + "_fond.png"), sur_fond(im, *fond))
    print(nom, im.shape[1], "x", im.shape[0], f"{time.time() - t:.0f} s")
