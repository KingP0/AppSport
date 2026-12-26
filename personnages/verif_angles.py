"""contrôle multi-angles en argile : python3 verif_angles.py Sexe R1,R2 [angles] [zoom] -> essais/angles.png"""

from chemins import donnee, image, essai, source
from poses_rangs import *
from mains import mains
from rangs import forme as mesures
from chair3d import *
import time


def corps(sexe, r, dire=True, P=None, relache=True):
    k = mesures(sexe, r)
    P = dict(P or PJ(sexe, r))
    P["HH"] = k["HH"]
    kk = {a: c for a, c in k.items() if a in Forme.D}
    A, b, w, T, uv, f = modele(sexe, **dict(kk, abd=0, flex=(0, 0), vrille=(0, 0), trapup=(0, 0), pron=(0, 0)))
    corps_pose(A, P, mains)
    print(sexe[0], r) if dire else 0
    K = bras_tous(A, P, dire)
    W, G = poids(sexe)
    x = peau(w, W, G, A, K)
    return A, w, T, x, K, P, f


def vue(x, T, ang, cx=0.0, cy=15.0, h=9.6, Wd=560, Hd=560, site=0.0):
    r = math.radians(ang)
    d = np.array([math.sin(r), math.sin(math.radians(site)), math.cos(r)]) * 60
    at = np.array([cx, cy, 0.0])
    V = Y(x)
    N = normals(V, T)
    cam = Cam(at + d, at, f=60 / h, W=Wd, H=Hd)
    b = Tampon(cam, [dict(v=V, t=T)])
    n = unit(b.att(N))
    vv = unit(cam.pos - b.att(b.V))
    n[(n * vv).sum(1) < 0] *= -1
    L = norm(np.array([-0.5 * math.cos(r) + 0.6 * math.sin(r), 0.75, 0.5 * math.sin(r) + 0.6 * math.cos(r)]))
    s = np.clip(n @ L * 0.55 + 0.45, 0, 1)
    return b.im(s * 225 + 20, 60).astype(np.uint8)


if __name__ == "__main__":
    R = []
    for r in sys.argv[2].split(","):
        T0 = time.time()
        k = mesures(sys.argv[1], r)
        P = PJ(sys.argv[1], r)
        P["HH"] = k["HH"]
        A, b, w, T, uv, f, x, K, V = corps_chair(sys.argv[1], r, k, P, mains)
        print("  %.1f s" % (time.time() - T0))
        an = [float(a) for a in sys.argv[3].split(",")] if len(sys.argv) > 3 else (0, 45, -45, 180)
        h = float(sys.argv[4]) if len(sys.argv) > 4 else 9.6
        hc = float(np.array(A.pose.bones["spine_03"].head)[2] * 10)
        R.append(np.hstack([vue(x, T, a, cy=hc + 1.6, h=h) for a in an]))
    cv2.imwrite(essai("angles.png"), np.vstack(R))
