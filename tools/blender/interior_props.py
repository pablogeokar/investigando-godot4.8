"""Furniture and door hardware for the playable, human-scale mansion interiors."""

from math import pi

import furniture as f
import scenery as sc
from interior_salon import dining, music
from interior_service import cellar, kitchen
from interior_study import bedroom, desk
from miniatures import place
from scenery import BRASS, EBONY, GOLD, OAK


def portal(m, leaf):
    """Frame on the west wall. The separate leaf rotates about its left stile."""

    def frame(p):
        for s in (-1, 1):
            x = s * 0.928
            p.panel((x, 0, 1.56), 0.217, 0.38, 3.12, EBONY)
            p.panel((x, -0.207, 1.56), 0.125, 0.07, 3.12, OAK)
            p.panel((x, -0.245, 1.56), 0.042, 0.025, 3.12, BRASS)
            for z in (0.16, 2.93):
                p.panel((x, -0.04, z), 0.29, 0.5, 0.31, OAK, 0.034)
                p.panel((x, -0.04, z + 0.128), 0.302, 0.512, 0.033, BRASS)
        for z, w, h, col in [
            (3.13, 2.22, 0.16, EBONY),
            (3.235, 2.3, 0.05, BRASS),
            (3.36, 2.39, 0.22, OAK),
            (3.51, 2.46, 0.08, EBONY),
        ]:
            p.panel((0, -0.03, z), w, 0.51, h, col, 0.02)
        p.panel((0, -0.31, 3.36), 1.95, 0.04, 0.085, EBONY)
        f.oval(p, (0, -0.349, 3.35), 0.157, 0.046, 0.13, GOLD)
        # Fixed fanlight above the moving leaf.
        p.panel((0, 0, 2.768), 1.64, 0.136, 0.704, "243441")
        for z in (2.413, 3.055):
            p.panel((0, -0.045, z), 1.68, 0.146, 0.084, OAK)
            p.panel((0, -0.122, z), 1.68, 0.018, 0.024, GOLD)
        for j in range(-2, 3):
            x = j * 0.326
            p.rail(
                [
                    (x + u, -0.092, z)
                    for u, z in [
                        (0, 2.423),
                        (0.163, 2.742),
                        (0, 3.059),
                        (-0.163, 2.742),
                        (0, 2.423),
                    ]
                ],
                0.014,
                BRASS,
                6,
            )
        p.panel((0, 0.33, 1.54), 1.62, 0.08, 3.08, sc.LIGHT)
        p.panel((0, 0, 0.024), 1.77, 0.52, 0.049, BRASS)

    place(m, frame, (-6.96, 1.85, 0), yaw=pi / 2)
    leaf.panel((0.81, 0, 1.205), 1.62, 0.136, 2.32, "4e2519", 0.027)
    for z, h in [(0.489, 0.695), (1.099, 0.344), (1.814, 0.915)]:
        for x in [0.483, 1.137]:
            for y, w, d, c in [
                (-0.079, 0.592, 0, BRASS),
                (-0.099, 0.548, 0.055, OAK),
                (-0.11, 0.48, 0.142, EBONY),
                (-0.124, 0.443, 0.189, "713c27"),
            ]:
                leaf.panel((x, y, z), w, 0.035, h - d, c)
    leaf.panel((1.496, -0.09, 1.035), 0.11, 0.082, 0.43, BRASS)
    f.oval(leaf, (1.496, -0.155, 1.094), 0.058, 0.072, 0.058, GOLD, 16)
    for z in (0.26, 1.08, 1.963):
        leaf.turn((0, -0.079, z), [(0, 0.034), (0.25, 0.034)], BRASS, 12)


def exhibit(m):
    """Four velvet-lined positions. The tray surface matches SLOT_WEAPON at 0.77 m."""
    for x in (-1.31, 1.31):
        for y in (-0.33, 0.33):
            sc.leg(m, x, y, 0.629)
            m.turn((x, y, 0), [(0, 0.076), (0.036, 0.077), (0.052, 0.07)], BRASS, 16)
        m.panel((x, 0, 0.216), 0.054, 0.659, 0.072, OAK)
    m.panel((0, 0, 0.22), 2.66, 0.093, 0.097, EBONY)
    m.panel((0, 0, 0.587), 2.78, 0.739, 0.166, OAK, 0.024)
    for x in (-0.89, 0, 0.89):
        m.panel((x, -0.378, 0.591), 0.849, 0.034, 0.142, EBONY)
        m.panel((x, -0.396, 0.591), 0.78, 0.032, 0.11, OAK)
        # Escutcheon, keyhole and curved brass bail pulls.
        f.oval(m, (x, -0.415, 0.589), 0.036, 0.008, 0.048, BRASS, 10)
        m.rail([(x, -0.425, 0.602), (x, -0.425, 0.576)], 0.008, EBONY)
        for s in (-1, 1):
            u = x + s * 0.234
            for b in (-1, 1):
                m.rail(
                    [(u + b * 0.061, -0.41, 0.61), (u + b * 0.061, -0.446, 0.61)],
                    0.018,
                    GOLD,
                )
            m.rail(
                [
                    (u + dx, -0.442, 0.61 - dz)
                    for dx, dz in [
                        (-0.061, 0),
                        (-0.05, 0.03),
                        (0, 0.045),
                        (0.05, 0.03),
                        (0.061, 0),
                    ]
                ],
                0.009,
                GOLD,
            )
    for z, w, d, h, c in [
        (0.66, 3.018, 0.978, 0.039, BRASS),
        (0.702, 3.073, 1.015, 0.064, EBONY),
        (0.744, 3.038, 0.975, 0.021, GOLD),
        (0.761, 2.96, 0.895, 0.018, "58242c"),
    ]:
        m.panel((0, 0, z), w, d, h, c)
    for s in (-1, 1):
        m.panel((0, s * 0.415, 0.771), 2.91, 0.012, 0.002, BRASS)
        m.panel((s * 1.455, 0, 0.771), 0.012, 0.83, 0.002, BRASS)


def build(m, name):
    if name in ("salao_de_festas", "sala_de_jantar"):
        dining(m, name == "salao_de_festas")
    elif name in ("biblioteca", "escritorio"):
        desk(m, name == "biblioteca")
    else:
        {
            "cozinha": kitchen,
            "adega": cellar,
            "quarto_principal": bedroom,
            "sala_de_musica": music,
        }[name](m)
