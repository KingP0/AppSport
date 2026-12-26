"""Lecture de créatures existantes (format Inter-Quake Export) : maillages, squelette, poids."""

import numpy as np


def _quat(q):
    x, y, z, w = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def lire_iqe(f):
    J, PQ, M, cur, anim = [], [], [], None, False
    for l in open(f, encoding="utf-8", errors="replace"):
        a = l.split()
        if not a:
            continue
        k = a[0]
        if k == "animation":
            break  # les animations ne servent pas ici
        if k == "joint":
            n = l[l.index('"') + 1 : l.rindex('"')] if '"' in l else a[1]
            J.append((n, int(l.split()[-1])))
        elif k == "pq":
            PQ.append([float(x) for x in a[1:]])
        elif k == "mesh":
            cur = dict(nom=l[l.index('"') + 1 : l.rindex('"')] if '"' in l else a[1], vp=[], vt=[], vn=[], vb=[], fm=[], mat="")
            M.append(cur)
        elif k == "material":
            cur["mat"] = l.split(None, 1)[1].strip().strip('"')
        elif k in ("vp", "vt", "vn"):
            cur[k].append([float(x) for x in a[1:4]])
        elif k == "vb":
            cur["vb"].append([float(x) for x in a[1:]])
        elif k in ("fm", "fa"):
            cur["fm"].append([int(x) for x in a[1:4]])
    T = []
    for (n, p), q in zip(J, PQ):
        L = np.eye(4)
        L[:3, :3] = _quat(np.array(q[3:7])) * (np.array(q[7:10]) if len(q) >= 10 else 1.0)
        L[:3, 3] = q[:3]
        T.append(T[p] @ L if p >= 0 else L)
    R = []
    for m in M:
        v = np.array(m["vp"])
        W = np.zeros((len(v), len(J)), np.float32)
        for i, b in enumerate(m["vb"]):
            for j in range(0, len(b) - 1, 2):
                W[i, int(b[j])] += b[j + 1]
        W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
        R.append(dict(nom=m["nom"], mat=m["mat"], v=v, uv=np.array(m["vt"])[:, :2], n=np.array(m["vn"]) if m["vn"] else None, t=np.array(m["fm"], np.int64), W=W))
    return dict(os=[n for n, _ in J], parent=[p for _, p in J], T=np.array(T), m=R)


def lire_ogre(f):
    """maillage Ogre binaire (.mesh)"""
    import struct

    b = open(f, "rb").read()
    fin = "<" if b[:2] == b"\x00\x10" else ">"
    u = lambda c, p: struct.unpack_from(fin + c, b, p)
    p = 2
    e = b.index(b"\n", p)
    ver, p = b[p:e].decode(), e + 1
    M, partage = [], {}

    def geo(p, fin_):
        """sommets : renvoie dict des tableaux"""
        n = u("I", p)[0]
        p += 4
        El, Bu = [], {}
        while p < fin_ - 5:
            i, l = u("HI", p)[0], u("I", p + 2)[0]
            if i == 0x5100:
                p += 6
            elif i == 0x5110:
                El.append(u("5H", p + 6))
                p += l
            elif i == 0x5200:
                bi, vs = u("2H", p + 6)
                q = p + 10
                Bu[bi] = np.frombuffer(b, np.uint8, n * vs, q + 6).reshape(n, vs)
                p += l
            else:
                break
        R = {}
        for so, ty, se, of, ix in El:
            k = {0: 1, 1: 2, 2: 3, 3: 4}.get(ty)
            if k and so in Bu:
                a = np.frombuffer(Bu[so][:, of : of + 4 * k].tobytes(), fin + "f4").reshape(n, k).astype(float)
                R.setdefault({1: "v", 4: "n", 7: "uv", 9: "tan"}.get(se, f"s{se}"), a)
        return R, p

    def bloc(p, fin_, m):
        while p < fin_ - 5:
            i, l = u("H", p)[0], u("I", p + 2)[0]
            q, f_ = p + 6, p + l
            if i == 0x3000:
                bloc(q + 1, f_, None)
            elif i == 0x4000:
                e = b.index(b"\n", q)
                s = dict(nom=b[q:e].decode(errors="replace"), W=[])
                q = e + 1
                sh = b[q]
                n, big = u("I", q + 1)[0], b[q + 5]
                q += 6
                s["t"] = np.frombuffer(b, fin + ("u4" if big else "u2"), n, q).reshape(-1, 3).astype(np.int64)
                q += n * (4 if big else 2)
                s["partage"] = bool(sh)
                if not sh and u("H", q)[0] == 0x5000:
                    g, q = geo(q + 6, f_)
                    s.update(g)
                M.append(s)
                bloc(q, f_, s)
            elif i == 0x5000:
                g, _ = geo(q, f_)
                partage.update(g)
            elif i in (0x4100, 0x7000):
                vi, bi = u("IH", q)[0], u("H", q + 4)[0]
                (m["W"] if m is not None and i == 0x4100 else partage.setdefault("W", [])).append((vi, bi, u("f", q + 6)[0]))
            p = f_ if l >= 6 else p + 6

    bloc(p, len(b), None)
    for s in M:
        if s["partage"]:
            for k in ("v", "n", "uv"):
                if k in partage:
                    s[k] = partage[k]
            s["W"] = partage.get("W", [])
    return dict(version=ver, m=[s for s in M if "v" in s])


def lire_squelette(f):
    """squelette Ogre binaire (.skeleton) : os, parents, repos, animations {nom: (durée, {os: (temps, quaternions wxyz, déplacements)})}"""
    import struct

    b = open(f, "rb").read()
    e = b.index(b"\n", 2)
    p = e + 1
    O, Par, An, cur, tr = {}, {}, {}, None, None

    def ch(p):
        e = b.index(b"\n", p)
        return b[p:e].decode(errors="replace"), e + 1

    while p < len(b) - 5:
        i, l = struct.unpack_from("<HI", b, p)
        q, f_ = p + 6, p + l
        if i == 0x2000:
            n, q = ch(q)
            h = struct.unpack_from("<H", b, q)[0]
            x = struct.unpack_from("<7f", b, q + 2)
            O[h] = (n, np.array(x[:3]), np.array([x[6], x[3], x[4], x[5]]))
            p = q + 2 + 28 + (12 if l >= 48 else 0)  # la longueur annoncée ne compte pas le nom
            continue
        elif i == 0x3000:
            c, pa = struct.unpack_from("<HH", b, q)
            Par[c] = pa
        elif i == 0x4000:
            n, q = ch(q)
            cur = An[n] = (struct.unpack_from("<f", b, q)[0], {})
            p = q + 4
            continue
        elif i == 0x4010:
            n, q = ch(q)
            p = q + 4
            continue
        elif i == 0x4100:
            tr = cur[1].setdefault(struct.unpack_from("<H", b, q)[0], [])
            p = q + 2
            continue
        elif i == 0x4110:
            x = struct.unpack_from("<8f", b, q)
            tr.append((x[0], np.array([x[4], x[1], x[2], x[3]]), np.array(x[5:8])))
        elif i not in (0x1010, 0x2010, 0x5000):
            break
        p = f_
    return O, Par, An
