"""Tête : modèle anime CC0 retouché (mâchoire, nez, oreilles) + traits du visage dessinés en vecteurs et projetés sur la tête.
Repère de dessin : x=0 axe, y=0 menton, y=-500 sommet du crâne (unité u ~ 0,5 mm)."""

from chemins import donnee, image, essai, source
import sys

pass
from noyau import *
import skia
from scipy.interpolate import PchipInterpolator
import visages_fiches as VF
from visages import shape as _sh

U = dict(Male=0.0005017, Female=0.0004791)
ZM = dict(Male=-0.0486, Female=-0.0332)
TETE = dict(Male="HairSample_Male", Female="Sendagaya_Shino")
G = lambda a, b, s, t: np.exp(-0.5 * (a / s) ** 2 - 0.5 * (b / t) ** 2)


def mel(a, b, t):
    """interpole deux dessins de même structure"""
    if isinstance(a, (list, tuple)):
        if len(a) != len(b):
            return b if t >= 0.5 else a
        return type(a)(mel(x, y, t) for x, y in zip(a, b))
    if isinstance(a, dict):
        return {k: (mel(a[k], b[k], t) if k in a and k in b else (a.get(k, b.get(k)))) for k in set(a) | set(b)}
    if isinstance(a, str):
        p, q = [np.array([int(h.lstrip("#")[i : i + 2], 16) for i in (0, 2, 4)], float) for h in (a, b)]
        r = np.clip(p + (q - p) * t, 0, 255)
        return "#%02x%02x%02x" % tuple(int(round(x)) for x in r)
    return a + (b - a) * t


def forme_tete(sexe, t, joues=0.0):
    """t : 0 = rang E (jeune, doux) ... 1 = rang S (mâchoire forte)"""
    d = np.load(donnee("tetes", f"tete_{TETE[sexe]}.npz"))
    v = d["v"].copy()
    T = d["t"]
    tag = d["tag"]
    u = U[sexe]
    x, y, z = (
        v[:, 0] / u,
        v[:, 1] / u,
        -(v[:, 2] - ZM[sexe]) / u,
    )  # y : avant = négatif ; z : hauteur en unités de dessin (négatif = haut)
    av = 1 - pas(y, -60, 10)
    ax = np.abs(x)
    v0 = v.copy()
    vt = np.zeros(len(v), bool)
    vt[np.unique(T[tag != 1])] = True
    vs = np.zeros(len(v), bool)
    vs[np.unique(T[tag == 1])] = True
    ou = (vt & ~vs & (y > -28) & (-z > 90) & (-z < 305)).astype(float)  # oreilles
    if sexe == "Male":
        yy = [0, 2, 6, 12, 25, 50, 75, 100, 140, 180, 220, 250, 290, 340, 400, 460, 500]
        E = [1.35, 1.30, 1.22, 1.12, 1.0, 0.93, 0.92, 0.93, 0.95, 0.935, 0.915, 0.91, 0.91, 0.925, 0.95, 0.97, 1]
        S = [2.0, 1.9, 1.62, 1.36, 1.17, 1.035, 0.995, 0.985, 0.975, 0.945, 0.918, 0.905, 0.90, 0.915, 0.945, 0.97, 1]
    else:
        yy = [0, 2, 6, 12, 25, 50, 75, 100, 140, 180, 220, 250, 290, 340, 400, 460, 500]
        E = [1.15, 1.10, 1.05, 1.0, 0.93, 0.86, 0.85, 0.85, 0.875, 0.88, 0.87, 0.865, 0.865, 0.88, 0.92, 0.96, 1]
        S = [1.35, 1.28, 1.18, 1.08, 0.96, 0.88, 0.86, 0.86, 0.875, 0.885, 0.87, 0.865, 0.865, 0.88, 0.92, 0.96, 1]
    k = PchipInterpolator(yy, np.array(E) + (np.array(S) - np.array(E)) * t)(np.clip(-z, 0, 500))
    cou = pas(z, -150, -60) * pas(y, -118, -70) * vs
    bas_ = pas(z, 2, 16) * (y > -150)
    w = np.clip(1 - np.maximum(cou, bas_), 0, 1)
    k = 1 + (k - 1) * w  # le cou garde sa forme
    axs = np.where(ou > 0, 150 + (np.maximum(ax, 150) - 150) * 0.62 + (np.minimum(ax, 150) - 150), ax)
    xs = np.sign(x) * axs * k
    z = z + ou * ((-200 - z) * 0.12)
    ys = y.copy()
    s = 1 if sexe == "Male" else 0.45
    tt = 0.35 + 0.65 * t
    # nez : arête plus longue, pointe plus basse ; arcade ; menton ; lèvres
    f = G(x, z + 138, 16, 20) * (y < -190)
    z = z + f * (12 * tt * s + 2)
    ys -= f * 5 * tt * s
    ys -= G(x, z + 195, 11, 34) * (y < -150) * 7 * tt * s
    ys -= (G(ax - 62, z + 268, 42, 16) + G(x, z + 262, 26, 18) * 0.7) * (y < -110) * 5 * t * s
    ys -= G(x, z + 12, 46, 30) * (y < -120) * (7 * tt + 3 * t) * s
    ys += G(ax - 84, z + 230, 34, 24) * (y < -110) * -3.5  # paupières bombées, sans marche
    if joues:
        xs = xs + np.sign(x) * joues / 1.9 * np.interp(
            -z, [-6, 0, 5, 12, 25, 50, 88, 130, 180, 225], [2, 9, 16, 23, 29, 30, 24, 13, 4, 0]
        ) * np.clip(
            ax / np.maximum(np.interp(-z, [0, 6, 25, 50, 88, 130], [14, 22, 52, 84, 118, 140]), 1), 0, 1
        ) ** 1.2 * np.where(
            vs & (z > -60), 0, 1
        )
        z = z + joues * 4 * G(x, z + 4, 60, 22) * av
        ys -= joues * 3.5 * G(ax - 70, z + 90, 50, 40) * (y < -60)
    st = vs * pas(z, -30, 40) * 0.30
    xs = xs * (1 - st)
    yc = 20.0
    ys = yc + (ys - yc) * (1 - st)
    D = np.stack([xs * u, ys * u, -z * u + ZM[sexe]], 1) - v0
    D = lissage(sexe)(D)
    V = v0 + D
    return V, T, tag, np.stack([V[:, 0] / u, -(V[:, 2] - ZM[sexe]) / u], 1).astype(np.float32), ou


_l = {}


def lissage(sexe):
    if sexe not in _l:
        from corps import Lisse

        d = np.load(donnee("tetes", f"tete_{TETE[sexe]}.npz"))
        _l[sexe] = Lisse(d["v"], d["t"], 0.0045)
    return _l[sexe]


# ---------- dessin vectoriel
def chemin(d):
    p = skia.Path()
    i = 0
    s = d
    import re

    for c, a in re.findall(r"([MCLZ])([^MCLZ]*)", s):
        q = [float(w) for w in re.findall(r"-?\d+\.?\d*(?:e-?\d+)?", a)]
        if c == "M":
            p.moveTo(*q[:2])
        elif c == "L":
            p.lineTo(*q[:2])
        elif c == "C":
            for j in range(0, len(q), 6):
                p.cubicTo(*q[j : j + 6])
        else:
            p.close()
    return p


class Toile:
    def __init__(s, x0, y0, x1, y1, k):
        s.x0, s.y0, s.k = x0, y0, k
        s.W, s.H = int((x1 - x0) * k), int((y1 - y0) * k)
        s.S = skia.Surface(s.W, s.H)
        s.c = s.S.getCanvas()
        s.c.clear(0)
        s.c.scale(k, k)
        s.c.translate(-x0, -y0)

    def p(s, col, a=1.0, trait=0, flou=0, mode=None, grad=None):
        c = skia.Paint(AntiAlias=True)
        if isinstance(col, str):
            h = col.lstrip("#")
            c.setColor(skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(round(a * 255))))
        if grad:
            (xa, ya), (xb, yb), cs, ps = grad
            c.setShader(
                skia.GradientShader.MakeLinear(
                    [skia.Point(xa, ya), skia.Point(xb, yb)],
                    [
                        skia.Color(
                            int(h.lstrip("#")[0:2], 16), int(h.lstrip("#")[2:4], 16), int(h.lstrip("#")[4:6], 16), 255
                        )
                        for h in cs
                    ],
                    ps,
                )
            )
        if trait:
            c.setStyle(skia.Paint.kStroke_Style)
            c.setStrokeWidth(trait)
            c.setStrokeJoin(skia.Paint.kRound_Join)
            c.setStrokeCap(skia.Paint.kRound_Cap)
        if flou:
            c.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, flou))
        if mode:
            c.setBlendMode(mode)
        return c

    def tr(s, d, col, **k):
        s.c.drawPath(chemin(d) if isinstance(d, str) else d, s.p(col, **k))

    def img(s):
        a = s.S.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).astype(np.float32) / 255
        return np.dstack([a[..., 2], a[..., 1], a[..., 0], a[..., 3]])  # BGR, alpha (non prémultiplié)


from visages import brush

IRS = dict(SS=("#5A0A0C", "#E5482A", "#FFBE7A", "#FFE9CF"), SSS=("#7A5A10", "#FFD34D", "#FFF6C8", "#FFFFFF"))


def iris(x, rang, t):
    """un seul regard qui s'éveille : gris brun (lui) ou vert d'eau (elle) vers l'or"""
    if x == "F" and rang == "SSS":
        return ("#0B5A46", "#27C795", "#D8FFE9", "#FFE58A")  # elle garde son regard jade, éclairé d'or par le bas
    if rang in IRS:
        return IRS[rang]
    a, b = VF.IRIS[x, "E"], VF.IRIS[x, "S"]
    return tuple(mel(a[k], b[k], min(t, 1)) for k in ("haut", "mil", "clair", "bas"))


def peint(sexe, t, rang, ln="#3B1526", peau=None, k=7, regard=None):
    """renvoie les calques du visage : yeux (visibles à travers les mèches), traits, ombre, lumière, rose"""
    x = "M" if sexe == "Male" else "F"
    tc = float(np.clip(t, 0, 1.15))
    E = mel(VF.OEIL[x, "E"], VF.OEIL[x, "S"], tc)
    Eo = VF.OEIL[x, "S"].get("orb")
    B = (-230, -420, 230, 30)
    y = Toile(*B, k)
    l = Toile(*B, k)
    o = Toile(*B, k)
    h = Toile(*B, k)
    r = Toile(*B, k)
    ir = iris(x, rang, t)
    gx, gy = regard if regard is not None else mel(VF.OEIL[x, "E"]["gaze"], VF.OEIL[x, "S"]["gaze"], min(tc * 1.6, 1))
    bord = mel(ir[0], "#0a0410", 0.35)
    noir = mel(ir[0], "#07030c", 0.75)
    pau = "#4A2A4A"
    for sg in (-1, 1):
        pr = lambda P: [(sg * a, b) for a, b in P]
        up, lo = pr(E["up"]), pr(E["lo"])
        F = chemin(_sh(up, lo[::-1]))
        if Eo and tc > 0.3:
            o.tr(_sh(*[pr(q) for q in Eo]), "#ffffff", a=min(1, (tc - 0.3) / 0.5))
        y.tr(F, "#F4F0F7")
        y.c.save()
        y.c.clipPath(F, True)
        cx, cy = E["ic"]
        cx = sg * cx + gx
        cy = cy + gy
        R = E["ir"]
        rx = R * E.get("ix", 0.9) * 1.04
        ov = skia.Rect.MakeLTRB(cx - rx, cy - R, cx + rx, cy + R)
        y.c.drawOval(ov, y.p(None, grad=((cx, cy - R), (cx, cy + R), ir[:3], [0, 0.45, 1.0])))
        y.c.drawOval(ov, y.p(bord, trait=4.6))
        y.tr(
            f"M{cx-rx*.74},{cy+R*.26}C{cx-rx*.5},{cy+R*.98} {cx+rx*.5},{cy+R*.98} {cx+rx*.74},{cy+R*.26}C{cx+rx*.4},{cy+R*.74} {cx-rx*.4},{cy+R*.74} {cx-rx*.74},{cy+R*.26}Z",
            ir[3],
            a=0.95,
        )
        pu = 0.36 - 0.05 * tc
        y.c.drawOval(
            skia.Rect.MakeLTRB(cx - rx * pu, cy - R * pu * 1.15, cx + rx * pu, cy + R * pu * 1.15), y.p(noir)
        )
        dn = [(a, b + E["omb"]) for a, b in up]
        y.tr(_sh(up, dn[::-1]), pau, a=0.60)
        q = 1.05 - 0.15 * tc
        y.c.drawOval(
            skia.Rect.MakeLTRB(cx - rx * 0.68 * q, cy - R * 0.72 * q, cx - rx * 0.14 * q, cy - R * 0.10 * q),
            y.p("#ffffff"),
        )
        y.c.drawOval(
            skia.Rect.MakeLTRB(cx + rx * 0.26, cy + R * 0.28, cx + rx * 0.54, cy + R * 0.55), y.p("#ffffff", a=0.9)
        )
        y.c.restore()
        y.tr(_sh(*[pr(q) for q in E["cil"]]), ln)
        for P, w in E["traits"]:
            y.tr(brush(pr(P), [a * 1.15 for a in w]), ln)
        so = mel(VF.SOURC[x, "E"], VF.SOURC[x, "S"], min(1.0, tc * 1.7))
        y.tr(_sh(*[pr(q) for q in so]), "#1B2239" if x == "M" else "#4A2445")
    cle = "S" if tc >= 0.5 else "E"
    for d, c in VF.OM[x, cle, "f"][1:]:
        o.tr(d, "#ffffff")  # nez, lèvre (l'ombre latérale vient de la lumière)
    for d, c in VF.TR[x, cle, "f"]:
        if c == VF.ROSE:
            r.tr(d, VF.ROSE, a=1 if tc < 0.35 else 0)
        else:
            l.tr(d, ln)
            l.tr(d, ln, trait=1.9 if tc >= 0.5 else 1.4)
    for d, c in VF.LU.get((x, "S", "f"), []):
        h.tr(d, "#ffffff", a=min(1, max(0, tc - 0.2) * 1.6))
    return dict(B=B, k=k, yeux=y.img(), traits=l.img(), ombre=o.img()[..., 3], lumiere=h.img()[..., 3], rose=r.img())


def lit(calque, B, k, xy):
    """échantillonne un calque aux coordonnées de dessin (prémultiplié pour des bords propres)"""
    a = calque if calque.ndim == 3 else calque[..., None]
    a = a.astype(np.float32)
    if a.shape[2] == 4:
        a = np.dstack([a[..., :3] * a[..., 3:], a[..., 3]])
    m = ((xy[:, 0] - B[0]) * k - 0.5).astype(np.float32)
    n = ((xy[:, 1] - B[1]) * k - 0.5).astype(np.float32)
    q = len(m)
    w = 2048
    hh = -(-q // w)
    p = hh * w - q
    m = np.pad(m, (0, p), constant_values=-9).reshape(hh, w)
    n = np.pad(n, (0, p), constant_values=-9).reshape(hh, w)
    r = np.dstack(
        [
            cv2.remap(a[..., i], m, n, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            for i in range(a.shape[2])
        ]
    )
    return r.reshape(hh * w, -1)[:q]


def calotte(hv, sexe, xy):
    """zone chevelue du crâne : > 0 dedans (unités de dessin). hv : repère de l'os de tête, xy : dessin"""
    az = np.degrees(np.arctan2(np.abs(xy[:, 0]), -(hv[:, 1] / U[sexe] + 4)))
    h = -xy[:, 1]
    ha = np.interp(
        az,
        [0, 14, 26, 40, 50, 58, 64, 70, 76, 84, 100, 108, 116, 130, 150, 180],
        [404, 408, 406, 384, 350, 300, 240, 196, 215, 300, 300, 220, 150, 100, 86, 84],
    )
    return h - ha
