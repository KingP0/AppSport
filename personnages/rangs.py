"""Un même personnage du rang E au rang SSS : cibles de proportions de l'expert, ajustées sur le maillage."""

from chemins import donnee, image, essai, source
import json, sys, os
import numpy as np

RG = ["E1", "E2", "D1", "D2", "C", "B", "A", "S", "SS", "SSS"]


def T(E, C, A, Z):
    return dict(E1=E, D1=(E + C) / 2, C=C, B=(C + A) / 2, A=A, S=A + (Z - A) * 0.38, SS=A + (Z - A) * 0.70, SSS=Z)


CIB = dict(
    Male=dict(
        tetes=T(7.3, 7.6, 8.0, 8.5),
        epaules=T(0.43, 0.52, 0.61, 0.72),
        joints=T(0.36, 0.385, 0.415, 0.45),
        taille=T(0.27, 0.285, 0.295, 0.305),
        hanches=T(0.31, 0.33, 0.345, 0.365),
        cuisse=T(0.145, 0.175, 0.20, 0.235),
        cou=T(0.38, 0.46, 0.55, 0.70),
        fourche=T(48, 49, 50, 51),
    ),
    Female=dict(
        tetes=T(7.3, 7.6, 7.9, 8.3),
        epaules=T(0.37, 0.415, 0.47, 0.55),
        joints=T(0.31, 0.325, 0.345, 0.38),
        taille=T(0.245, 0.255, 0.265, 0.275),
        hanches=T(0.335, 0.345, 0.35, 0.36),
        cuisse=T(0.15, 0.165, 0.18, 0.205),
        cou=T(0.24, 0.285, 0.34, 0.44),
        fourche=T(48.5, 50, 51, 51.5),
    ),
)
for s, e2, d2 in (
    (
        "Male",
        dict(tetes=7.3, epaules=0.475, joints=0.36, taille=0.40, hanches=0.40, cuisse=0.195, cou=0.47, fourche=47.5),
        dict(
            tetes=7.45, epaules=0.495, joints=0.373, taille=0.345, hanches=0.37, cuisse=0.185, cou=0.46, fourche=48.5
        ),
    ),
    (
        "Female",
        dict(tetes=7.3, epaules=0.415, joints=0.31, taille=0.37, hanches=0.42, cuisse=0.20, cou=0.31, fourche=48),
        dict(
            tetes=7.45, epaules=0.41, joints=0.318, taille=0.315, hanches=0.385, cuisse=0.182, cou=0.29, fourche=49
        ),
    ),
):
    for k in e2:
        CIB[s][k]["E2"] = e2[k]
        CIB[s][k]["D2"] = d2[k]


# réglages directs : bras coude avant poignet pec dos trap cage prof fesse genou mollet cheville rel (musc)
def F(**k):
    return k


FIX = dict(
    E1=F(
        bras=0.80,
        coude=0.90,
        avant=0.84,
        poignet=0.92,
        pec=-0.010,
        dos=-0.010,
        trap=-0.004,
        cage=0.88,
        prof=0.86,
        genou=0.90,
        mollet=0.84,
        cheville=0.92,
        rel=0.45,
    ),
    E2=F(
        bras=1.0,
        coude=1.02,
        avant=1.0,
        poignet=1.0,
        pec=0.0,
        dos=0.0,
        trap=0.0,
        cage=0.98,
        prof=0.98,
        genou=1.02,
        mollet=1.0,
        cheville=1.02,
        rel=0.15,
        ventre=0.95,
        gras=0.75,
    ),
    D1=F(
        bras=0.90,
        coude=0.95,
        avant=0.92,
        poignet=0.96,
        pec=0.0,
        dos=0.0,
        trap=0.002,
        cage=0.94,
        prof=0.93,
        genou=0.94,
        mollet=0.92,
        cheville=0.95,
        rel=0.8,
    ),
    D2=F(
        bras=1.02,
        coude=1.0,
        avant=1.0,
        poignet=1.0,
        pec=0.004,
        dos=0.004,
        trap=0.004,
        cage=0.99,
        prof=0.98,
        genou=1.0,
        mollet=1.0,
        cheville=1.0,
        rel=0.45,
        ventre=0.48,
        gras=0.38,
    ),
    C=F(
        bras=1.03,
        coude=1.0,
        avant=1.02,
        poignet=0.98,
        pec=0.008,
        dos=0.008,
        trap=0.010,
        cage=1.0,
        prof=0.98,
        genou=0.97,
        mollet=1.0,
        cheville=0.96,
        rel=1.25,
    ),
    B=F(
        bras=1.14,
        coude=1.03,
        avant=1.11,
        poignet=1.0,
        pec=0.013,
        dos=0.014,
        trap=0.016,
        cage=1.03,
        prof=1.02,
        genou=1.0,
        mollet=1.06,
        cheville=0.97,
        rel=1.7,
    ),
    A=F(
        bras=1.25,
        coude=1.06,
        avant=1.19,
        poignet=1.02,
        pec=0.018,
        dos=0.020,
        trap=0.022,
        cage=1.05,
        prof=1.05,
        fesse=0.004,
        genou=1.03,
        mollet=1.12,
        cheville=0.98,
        rel=2.0,
    ),
    S=F(
        bras=1.38,
        coude=1.10,
        avant=1.28,
        poignet=1.05,
        pec=0.023,
        dos=0.026,
        trap=0.028,
        cage=1.07,
        prof=1.09,
        fesse=0.006,
        genou=1.06,
        mollet=1.19,
        cheville=1.0,
        rel=2.35,
    ),
    SS=F(
        bras=1.50,
        coude=1.14,
        avant=1.36,
        poignet=1.08,
        pec=0.028,
        dos=0.032,
        trap=0.034,
        cage=1.09,
        prof=1.12,
        fesse=0.008,
        genou=1.09,
        mollet=1.25,
        cheville=1.02,
        rel=2.65,
    ),
    SSS=F(
        bras=1.64,
        coude=1.18,
        avant=1.45,
        poignet=1.11,
        pec=0.034,
        dos=0.040,
        trap=0.042,
        cage=1.12,
        prof=1.16,
        fesse=0.010,
        genou=1.13,
        mollet=1.32,
        cheville=1.04,
        rel=2.95,
    ),
)
MUSC = dict(E1=0, E2=0, D1=0.25, D2=0.1, C=0.65, B=1.05, A=1.4, S=1.75, SS=2.1, SSS=2.45)


def fixe(sexe, r):
    d = dict(FIX[r])
    d["main"] = 0.93 if sexe == "Male" else 0.94
    d["pied"] = 0.99 if sexe == "Male" else 0.93
    if sexe == "Female":
        for k in ("bras", "avant", "mollet", "coude", "poignet", "cage", "prof"):
            d[k] = 1 + (d[k] - 1) * (0.62 if d[k] > 1 else 0.9)
        d["pec"] = 0
        d["dos"] *= 0.62
        d["trap"] *= 0.55
        d["rel"] = 0.7 + 0.18 * RG.index(r) ** 0.5 if r[0] not in "E" else 0.6
        d["musc"] = MUSC[r]
        d["hum"], d["rad"] = 1.23, 1.0
        d["buste"] = 0.60 if r != "E2" else 0.8
        if "gras" in d:
            d["gras"] *= 0.9
    return d


def chemin(s):
    return donnee(f"formes_{s}.json")


MAIN_ = dict(
    E1=dict(
        bras=0.62,
        avant=0.70,
        poignet=0.84,
        coude=0.80,
        main=0.88,
        carr=-0.030,
        mollet=0.74,
        cuisse=0.66,
        cage=0.82,
        taille=1.10,
        prof=0.82,
        delt=0.48,
    ),
    E2=dict(taille=1.16, hanche=1.12, cuisse=0.99, ventre=0.80, gras=0.80, prof=1.02, cage=1.02),
    D2=dict(taille=1.10, hanche=1.02, cuisse=0.95, ventre=0.42, gras=0.42),
)
MAINF = dict(
    E1=dict(bras=0.76, avant=0.80, poignet=0.90, main=0.90, cage=0.84, taille=1.22, carr=0.0),
    E2=dict(taille=1.38, hanche=1.07, cuisse=1.02, ventre=0.58, gras=0.75),
    D2=dict(taille=1.28, hanche=0.98, cuisse=0.94, ventre=0.30, gras=0.38),
)
TRIC = dict(
    Male=dict(B=0.05, A=0.10, S=0.24, SS=0.29, SSS=0.34), Female=dict(S=0.10, SS=0.13, SSS=0.16)
)  # triceps affiné
SUITE = dict(E1="D1", E2="D2", D1="C", D2="C", C="B", B="A", A="S", S="SS", SS="SSS")


def forme(sexe, r):
    if r[-1] == "+":  # forme évoluée : presque le corps du rang suivant, même tenue et même pose
        a, b = forme(sexe, r[:-1]), forme(sexe, SUITE[r[:-1]])
        return {k: a.get(k, 0) * 0.15 + b.get(k, 0) * 0.85 for k in {**a, **b}}
    d = json.load(open(chemin(sexe)))[r]
    d["tric"] = TRIC[sexe].get(r, 0)
    d["creuxb"] = dict(E1=0, E2=0, D1=0, D2=0, C=0.5).get(r, 0.9)
    if r in MAIN_:
        d.update((MAIN_ if sexe == "Male" else MAINF)[r])
    return d


if __name__ == "__main__":
    from mesure import mesure

    for sexe in (sys.argv[1].split(",") if len(sys.argv) > 1 else ("Male", "Female")):
        R = json.load(open(chemin(sexe))) if os.path.exists(chemin(sexe)) else {}
        C = CIB[sexe]
        for r in (sys.argv[2].split(",") if len(sys.argv) > 2 else RG):
            k = fixe(sexe, r)
            k.update(carr=0, delt=k["bras"], taille=1, hanche=1, cuisse=1, cou=1, jambe=1)
            c = {q: C[q][r] for q in C}
            for it in range(6):
                m = mesure(sexe, k)
                m = {a: float(b) for a, b in m.items()}
                mz = (1.585 if sexe == "Male" else 1.533) + (k["jambe"] - 1) * 0.86
                HH = mz / (c["tetes"] - 1)
                if it == 5:
                    break
                k["jambe"] = float(
                    np.clip(k["jambe"] + (c["fourche"] / 100 * (mz + HH) - m["entrejambe"]) / 0.86 * 1.6, 0.9, 1.2)
                )
                k["carr"] += (c["joints"] - m["joints"]) / 2 * 0.95
                k["delt"] = float(np.clip(k["delt"] + (c["epaules"] - m["epaules"]) / 2 / 0.075 * 0.7, 0.5, 2.4))
                k["taille"] = float(np.clip(k["taille"] * (c["taille"] / m["taille"]) ** 0.9, 0.5, 1.8))
                k["hanche"] = float(np.clip(k["hanche"] * (c["hanches"] / m["hanches"]) ** 0.75, 0.5, 1.6))
                k["cuisse"] = float(np.clip(k["cuisse"] * (c["cuisse"] / m["cuisse"]) ** 0.9, 0.5, 2))
                k["cou"] = float(np.clip(k["cou"] * (c["cou"] * HH / m["cou"]) ** 0.8, 0.4, 2))
            k["HH"] = HH
            k["menton"] = mz
            R[r] = {a: (round(b, 4) if isinstance(b, float) else b) for a, b in k.items()}
            json.dump(R, open(chemin(sexe), "w"), indent=1)
            print(
                sexe,
                r,
                "|",
                " ".join(
                    f"{q}:{m[q]:.3f}/{(c[q]*HH if q=='cou' else c[q]):.3f}"
                    for q in ("epaules", "joints", "taille", "hanches", "cuisse", "cou")
                ),
                f"fourche {m['entrejambe']/(mz+HH)*100:.1f}/{c['fourche']} H {mz+HH:.2f}",
                {q: k[q].__round__(2) for q in ("carr", "delt", "taille", "hanche", "cuisse", "cou", "jambe")},
                flush=True,
            )
