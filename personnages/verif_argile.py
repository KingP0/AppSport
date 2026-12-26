from chemins import donnee, image, essai, source
from verif_angles import *
import gc

for sx in sys.argv[1].split(","):
    for r in sys.argv[2].split(","):
        k = mesures(sx, r)
        P = PJ(sx, r)
        P["HH"] = k["HH"]
        A, b, w, T, uv, f, x, K, V = corps_chair(sx, r, k, P, mains, True)
        hc = float(np.array(A.pose.bones["spine_03"].head)[2] * 10)
        cx = float(np.array(A.pose.bones["spine_03"].head)[0] * 10)
        h = {"SSS": 11.6, "SS": 11.4, "S": 10.6, "B": 11.6}.get(r, 10.2)
        cy = hc + {"SSS": 2.6, "SS": 2.2, "S": 2.0}.get(r, 1.2)
        im = np.hstack(
            [
                vue(x, T, a, cx=cx * math.cos(math.radians(a)) if a in (0, 180) else 0, cy=cy, h=h, Wd=760, Hd=760)
                for a in (0, 45, -45, 180)
            ]
        )
        cv2.imwrite(essai(f"argile_{sx[0]}_{r}.png"), im)
        del V
        gc.collect()
