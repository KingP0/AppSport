"""Corps niveau 1 (quads, poids des os) : sert de patron aux vêtements."""

from chemins import donnee, image, essai, source
import bpy, sys, numpy as np
from noyau import *
from outils_bl import getco

for n in ("Male", "Female"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=B_ + f"Superhero_{n}_FullBody.gltf")
    b = [o for o in bpy.data.objects if o.name.lower().startswith("superhero")][0]
    bpy.context.view_layer.objects.active = b
    for o in bpy.data.objects:
        o.select_set(o is b)
    for m in list(b.modifiers):
        b.modifiers.remove(m)
    w = b.modifiers.new("w", "WELD")
    w.merge_threshold = 1e-5
    bpy.ops.object.modifier_apply(modifier="w")
    # triangles -> quads avant subdivision : grille plus régulière
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.tris_convert_to_quads(face_threshold=1.0, shape_threshold=1.2)
    bpy.ops.object.mode_set(mode="OBJECT")
    s = b.modifiers.new("s", "SUBSURF")
    s.levels = 1
    bpy.ops.object.modifier_apply(modifier="s")
    me = b.data
    v = getco(me)
    Q = np.array([p.vertices[:] for p in me.polygons if len(p.vertices) == 4])
    G = [g.name for g in b.vertex_groups]
    W = np.zeros((len(v), len(G)), np.float32)
    for i, q in enumerate(me.vertices):
        for g in q.groups:
            W[i, g.group] = g.weight
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    print(n, len(v), len(Q), len(me.polygons))
    np.savez_compressed(donnee(f"patron_{n}.npz"), v=v, q=Q, W=W, G=np.array(G))
