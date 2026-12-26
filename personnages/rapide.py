"""rendu d'essai réduit : python3 rapide.py Sexe R1,R2 -> essais/rapide_{M,F}_{rang}.png (fond sombre)"""

from chemins import donnee, image, essai, source
from figure import *
import gc

for r in sys.argv[2].split(","):
    im, D = rendre(sys.argv[1], r, float(sys.argv[3]) if len(sys.argv) > 3 else 0.6)
    a = im.astype(np.float32)
    al = a[..., 3:] / 255
    cv2.imwrite(
        essai(f"rapide_{sys.argv[1][0]}_{r}.png"),
        (a[..., :3] * al + np.array([58, 40, 36], np.float32) * (1 - al)).astype(np.uint8),
    )
    del D
    gc.collect()
