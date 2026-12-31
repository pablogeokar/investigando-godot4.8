"""Full-size cabinet work for the library, writing room and principal suite."""

from math import cos, pi, sin, tau

import board
import furniture as f
import miniatures as mini
import scenery as sc
from miniatures import place
from scenery import BRASS, CREAM, EBONY, GOLD, OAK

MAHOGANY = "52251d"


def _cabinet(m, x, y, depth):
    """Three graduated drawers with recessed fields and hanging bail handles."""
    front = y - depth / 2
    m.panel((x, y, 0.375), 0.625, depth, 0.61, MAHOGANY)
    m.panel((x, y, 0.05), 0.655, depth + 0.04, 0.1, EBONY, 0.022)
    m.panel((x, y, 0.106), 0.65, depth + 0.04, 0.014, BRASS)
    for sign in (-1, 1):
        m.turn(
            (x + sign * 0.278, front, 0.11),
            [
                (0, 0.042),
                (0.054, 0.042),
                (0.079, 0.028),
                (0.48, 0.028),
                (0.5, 0.042),
                (0.58, 0.042),
            ],
            OAK,
            10,
        )
    for z, h in [(0.22, 0.2), (0.416, 0.174), (0.588, 0.154)]:
        m.panel((x, front, z), 0.469, 0.056, h, OAK)
        m.panel((x, front - 0.029, z), 0.409, 0.012, h - 0.048, BRASS)
        m.panel((x, front - 0.035, z), 0.398, 0.009, h - 0.059, MAHOGANY)
        m.rail(
            [
                (
                    x + 0.075 * cos(i * pi / 8),
                    front - 0.038 - 0.03 * sin(i * pi / 8),
                    z + 0.015 - 0.046 * sin(i * pi / 8),
                )
                for i in range(9)
            ],
            0.009,
            GOLD,
            6,
        )


def _armchair(m, color):
    sc.chair(m, color)
    for s in (-1, 1):
        x = s * 0.373
        m.rail([(x, -0.248, 0.48), (x, -0.32, 0.77), (x, 0.347, 0.81)], 0.04, OAK)
        m.rail([(x, -0.216, 0.797), (x, 0.266, 0.826)], 0.052, color)
        m.rail([(x, -0.316, 0.763), (x, -0.354, 0.763)], 0.042, GOLD)
    for x, z in [(0, 0), (-0.16, 0.1), (0.16, 0.1), (-0.16, -0.1), (0.16, -0.1)]:
        f.oval(m, (x, 0.282 if x == 0 else 0.3, 1.06 + z), 0.018, 0.016, 0.018, BRASS, 6)


def _typewriter(m):
    board.outline(m, 0, 0, 0, 0.476, 0.39, 0.051, 0.051, f.INK)
    m.panel((0, 0.092, 0.102), 0.438, 0.181, 0.155, f.BLACK, 0.032)
    m.rail([(-0.274, 0.095, 0.183), (0.274, 0.095, 0.183)], 0.035, BRASS, 12)
    m.panel((0, 0.074, 0.281), 0.248, 0.01, 0.19, f.SILK)
    for i in range(4):
        m.panel((-0.01, 0.066, 0.246 + i * 0.024), 0.169, 0.006, 0.006, f.INK)
    for i in range(3):
        for j in range(10):
            x, y = (j - 4.5) * 0.041, -0.117 + i * 0.042
            m.turn((x, y, 0.047), [(0, 0.009), (0.023, 0.018), (0.03, 0.018)], CREAM, 8)
    m.panel((0, -0.161, 0.063), 0.233, 0.023, 0.026, BRASS)


def _safe(m):
    m.panel((0, 0, 0.706), 1.11, 0.93, 1.407, f.INK, 0.055)
    m.panel((0, 0, 0.055), 1.17, 0.98, 0.11, BRASS)
    m.panel((0, -0.46, 0.744), 0.99, 0.088, 1.14, BRASS)
    m.panel((0, -0.497, 0.744), 0.943, 0.088, 1.096, f.BLACK, 0.035)
    for s in (-1, 1):
        m.turn((-0.468, -0.511, 0.689 + 0.31 * s), [(0, 0.052), (0.159, 0.052)], BRASS, 10)
    f.hoop(m, (0, -0.612, 0.644), 0.243, 0.024, GOLD, True)
    for i in range(6):
        a = i * tau / 6
        m.rail(
            [(0, -0.59, 0.644), (0.243 * cos(a), -0.612, 0.644 + 0.243 * sin(a))],
            0.017,
            BRASS,
        )
    for z, r in [(0.644, 0.066), (1.088, 0.091)]:
        m.rail([(0, -0.53, z), (0, -0.63, z)], r, BRASS, 16)
    for i in range(12):
        a = i * tau / 12
        m.rail(
            [(r * cos(a), -0.632, 1.088 + r * sin(a)) for r in (0.052, 0.077)],
            0.006,
            GOLD,
            5,
        )


def _atlas_set(m):
    """Separate the miniature's floor globe from its desktop books."""
    first = len(m.xyz)
    f.library(m, None)
    for i in range(first, len(m.xyz)):
        x, y, z = m.xyz[i]
        if x > 1.25:  # Space between the books and the meridian ring.
            m.xyz[i] = (2.538 + (x - 2.14) * 0.914, y * 0.914, z * 0.914)
        elif x > 0.45:
            # The board uses gaps to separate each atlas at a distance.
            layer = round((z - 0.756) / 0.11)
            h = z - 0.7095 - layer * 0.017
            m.xyz[i] = (x * 0.79, y * 0.75, 0.76 + h * 0.68)
        else:
            m.xyz[i] = (x * 0.79, y * 0.75, 0.76 + (z - 0.695) * 0.68)
    m.turn((2.538, -0.174, 0.344), [(0, 0.063), (0.104, 0.042)], BRASS, 12)


def desk(m, library, *, console=(-4.388, 5.095), palm=(-5.34, 3.31)):
    y = 3.33
    for s in (-1, 1):
        _cabinet(m, 0.892 * s, y, 0.93)
    m.panel((0, y, 0.633), 1.22, 0.866, 0.097, MAHOGANY)
    for z, w, d, h, color in [
        (0.681, 2.49, 1.031, 0.029, BRASS),
        (0.721, 2.57, 1.092, 0.062, OAK),
        (0.751, 2.412, 0.988, 0.008, GOLD),
        (0.756, 2.376, 0.952, 0.008, "1e4d40" if library else "68252a"),
    ]:
        m.panel((0, y, z), w, d, h, color)
    place(m, board.lamp, (-0.864, y, 0.76), (0.637,) * 3)
    m.lamps.append((-0.864, y, 1.084))
    place(m, lambda p: _armchair(p, MAHOGANY), (0, y + 1, 0), (0.82,) * 3)
    place(m, lambda p: _armchair(p, f.RUBY), (-2.417, 2.342, 0), (0.83,) * 3, 0.8)
    if library:
        place(m, _atlas_set, (0, y, 0))
        for s in (-1, 1):
            x = 4.74 + s * 0.34
            m.rail([(x, 5.18, 0.04), (x, 6.74, 3.975)], 0.041, OAK)
            m.rail([(x, 5.18, 0.04), (x, 5.244, 0.2)], 0.052, BRASS)
            f.oval(m, (x, 6.74, 3.975), 0.084, 0.084, 0.084, GOLD)
        for i in range(13):
            m.panel((4.74, 5.274 + i * 0.114, 0.236 + i * 0.288), 0.713, 0.132, 0.045, OAK)
        place(m, lambda p: _armchair(p, "234840"), (-5.149, 4.11, 0), (0.86,) * 3, 0.61)
        place(m, sc.console, (-4.12, 3.73, 0), (0.42, 0.72, 0.83), -0.45)
        place(m, lambda p: f.candles(p, 0, 0, 0), (-4.12, 3.73, 0.637), (0.692,) * 3)
    else:
        place(m, _typewriter, (0.035, y, 0.76), yaw=-0.14)
        for i in range(3):
            place(
                m,
                lambda p: p.panel((0, 0, 0), 0.226, 0.299, 0.005, CREAM),
                (0.694, y - 0.081, 0.762 + i * 0.006),
                yaw=0.282 - 0.25 * i,
            )
        m.turn((0.676, y - 0.14, 0.777), [(0, 0.033), (0.012, 0.031)], f.RUBY, 10)
        place(m, _safe, (3.425, 4.59, 0), yaw=-0.31)
        place(m, sc.console, (*console, 0), (0.79, 0.76, 1), 0.38)
        place(m, lambda p: f.bouquet(p, 0, 0, 0), (*console, 0.768), (0.88,) * 3)
        place(m, sc.palm, (*palm, 0), (0.742,) * 3)


def _valance(m):
    """Three scalloped swags hanging from the forward canopy rod."""
    m.rail([(-1.08, 3.502, 2.395), (1.08, 3.502, 2.395)], 0.036, BRASS, 10)
    for s in (-1, 1):
        m.rail([(s * 1.08, 3.502, z) for z in (2.288, 2.408)], 0.032, GOLD)
    for section in (-1, 0, 1):
        prev = None
        edge = []
        for i in range(25):
            t = i / 24
            x = (section + t - 0.5) * 0.72
            drop = sin(pi * t) * (0.231 if section else 0.174)
            row = []
            for j in range(9):
                r = j / 8
                fold = cos(5 * pi * r)
                point = (
                    x,
                    3.5 - 0.07 * sin(pi * t) - fold * 0.016,
                    2.408 - r * (0.142 + drop),
                )
                row.append(m.point(point, f.RUBY, 0.88 + 0.203 * fold))
            if prev:
                m.strip(prev, row, f.RUBY, False)
            prev = row
            edge.append(point)
        m.rail(edge, 0.014, GOLD, 5)
    for s in (-1, 1):
        m.turn(
            (s * 0.36, 3.46, 2.093),
            [(0, 0.042), (0.109, 0.016), (0.139, 0.037), (0.174, 0.02)],
            BRASS,
            10,
        )
        f.oval(m, (s * 0.36, 3.47, 2.299), 0.066, 0.056, 0.066, GOLD)


def bedroom(m):
    # Keep the board's carved four poster, with a 2.16 x 2.28 m mattress.
    # The canopy needs headroom independently of the sleeping surface.
    first = len(m.xyz)
    place(m, mini.bedroom, (0, 4.293, -0.067), (0.773, 0.79, 1))
    for i in range(first, len(m.xyz)):
        x, y, z = m.xyz[i]
        m.xyz[i] = (x, y, 0.84 * min(z, 1.1) + 1.18 * max(z - 1.1, 0))
    for s in (-1, 1):
        m.lamps.append((s * 1.716, 4.72, 1.113))
    _valance(m)
    # Padded ottoman at the foot of the bed with contrasting piping.
    for x in (-0.592, 0.592):
        for y in (2.487, 2.854):
            sc.leg(m, x, y, 0.29)
    for z, h, c in [(0.266, 0.082, OAK), (0.348, 0.018, GOLD), (0.366, 0.115, f.RUBY)]:
        board.outline(m, 0, 2.67, z, 1.476, 0.574, 0.103, h, c)
    for i in range(5):
        for s in (-1, 1):
            f.oval(
                m,
                ((i - 2) * 0.269, 2.67 + s * 0.106, 0.481),
                0.017,
                0.017,
                0.01,
                BRASS,
                6,
            )
    # A fitted vanity with twin drawer stacks, an arched mirror and scent flacons.
    x, y = 4.073, 4.68
    for s in (-1, 1):
        _cabinet(m, x + 0.719 * s, y, 0.592)
    m.panel((x, y, 0.697), 2.162, 0.735, 0.058, OAK)
    m.panel((x, y, 0.741), 2.178, 0.744, 0.032, sc.STONE)
    for r, offset, c in [(1, 0, OAK), (0.947, 0.032, GOLD), (0.89, 0.052, "769096")]:
        f.oval(m, (x, y + 0.224 - offset, 1.428), 0.571 * r, 0.062, 0.774 * r, c, 28)
    for j, c in enumerate([f.JADE, sc.WINE, f.INK]):
        place(
            m,
            lambda p, c=c: f.bottle(p, 0, 0, 0, c),
            (x - 0.872 + j * 0.121, y, 0.757),
            (0.408, 0.408, 0.34 - j * 0.041),
        )
    place(m, lambda p: f.bouquet(p, 0, 0, 0), (x + 0.782, y, 0.757), (0.6,) * 3)
    place(
        m,
        lambda p: sc.chair(p, "6e2037"),
        (x, y - 0.828, 0),
        (0.736, 0.73, 0.78),
        pi - 0.52,
    )
    place(m, lambda p: _armchair(p, f.RUBY), (-3.418, 3.64, 0), (0.85,) * 3, 0.571)
    place(m, sc.palm, (-5.063, 4.789, 0), (0.934,) * 3)
