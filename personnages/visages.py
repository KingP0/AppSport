"""Original face design sheet (hero / heroine, rank E and rank S, front and 3/4). Pure vector output: visages.svg
Local frame: x=0 face axis, y=0 chin (up is negative), skull top y=-500, z towards the viewer. 100 units = 0.2 head height.
"""

import math, subprocess, sys

W, H = 900, 1040


# ---------- tiny vector toolbox
def _u(a, b):
    d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1e-6
    return ((b[0] - a[0]) / d, (b[1] - a[1]) / d, d)


def cr(P):
    """smooth cubic path through P (no overshoot)"""
    n = len(P)
    T = []
    for i in range(n):
        a = P[max(i - 1, 0)]
        b = P[min(i + 1, n - 1)]
        T.append(_u(a, b)[:2])
    if n > 2:
        for i, j, k in ((0, 1, 1), (n - 1, n - 2, -1)):
            d = _u(P[i], P[j])
            t = T[j]
            q = (
                (2 * d[0] * k * (1 if k > 0 else 1) - t[0], 2 * d[1] * k - t[1])
                if k > 0
                else (2 * -d[0] - t[0], 2 * -d[1] - t[1])
            )
            m = math.hypot(*q) or 1
            T[i] = (q[0] / m, q[1] / m)
    s = ""
    for i in range(n - 1):
        p, q = P[i], P[i + 1]
        L = _u(p, q)[2] * 0.35
        a, b = T[i], T[i + 1]
        s += "C%.1f,%.1f %.1f,%.1f %.1f,%.1f" % (
            p[0] + a[0] * L,
            p[1] + a[1] * L,
            q[0] - b[0] * L,
            q[1] - b[1] * L,
            q[0],
            q[1],
        )
    return s


def shape(*S, close=True):
    return "M%.1f,%.1f" % tuple(S[0][0][:2]) + "".join(cr([p[:2] for p in s]) for s in S) + ("Z" if close else "")


def samp(P, n):
    """n points along the smooth curve through P"""
    Q = []
    N = len(P)
    for i in range(N - 1):
        p0 = P[max(i - 1, 0)]
        p1 = P[i]
        p2 = P[i + 1]
        p3 = P[min(i + 2, N - 1)]
        for k in range(12):
            t = k / 12
            Q.append(
                tuple(
                    0.5
                    * (
                        (2 * p1[j])
                        + (-p0[j] + p2[j]) * t
                        + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                        + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t**3
                    )
                    for j in (0, 1)
                )
            )
    Q.append(tuple(P[-1][:2]))
    L = [0]
    for a, b in zip(Q, Q[1:]):
        L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    R = []
    j = 0
    for i in range(n):
        g = L[-1] * i / (n - 1)
        while j < len(L) - 2 and L[j + 1] < g:
            j += 1
        f = (g - L[j]) / max(L[j + 1] - L[j], 1e-6)
        R.append((Q[j][0] + (Q[j + 1][0] - Q[j][0]) * f, Q[j][1] + (Q[j + 1][1] - Q[j][1]) * f))
    return R


def ribbon(P, w, n=9):
    """tapered stroke as a closed shape; w = widths along the path"""
    Q = samp(P, n)
    A = []
    B = []
    for i, q in enumerate(Q):
        a = Q[max(i - 1, 0)]
        b = Q[min(i + 1, n - 1)]
        d = _u(a, b)
        t = i / (n - 1) * (len(w) - 1)
        k = min(int(t), len(w) - 2)
        ww = (w[k] + (w[k + 1] - w[k]) * (t - k)) / 2
        A.append((q[0] - d[1] * ww, q[1] + d[0] * ww))
        B.append((q[0] + d[1] * ww, q[1] - d[0] * ww))
    return A, B


def brush(P, w, n=9):
    A, B = ribbon(P, w, n)
    return shape(A, [A[-1], B[-1]], B[::-1], [B[0], A[0]])


def el(d, fill="none", **k):
    k = {a.replace("_", "-"): v for a, v in k.items()}
    return f'<path d="{d}" fill="{fill}"' + "".join(f' {a}="{v}"' for a, v in k.items()) + "/>"


class Vue:
    def __init__(s, yaw=0, pitch=0):
        s.c, s.s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        s.pc, s.ps = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
        s.yaw = yaw

    def __call__(s, x, y, z=0):
        X = x * s.c - z * s.s
        Z = x * s.s + z * s.c
        yy = y + 250
        return (X, -250 + yy * s.pc + Z * s.ps, Z * s.pc - yy * s.ps)
