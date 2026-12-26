from chemins import donnee, image, essai, source
from poses import *
import sys


def vue_main(
    A,
    v,
    t,
    s="l",
    vues_=(("haut", (0, 0, 1)), ("dessous", (0, 0, -1)), ("avant", (0, -1, 0)), ("bout", (1, 0, 0))),
    W=520,
    taille=0.26,
    centre=None,
):
    """v en repère Blender ; dessine la main et ses os"""
    p = A.pose.bones
    V = v
    N = normals(V, t)
    c = np.array(p["middle_01_" + s].head) if centre is None else np.array(centre)
    R = []
    M = Y(V)
    NN = normals(M, t)
    for nom, d in vues_:
        d = np.array(d, float)
        d /= np.linalg.norm(d)
        dm = np.array([d[0], d[2], -d[1]])
        cm = np.array([c[0], c[2], -c[1]]) * 10
        cam = Cam(cm + dm * 60 + np.array([1e-3, 0, 1e-3]), cm, f=60 / (taille * 10), W=W, H=W)
        b = Tampon(cam, [dict(v=M, t=t)])
        n = unit(b.att(NN))
        L = norm(dm + np.array([-0.4, 0.6, 0.3]))
        sh = np.clip(n @ L * 0.55 + 0.45, 0, 1)
        im = cv2.cvtColor(b.im(sh * 225 + 20, 60).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        for k in ("thumb", "index", "middle", "ring", "pinky"):
            pts = [np.array(p[f"{k}_0{i}_{s}"].head) for i in (1, 2, 3)] + [np.array(p[f"{k}_04_leaf_{s}"].head)]
            q = cam.proj(Y(np.array(pts)))[:, :2]
            cv2.polylines(
                im,
                [np.round(q).astype(np.int32)],
                False,
                (0, 0, 255) if k == "thumb" else (255, 120, 0),
                2,
                cv2.LINE_AA,
            )
        cv2.putText(im, nom, (8, 22), 0, 0.7, (255, 255, 255), 2)
        R.append(im)
    return np.hstack(R)


if __name__ == "__main__":
    A, b, w, t, uv, f = modele("Male", greffe=False, rel=1)
    armer(A, b, 6, 0.5, False)
    v = lire(b)
    cv2.imwrite(
        essai("mains.png"),
        np.vstack(
            [
                vue_main(A, v, t, "l"),
                vue_main(
                    A,
                    v,
                    t,
                    "l",
                    vues_=(
                        ("34a", (1, -1, 0.6)),
                        ("34b", (1, -1, -0.6)),
                        ("34c", (1, 1, 0.6)),
                        ("34d", (-0.5, -1, -1)),
                    ),
                ),
            ]
        ),
    )
