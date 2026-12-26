"""IGNAR, le Cornu. Base : « Mountain Dragon » d'Alexey Zaika (Sketchfab), CC BY 4.0. Ajouts : cornes géantes, lave, flammes, couleurs."""

from creature import *
from anatomie import *

SRC = monstre("ignar", "ignar")
TEINTES = [
    M("#c9402c", "#7d1d2e", "#390d1f", "#ff9a5e"),  # écailles
    M("#f0a04a", "#b0502c", "#5a1f22", "#ffe0a0"),  # ventre
    M("#ff7f2e", "#b63a26", "#5c1424", "#ffc46a"),  # voiles des ailes
    M("#f4e2b8", "#b98a62", "#6a3c36", "#fffbe6"),  # griffes et crocs
    M("#d8304a", "#7c1236", "#3c0a22", "#ff8a8a"),  # gueule
]
FX = {}


def modele(cote=0.09):
    FX["F"] = F = Fige(SRC)
    A = prepare(F.peau(), F.m, F.cartes("normale"), 20.0, cote, 0.6, 0.03, 1.25, 0.8, tourne=-40)
    m = [v for k, v in F.os.items() if "Head" in k][0]
    R = A["R"] @ m[:3, :3]
    A["tete"], A["axes"] = A["pt"](m[:3, 3]), R / np.linalg.norm(R, axis=0)
    a = cv2.imread(F.cartes("couleur")[0]).astype(np.float32)
    FX.update(fin={0: flou(a, 0.6)}, gros={0: flou(a, 4)}, lum={0: cv2.imread(F.cartes("lum")[0]).astype(np.float32)})
    return A


OEIL = np.array([-9.089, 7.759, 18.246])


def zones(z):
    c = z.carte(z.tex(FX["gros"]), 1.0)
    g = z.carte(z.tex(FX["gros"]), 6.0)
    n = z.carte(z.N, 8.0)
    b, v, r = c[:, 0], c[:, 1], c[:, 2]
    l = np.zeros(len(c), int)
    aile = z.P[:, 1] > 9.6
    l[(g[:, 0] > g[:, 2] * 0.82) & (g[:, 2] > 78) & (n[:, 1] < 0.35) & ~aile] = 1
    l[(g[:, 2] > g[:, 0] * 1.55) & (g[:, 2] > 72) & aile] = 2
    l[(r > 150) & (v > r * np.where(aile, 0.885, 0.80))] = 3
    l[(r > v * 1.45) & (r > 70) & ~aile] = 4
    return l


def peau(z):
    z.details(FX["fin"], "#2a0a18", None, 0.72, 9, 6.0, 0.4, 0.025, 0.75)
    # braise dans les plis
    k = z.att(z.q["creux"]) * 10
    P = z.P
    m = pas(bruit(P, 0.25, 9, 2), -0.10, 0.3) * (P[:, 1] < 9.6)
    z.brille("#ff5a1a", pas(k, 60, 80) * m * 0.9)
    z.brille("#ffc04a", pas(k, 95, 120) * m)
    f = z.carte(z.tex(FX["lum"]).max(1), 1.0)
    z.brille("#ff6a1c", pas(f, 30, 45))
    z.brille("#ffb43a", pas(f, 100, 120))
    z.brille("#fff2b0", pas(f, 190, 210))
    # œil : fente sous une arcade froncée
    q = (P - OEIL) @ z.q["axes"]
    x, y = q[:, 0], -q[:, 1]
    pr = np.linalg.norm(P - OEIL, axis=1) < 0.9
    r = np.hypot(x / 1.75, y / 1.0)
    haut = y - (0.10 - 0.30 * x)  # paupière qui descend vers le museau
    z.peint("#1c0814", z.bord(np.maximum(r - 0.33, haut - 0.10), 0) * pr)
    z.brille("#ffc02a", z.bord(np.maximum(r - 0.25, haut), 0) * pr)
    z.brille("#fff6c0", z.bord(np.maximum(np.hypot((x + 0.06) / 1.4, y + 0.03) - 0.13, haut), 0) * pr)
    z.peint("#3a0a10", z.bord(np.maximum(np.abs(x + 0.02 + 0.2 * y) - 0.035, r - 0.24), 0) * pr)


CORPS = M("#c9402c", "#7d1d2e", "#390d1f", "#ff9a5e", "#1c0814", teintes=TEINTES, plis=(15, 30, 9, 1.7, 0.75), loc=1.9, rn=1.7, larg=12, seuil=0.22, eclat=0.965, aire=0.4, azone=0.10, fzone=1.0)

CAM = dict(pos=(-8.0, 2.0, 40.0), at=(-0.9, 9.6, 0), f=1.36)
OPT = dict(crim="#ffc45a", degrade=0.26, cdeg="#5a2a50", halo=0.9, rimf=0.92, lum=(-0.62, 0.52, 0.72))


def scene(cote=0.09):
    A = modele(cote)
    P = [corps("corps", A, CORPS, zones=zones, motif=peau, tete=A["tete"], axes=A["axes"])]
    o, R = A["tete"], A["axes"]
    q = lambda f, u, s: o + R @ np.array([f, -u, s], float)
    IVOIRE = M("#f0dcb0", "#b0805a", "#5e3434", "#fffae0", "#24101a", loc=1.2, rn=1.6, eclat=0.972, fam="corne", plis=(34, 66, 12, 1.8, 1.2))

    def tcorne(z):
        s = z.att(z.q["uv"])[:, 0] + 0.05 * bruit(z.P, 1.6, 3, 2)
        z.peint("#8a4a3c", pas(s, 0.50, 0.54) * 0.55)
        z.brille("#ff7a22", pas(s, 0.72, 0.75))
        z.brille("#ffd25a", pas(s, 0.86, 0.88))

    for s in (-1, 1):
        C = [q(0.7, 1.35, s * 0.75), q(-0.5, 2.3, s * 1.3), q(-1.2, 4.0, s * 2.4), q(-0.3, 6.0, s * 3.4), q(1.8, 7.3, s * 3.5), q(3.7, 7.2, s * 2.8)]
        P.append(piece(f"corne{s}", corne(C, (0.72, 0.80, 0.72, 0.54, 0.32, 0.04), 120, 30, anneaux=15, creux=0.16), IVOIRE, motif=tcorne, ombre=False))
    # braises
    g = np.random.default_rng(8)
    L = []
    for i in range(34):
        p = np.array([g.uniform(-14, 11), g.uniform(3, 20), g.uniform(-2, 18)])
        s = g.uniform(0.07, 0.20)
        L.append(prisme(p, g.normal(size=3) + [0, 1.2, 0], s, s * 3, 4, 0.5, graine=i))
    P.append(piece("braises", joindre(L), M("#ffb43a", "#ffb43a", "#ffb43a", ln="#ff5a1a", plat=True, trait=0.6, brille=1.0), ombre=False))
    return P, A


if __name__ == "__main__":
    apercu("ignar", scene, CAM, OPT, ("#1c1836", "#4a2440"))
