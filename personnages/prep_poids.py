"""Poids des os par sommet du corps préparé (une ligne par sommet, une colonne par os)."""

import bpy, numpy as np
from chemins import donnee

for n in ("Male", "Female"):
    bpy.ops.wm.open_mainfile(filepath=donnee(f"base_{n}.blend"))
    b = bpy.data.objects["corps"]
    G = [g.name for g in b.vertex_groups]
    W = np.zeros((len(b.data.vertices), len(G)), np.float32)
    for i, v in enumerate(b.data.vertices):
        for g in v.groups:
            W[i, g.group] = g.weight
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    np.savez_compressed(donnee(f"poids_{n}.npz"), W=W, G=np.array(G))
    print(n, W.shape)
