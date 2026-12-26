"""Envoie les boss dans une copie de l'app : python export_app.py /chemin/vers/AppSport"""

import os
import sys

from PIL import Image

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(ICI), "personnages"))
from chemins import image
from maj_app import dossier_app, nouvelle_version

app = dossier_app()
H = 1000  # hauteur dans l'app
for n in ("ignar", "roghal", "givrax", "umbrok"):
    a = Image.open(image("boss", n + ".png"))
    a = a.resize((round(a.width * H / a.height), H), Image.LANCZOS)
    p = os.path.join(app, "img", "boss", n + ".webp")
    a.save(p, "WEBP", quality=82, alpha_quality=85, method=6)
    print(n, a.size, round(os.path.getsize(p) / 1024), "Ko")
nouvelle_version(app)
