"""Prépare une créature existante (.glb, .gltf, .fbx, .blend) : pose choisie dans ses animations, maillage et textures.
python prep_glb.py fichier sortie [animation] [image]   -> sortie.npz et sortie_*.png"""

import os, sys
import bpy, numpy as np

f, s = sys.argv[1:3]
bpy.ops.wm.read_factory_settings(use_empty=True)
if f.endswith((".glb", ".gltf")):
    bpy.ops.import_scene.gltf(filepath=f)
elif f.endswith(".fbx"):
    bpy.ops.import_scene.fbx(filepath=f)
else:
    bpy.ops.wm.open_mainfile(filepath=f)
S = bpy.context.scene
A = [o for o in bpy.data.objects if o.type == "ARMATURE"]
print("animations", [(a.name, [round(x) for x in a.frame_range]) for a in bpy.data.actions])
if len(sys.argv) > 3 and sys.argv[3] not in ("", "repos"):
    a = bpy.data.actions[int(sys.argv[3])] if sys.argv[3].isdigit() else bpy.data.actions[sys.argv[3]]
    for o in A:
        o.animation_data_create()
        for t in list(o.animation_data.nla_tracks):
            t.mute = True
        o.animation_data.action = a
        if hasattr(o.animation_data, "action_slot") and a.slots:
            o.animation_data.action_slot = a.slots[0]
    S.frame_set(int(sys.argv[4]) if len(sys.argv) > 4 else int(a.frame_range[0]))
elif len(sys.argv) > 3 and sys.argv[3] == "repos":
    for o in A:
        o.data.pose_position = "REST"
bpy.context.view_layer.update()
D = bpy.context.evaluated_depsgraph_get()
V, N, T, UV, MI, OB, o_, MAT, NOM = [], [], [], [], [], [], 0, [], []
for ob in S.objects:
    if ob.type != "MESH" or ob.hide_render or ob.name.startswith("Icosphere"):
        continue
    e = ob.evaluated_get(D)
    m = e.to_mesh()
    m.calc_loop_triangles()
    n = len(m.vertices)
    c = np.empty(n * 3, np.float32)
    m.vertices.foreach_get("co", c)
    w = np.array(e.matrix_world)
    c = c.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]
    t = np.empty(len(m.loop_triangles) * 3, np.int32)
    m.loop_triangles.foreach_get("vertices", t)
    l = np.empty(len(m.loop_triangles) * 3, np.int32)
    m.loop_triangles.foreach_get("loops", l)
    mi = np.empty(len(m.loop_triangles), np.int32)
    m.loop_triangles.foreach_get("material_index", mi)
    u = np.zeros((len(m.loops), 2), np.float32)
    if m.uv_layers:
        q = np.empty(len(m.loops) * 2, np.float32)
        m.uv_layers[0].data.foreach_get("uv", q)
        u = q.reshape(-1, 2)
    ms = [x.name if x else "?" for x in m.materials] or ["?"]
    for x in ms:
        if x not in MAT:
            MAT.append(x)
    if np.linalg.det(w[:3, :3]) < 0:
        t, l = t.reshape(-1, 3)[:, ::-1].ravel(), l.reshape(-1, 3)[:, ::-1].ravel()
    V.append(c)
    T.append(t.reshape(-1, 3) + o_)
    UV.append(u[l].reshape(-1, 3, 2))
    MI.append(np.array([MAT.index(x) for x in ms])[np.minimum(mi, len(ms) - 1)])
    OB.append(np.full(len(mi), len(NOM)))
    NOM.append(ob.name)
    o_ += n
    e.to_mesh_clear()
V = np.concatenate(V)
V = np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1)  # repère du dessin : y en haut, z vers le spectateur
tex = {}
for i, x in enumerate(MAT):
    m = bpy.data.materials.get(x)
    if not m or not m.use_nodes:
        continue
    b = [n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"]
    if not b:
        continue

    def remonte(so):
        """première image trouvée en amont d'une prise"""
        vus, pile = set(), [l.from_node for l in so.links]
        while pile:
            n = pile.pop(0)
            if n in vus:
                continue
            vus.add(n)
            if n.type == "TEX_IMAGE" and n.image:
                return n.image
            pile += [l.from_node for p in n.inputs for l in p.links]

    for k, p in (("couleur", "Base Color"), ("normale", "Normal"), ("rug", "Roughness"), ("lum", "Emission Color")):
        im = remonte(b[0].inputs[p]) if p in b[0].inputs else None
        if im:
            g = f"{s}_{i}_{k}.png"
            im.filepath_raw, im.file_format = g, "PNG"
            im.save()
            tex[f"{i}_{k}"] = os.path.basename(g)
    tex[f"{i}_teinte"] = [round(v, 3) for v in b[0].inputs["Base Color"].default_value]
OS, MO = [], []
Q = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float)
for o in A:
    for b in o.evaluated_get(D).pose.bones:
        OS.append(b.name)
        MO.append(Q @ np.array(o.matrix_world @ b.matrix))
np.savez_compressed(s + ".npz", v=V, os=np.array(OS), mos=np.array(MO), t=np.concatenate(T), uv=np.concatenate(UV), mi=np.concatenate(MI), ob=np.concatenate(OB), mat=np.array(MAT), noms=np.array(NOM), tex=np.array([repr(tex)]))
print(len(V), "sommets", sum(map(len, T)), "triangles", MAT, NOM[:12], tex)
