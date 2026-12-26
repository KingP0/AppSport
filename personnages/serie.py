"""Rend plusieurs figures l'une après l'autre : python serie.py Male "A A+ S"  (sans argument : les 38 images)
Une seule à la fois : chaque rendu prend environ 3,5 Go de mémoire."""

import subprocess, sys, time
from rangs import RG

TOUT = [r + p for r in RG for p in ("", "+") if not (r == "SSS" and p)]
sexes = sys.argv[1].split(",") if len(sys.argv) > 1 else ["Male", "Female"]
rangs = sys.argv[2].split() if len(sys.argv) > 2 else TOUT
for s in sexes:
    for r in rangs:
        t = time.time()
        ok = subprocess.run([sys.executable, "figure.py", s, r], capture_output=True, text=True)
        print(s, r, f"{time.time() - t:.0f} s" if ok.returncode == 0 else "ÉCHEC\n" + ok.stderr[-1500:], flush=True)
