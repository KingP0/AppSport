"""Personnage complet : corps retouché + tête et mèches anime + rendu celluloïd."""

from poses import *
from cheveux import *
from rendu import *

PAL = dict(
    Male=dict(
        peau="#EDBB96",
        om="#C07C69",
        pr="#7E4552",
        lu="#FBE2C9",
        ln="#3B1526",
        ch="#3D4A68",
        cho="#222B47",
        chl="#93A9D2",
        chn="#0E1228",
    ),
    Female=dict(
        peau="#F7CFB3",
        om="#D48F80",
        pr="#8F5163",
        lu="#FFEDDC",
        ln="#43162B",
        ch="#82486E",
        cho="#51294D",
        chl="#DD9CBC",
        chn="#260E2A",
    ),
)
RIM = dict(E="#8E9CD0", D="#7BE3B0", C="#6FDBFF", B="#97B5FF", A="#CDA2FF", S="#FFC45A", SS="#FF93A6", SSS="#FFEFC4")
NIV = dict(E=0, D=0.2, C=0.38, B=0.58, A=0.8, S=1.0, SS=1.08, SSS=1.15)
TR = dict(  # ombres : seuil, lissage mm, relief local, taille mini des îlots ; lignes : bas, haut, longueur mm, lissage mm, largeur
    E=(0.06, 5.0, 1.0, 0.9, 60, 110, 40, 3.0, 1.5),
    D=(0.12, 4.2, 1.4, 0.8, 38, 72, 36, 2.8, 1.6),
    C=(0.20, 3.6, 2.0, 0.75, 25, 48, 30, 2.4, 1.8),
    B=(0.26, 3.3, 2.4, 0.70, 21, 40, 28, 2.2, 2.0),
    A=(0.30, 3.1, 2.7, 0.62, 18, 34, 30, 2.1, 2.1),
    S=(0.33, 3.0, 3.0, 0.55, 17, 32, 30, 2.0, 2.2),
    SS=(0.35, 3.0, 3.2, 0.55, 16, 30, 30, 2.0, 2.4),
    SSS=(0.37, 3.0, 3.4, 0.50, 15, 28, 30, 2.0, 2.6),
)


def lin_(D, k):
    """interpolateur d'attributs pour la pièce k"""
    b = D.b
    i = b.pid == k
    q = D.P[k]
    tr = b.tri[i] - b.dt[k]
    tt = q["t"][tr]
    bb = b.b[i]
    return (
        i,
        tr,
        (
            lambda a: (
                (a[tt[:, 0]] * (1 - bb.sum(1, keepdims=True)) + a[tt[:, 1]] * bb[:, :1] + a[tt[:, 2]] * bb[:, 1:])
                if a.ndim > 1
                else a[tt[:, 0]] * (1 - bb.sum(1)) + a[tt[:, 1]] * bb[:, 0] + a[tt[:, 2]] * bb[:, 1]
            )
        ),
        tt,
    )


def compose(D, sexe, rang, t, opts):
    p = PAL[sexe]
    C = {k: bgr(v) for k, v in dict(p, **opts.get("pal", {})).items()}
    H, W = D.H, D.W
    e = D.ech
    b = D.b
    L = D.L
    mm = D.mm
    N1 = np.ones((H, W, 1), np.float32)
    S_ = NIV[rang]
    carte = lambda x, f=0: b.im(x, f)

    def doux(f, z, s):
        return flou(f * z, s) / np.maximum(flou(z.astype(np.float32), s), 0.2)

    shm = carte(D.sh, 1.0)
    if opts.get("sans_portee"):
        zp_ = (D.pid == [k for k, q in enumerate(D.P) if q["genre"] == "peau"][0]) & ~opts["zcou"]
        shm = np.where(zp_, 1.0, shm)
    out = np.zeros((H, W, 3), np.float32)
    nl = carte(D.n @ L)
    info = {}
    D.nl = nl
    D.shm = shm
    aire = opts.get("aire", 1.0) * (mm * 22) ** 2  # îlots plus petits que ~2 cm x 2 cm : effacés

    def aplat(
        z,
        ks,
        rs,
        cb,
        co,
        cp,
        ao1=0.30,
        pf=0.85,
        portee=True,
        prof=True,
        loc=0,
        aire=aire,
        larg=None,
        flo=0,
        clair=None,
        sansprof=None,
        aire2=None,
        bord=False,
    ):
        d = doux(nl, z, rs * mm)
        shz = doux(shm, z, flo * mm) if flo else shm
        if loc:
            g_ = doux(nl, z, (larg or rs * 5.5) * mm)
            d = g_ + loc * (d - g_)  # relief local accentué : un croissant d'ombre par muscle
        om = ((d < ks) | ((shz < 0.5) if portee else False)) & z
        if clair is not None:
            om = om & ~clair
        om = lisse_masque(
            propre(lisse_masque(om, 2.6 * mm, z) > 0.5, aire, z if bord else None), max(1.2, 2.2 * mm), z
        )
        c = cb * N1
        c = c + (co - c) * om[..., None]
        if prof:
            pr = (((d < -0.38) & (D.ao < 0.55)) | (D.ao < ao1) | ((d < -0.05) & (shm < 0.5) & (D.ao < 0.45))) & z
            if clair is not None:
                pr = pr & ~clair
            if sansprof is not None:
                pr = pr & ~sansprof
            pr = lisse_masque(propre(pr, aire2 or aire), max(1.2, 2 * mm), z)
            c = c + (cp - c) * (pr * pf)[..., None]
        else:
            pr = om * 0
        return c, d, om, pr

    for k, q in enumerate(D.P):
        g = q["genre"]
        z = D.pid == k
        if not z.any():
            continue
        if g == "peau":
            R_ = opts.get("reg", TR[rang])
            c, d, om, pr = aplat(
                z,
                R_[0],
                R_[1],
                C["peau"],
                C["om"],
                C["pr"],
                loc=R_[2],
                aire=opts.get("aire", 1.8) * (mm * 22) ** 2,
                aire2=opts.get("aire2", 2.9) * (mm * 22) ** 2,
                larg=14.0,
                sansprof=opts.get("zmain"),
            )
            info["om"] = om
            info["pr"] = pr
            if S_ >= 0.38:  # reflets : une lame par volume, du côté de la lumière
                hv = unit(D.vue + L[None])
                S = doux(carte((D.n * hv).sum(1)), z, 4.0 * mm)
                s0 = np.interp(S_, [0.38, 1.15], [0.985, 0.968])
                lu = (S > s0) & (om < 0.5) & z & (shm > 0.5) & (~opts["zcou"] if "zcou" in opts else True)
                lu = lisse_masque(lu, 2.2 * mm, z) > 0.5
                dx_, dy_ = int(round(9 * mm)), int(round(8 * mm))
                de = np.zeros_like(lu)
                de[dy_:, dx_:] = lu[:-dy_, :-dx_]
                lu = lu & ~(cv2.erode(de.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
                lu = lisse_masque(propre(lu, aire * 0.16), 1.6 * mm, z)  # lame fine sur le bord éclairé
                lar = cv2.distanceTransform((lu > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
                c = c + (C["lu"] - c) * (lu * np.interp(S_, [0.38, 0.6, 1.0], [0.35, 0.7, 0.9]))[..., None]
                info["lu"] = lu
            out[z] = c[z]
        elif g == "visage":
            i, tr, lin, tt = lin_(D, k)
            xy = lin(q["xy"])
            hv = lin(q["hv"])
            fr = hv[:, 1] < -0.030
            cal = peint(sexe, t, rang, p["ln"], k=opts.get("ktex", 8), regard=opts.get("regard"))
            idv = b.idx[i]
            Lv = norm(opts.get("lumv", (-0.72, 0.42, 0.62))).astype(np.float32)
            dv = np.zeros(H * W, np.float32)
            dv[idv] = D.n[i] @ Lv
            dv = doux(dv.reshape(H, W), z, 5 * mm)
            zh = np.full(H * W, 9.0, np.float32)
            zh[idv] = hv[:, 2]
            zh = zh.reshape(H, W)
            nk = np.zeros(H * W, bool)
            nk[idv] = (q["tag"][tr] == 1) | ((hv[:, 2] < -0.030) & (hv[:, 1] > -0.055))
            nk = nk.reshape(H, W)  # pas d'ombre portée du nez sur la bouche et le menton
            om = (
                (dv < opts.get("sv", float(np.interp(S_, [0, 0.3, 0.6], [-0.02, -0.10, -0.20]))))
                | ((shm < 0.5) & (((nl > -0.35) & (zh > opts.get("znez", 0.022))) | nk))
            ) & z
            om = lisse_masque(propre(om, aire * 0.5), max(1.2, 1.5 * mm), z)
            if (
                nk.any() and "om" in info and "zcou" in opts
            ):  # dessous du menton : l'ombre du cou se prolonge sans marche
                src = opts["zcou"] & (D.pid == [k_ for k_, q_ in enumerate(D.P) if q_["genre"] == "peau"][0])
                if src.any():
                    lb = cv2.distanceTransformWithLabels(
                        (~src).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL
                    )[1]
                    ids = np.flatnonzero(src.ravel())
                    mp_ = np.zeros(lb.max() + 1, np.int64)
                    mp_[lb.ravel()[ids]] = ids
                    zn_ = nk & z
                    ex = info["om"].ravel()[mp_[lb]].reshape(H, W)
                    ex = lisse_masque(
                        propre(
                            lisse_masque(((ex > 0.5) | (shm < 0.5)) & (zn_ | src), 6.0 * mm, zn_ | src) > 0.5,
                            (mm * 18) ** 2,
                            zn_ | src,
                        ),
                        3.0 * mm,
                        zn_ | src,
                    )
                    om = np.where(zn_, ex, om)

            def cal_(a):
                c = lit(a, cal["B"], cal["k"], xy) * fr[:, None]
                r = np.zeros((H * W, c.shape[1]), np.float32)
                r[idv] = c
                return r.reshape(H, W, -1)

            om = np.maximum(om, cal_(cal["ombre"])[..., 0])
            c = C["peau"] * N1
            c = c + (C["lu"] - c) * cal_(cal["lumiere"])
            c = c + (C["om"] - c) * om[..., None]
            pr = lisse_masque(propre((((dv < -0.5) & (D.ao < 0.5)) | (D.ao < 0.24)) & z, aire * 0.5), 1.5 * mm, z)
            c = c + (C["pr"] - c) * (pr * 0.8)[..., None]
            for nm in ("rose", "traits"):
                a = cal_(cal[nm])
                c = c * (1 - a[..., 3:]) + a[..., :3] * 255
            D.yeux = cal_(cal["yeux"])
            D.zv = z
            a = D.yeux
            c = c * (1 - a[..., 3:]) + a[..., :3] * 255
            cr = np.zeros(H * W, np.float32)
            cr[idv] = marche(calotte(hv, sexe, xy), 0, 5.0)
            cr = cr.reshape(H, W)[..., None]
            c = c * (1 - cr) + C["cho"] * cr
            out[z] = c[z]
        elif g == "cheveux":
            i, tr, lin, tt = lin_(D, k)
            uvl = lin(q["uvl"])
            M = lin(q["meta"])
            u = uvl[:, 1]
            s_ = uvl[:, 0]
            lk = q["lock"][tt[:, 0]]
            ju = np.random.default_rng(5).uniform(-1, 1, (lk.max() + 1, 3))[lk]
            bo = 0.60 + 0.05 * ju[:, 0] - 0.10 * np.clip((s_ - 0.4) / 0.6, 0, 1)
            so = marche(u - bo, 0, 0.035)
            a, bh = M[:, 0], M[:, 1]
            zz = np.abs(((u * 5.2 + ju[:, 1]) % 1) * 2 - 1)
            ctr = (a + bh) / 2 + 0.02 * ju[:, 2]
            hh = (bh - a) * 0.5 * (1 - 0.55 * zz) * (1 - ((u - 0.30) / 0.34) ** 2)
            hl = (a > 0) * marche(hh - np.abs(s_ - ctr), 0, 0.02) * (u < 0.66)
            det = (
                (M[:, 2] > 44)
                * (M[:, 3] < 0.5)
                * marche(
                    0.055 * np.clip(np.sin(np.pi * np.clip((s_ - 0.22) / 0.62, 0, 1)), 0, 1) ** 0.7
                    - np.abs(u - (0.36 + 0.10 * s_)),
                    0.0,
                    0.03,
                )
                * ((s_ > 0.24) & (s_ < 0.82))
            )
            c = C["ch"] + (C["cho"] - C["ch"]) * so[:, None]
            fo = (D.sh[i] < 0.5) * (D.n[i] @ L < 0.3)
            c = c + (C["cho"] - c) * (fo * 0.8)[:, None]
            c = c + (C["chl"] - c) * (hl * (1 - so))[:, None]
            if "pointe" in opts:
                c = (
                    c
                    + (bgr(opts["pointe"]) - c)
                    * (
                        marche(s_ - 0.80 - 0.06 * ju[:, 2] + 0.10 * np.abs(u - 0.5), 0, 0.03) * 0.95 * q["teinte"][lk]
                    )[:, None]
                )
            c = c + (C["chn"] - c) * (det * 0.85)[:, None]
            o2 = out.reshape(-1, 3)
            o2[b.idx[i]] = c
            out = o2.reshape(H, W, 3)
        else:
            m_ = q["mat"]
            cb, co, cp = [bgr(x) for x in m_["c"]]
            cl_ = None
            if q["nom"] == "pantalon":
                i, tr, lin, tt = lin_(D, k)
                rr = lin(q["rest"])
                z0 = np.zeros(H * W, bool)
                z0[b.idx[i]] = (
                    (np.abs(rr[:, 0]) < 0.075)
                    & (rr[:, 2] > 0.775 + 1.75 * np.maximum(np.abs(rr[:, 0]) - 0.004, 0))
                    & (rr[:, 1] < 0.05)
                )
                cl_ = z0.reshape(H, W)
            ts_ = q["nom"] in ("tshirt", "debardeur")
            br_ = q["nom"] == "brassiere"
            bt_ = q["nom"] in ("tige", "bottes") and any(w_["nom"] == "tige" for w_ in D.P)
            zz_ = np.isin(D.pid, [j_ for j_, w_ in enumerate(D.P) if w_["nom"] in ("tige", "bottes")]) if bt_ else z
            c, d, om, pr = aplat(
                zz_,
                m_.get("seuil", 0.18),
                m_.get("rn", 20.0 if ts_ else 11.0 if br_ else 5.0),
                cb,
                co,
                cp,
                loc=m_.get("loc", 0.25 if ts_ else 0.8 if br_ else 1.6),
                larg=26.0,
                aire=aire
                * (
                    5.5
                    if q["nom"] == "tshirt"
                    else (
                        5.0
                        if q["nom"] in ("debardeur", "brassiere")
                        else 3.0 if q["nom"] in ("pantalon", "tige", "bottes") else 1.4
                    )
                ),
                flo=11.0,
                clair=cl_,
                bord=q["nom"] in ("pantalon", "tige", "bottes"),
                portee=q["nom"] != "bride",
                ao1=m_.get("ao", 0.28),
                pf=m_.get("pf", 0.8),
            )
            if "lu" in m_:
                hv = unit(D.vue + L[None])
                S = doux(carte((D.n * hv).sum(1)), z, 3.0 * mm)
                lu = lisse_masque(propre((S > m_.get("eclat", 0.96)) & (om < 0.5) & z, aire * 0.2), 1.3 * mm, z)
                c = c + (bgr(m_["lu"]) - c) * (lu * 0.9)[..., None]
            if q.get("motif") is not None:
                i, tr, lin, tt = lin_(D, k)
                c2 = c[z].copy()
                c2 = q["motif"](c2, lin(q["rest"]), 0.10 + (0.5 - om[z]) * 0.2, [cb, co, cp])
                c[z] = c2
            out[z] = c[z]
    # contre-jour côté droit, à l'intérieur du trait
    lr = np.interp(S_, [0, 1.0], [1.9, 3.1]) * e * opts.get("rim", 1.0)
    if lr > 0:
        r = D.rim(int(round(lr + 1.7 * e)), -int(round(lr * 0.45)), 1.1) & (D.pid >= 0)
        n_, L_, st_, _ = cv2.connectedComponentsWithStats(r.astype(np.uint8), connectivity=8)
        ga = st_[:, cv2.CC_STAT_HEIGHT] >= 26 * e
        ga[0] = False
        r = ga[L_]
        r = lisse_masque(r, 0.8 * e)
        cr = bgr(opts.get("crim", RIM[rang]))
        out = out + (cr - out) * (r * np.interp(S_, [0, 1], [0.70, 0.88]))[..., None]
        info["rim"] = r
    # yeux et sourcils visibles à travers les mèches
    if hasattr(D, "yeux"):
        k = [k for k, q in enumerate(D.P) if q["genre"] == "visage"][0]
    return out, info


def encrage(D, out, sexe, opts, champ=None):
    p = dict(PAL[sexe], **opts.get("pal", {}))
    e = D.ech
    H, W = D.H, D.W
    gap, typ = D.bords()
    g = np.clip(pas(gap, 0.04, 0.9), 0, 1)
    # à 1500 px de haut : silhouette 3,6 (5,2 côté ombre), recouvrements 2,8, mèches 1,6, muscles 2
    so = np.clip(0.45 - flou(D.nl, 3 * e), 0, 1)
    f = opts.get("trait", 1.0)
    lw = np.zeros((H, W), np.float32)
    lw = np.where(typ == 4, 3.4 + 1.6 * so, lw)
    lw = np.where(typ == 3, 1.1 + 1.7 * g + 0.7 * so, lw)
    lw = np.where(typ == 2, 1.7 + 1.0 * g, lw)
    lw = np.where(typ == 1, 1.4 + 0.5 * g, lw)
    lw = np.where((typ == 1) & (D.grp == 0), 1.9, lw)
    lw *= e * f
    gen = np.array([dict(cheveux=1, peau=0, visage=0).get(q["genre"], 2) for q in D.P] + [-1])
    gp = gen[D.pid]
    lw = np.where((gp == 1) & (typ >= 3), lw * 0.85, lw)
    for k_, q_ in enumerate(D.P):  # petits traits parasites dans les plis du tissu
        if q_["genre"] == "peau" or q_["nom"] in ("tshirt", "debardeur", "brassiere", "pantalon", "tige", "bottes"):
            mk = ((typ == 2) | (typ == 3) | ((typ == 1) & (q_["genre"] == "peau"))) & (D.pid == k_)
            n_, L_, st_, _ = cv2.connectedComponentsWithStats(mk.astype(np.uint8), connectivity=8)
            if n_ > 1:
                pt = (
                    np.maximum(st_[:, cv2.CC_STAT_WIDTH], st_[:, cv2.CC_STAT_HEIGHT])
                    < (
                        46
                        if q_["nom"] in ("tshirt", "debardeur", "brassiere")
                        else 26 if q_["nom"] == "pantalon" else 48 if q_["nom"] in ("tige", "bottes") else 20
                    )
                    * e
                )
                pt[0] = False
                lw = np.where(pt[L_], 0, lw)
    # recouvrements de la peau (bras devant le torse, dorsal derrière la poitrine) : retracés d'un seul geste, sans tremblement
    kp = [k_ for k_, q_ in enumerate(D.P) if q_["genre"] == "peau"]
    lis = np.zeros((H, W), np.uint8)
    if kp:
        mk = (typ == 3) & (D.pid == kp[0]) & (lw > 0)
        mk = mk & ~opts["zmain"] if opts.get("zmain") is not None else mk
        if mk.any():
            for p_ in tracer(
                skeletonize(cv2.morphologyEx(mk.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0),
                int(max(16 * e, 26 * D.mm)),
            ):
                i_ = np.clip(p_.astype(int), 0, [W - 1, H - 1])
                w_ = lw[i_[:, 1], i_[:, 0]]
                w_ = np.where(w_ > 0, w_, np.median(w_))
                k_ = max(5, min(int(16 * e), len(w_) // 3))
                w_ = np.convolve(np.pad(w_, k_, "edge"), np.ones(2 * k_ + 1) / (2 * k_ + 1), "valid")
                T_ = np.linspace(0, 1, len(w_))
                trait(
                    lis,
                    lissepoly(p_, max(7.0 * e, 10.0 * D.mm)),
                    w_ * (0.40 + 0.60 * np.clip(np.minimum(T_, 1 - T_) / 0.14, 0, 1)),
                )
            lw = np.where(mk, 0, lw)
    cov = np.maximum(D.encre(lw.astype(np.float32)), lis.astype(np.float32) / 255)
    lig = np.zeros((H, W), np.float32)
    ligt = np.zeros((H, W), np.float32)
    if champ is not None:
        R_ = opts.get("reg", TR[opts["rang"]])
        zp = gp == 0
        contour = (
            cv2.dilate(
                ((typ >= 2)).astype(np.uint8),
                cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(max(6 * e, 9 * D.mm)) | 1,) * 2),
            )
            > 0
        )
        mn = opts.get("zmain")
        zc = zp & ~mn if mn is not None else zp
        zc = zc & ~opts["zgorge"] if "zgorge" in opts else zc
        lig, n = D.nervures(champ, R_[4], R_[5], R_[6] * D.mm, R_[8] * e * f, R_[7] * D.mm, evite=contour, zone=zc)
        if mn is not None:
            l2, n = D.nervures(
                champ,
                60,
                110,
                20 * D.mm,
                1.35 * e * f,
                1.2 * D.mm,
                evite=cv2.erode(contour.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0,
                zone=zp & mn,
            )
            lig = np.maximum(lig, l2)
        if "oreille" in opts:
            zo = opts["oreille"] != 0
            if zo.any():
                l3, n = D.nervures(opts["oreille"], 60, 110, 9 * D.mm, 1.3 * e * f, 1.3 * D.mm, zone=zo)
                lig = np.maximum(lig, l3)
        zt = (gp == 2) & (opts["tissu"] > -900) if "tissu" in opts else None
        if zt is not None and zt.any():
            ligt, n = D.nervures(
                np.where(zt, opts["tissu"], 0), 9, 19, 46 * D.mm, 1.9 * e * f, 4.0 * D.mm, evite=contour, zone=zt
            )
    ink = np.stack([bgr(p["ln"]), bgr(p["chn"]), bgr(opts.get("lnv", "#161433"))])
    pl = np.where(D.pid >= 0, D.pid, -1)
    G = gen[pl]
    # couleur du trait : celle de la pièce la plus proche
    if (G < 0).any():
        d, lab = cv2.distanceTransformWithLabels(
            (G < 0).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL
        )
        src = np.flatnonzero(G.ravel() >= 0)
        L0 = lab.ravel()[src]
        mp = np.zeros(lab.max() + 1, np.int64)
        mp[L0] = src
        G = G.ravel()[mp[lab]].reshape(H, W)
    cl = ink[np.clip(G, 0, 2)]
    out = out * (1 - lig[..., None]) + bgr(p["ln"]) * lig[..., None]
    out = out * (1 - ligt[..., None] * 0.9) + bgr(opts.get("lnv", "#161433")) * ligt[..., None] * 0.9
    out = out * (1 - cov[..., None]) + cl * cov[..., None]
    return out, np.maximum(cov, lig * 0)


def courbure(v, t, r=0.0035):
    L, m = lap(v, t)
    m = np.maximum(m, 1e-10)
    N = normals(v, t)
    k = (-(L @ v) / m[:, None] * N).sum(1)
    S = (sp.diags(m) + L * r * r).tocsr()
    return sl.cg(S, np.clip(k, -300, 300) * m, rtol=1e-4, maxiter=200, M=sp.diags(1 / S.diagonal()))[0]
