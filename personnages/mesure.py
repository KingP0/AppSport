from chemins import donnee, image, essai, source
from poses import *


def bras_bas(A, q=0.05):
    for s, k in (("l", 1), ("r", -1)):
        tourne(A, "clavicle_" + s, (0, 1, 0), k * 0.20)
        vise(A, "upperarm_" + s, (q * k, 0, -1))
        vise(A, "lowerarm_" + s, (0.08 * k, -0.2, -1))


def mesure(sexe, k):
    A, b, w, t, uv, f = modele(sexe, **dict(k, abd=0.30))
    armer(A, b, 14, 0.5, False)
    bras_bas(A)
    v = aisselles(w, lire(b), t, f)
    sol = v[:, 2].min()
    v[:, 2] -= sol
    d = np.load(donnee(f"base_{sexe}.npz")) if sexe not in _r else _r[sexe]
    _r[sexe] = d
    r = d["v"]
    a = np.abs(r[:, 0])
    z = r[:, 2]
    x = np.abs(v[:, 0])
    M = {}
    bras = (a > f.sh + 0.0) & (z > 1.2)
    tor = ~bras
    M["epaules"] = 2 * x[(a > f.sh - 0.03) & (a < f.sh + 0.17) & (z > 1.2)].max()
    M["joints"] = float(
        np.linalg.norm(np.array(A.pose.bones["upperarm_l"].head) - np.array(A.pose.bones["upperarm_r"].head))
    )
    dz = (f.jambe - 1) * 0.86
    V = v[:, 2]
    M["taille"] = min(2 * x[tor & (np.abs(V - q) < 0.006)].max() for q in np.arange(1.04, 1.22, 0.01) + dz - sol * 0)
    M["hanches"] = max(2 * x[tor & (np.abs(V - q) < 0.006)].max() for q in np.arange(0.93, 1.02, 0.01) + dz)
    g = (v[:, 0] > 0) & (z < 0.86)
    M["cuisse"] = max(np.ptp(v[g & (np.abs(V - q) < 0.006), 0]) for q in np.arange(0.66, 0.80, 0.01) + dz)
    zc = 1.555 if sexe == "Male" else 1.512
    M["cou"] = 2 * x[tor & (np.abs(z - zc) < 0.004) & (a < 0.13)].max()
    M["entrejambe"] = float(V[(a < 0.006) & (z > 0.83) & (z < 0.97)].min())
    p = A.pose.bones
    M["bras"] = float((p["lowerarm_l"].head - p["upperarm_l"].head).length)
    M["avant"] = float((p["hand_l"].head - p["lowerarm_l"].head).length)
    M["main"] = float(
        np.linalg.norm(w[a > f.wr + 0.02][np.argmax(np.abs(w[a > f.wr + 0.02][:, 0]))] - np.array([0, 0, 0])) * 0
        + np.abs(w[:, 0]).max()
        - (np.array(A.data.bones["hand_l"].head_local)[0])
    )
    g = (z < 0.14) & (v[:, 0] > 0)
    M["pied"] = float(np.ptp(v[g, 1]))
    M["epz"] = float(p["upperarm_l"].head.z - sol)
    return M


_r = {}
if __name__ == "__main__":
    for s in ("Male", "Female"):
        print(s, {k: round(v, 3) for k, v in mesure(s, {}).items()})
