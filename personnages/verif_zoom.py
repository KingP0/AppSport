"""python3 verif_zoom.py Sexe R 'cx,cy,h,angle;...' : gros plans en argile"""

from chemins import donnee, image, essai, source
from verif_angles import *

if __name__ == "__main__":
    sx, r = sys.argv[1:3]
    k = mesures(sx, r)
    P = PJ(sx, r)
    P["HH"] = k["HH"]
    A, b, w, T, uv, f, x, K, V = corps_chair(sx, r, k, P, mains, False)
    np.savez(essai("pose.npz"), w=w, T=T, x=x, dz=V.dz)
    for s in "lr":
        print(
            s,
            "épaule",
            np.round(K[s]["H"] * 10, 1),
            "coude",
            np.round(K[s]["K"] * 10, 1),
            "poignet",
            np.round(K[s]["C"] * 10, 1),
        )
    R = []
    for q in sys.argv[3].split(";"):
        cx, cy, h, a = [float(z) for z in q.split(",")]
        R.append(vue(x, T, a, cx=cx, cy=cy, h=h, Wd=620, Hd=620))
    cv2.imwrite(essai("zoom.png"), np.hstack(R))
