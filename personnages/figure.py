"""Une figure complète : python3 figure.py Male|Female RANG [echelle] -> images/{M,F}_{rang}.png (fond transparent)"""

from chemins import donnee, image, essai, source
import sys, os, time
from perso import *
from garde_robe import *
from mains import mains
from rangs import forme as mesures, RG, SUITE
from poses_rangs import *
from chair3d import *
from tissu import CINE


def niv(r):
    r = r.rstrip("+")
    return r[:-1] if r in ("E1", "E2", "D1", "D2") else r


def tniv(r):
    return (NIV[niv(r)] + NIV[niv(SUITE[r[:-1]])]) / 2 if r[-1] == "+" else NIV[niv(r)]


def objet_tete(sexe, A, f, k, t, joues, dz=0.0, agr=1.0):
    e = k["HH"] / (500 * U[sexe]) * agr
    z0 = (1.60 if sexe == "Male" else 1.55) + (f.jambe - 1) * 0.86
    me = k["menton"] + dz
    m = tete_monde(A, f, e, me - z0 - ZM[sexe] * e, -0.012 if sexe == "Male" else -0.006)
    return m


_di = {}


def doigts_id(sexe, b):
    """numéro du doigt dominant par sommet (0 : pas un doigt)"""
    if sexe not in _di:
        G = [g.name for g in b.vertex_groups]
        k = np.zeros(len(G), int)
        for i, n in enumerate(G):
            for j, d in enumerate(("thumb", "index", "middle", "ring", "pinky")):
                if n.startswith(d) and not n.startswith("thumb_01"):
                    k[i] = j + 1
        W = np.zeros((len(b.data.vertices), 6), np.float32)
        for i, v in enumerate(b.data.vertices):
            for g in v.groups:
                W[i, k[g.group]] += g.weight
        _di[sexe] = np.where(W[:, 1:].max(1) > 0.5, W[:, 1:].argmax(1) + 1, 0)
    return _di[sexe]


def scene(sexe, r, cam, opt):
    N = niv(r)
    t = tniv(r)
    k = mesures(sexe, r)
    P = PJ(sexe, r.rstrip("+"))
    P["HH"] = k["HH"]
    A, b, w, T, uv, f, v, K, V = corps_chair(sexe, r, k, P, mains)
    CINE.update(K=K, dz=V.dz, arbre=cKDTree(V.repos))
    L = []
    d = patron(sexe)
    r0 = np.load(donnee(f"base_{sexe}.npz"))["v"]
    L.append(
        dict(nom="corps", genre="peau", v=Y(v), t=T, rest=r0, cut=(r0[:, 2] - 0.165) * 50, lock=doigts_id(sexe, b))
    )
    jo = dict(E2=1.9, D2=1.0).get(r, 0.0) if r[-1] != "+" else {"E2+": 1.45, "D2+": 0.5}.get(r, 0.0)
    m = objet_tete(sexe, A, f, k, t, jo, opt.get("dz", 0), opt.get("agr", 1 + 0.07 * min(t, 1)))
    HV, HT, tag, xy, ou = forme_tete(sexe, t, jo)
    ko = ~((HV[HT][:, :, 2].min(1) < -0.062) & (tag == 1))
    HT = HT[ko]
    tag = tag[ko]
    V = m(HV)
    nc = np.zeros(len(HV), bool)
    nc[np.unique(HT[tag == 1])] = True
    bv = L[0]["v"]
    hz = float(V[nc][:, 1].mean()) if nc.any() else 0.0
    if nc.any():  # le bas du cou de la tête s'enfonce dans le cou du corps : pas de marche
        zo = np.flatnonzero(
            (np.abs(bv[:, 1] - hz) < 1.6)
            & (np.hypot(bv[:, 0] - V[nc][:, 0].mean(), bv[:, 2] - V[nc][:, 2].mean()) < 1.5)
        )
        Nb = normals(bv, T)
        j = zo[cKDTree(bv[zo]).query(V[nc])[1]]
        wc = (1 - pas(HV[nc][:, 2], -0.060, -0.012))[:, None]
        V = V.copy()
        V[nc] = V[nc] + wc * (bv[j] - 0.025 * Nb[j] - V[nc])
    n = normals(V, HT)
    e = (HV - [0, -0.005, 0.07]) / np.array([0.085, 0.108, 0.135]) ** 2
    e = unit(e) @ m.R.T
    e = np.stack([e[:, 0], e[:, 2], -e[:, 1]], 1)
    q = 0.62 * pas(-HV[:, 1], -0.02, 0.05)[:, None]
    L.append(
        dict(nom="tete", genre="visage", v=V, t=HT, n=unit(n * (1 - q) + e * q), xy=xy, hv=HV, tag=tag, geo=n, ou=ou)
    )
    st, vol, lo, ve = opt.get("cheveux", ("S", 1, 1, 1))
    H = [
        (a[0], a[1], (a[2][0] * (1 if a[2][0] < 120 else ve),) + tuple(a[2][1:])) + tuple(a[3:])
        for a in VF.H["M" if sexe == "Male" else "F", st]
    ]
    H = [
        (
            (a[0], a[1] + 4.5 * math.sin(i * 2.4) - 1.5)
            + a[2:5]
            + (dict(a[5] if len(a) > 5 else {}, r0=min(0.72, (a[5] if len(a) > 5 else {}).get("r0", 1))),)
            if st == "S" and sexe == "Male" and 22 < a[1] < 40 and not (a[5] if len(a) > 5 else {}).get("b")
            else a
        )
        for i, a in enumerate(H)
    ]
    av = (m.R @ np.array([0, -1.0, 0]))[0]
    mi = opt.get("miroir", av > 0.05)
    G = guides(
        H,
        vol,
        lo,
        sexe,
        miroir=mi,
        kw=opt.get("meche", 1.38 if st == "E" else 1.15),
        recul=72.0 if st == "E" else 0.0,
    )
    h = rubans(G, sexe, m, cam)
    h.update(
        nom="meches",
        genre="cheveux",
        teinte=np.array([1.0 if (g_["o"].get("b") or g_["P"][-1][2] < 45) else 0.0 for g_ in G]),
    )
    L.append(h)
    if sexe == "Female" and st == "S":
        a_, b_ = np.meshgrid(np.linspace(0, 2 * np.pi, 33), np.linspace(0, np.pi, 17))
        q_ = (
            np.stack([np.cos(a_) * np.sin(b_) * 80, np.cos(b_) * 46, np.sin(a_) * np.sin(b_) * 62], -1)
            * (1 + 0.10 * np.sin(a_ * 5))[..., None]
        )
        d_ = np.array(
            [
                math.cos(math.radians(56)) * math.sin(math.radians(178)),
                -math.sin(math.radians(56)),
                math.cos(math.radians(56)) * math.cos(math.radians(178)),
            ]
        )
        c_ = C_ + RA * 1.16 * d_
        q_ = (q_ + c_) * ([-1, 1, 1] if mi else 1)
        g_ = np.arange(a_.size).reshape(a_.shape)
        e_ = np.stack([g_[:-1, :-1], g_[1:, :-1], g_[1:, 1:], g_[:-1, 1:]], -1).reshape(-1, 4)
        L.append(
            dict(
                nom="attache",
                genre="tissu",
                mat=opt.get("attache", dict(c=("#F2AE35", "#B06A1E", "#6E3A16"))),
                v=m(vers_tete(q_.reshape(-1, 3), sexe)),
                t=np.concatenate([e_[:, [0, 1, 2]], e_[:, [0, 2, 3]]]),
                rest=np.zeros((a_.size, 3)),
                motif=None,
            )
        )
    te = Tenue(sexe, A, f, v, T, P)
    opt["tenue"](te)
    L += te.R
    L[0]["cut"] = (
        np.minimum(
            L[0]["cut"],
            (
                0.040
                + 0.050 * pas(np.abs(r0[:, 0]), te.sh + 0.01, te.sh + 0.06) * pas(r0[:, 2], 1.375, 1.400)
                - te.couvre(r0)
            )
            * 50,
        )
        if hasattr(te, "couvre")
        else L[0]["cut"]
    )
    for z0_, z1_ in getattr(te, "cache", []):
        L[0]["cut"] = np.minimum(
            L[0]["cut"],
            np.maximum(z0_ - r0[:, 2], r0[:, 2] - z1_) * 50
            + np.where(np.abs(r0[:, 0]) > (0.30 if sexe == "Male" else 0.26), 9, 0),
        )
    return L, m, f, b


FO = dict(E=0.10, D=0.12, C=0.13, B=0.14, A=0.15, S=0.16, SS=0.17, SSS=0.18)


def trous_tissu(D, al, out):
    """petits jours entre deux pièces de tissu (pan de ceinture et pantalon) : bouchés à l'encre"""
    n, L, st, _ = cv2.connectedComponentsWithStats((al < 0.5).astype(np.uint8), connectivity=4)
    ti = np.array([q["genre"] in ("tissu", "cuir") for q in D.P] + [False])
    for i in np.flatnonzero(st[:, cv2.CC_STAT_AREA] < 1100 * (D.ech / 2) ** 2):
        if i == 0:
            continue
        x, y, w, h = st[i, :4]
        s = (slice(max(y - 14, 0), y + h + 14), slice(max(x - 14, 0), x + w + 14))
        m = L[s] == i
        an = (cv2.dilate(m.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0) & (D.pid[s] >= 0)
        if an.any() and ti[D.pid[s][an]].all():
            al[s][m] = 1.0
            out[s][m] = bgr("#161433")
    m = (al > 0.5) & (al < 1)
    return al, out


def rendre(sexe, r, ech=1.0, ss=2, cadre=None, opt=None, W=1300, H=1500):
    from tenues import OPT

    o = dict(OPT[sexe][r.rstrip("+")])
    o.update(opt or {})
    N = niv(r)
    T0 = time.time()
    if r[-1] == "+":  # définition des muscles : à mi-chemin aussi
        q_ = SUITE[r[:-1]]
        ra_ = o.get("reg", TR[N])
        rb_ = OPT[sexe][q_].get("reg", TR[niv(q_)])
        o["reg"] = tuple((a + b) / 2 for a, b in zip(ra_, rb_))
    cx = o.get("cx", 3.0)
    cadre = cadre or (0, 10.35, 2.18)
    cam = Cam(
        (cadre[0] + cx, 12.3, 52), (cadre[0], cadre[1], 0), f=cadre[2], W=int(W * ech * ss), H=int(H * ech * ss)
    )
    L, m, f, b = scene(sexe, r, cam, o)
    print("scène %.1f" % (time.time() - T0), flush=True)
    D = Dessin(cam, L, lum=o.get("lum", (-0.55, 0.80, 0.62)))
    kk = courbure(L[0]["v"] / 10, L[0]["t"])
    ra = np.abs(L[0]["rest"][:, 0])
    kk = kk * (
        1
        + 0.85
        * pas(ra, 0.17, 0.24)
        * (1 - pas(ra, 0.66, 0.70))
        * (L[0]["rest"][:, 2] > 1.2)
        * (np.clip(NIV[niv(r)], 0.3, 1))
    )
    ch = np.zeros(D.H * D.W, np.float32)
    i, tr, lin, tt = lin_(D, 0)
    ch[D.b.idx[i]] = lin(kk)
    kt = courbure(L[1]["v"] / 10, L[1]["t"], 0.0018)
    i3, _, l3, _ = lin_(D, 1)
    ot = l3(L[1]["ou"]) > 0.5
    ce = np.zeros(D.H * D.W, np.float32)
    ce[D.b.idx[i3]] = l3(kt) * ot
    ch = ch.reshape(D.H, D.W)
    X = np.zeros((D.H * D.W, 3), np.float32)
    X[D.b.idx[i]] = lin(L[0]["rest"])
    wr = 0.706 if sexe == "Male" else 0.641
    mn = (np.abs(X[:, 0]) > wr + 0.012).reshape(D.H, D.W)
    zco = (
        (np.abs(X[:, 0]) < 0.125) & (X[:, 2] > (1.455 if sexe == "Male" else 1.425)) & (np.abs(X[:, 2]) > 0)
    ).reshape(D.H, D.W)
    ct = np.full(D.H * D.W, -999.0, np.float32)
    if o.get(
        "plis"
    ):  # essai laissé de côté : traits de pli sur pantalon et haut (les images de l'app sont faites sans)
        for j, p_ in enumerate(L):
            if p_["genre"] in ("tissu", "cuir") and p_["nom"] in ("pantalon", "brassiere"):
                i2, _, l2, _ = lin_(D, j)
                ct[D.b.idx[i2]] = l2(courbure(p_["v"] / 10, p_["t"], 0.006))
    zg = ((np.abs(X[:, 0]) < 0.10) & (X[:, 2] > (1.525 if sexe == "Male" else 1.488))).reshape(D.H, D.W)
    q = dict(o, rang=N, zgorge=zg, oreille=ce.reshape(D.H, D.W), zmain=mn, zcou=zco, tissu=ct.reshape(D.H, D.W))
    q.setdefault("creux0", 30 if NIV[N] > 0.5 else 40)
    q.setdefault("creux1", 58 if NIV[N] > 0.5 else 75)
    out, info = compose(D, sexe, N, tniv(r), q)
    out, cov = encrage(D, out, sexe, q, ch)
    al = np.maximum((D.pid >= 0).astype(np.float32), cov)
    al, out = trous_tissu(D, al, out)
    print("rendu %.1f" % (time.time() - T0), flush=True)
    # dégradé : plus sombre vers les pieds
    h = np.linspace(0, 1, D.H)[:, None]
    hy = np.array([D.cam.proj(np.array([[0, z, 0.0]]))[0, 1] for z in (12.0, 0.0)])
    g = np.clip((np.arange(D.H) - hy[0]) / (hy[1] - hy[0]), 0, 1)[:, None, None] * o.get("degrade", 0.30)
    out = out * (1 - g) + out * (bgr("#4a4378") / 255.0) * g
    S = (int(W * ech), int(H * ech))
    pm = cv2.resize(out * al[..., None], S, interpolation=cv2.INTER_AREA)
    a = cv2.resize(al, S, interpolation=cv2.INTER_AREA)
    return np.dstack([np.clip(pm / np.maximum(a[..., None], 1e-3), 0, 255), a * 255]).astype(np.uint8), D


if __name__ == "__main__":
    sx, r = sys.argv[1:3]
    e = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
    im, D = rendre(sx, r, e)
    cv2.imwrite(image(f"{sx[0]}_{r}.png"), im)
    import json

    nm = [p["nom"] for p in D.P]
    s = D.W / im.shape[1]

    def cadre_(n, y1=None):
        ys, xs = np.nonzero(D.pid == nm.index(n))
        m = ys <= ys.min() + (ys.max() - ys.min()) * (y1 or 1)
        return [round(float(v) / s, 1) for v in (xs[m].min(), ys[m].min(), xs[m].max(), ys[m].max())]

    json.dump(
        dict(visage=cadre_("tete"), bassin=cadre_("pantalon", 0.10), pieds=cadre_("bottes")),
        open(image(f"{sx[0]}_{r}.json"), "w"),
    )
