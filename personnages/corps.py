"""Corps v2 : modèles existants subdivisés, morphologie lissée (sans marche), relief réel, pose, lissage correctif."""

from chemins import donnee, image, essai, source
import bpy, sys, math, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
from noyau import *
from outils_bl import getco, setco, vise, tourne, lerp
from mathutils import Vector, Matrix, Quaternion

g = lambda x, m, s: np.exp(-0.5 * ((x - m) / s) ** 2)


def lap(v, t):
    p0, p1, p2 = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    fn = np.cross(p1 - p0, p2 - p0)
    a2 = np.maximum(np.linalg.norm(fn, axis=1), 1e-12)
    fu = fn / a2[:, None]
    gr = [
        np.cross(fu, p2 - p1) / a2[:, None],
        np.cross(fu, p0 - p2) / a2[:, None],
        np.cross(fu, p1 - p0) / a2[:, None],
    ]
    ar = a2 / 2
    M = len(v)
    I = []
    J = []
    K = []
    for i in range(3):
        for j in range(3):
            I.append(t[:, i])
            J.append(t[:, j])
            K.append(ar * (gr[i] * gr[j]).sum(1))
    return sp.csr_matrix((np.concatenate(K), (np.concatenate(I), np.concatenate(J))), (M, M)), np.bincount(
        t.ravel(), np.repeat(ar / 3, 3), M
    )


class Lisse:
    """lissage implicite d'un champ sur la peau, rayon r en mètres"""

    def __init__(s, v, t, r):
        L, m = lap(v, t)
        s.m = m
        s.S = (sp.diags(m) + L * r * r).tocsr()
        s.P = sp.diags(1 / s.S.diagonal())

    def __call__(s, f):
        f = np.asarray(f, float)
        u = f.ndim == 1
        f = f.reshape(len(f), -1)
        r = np.empty_like(f)
        for k in range(f.shape[1]):
            r[:, k] = sl.cg(s.S, f[:, k] * s.m, x0=f[:, k], rtol=1e-5, maxiter=400, M=s.P)[0]
        return r[:, 0] if u else r


def ouvrir(sexe):
    bpy.ops.wm.open_mainfile(filepath=donnee(f"base_{sexe}.blend"))
    A = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    b = bpy.data.objects["corps"]
    d = np.load(donnee(f"base_{sexe}.npz"))
    return A, b, d


def os_(A, f):
    """déplace les articulations comme la peau (f : (n,3)->(n,3))"""
    bpy.context.view_layer.objects.active = A
    bpy.ops.object.mode_set(mode="EDIT")
    for e in A.data.edit_bones:
        e.use_connect = False
    p = {e.name: (np.array(e.head), np.array(e.tail)) for e in A.data.edit_bones}
    for e in A.data.edit_bones:
        a, b = p[e.name]
        n = f(a[None])[0]
        e.head = n
        e.tail = n + (b - a)
    bpy.ops.object.mode_set(mode="OBJECT")


def armer(A, b, it=12, fac=0.5, vol=False):
    for m in list(b.modifiers):
        b.modifiers.remove(m)
    m = b.modifiers.new("a", "ARMATURE")
    m.object = A
    m.use_deform_preserve_volume = vol
    if it:
        c = b.modifiers.new("c", "CORRECTIVE_SMOOTH")
        c.iterations = it
        c.factor = fac
        c.rest_source = "ORCO"
        c.use_only_smooth = False
        c.smooth_type = "LENGTH_WEIGHTED"


def lire(b):
    bpy.context.view_layer.update()
    e = b.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = e.to_mesh()
    mw = np.array(b.matrix_world)
    v = getco(me) @ mw[:3, :3].T + mw[:3, 3]
    e.to_mesh_clear()
    return v


def vues(v, t, angs=(0, 40, 90, 180), h=19.6, cy=9.2, W=620, H=1000, col=None):
    V = Y(v)
    N = normals(V, t)
    R = []
    for a in angs:
        r = math.radians(a)
        d = np.array([math.sin(r), 0.04, math.cos(r)]) * 60
        at = np.array([0, cy, 0])
        cam = Cam(at + d, at, f=60 / h, W=W, H=H)
        b = Tampon(cam, [dict(v=V, t=t)])
        n = unit(b.att(N))
        x = np.array([math.cos(r), 0, -math.sin(r)])
        z = np.array([math.sin(r), 0, math.cos(r)])
        L = norm(-0.5 * x + np.array([0, 0.75, 0]) + 0.55 * z)
        s = np.clip(n @ L * 0.55 + 0.45, 0, 1)
        R.append(b.im(s * 230 + 15, 60).astype(np.uint8))
    return np.hstack(R)


if __name__ == "__main__":
    import time

    sx = "Male"
    out = []
    for cl, it, vol in ((0, 0, False), (0, 20, False), (-0.16, 20, False), (-0.16, 20, True)):
        A, b, d = ouvrir(sx)
        v = d["v"]
        t = d["t"]
        N = normals(v, t)
        setco(b.data, v + N * (d["h"] * 1.3)[:, None])
        armer(A, b, it, 0.5, vol)
        T0 = time.time()
        for s, k in (("l", 1), ("r", -1)):
            if cl:
                vise(A, "clavicle_" + s, (k * 1, 0.45, cl - 0.21))
            vise(A, "upperarm_" + s, (0.20 * k, 0, -1))
            vise(A, "lowerarm_" + s, (0.10 * k, -0.25, -1))
        im = vues(lire(b), t)
        print(cl, it, vol, time.time() - T0)
        out.append(im)
    cv2.imwrite(essai("corps.png"), np.vstack([np.hstack(out[:2]), np.hstack(out[2:])]))
