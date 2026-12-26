"""Outils communs pour écrire dans une copie de l'app AppSport."""

import os
import re
import sys


def dossier_app():
    """premier argument de la commande : le dossier d'une copie de l'app"""
    if len(sys.argv) < 2:
        sys.exit(f"usage : python {os.path.basename(sys.argv[0])} /chemin/vers/AppSport")
    app = os.path.abspath(sys.argv[1])
    if not os.path.isfile(os.path.join(app, "sw.js")) or not os.path.isdir(os.path.join(app, "img", "hero")):
        sys.exit(f"{app} n'est pas une copie de l'app (il manque sw.js ou img/hero)")
    return app


def nouvelle_version(app):
    """augmente le numéro du cache dans sw.js, sinon les téléphones gardent les anciennes images"""
    p = os.path.join(app, "sw.js")
    code = open(p, encoding="utf-8").read()
    m = re.search(r"V = 'appsport-v(\d+)'", code)
    if not m:
        sys.exit("numéro de version introuvable dans sw.js : augmente-le à la main")
    n = int(m.group(1)) + 1
    open(p, "w", encoding="utf-8", newline="\n").write(code.replace(m.group(0), f"V = 'appsport-v{n}'"))
    print(f"sw.js : version appsport-v{n}")
