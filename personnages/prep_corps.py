"""Prépare une fois le corps existant : soudure, subdivision x2, relief sculpté converti en hauteur réelle (Poisson filtré)."""

from chemins import donnee, image, essai, source
import bpy, sys, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
from noyau import *
from outils_bl import getco, setco

n = sys.argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=B_ + f"Superhero_{n}_FullBody.gltf")
for o in list(bpy.data.objects):
    if o.name.startswith("Icosphere"):
        bpy.data.objects.remove(o)
A = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
b = [o for o in bpy.data.objects if o.name.lower().startswith("superhero")][0]
for o in list(bpy.data.objects):
    if o.type == "MESH" and o is not b:
        bpy.data.objects.remove(o)
b.name = "corps"
bpy.context.view_layer.objects.active = b
b.select_set(True)
for m in list(b.modifiers):
    b.modifiers.remove(m)
w = b.modifiers.new("w", "WELD")
w.merge_threshold = 1e-5
bpy.ops.object.modifier_apply(modifier="w")
s = b.modifiers.new("s", "SUBSURF")
s.levels = 2
s.render_levels = 2
s.uv_smooth = "PRESERVE_BOUNDARIES"
bpy.ops.object.modifier_apply(modifier="s")
print(n, len(b.data.vertices), len(b.data.polygons), tuple(b.location), tuple(b.scale), b.parent)
me = b.data
me.calc_loop_triangles()
v = getco(me)
t = np.array([l.vertices[:] for l in me.loop_triangles])
lo = np.array([l.loops[:] for l in me.loop_triangles])
uv = np.empty(len(me.loops) * 2, np.float32)
me.uv_layers[0].data.foreach_get("uv", uv)
uv = uv.reshape(-1, 2)[lo]
# --- hauteur : grad h = -(nx T + ny B)/nz
N = normals(v, t)
inv, Ta, Bi = tangentes(v, t, uv, N)
cr = carte_relief(n, 2.5)
G = np.zeros((len(t), 3))
W = 0
for bc in ((1 / 3, 1 / 3, 1 / 3), (0.6, 0.2, 0.2), (0.2, 0.6, 0.2), (0.2, 0.2, 0.6)):
    bc = np.array(bc)
    u = (uv * bc[None, :, None]).sum(1)
    q = ech(cr, u)
    nz = np.sqrt(np.clip(1 - (q**2).sum(1), 0.05, 1))
    T_ = (Ta[inv] * bc[None, :, None]).sum(1)
    B__ = (Bi[inv] * bc[None, :, None]).sum(1)
    G -= (q[:, :1] * T_ + q[:, 1:] * B__) / nz[:, None]
    W += 1
G /= W
gn = np.linalg.norm(G, axis=1)
G *= np.minimum(1, 1.6 / np.maximum(gn, 1e-9))[:, None]
p0, p1, p2 = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
fn = np.cross(p1 - p0, p2 - p0)
a2 = np.linalg.norm(fn, axis=1)
a2 = np.maximum(a2, 1e-12)
fu = fn / a2[:, None]
gr = [np.cross(fu, p2 - p1) / a2[:, None], np.cross(fu, p0 - p2) / a2[:, None], np.cross(fu, p1 - p0) / a2[:, None]]
ar = a2 / 2
M = len(v)
b_ = np.zeros(M)
I = []
J = []
K = []
for i in range(3):
    np.add.at(b_, t[:, i], ar * (gr[i] * G).sum(1))
    for j in range(3):
        I.append(t[:, i])
        J.append(t[:, j])
        K.append(ar * (gr[i] * gr[j]).sum(1))
L = sp.csr_matrix((np.concatenate(K), (np.concatenate(I), np.concatenate(J))), (M, M))
mass = np.bincount(t.ravel(), np.repeat(ar / 3, 3), M)
H = {}
for nom, lam in (("h", (2 * np.pi / 0.55) ** 2),):
    S = (L + sp.diags(mass * lam)).tocsr()
    P = sp.diags(1 / S.diagonal())
    h, info = sl.cg(S, b_, rtol=1e-6, maxiter=4000, M=P)
    H[nom] = h
    print(nom, info, np.percentile(h * 1000, [1, 5, 25, 50, 75, 95, 99]).round(2), "mm")
np.savez_compressed(donnee(f"base_{n}.npz"), v=v, t=t, uv=uv.astype(np.float32), h=H["h"], lo=lo)
bpy.ops.wm.save_as_mainfile(filepath=donnee(f"base_{n}.blend"))
