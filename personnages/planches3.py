"""Planches à valider : un personnage par planche, deux colonnes lisibles sur téléphone."""

from chemins import donnee, image, essai, source
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np, sys, os, cv2

AC = dict(E="#9AA8CF", D="#4FD18B", C="#35C9FF", B="#6F98FF", A="#B57BFF", S="#FFB52E", SS="#FF6B86", SSS="#F0D9A0")


def _police(debut):
    """cherche une police installée ; sans elle, la planche se fait avec la police par défaut"""
    for base in (
        "/usr/share/fonts",
        "/usr/local/share/fonts",
        "/Library/Fonts",
        "C:/Windows/Fonts",
        os.path.expanduser("~/.fonts"),
    ):
        for d, _, F in os.walk(base):
            for f in F:
                if f.lower().startswith(debut) and f.lower().endswith((".ttf", ".otf")):
                    return os.path.join(d, f)


AN, IN = _police("anton-"), _police("interdisplay-semibold") or _police("inter")
_ecrit = lambda f, s: ImageFont.truetype(f, s) if f else ImageFont.load_default(s)
an = lambda s: _ecrit(AN, s)
it = lambda s: _ecrit(IN, s)
rgb = lambda h: np.array([int(h.lstrip("#")[i : i + 2], 16) for i in (0, 2, 4)], np.float32)


def fond(w, h, c, k=1.0):
    """panneau sombre, halo de la couleur du rang derrière le buste, sol"""
    c = rgb(c)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    a = np.array([20, 17, 42], np.float32)
    b = np.array([34, 29, 66], np.float32)
    t = (y / h)[..., None]
    im = a * (1 - t) + b * t
    d = np.hypot((x - w * 0.5) / (w * 0.62), (y - h * 0.40) / (h * 0.46))
    g = np.clip(1 - d, 0, 1) ** 1.6
    im = im + (c * 0.62 - im * 0.25) * (g * k)[..., None]
    s = np.hypot((x - w * 0.5) / (w * 0.52), (y - h * 0.925) / (h * 0.055))
    im = im * (1 - 0.45 * np.clip(1 - s, 0, 1)[..., None])
    return im


def figure(p, ech, fl=1):
    a = cv2.imread(p, -1)
    a = a[..., [2, 1, 0, 3]]
    return a


def panneau(w, h, rang, lettre, sous, p, ech, sol=0.925, dx=0, lum=1.0, taille=330):
    c = AC[rang]
    im = Image.fromarray(np.clip(fond(w, h, c, lum), 0, 255).astype(np.uint8)).convert("RGBA")
    L = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    cc = tuple(int(v) for v in rgb(c))
    d.text((w - 26, 6), lettre, font=an(taille), fill=cc + (64,), anchor="ra")
    im = Image.alpha_composite(im, L)
    a = Image.fromarray(figure(p, ech))
    bb = a.getchannel("A").getbbox()
    W0, H0 = a.size
    a = a.resize((int(W0 * ech), int(H0 * ech)), Image.LANCZOS)
    y1 = int(bb[3] * ech)
    x = (w - a.width) // 2 + int(dx)
    y = int(h * sol) - y1
    # ombre au sol
    al = np.array(a.getchannel("A"))
    xs = np.nonzero(al[max(0, y1 - int(60 * ech)) : y1].max(0) > 100)[0]
    o = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(o)
    gx0, gx1 = x + xs.min(), x + xs.max()
    od.ellipse(
        (gx0 - 30, int(h * sol) - 22 * ech * 1.6, gx1 + 30, int(h * sol) + 26 * ech * 1.6), fill=(9, 7, 26, 190)
    )
    im = Image.alpha_composite(im, o.filter(ImageFilter.GaussianBlur(9)))
    # halo de contre-jour derrière la figure
    m = Image.new("L", (w, h), 0)
    m.paste(a.getchannel("A"), (x, y))
    hl = m.filter(ImageFilter.GaussianBlur(26))
    k = 0.55 if rang in ("S", "SS", "SSS") else 0.30
    im = Image.composite(Image.new("RGBA", (w, h), cc + (255,)), im, hl.point(lambda v: int(v * k)))
    T = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    T.paste(a, (x, y), a)
    im = Image.alpha_composite(im, T)
    d = ImageDraw.Draw(im)
    d.text((24, 66), f"Rang {lettre}", font=an(46), fill="#F5F1FF", anchor="ls")
    if sous and lettre == "SSS":
        d.text((25, 104), sous, font=it(29), fill="#D3CDEE", anchor="ls")
    elif sous:
        d.text(
            (24 + d.textlength(f"Rang {lettre}", font=an(46)) + 20, 65),
            sous,
            font=it(29),
            fill="#D3CDEE",
            anchor="ls",
        )
    return im.convert("RGB")


def planche(sx, nom, O=image(".")):
    F = sx == "F"
    w, h = 890, 1080
    g = 14
    W = 2 * w + 3 * g
    rangs = [
        ("E1", "E", "Départ mince"),
        ("E2", "E", "Départ en surpoids"),
        ("D1", "D", "Suite du départ mince"),
        ("D2", "D", "Suite du départ en surpoids"),
        ("C", "C", "Les deux départs se rejoignent"),
        ("B", "B", ""),
        ("A", "A", ""),
        ("S", "S", ""),
        ("SS", "SS", ""),
        ("SSS", "SSS", "Forme finale"),
    ]
    S = Image.new("RGB", (W, 130 + 5 * (h + g) + g), "#110E26")
    d = ImageDraw.Draw(S)
    d.text((g + 10, 28), nom, font=an(66), fill="#F5F1FF")
    for i, (k, l, s) in enumerate(rangs):
        p = f"{O}/{sx}_{k}.png"
        if not os.path.exists(p):
            continue
        bx = cv2.imread(p, -1)[..., 3] > 60
        xs = np.nonzero(bx.any(0))[0]
        e = 0.72
        dx = float(np.clip((650 - (xs[0] + xs[-1]) / 2) * e, -70, 70))  # figure centrée dans le panneau
        S.paste(
            panneau(
                w,
                h,
                l,
                l,
                s,
                p,
                e,
                sol=0.957 if l == "SSS" else 0.925,
                dx=dx + (22 if l == "SSS" else 0),
                taille={1: 330, 2: 270, 3: 200}[len(l)],
            ),
            (g + (i % 2) * (w + g), 130 + g + (i // 2) * (h + g)),
        )
    return S


if __name__ == "__main__":
    for sx, nom, f in (
        ("M", "Le héros, du rang E au rang SSS", "heros"),
        ("F", "L’héroïne, du rang E au rang SSS", "heroine"),
    ):
        if len(sys.argv) > 1 and sx not in sys.argv[1]:
            continue
        planche(sx, nom).save(essai(f"planche-{f}.jpg"), quality=90, subsampling=0)
