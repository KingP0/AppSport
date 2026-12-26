"""Poses théâtrales (torsion, hanche cassée, mains expressives), de plus en plus marquées avec le rang.
l = côté droit de l'image, r = côté gauche. Directions (x droite image, y arrière, z haut). main_s = (direction des doigts, normale de la paume).
"""

from poses import *

H_ = lambda q: dict([("hand_" + q, (-0.62 if q == "l" else 0.62, -0.72, -0.32))])


def poignet_hanche(q, dx=0.250, z=0.030, y=-0.060):
    """main posée sur la hanche : poignet visé"""
    s = 1 if q == "l" else -1
    return {
        "poignet_" + q: (s * dx, y, z),
        "coude_" + q: (s, 0.30, 0.05),
        "main_" + q: ((-0.86 * s, -0.10, -0.50), (-0.30 * s, 0.85, -0.45)),
        "upperarm_" + q: (0.80 * s, 0.22, -0.75),
        "lowerarm_" + q: (-0.78 * s, -0.30, -0.42),
    }


def poing_hanche(q, jeu=0.008, z=0.015, y=-0.035):
    """poing sur la hanche : les phalanges touchent le corps, le poignet reste presque droit ; jeu = épaisseur du tissu"""
    s = 1 if q == "l" else -1
    return {
        "contact_" + q: (jeu, y, z),
        "coude_" + q: (s, 0.28, 0.05),
        "poing_" + q: (-0.30 * s, 0.85, -0.45),
        "upperarm_" + q: (0.80 * s, 0.22, -0.75),
        "lowerarm_" + q: (-0.78 * s, -0.30, -0.42),
    }


J = dict(
    # D : premier essai, poings sur les hanches
    D1=dict(
        dl="poing",
        dr="poing",
        bassin=(0, 0.09, -0.14),
        spine_01=(-0.05, 0, 1, -0.03),
        spine_02=(0.02, 0.01, 1, -0.08),
        spine_03=(0.10, -0.02, 1, -0.16),
        neck_01=(0.02, -0.34, 1),
        tete=(0.02, -0.10, 0.42),
        **poing_hanche("l", 0.020),
        **poing_hanche("r", 0.020),
        pied_r=(-0.05, 0.02),
        pied_l=(0.27, -0.06),
        genou_r=(-0.3, -1, 0),
        genou_l=(-0.25, -1, 0),
        leve=dict(l=0.02),
        foot_r=(-0.45, -1, -0.45),
        foot_l=(0.5, -1, -0.45)
    ),
    # C : main derrière la nuque, l'autre sur la hanche, hanche cassée
    C=dict(
        dl="detendu",
        dr="poing",
        bassin=(0, 0.16, 0.18),
        spine_01=(-0.06, 0, 1, 0.05),
        spine_02=(0.04, 0.02, 1, 0.12),
        spine_03=(0.18, 0.03, 1, 0.20),
        neck_01=(0.02, -0.28, 1),
        tete=(0.0, -0.10, -0.42),
        ptete_l=(0.50, 0.42, 0.22),
        coude_l=(1, -0.05, 0.55),
        hand_l=(-0.95, 0.15, 0.10),
        upperarm_l=(0.85, -0.05, 0.50),
        lowerarm_l=(-0.55, 0.25, 0.75),
        **poing_hanche("r", 0.014),
        pied_r=(-0.03, 0.02),
        pied_l=(0.27, -0.08),
        genou_r=(-0.3, -1, 0),
        genou_l=(-0.40, -1, 0),
        leve=dict(l=0.05),
        foot_r=(-0.45, -1, -0.45),
        foot_l=(0.45, -1, -0.45)
    ),
    # B : bras tendu, doigt pointé, buste en arrière
    B=dict(
        dr="pointe",
        dl="poing",
        bassin=(0, -0.10, -0.25),
        spine_01=(0.14, 0.02, 1, -0.05),
        spine_02=(0.14, 0.04, 1, -0.12),
        spine_03=(0.12, 0.06, 1, -0.30),
        neck_01=(-0.04, -0.25, 1),
        tete=(0.02, -0.06, 0.20),
        upperarm_r=(-1, -0.40, 0.12),
        lowerarm_r=(-1, -0.45, 0.20),
        main_r=((-1, -0.45, 0.10), (0, -0.35, -1)),
        **poing_hanche("l", 0.006),
        pied_r=(-0.46, -0.18),
        pied_l=(0.44, 0.08),
        genou_r=(-0.7, -1, 0),
        genou_l=(0.4, -1, 0),
        foot_r=(-1, -1, -0.45),
        foot_l=(0.6, -1, -0.45)
    ),
    # A : main ouverte devant le visage, l'autre bras rejeté
    A=dict(
        dr="face",
        dl="griffe",
        bassin=(0, -0.16, 0.22),
        spine_01=(0.05, 0, 1, -0.04),
        spine_02=(-0.05, 0.04, 1, -0.12),
        spine_03=(-0.18, 0.03, 1, -0.24),
        neck_01=(-0.02, -0.30, 1),
        tete=(0.10, 0.12, 0.30),
        ptete_r=(-0.62, -0.80, -0.24),
        coude_r=(-1, -0.10, -0.62),
        main_r=((0.30, -0.02, 0.95), (0.55, 0.85, -0.10)),
        upperarm_r=(-0.85, -0.45, -0.20),
        lowerarm_r=(0.70, -0.10, 0.60),
        upperarm_l=(0.80, 0.35, -0.50),
        lowerarm_l=(0.55, -0.10, -0.82),
        main_l=((0.95, -0.20, 0.05), (0.05, -0.45, -1)),
        pied_l=(0.03, 0.02),
        pied_r=(-0.30, -0.10),
        genou_l=(0.3, -1, 0),
        genou_r=(0.40, -1, 0),
        leve=dict(r=0.06),
        foot_l=(0.5, -1, -0.45),
        foot_r=(-0.45, -1, -0.45),
    ),
    # S : bras en arche, poignet cassé, l'autre paume vers le sol
    S=dict(
        dl="grace",
        dr="eventail",
        bassin=(0, 0.18, -0.25),
        spine_01=(-0.12, 0.02, 1, -0.05),
        spine_02=(0.02, 0.05, 1, -0.12),
        spine_03=(0.20, 0.08, 1, -0.25),
        neck_01=(0.02, -0.25, 1),
        tete=(0.06, -0.14, 0.45),
        ptete_l=(0.66, -0.42, 1.34),
        coude_l=(1, -0.30, 0.12),
        main_l=((-0.62, -0.24, -0.74), (0.72, 0.02, -0.62)),
        upperarm_l=(0.62, -0.25, 0.75),
        lowerarm_l=(-0.85, -0.05, 0.50),
        upperarm_r=(-0.78, 0.10, -0.60),
        lowerarm_r=(-0.45, -0.15, -0.88),
        main_r=((-1, -0.25, 0.10), (-0.10, -0.08, -0.99)),
        pied_r=(-0.02, 0.02),
        pied_l=(0.32, -0.12),
        genou_r=(-0.3, -1, 0),
        genou_l=(-0.45, -1, 0),
        leve=dict(l=0.07),
        foot_r=(-0.5, -1, -0.45),
        foot_l=(0.5, -1, -0.45),
    ),
    # SS : doigt vers le ciel, buste renversé
    SS=dict(
        dr="pointe",
        dl="griffe",
        rot_r=45,
        bassin=(0, -0.14, 0.25),
        spine_01=(-0.06, 0.05, 1, 0.03),
        spine_02=(-0.14, 0.10, 1, 0.07),
        spine_03=(-0.26, 0.14, 1, 0.14),
        neck_01=(-0.06, -0.22, 1),
        tete=(-0.02, 0.16, -0.18),
        upperarm_r=(-0.80, -0.26, 0.58),
        lowerarm_r=(-0.67, -0.26, 0.72),
        main_r=((-0.64, -0.22, 0.74), (0.45, -1, 0.10)),
        **{
            **poignet_hanche("l", 0.262, 0.05, 0.045),
            "coude_l": (1, 0.10, 0.12),
            "main_l": ((-0.34, -0.40, -0.85), (-0.55, 0.70, -0.10)),
        },
        pied_r=(-0.14, -0.10),
        pied_l=(0.50, 0.05),
        genou_r=(-0.6, -1, 0),
        genou_l=(0.35, -1, 0),
        foot_r=(-0.8, -1, -0.45),
        foot_l=(0.75, -1, -0.45)
    ),
    # SSS : couronne, poignets croisés au-dessus de la tête
    SSS=dict(
        dl="eventail",
        dr="eventail",
        bassin=(0, 0.16, 0.22),
        spine_01=(-0.10, 0.02, 1, 0.03),
        spine_02=(0, 0.08, 1, 0.07),
        spine_03=(0.12, 0.14, 1, 0.13),
        neck_01=(0.0, -0.26, 1),
        tete=(0.12, -0.06, -0.24),
        ptete_l=(0.78, -0.42, 1.42),
        coude_l=(1, -0.30, 0.10),
        main_l=((-0.70, -0.10, 0.72), (0.50, -1, 0.35)),
        upperarm_l=(0.60, -0.25, 0.76),
        lowerarm_l=(-0.80, -0.05, 0.60),
        ptete_r=(-0.62, -0.30, 1.86),
        coude_r=(-1, -0.30, 0.10),
        main_r=((0.62, -0.02, 0.80), (-0.45, -1, 0.30)),
        upperarm_r=(-0.55, -0.25, 0.80),
        lowerarm_r=(0.70, -0.05, 0.72),
        pied_r=(-0.10, 0.02),
        pied_l=(0.36, -0.14),
        genou_r=(-0.3, -1, 0),
        genou_l=(-0.45, -1, 0),
        leve=dict(l=0.07),
        foot_r=(-0.6, -1, -0.45),
        foot_l=(0.55, -1, -0.45),
    ),
)
J["D2"] = miroir(dict(J["D1"], **poing_hanche("l", 0.022), **poing_hanche("r", 0.022)))


def PJ(sexe, r):
    P = (
        dict(J[r])
        if r in J
        else dict(PO[r], main_l=((0.02, -0.22, -1), (-0.95, 0.30, 0)), main_r=((-0.02, -0.18, -1), (0.95, 0.30, 0)))
    )
    if r == "E1":
        P.update(lowerarm_l=(0.03, -0.42, -1), lowerarm_r=(-0.02, -0.22, -1))
    return miroir(P) if sexe == "Female" and r not in ("E1", "E2") else P


def pose_resolue(sexe, r, P, k):
    """première passe rapide : mesure les directions réelles des bras quand une main vise un point"""
    if not any(q + s in P for q in ("poignet_", "ptete_", "main_") for s in "lr"):
        return P
    from mains import mains

    A, b, w, T, uv, f = modele(sexe, **{a: c for a, c in k.items() if a in Forme.D})
    armer(A, b, 2, 0.5, False)
    corps_pose(A, P, mains)
    return resoudre(sexe, A, P, f)
