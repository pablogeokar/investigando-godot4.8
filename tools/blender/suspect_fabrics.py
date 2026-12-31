"""Small, tileable cloth samples, multiplied by the garment's painted folds."""

from math import tau

import bpy
import numpy as np


def weave(figure):
    size = 192
    v, u = (np.indices((size, size)) + 0.5) / size
    # The tile covers 96 mm. Broad motifs survive the mip levels seen on the board.
    yarn = np.cos(tau * 32 * u) * np.cos(tau * 32 * v)
    twill = np.sin(tau * (23 * v + 23 * u))
    if figure.professor:
        # Brown herringbone, with alternating directions and a finer weft.
        tooth = np.abs((u * 4) % 1 - 0.5)
        raised = np.cos(tau * (v * 18 + 4 * tooth))
        value = .824 + .121 * raised + .04 * np.cos(tau * 4 * u) + .033 * yarn
    elif figure.rosa or figure.violet:
        # A tone-on-tone damask of paired curling leaves on the silk.
        x, y = u * tau, v * tau
        leaf = np.cos(2 * x + 1.6 * np.sin(2 * y)) * np.cos(y)
        stem = np.cos(3 * y - 2 * np.sin(x))
        jacquard = np.exp(-((leaf - .25) / .14) ** 2) + .58 * np.maximum(0, stem) ** 6
        value = .855 + .082 * jacquard + .048 * leaf + .025 * twill + .021 * yarn
    elif figure.marine or figure.doctor:
        # Woven pinstripes, narrow threads and a muted shadow line.
        stripe = np.cos(tau * 8 * u)
        value = .877 + .087 * ((stripe + 1) / 2) ** 7 + .024 * twill + .020 * yarn
    elif figure.white:
        value = .943 + .019 * twill + .021 * yarn + .017 * np.cos(tau * 16 * v)
    else:
        # Gabardine on the trench coat, cavalry twill on the dress uniform.
        value = .846 + .038 * twill + .037 * yarn + .018 * np.cos(tau * (9 * u + 9 * v))
    image = bpy.data.images.new("Tecido_" + figure.name, width=size, height=size, alpha=False)
    tile = np.ones((size, size, 4), np.float32)
    tile[:, :, :3] = np.minimum(1, value[:, :, None])
    image.pixels.foreach_set(tile.ravel())
    image.pack()
    return image
