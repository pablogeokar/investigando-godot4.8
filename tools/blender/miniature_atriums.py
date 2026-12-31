"""Outdoor and reception room furnishings shared with the playable interiors."""

from math import cos, pi, sin, tau

import conservatory as garden
import interior_atriums as terrace
import interior_hall as foyer
import mansion_walls as trim
from miniatures import place
from scenery import CREAM, GOLD, WINE

FLOOR = trim.FLOOR
SCALE = (trim.SCALE,) * 3
POOL_Y = 0.68


def _garden(m):
    # Place both tea groups behind the fountain. Leave the passage at (+1.5, 0) open.
    for side in (-1, 1):
        for x, y, yaw in [(1.39, 1.23, 0.72), (2.326, 1.057, -1.05)]:
            place(m, terrace._cane_chair, (x * side, y, FLOOR), SCALE, side * yaw)
        place(m, lambda p: terrace._tea(p, 0, 0), (side * 1.87, 0.804, FLOOR), SCALE)
        # Hook into the rear transom. The pot hangs between two existing lanterns.
        place(
            m,
            lambda p: terrace._hanging_basket(p, 0),
            (side * 1.445, garden.BACK - terrace.BACK * SCALE[1], garden.EAVES - 5.1 * SCALE[2]),
            SCALE,
        )


def _lifebuoy(m):
    # A cork ring with four canvas bands, floating just above the water surface.
    for i in range(16):
        angles = [tau * (i + j / 2) / 16 for j in range(3)]
        m.rail(
            [(0.317 * cos(a), 0.317 * sin(a), 0) for a in angles],
            0.067 if i % 4 else 0.071,
            WINE if i % 4 else CREAM,
            7,
        )


def _pool(m):
    # The shift frees the southwest hatch without narrowing the east entrance.
    for side in (-1, 1):
        x, y = side * 1.612, POOL_Y + side * 1.512
        for i in range(12):
            v = (i - 5.5) * 0.26
            m.panel((x, POOL_Y + v, 0.083), 0.103, 0.256, 0.039, trim.IVORY)
            m.panel((v, y, 0.083), 0.256, 0.107, 0.039, trim.IVORY)
        m.panel((side * 1.675, POOL_Y, 0.075), 0.026, 3.163, 0.016, "3e767c")
        m.panel((0, y + side * 0.068, 0.075), 3.325, 0.027, 0.016, "3e767c")
        place(m, terrace._chaise, (side * 0.762, 2.517, FLOOR), SCALE, -pi / 2)
        garden._palm(m, side * 2.226, 2.227, 0.85, side)
    place(m, terrace._parasol, (2.053, -1.115, FLOOR), SCALE)
    place(m, lambda p: terrace._tea(p, 0, 0), (1.584, -1.26, FLOOR), SCALE)
    place(m, _lifebuoy, (1.033, POOL_Y + 0.764, 0.104), SCALE)
    # Each handrail wraps around the coping and descends into the water.
    for y in (POOL_Y - 0.072, POOL_Y + 0.264):
        m.turn((-1.61, y, 0.101), [(0, 0.046), (0.019, 0.032)], garden.BRONZE, 12)
        arch = [
            (-1.484 + 0.126 * cos(k * pi / 12), y, 0.322 + 0.126 * sin(k * pi / 12))
            for k in range(13)
        ]
        m.rail([(-1.358, y, 0.069), *arch, (-1.61, y, 0.11)], 0.018, GOLD, 8)
    m.panel((-1.358, POOL_Y + 0.096, 0.166), 0.082, 0.346, 0.028, garden.BRONZE)


def _hall(m):
    # Tuck the traveller's belongings between the fountain and the first newels.
    place(m, foyer._bentwood, (-1.476, 0.156, FLOOR), SCALE)
    for x, h, w, d, depth, tone, yaw in [
        (1.474, 0.004, 0.897, 0.524, 0.388, "864227", -0.19),
        (1.462, 0.4, 0.684, 0.388, 0.245, foyer.BLUE, -0.06),
    ]:
        place(
            m,
            lambda p, size=(w, d, depth, tone): foyer._case(p, *size),
            (x, 0.113, FLOOR + h * SCALE[2]),
            SCALE,
            yaw,
        )


def build(m, name):
    {"jardim_de_inverno": _garden, "area_da_piscina": _pool, "hall_central": _hall}[name](m)
