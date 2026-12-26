from garde_robe import RA_, M3

G_ = dict(
    tshirt=M3("#A9B2CC", "#737C9F", "#4C547A"),
    jog=M3("#5C6484", "#3B4163", "#262A47"),
    sombre=M3("#35335C", "#211F40", "#141230"),
    blanc=M3("#E9E6F0", "#A79FC0", "#6E668E"),
    bande=M3("#E6E0EE", "#A397BD", "#6B5F8A"),
    vert=M3("#4FAF85", "#2C7560", "#184A44"),
    bleu=M3("#2E86B8", "#1B5784", "#123657"),
    violet=M3("#8A55D6", "#5A319A", "#371C68"),
    or_=M3("#F2AE35", "#B06A1E", "#6E3A16", lu="#FFE9A8", eclat=0.93),
    rouge=M3("#D8405A", "#8F2342", "#551430"),
    ivoire=M3("#F3EAD3", "#BFA98C", "#7F6A5C"),
    metal=M3("#F3B53C", "#A8631C", "#5F3212", lu="#FFF1BE", eclat=0.90),
    cuir=M3("#4A3A4C", "#2C2134", "#1A1224"),
    cuirn=M3("#33304E", "#1F1C36", "#121024"),
    cuirr=M3("#5B2233", "#371426", "#200B1A"),
    chauss=M3("#DADCE8", "#9094B4", "#5C5F85"),
    noir=M3("#2A2536", "#191526", "#0f0c1a"),
)


def E(F, am_=(0.70, 0.80)):
    def f(s):
        s.pantalon(G_["jog"], bas=0.150, ample=am_[0], poignet=True, bande="#C9CEDF", long=0.985)
        s.haut_(G_["tshirt"], "tshirt", ample=am_[1], serre=am_[2] if len(am_) > 2 else 0.0)
        s.bottines(G_["chauss"], lacet="#5F6390", semelle="#FFFFFF")

    return f


def D(F):
    def f(s):
        s.pantalon(G_["sombre"], bas=0.150, ample=0.7, poignet=True, bande=RA_["D"], long=0.985)
        s.haut_(G_["vert"], "tshirt", ample=0.55)
        s.bottines(G_["blanc"], lacet="#6F6A92", semelle="#FFFFFF")

    return f


def C(F):
    def f(s):
        s.pantalon(
            G_["sombre"],
            bas=0.150 if F else 0.53,
            ample=0.5 if F else 0.9,
            poignet=F,
            bande=RA_["C"],
            long=0.985 if F else 1.02,
        )
        s.haut_(G_["bleu"], "brassiere" if F else "debardeur", ample=0.25)
        s.bottines(G_["blanc"], lacet="#6F6A92", semelle="#FFFFFF")

    return f


def B(F):
    def f(s):
        s.pantalon(G_["sombre"], bas=0.150, ample=0.75, poignet=True, bande=RA_["B"], long=0.99)
        if F:
            s.haut_(M3("#3D4C8F", "#26306A", "#171E48", rn=24.0, loc=0.2, seuil=0.04), "brassiere")
        s.bandes(G_["bande"], de=0.50)
        s.bottines(G_["noir"])

    return f


def A(F):
    def f(s):
        s.pantalon(G_["sombre"], bas=0.272, ample=0.9, poignet=True, long=1.08)
        if F:
            s.haut_(M3("#5A3B99", "#392266", "#221243"), "brassiere")
        s.ceinture(G_["violet"], larg=0.080)
        s.bandes(G_["bande"], de=0.50)
        s.bottines(G_["cuir"], tige=0.318, semelle="#17121F", lacet=None, revers=G_["violet"])

    return f


def S(F):
    def f(s):
        s.pantalon(G_["sombre"], bas=0.280, ample=1.0, poignet=True, long=1.09)
        if F:
            s.haut_(M3("#EDE6DC", "#B3A3B0", "#7A6A80", rn=24.0, loc=0.2, seuil=0.03), "brassiere", bord="#FFB52E")
        s.ceinture(G_["or_"], larg=0.085, long=1.0)
        s.bandes(G_["bande"], de=0.50, cote=1)
        s.bracelet(G_["metal"], cote=-1, l=0.050)
        s.bottines(G_["cuir"], tige=0.326, semelle="#17121F", lacet=None, revers=G_["or_"])

    return f


def SS(F):
    def f(s):
        s.pantalon(M3("#4A1C33", "#2E1026", "#1c0819"), bas=0.280, ample=1.0, poignet=True, long=1.09)
        if F:
            s.haut_(M3("#3A1526", "#240b1b", "#150611"), "brassiere", bord="#FFCF6B")
        s.ceinture(G_["rouge"], larg=0.090, long=1.05)
        s.bandes(M3("#3A2138", "#241428", "#140a18"), de=0.50)
        s.bracelet(G_["metal"], l=0.030, ep=0.013)
        s.bracelet(G_["metal"], l=0.026, ep=0.013, de=(s.el + (s.wr - s.el) * 0.46))
        s.bottines(G_["cuirr"], tige=0.328, semelle="#17121F", lacet=None, revers=G_["metal"])

    return f


def SSS(F):
    def f(s):
        s.pantalon(M3("#2B2350", "#1a1438", "#0f0b24"), bas=0.283, ample=1.0, poignet=True, long=1.09)
        if F:
            s.haut_(G_["ivoire"], "brassiere", bord="#F2AE35")
        s.ceinture(G_["ivoire"], larg=0.095, long=1.1)
        s.bandes(G_["ivoire"], de=0.50)
        s.bracelet(G_["metal"], l=0.034, ep=0.014)
        s.bracelet(G_["metal"], l=0.030, ep=0.014, de=(s.el + (s.wr - s.el) * 0.46))
        s.bottines(M3("#3A2F63", "#241c45", "#15102c"), tige=0.334, semelle="#C98B2B", lacet=None, revers=G_["metal"])

    return f


FN = dict(
    E1=lambda F: E(F, (0.55, 0.55)),
    E2=lambda F: E(F, (0.70, 0.80 if F else 0.58, 1.0)),
    D1=D,
    D2=D,
    C=C,
    B=B,
    A=A,
    S=S,
    SS=SS,
    SSS=SSS,
)
CH = dict(
    E1=("E", 1.0, 1.0, 1.0),
    E2=("E", 1.0, 1.0, 1.0),
    D1=("E", 1.03, 1.0, 1.0),
    D2=("E", 1.03, 1.0, 1.0),
    C=("S", 0.92, 1.0, 0.80),
    B=("S", 0.96, 1.0, 0.86),
    A=("S", 1.0, 1.0, 0.93),
    S=("S", 1.12, 1.0, 1.0),
    SS=("S", 1.18, 1.05, 1.05),
    SSS=("S", 1.26, 1.15, 1.08),
)
CX = dict(E1=5, E2=-5, D1=4, D2=-4, C=5, B=-4, A=-5, S=4, SS=-5, SSS=0)
OPT = {sx: {r: dict(tenue=FN[r](sx == "Female"), cheveux=CH[r], cx=CX[r]) for r in FN} for sx in ("Male", "Female")}
for sx in OPT:
    OPT[sx]["SSS"]["pal"] = {}
    OPT[sx]["SSS"]["pointe"] = "#F4D27A"
    OPT[sx]["SS"]["pointe"] = "#FF6B86"


from perso import TR as _TR

for a_, b_ in (("C", "B"), ("B", "A"), ("A", "S"), ("S", "SS"), ("SS", "SSS")):
    OPT["Female"][a_]["reg"] = _TR[b_]
OPT["Female"]["SSS"]["reg"] = (0.39, 3.0, 3.7, 0.11, 13, 24, 28, 2.0, 2.6)

for sx in OPT:
    OPT[sx]["SS"].update(lum=(-0.34, 0.74, 0.86), sans_portee=True)
OPT["Female"]["SSS"]["comble"] = False

for sx in OPT:
    OPT[sx]["S"]["znez"] = 0.085  # l'ombre de la main reste sur le front
OPT["Male"]["C"]["degrade"] = 0.14

OPT["Female"]["C"].update(aire=5.0)
OPT["Female"]["S"].update(aire=3.2)
OPT["Female"]["B"].update(aire=3.0)  # ventre : pas de taches isolées
OPT["Male"]["SSS"].update(aire=2.4)

OPT["Female"]["D1"].update(aire=4.0)  # t-shirt : pas de tache isolée sous la poitrine
