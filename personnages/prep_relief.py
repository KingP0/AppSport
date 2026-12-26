"""Relief musculaire du modèle masculin reporté sur le modèle féminin (mêmes repères osseux)."""

from chemins import donnee
from corps import *
from scipy.spatial import cKDTree

M = np.load(donnee("base_Male.npz"))
F = np.load(donnee("base_Female.npz"))
vm, tm, hm = M["v"], M["t"], M["h"]
vf, tf, hf = F["v"], F["t"], F["h"]
Nm = normals(Lisse(vm, tm, 0.012)(vm), tm)
Nf = normals(Lisse(vf, tf, 0.012)(vf), tf)


def prof(v, x0, x1, axe, sel, k=60):
    """centre et demi-largeurs par tranche le long d'un axe"""
    s = np.linspace(x0, x1, k)
    r = []
    for q in s:
        m = sel & (np.abs(v[:, axe] - q) < (x1 - x0) / k * 1.2)
        w = v[m]
        o = [i for i in (0, 1, 2) if i != axe]
        r.append(
            [np.nan] * 4
            if len(w) < 8
            else [
                (w[:, o[0]].min() + w[:, o[0]].max()) / 2,
                (w[:, o[1]].min() + w[:, o[1]].max()) / 2,
                np.ptp(w[:, o[0]]) / 2,
                np.ptp(w[:, o[1]]) / 2,
            ]
        )
    r = np.array(r)
    for j in range(4):
        b = np.isnan(r[:, j])
        r[b, j] = np.interp(s[b], s[~b], r[~b, j])
        r[:, j] = np.convolve(np.pad(r[:, j], 3, "edge"), np.ones(7) / 7, "valid")
    return s, r


def coords(v, F):
    sh, el, wr = (0.152, 0.392, 0.641) if F else (0.212, 0.463, 0.706)
    zp, zk, zw, zc, zn = (0.944, 0.535, 1.09, 1.29, 1.485) if F else (0.971, 0.542, 1.11, 1.32, 1.52)
    cx = 0.111 if F else 0.114
    a = np.abs(v[:, 0])
    w = v.copy()
    w[:, 0] = a
    bras = (a > sh + 0.02) & (v[:, 2] > 1.2)
    jam = v[:, 2] < zp - 0.09
    tor = ~bras & ~jam
    U = np.zeros((len(v), 3))
    Z = np.zeros(len(v), int)
    # bras : u = le long de l'os (0 épaule, 1 coude, 2 poignet)
    s, r = prof(w, sh + 0.02, wr + 0.02, 0, bras)
    u = np.interp(a, [sh, el, wr, wr + 0.2], [0, 1, 2, 2.8])
    c = [np.interp(a, s, r[:, j]) for j in range(4)]
    m = bras
    U[m] = np.stack([u, (v[:, 1] - c[0]) / c[2], (v[:, 2] - c[1]) / c[3]], 1)[m]
    Z[m] = 1
    s, r = prof(w, 0.02, zp - 0.05, 2, v[:, 2] < zp - 0.04)
    u = np.interp(v[:, 2], [0, 0.08, zk, zp], [0, 0.15, 1, 2])
    c = [np.interp(v[:, 2], s, r[:, j]) for j in range(4)]
    m = jam
    U[m] = np.stack([(a - c[0]) / c[2], (v[:, 1] - c[1]) / c[3], u * 1.0], 1)[m]
    Z[m] = 2
    s, r = prof(v, zp - 0.10, zn + 0.06, 2, (a < sh + 0.02))
    u = np.interp(v[:, 2], [zp - 0.1, zp, zw, zc, zn, zn + 0.1], [-0.25, 0, 1, 2, 3, 3.4])
    lw = np.interp(v[:, 2], s, r[:, 2])
    lw = np.minimum(lw, sh + 0.02)
    d = np.interp(v[:, 2], s, r[:, 3])
    cy = np.interp(v[:, 2], s, r[:, 1])
    m = tor
    U[m] = np.stack([a / lw, (v[:, 1] - cy) / d, u * 0.9], 1)[m]
    Z[m] = 0
    return U, Z


Um, Zm = coords(vm, False)
Uf, Zf = coords(vf, True)
h = np.zeros(len(vf))
for k in (0, 1, 2):
    a = Zm == k
    b = Zf == k
    W = 0.45
    Km = np.hstack([Um[a], Nm[a] * [1, 1, 1] * W * np.sign([1, 1, 1])])
    Km[:, 3] *= np.where(vm[a][:, 0] < 0, -1, 1)
    Kf = np.hstack([Uf[b], Nf[b] * W])
    Kf[:, 3] *= np.where(vf[b][:, 0] < 0, -1, 1)
    d, i = cKDTree(Km).query(Kf, k=6, workers=2)
    w = 1 / (d + 1e-3) ** 2
    h[b] = (hm[a][i] * w).sum(1) / w.sum(1)
    print(k, np.percentile(d, [50, 90, 99]).round(3))
h = Lisse(vf, tf, 0.0065)(h) * 1.12
a = np.abs(vf[:, 0])
z = vf[:, 2]
y = vf[:, 1]
# poitrine, visage, mains, pieds : relief d'origine conservé
poi = pas(-y, -0.01, 0.02) * pas(z, 1.185, 1.215) * (1 - pas(z, 1.40, 1.43)) * (1 - pas(a, 0.135, 0.16))
k = (1 - poi) * (1 - pas(z, 1.50, 1.53) * (a < 0.14)) * (1 - pas(a, 0.60, 0.64)) * pas(z, 0.10, 0.16)
np.savez_compressed(donnee("base_Female.npz"), **{q: F[q] for q in F.files if q not in ("hm", "km")}, hm=h * k, km=k)
