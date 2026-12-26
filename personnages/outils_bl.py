"""Outils Blender communs."""

import bpy, numpy as np, math
from mathutils import Vector, Matrix, Quaternion


def lerp(x, xs, ys):
    return np.interp(x, xs, ys)


def setco(me, v):
    me.vertices.foreach_set("co", np.asarray(v, np.float32).ravel())
    me.update()


def getco(me):
    a = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", a)
    return a.reshape(-1, 3).astype(float)


def vise(A, b, d, roll=0):
    """oriente l'os b (tête vers enfant) dans la direction monde d"""
    pb = A.pose.bones[b]
    bpy.context.view_layer.update()
    ch = {
        "upperarm": "lowerarm",
        "lowerarm": "hand",
        "hand": "middle_01",
        "thigh": "calf",
        "calf": "foot",
        "foot": "ball",
        "clavicle": "upperarm",
        "spine_01": "spine_02",
        "spine_02": "spine_03",
        "spine_03": "neck_01",
        "neck_01": "Head",
        "pelvis": "spine_01",
    }
    k = b[:-2] if b[-2:] in ("_l", "_r") else b
    c = ch[k] + (b[-2:] if b[-2:] in ("_l", "_r") else "")
    h = pb.head.copy()
    u = (A.pose.bones[c].head - h).normalized()
    d = Vector(d).normalized()
    q = u.rotation_difference(d)
    R = Matrix.Translation(h) @ (Quaternion(d, roll) @ q).to_matrix().to_4x4() @ Matrix.Translation(-h)
    pb.matrix = R @ pb.matrix
    bpy.context.view_layer.update()


def tourne(A, b, axe, ang):
    pb = A.pose.bones[b]
    bpy.context.view_layer.update()
    h = pb.head.copy()
    pb.matrix = Matrix.Translation(h) @ Matrix.Rotation(ang, 4, Vector(axe)) @ Matrix.Translation(-h) @ pb.matrix
    bpy.context.view_layer.update()
