"""Bottine CC0 (VRoid) : un pied, semelle amincie, contours lissés."""

from chemins import donnee, image, essai, source
import bpy, bmesh, numpy as np
from outils_bl import getco

d = np.load(donnee("tetes", "shoe_HairSample_Female.npz"))
v, t = d["v"].astype(float), d["t"]
k = v[t][:, :, 0].mean(1) > 0
t = t[k]
u, inv = np.unique(t, return_inverse=True)
v = v[u]
t = inv.reshape(-1, 3)
v[:, 0] -= (v[:, 0].min() + v[:, 0].max()) / 2
# ligne de semelle : 0,045 à la pointe -> 0,072 au talon ; ramenée à 0,018 -> 0,024
s = np.clip((v[:, 1] + 0.123) / 0.204, 0, 1)
L = np.interp(s, [0, 0.35, 0.7, 1], [0.043, 0.046, 0.062, 0.071])
C = np.interp(s, [0, 0.35, 0.7, 1], [0.019, 0.017, 0.019, 0.022])
z = v[:, 2]
v[:, 2] = np.where(z < L, z * C / L, C + (z - L) * np.interp(z - L, [0, 0.05, 0.1], [1, 1, 1.0]))
bpy.ops.wm.read_factory_settings(use_empty=True)
bm = bmesh.new()
q, inv = np.unique(np.round(v, 4), axis=0, return_inverse=True)
inv = inv.ravel()
vs = [bm.verts.new(x) for x in q]
for f in inv[t]:
    if len(set(f)) == 3:
        try:
            bm.faces.new([vs[i] for i in f])
        except ValueError:
            pass
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bmesh.ops.join_triangles(bm, faces=bm.faces, angle_face_threshold=0.9, angle_shape_threshold=0.9)
cr = bm.edges.layers.float.get("crease_edge") or bm.edges.layers.float.new("crease_edge")
for e in bm.edges:
    z = [w.co.z for w in e.verts]
    if max(z) < 0.006:
        e[cr] = 0.7  # bord de semelle net
me = bpy.data.meshes.new("b")
bm.to_mesh(me)
o = bpy.data.objects.new("b", me)
bpy.context.collection.objects.link(o)
m = o.modifiers.new("s", "SUBSURF")
m.levels = 3
e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
e.calc_loop_triangles()
V = getco(e)
T = np.array([l.vertices[:] for l in e.loop_triangles])
print(V.min(0), V.max(0), len(V))
np.savez_compressed(donnee("botte.npz"), v=V, t=T)
