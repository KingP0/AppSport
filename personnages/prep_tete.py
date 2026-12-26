"""Tête CC0 (VRoid) : visage + crâne soudés, yeux et bouche refermés, subdivisée pour des contours lisses."""

from chemins import donnee, image, essai, source
import bpy, bmesh, numpy as np, sys
from mathutils import Vector

for n in sys.argv[1:]:
    d = np.load(donnee("tetes", f"{n}.npz"), allow_pickle=True)
    M = [str(m) for m in d["visage_mat"]]
    cm = [str(m) for m in d["corps_mat"]]
    v, t, mi = d["visage_v"], d["visage_t"], d["visage_mi"]
    b, bt, bi = d["corps_v"], d["corps_t"], d["corps_mi"]
    sk = t[mi == [i for i, m in enumerate(M) if m.endswith("Face_00_SKIN")][0]]
    sb = bt[np.isin(bi, [i for i, m in enumerate(cm) if "SKIN" in m]) & (b[bt][:, :, 2].min(1) > -0.085)]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bm = bmesh.new()
    V = np.concatenate([v, b])
    T = np.concatenate([sk, sb + len(v)])
    tag = np.r_[np.zeros(len(sk), int), np.ones(len(sb), int)]
    u, inv = np.unique(np.round(V, 4), axis=0, return_inverse=True)
    inv = inv.ravel()
    us = np.unique(inv[T])
    mp = -np.ones(len(u), int)
    mp[us] = np.arange(len(us))
    vs = [bm.verts.new(u[i]) for i in us]
    for f, g in zip(mp[inv[T]], tag):
        if len(set(f)) < 3:
            continue
        try:
            q = bm.faces.new([vs[i] for i in f])
            q.material_index = int(g)
            q.smooth = True
        except ValueError:
            pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0006)
    bm.edges.ensure_lookup_table()
    # trous : yeux, bouche
    bd = [e for e in bm.edges if e.is_boundary]
    seen = set()
    L = []
    for e in bd:
        if e in seen:
            continue
        st = [e]
        grp = []
        while st:
            x = st.pop()
            if x in seen:
                continue
            seen.add(x)
            grp.append(x)
            for w in x.verts:
                for y in w.link_edges:
                    if y.is_boundary and y not in seen:
                        st.append(y)
        L.append(grp)
    for grp in L:
        c = np.mean([np.array(w.co) for e in grp for w in e.verts], 0)
        print(n, len(grp), c.round(3))
        if c[2] > -0.03:
            r = bmesh.ops.holes_fill(bm, edges=grp, sides=0)
            for f in r["faces"]:
                f.material_index = 2
                f.smooth = True
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # triangles -> quads pour une subdivision propre
    bmesh.ops.join_triangles(bm, faces=bm.faces, angle_face_threshold=0.7, angle_shape_threshold=0.7)
    me = bpy.data.meshes.new("t")
    bm.to_mesh(me)
    o = bpy.data.objects.new("t", me)
    bpy.context.collection.objects.link(o)
    s = o.modifiers.new("s", "SUBSURF")
    s.levels = 3
    s.render_levels = 3
    for _ in range(3):
        me.materials.append(bpy.data.materials.new("m"))
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    e.calc_loop_triangles()
    q = np.empty(len(e.vertices) * 3, np.float32)
    e.vertices.foreach_get("co", q)
    tt = np.array([l.vertices[:] for l in e.loop_triangles])
    mm = np.array([l.material_index for l in e.loop_triangles])
    q = q.reshape(-1, 3).astype(float)
    print(n, len(q), len(tt))
    np.savez_compressed(donnee("tetes", f"tete_{n}.npz"), v=q, t=tt, tag=mm)
