"""The winter garden and pool terrace. Coordinates are in metres, +Y towards the garden."""

import itertools
from math import cos, pi, sin, tau
from random import Random

import conservatory as garden
import furniture as f
import mansion_walls as trim
import scenery as sc
from conservatory import BRONZE, IRON, VERDIGRIS
from miniatures import place
from scenery import CREAM, GOLD, LIGHT

BACK = 7.5
HEIGHT = 7.6
WEST = (-12, -8.75, -5.5, -2.25, 1.03, 2.67, 5.085, 7.5)
EAST = (-12, -8.75, -5.5, -2.25, 1, 4.25, 7.5)


def _landscape(m):
    """Twilight, distant cypresses and layered borders beyond the terrace."""
    rng = Random(234)
    prev = None
    for height, tone in [(31, "131932"), (12, "223356"), (5, "5b6980"), (-5, "686b64")]:
        row = [
            m.point((25 * cos(i * tau / 60), 25 * sin(i * tau / 60), height), tone)
            for i in range(60)
        ]
        if prev:
            m.strip(prev, row, tone)
        prev = row
    # A soft disk above the canopy and star glints seen between the fanlights.
    for i in range(180):
        if i:
            a = rng.uniform(0.58, 2.53)
            x, y, z = 24 * cos(a), 24 * sin(a), rng.uniform(3.3, 11)
            radius = rng.uniform(0.009, 0.03)
            count = 4
        else:
            x, y, z = -5.7, 22.2, 6.92
            radius = 0.728
            count = 40
        m.face(
            [
                m.point(
                    (
                        x + radius * cos(k * tau / count),
                        y,
                        z + radius * sin(k * tau / count),
                    ),
                    LIGHT,
                )
                for k in range(count)
            ],
            LIGHT,
        )
    for layer in range(2):
        for i in range(51):
            a = (i + layer * 0.5) * tau / 51
            r = rng.uniform(12.8, 15.3) + layer * 4
            x, y = r * cos(a), r * sin(a)
            h = rng.uniform(2.4, 6.1) + layer * 1.8
            if y > 0 and abs(x + 0.18 * (y + 9)) < 2.3:
                h *= 0.66
            color = rng.choice(
                ["132c2a", "27403d", "1c393d", "263844"] if not layer else ["273349", "303f54"]
            )
            radius = rng.uniform(0.75, 1.45)
            m.turn(
                (x, y, -1),
                [
                    (0, radius),
                    (0.29 * h, radius * 1.07),
                    (0.6 * h, radius * 0.78),
                    (0.72 * h, radius * 0.81),
                    (0.82 * h, radius * 0.62),
                    (0.89 * h, radius * 0.63),
                    (0.95 * h, radius * 0.4),
                    (h, 0.048),
                ],
                color,
                9,
                0.13,
            )
    for side in [-1, 1]:
        for i in range(23):
            for x, y in [(side * (i * 0.47 + 0.21), 9.3), (side * 9, i * 0.92 - 12)]:
                height = rng.uniform(1.3, 2.25)
                f.oval(
                    m,
                    (x, y, 0.19),
                    0.88,
                    0.92,
                    height,
                    rng.choice(["24452e", "325341", "36573b"]),
                    7,
                )

                if y < 0:
                    continue
                for j in range(24):
                    a = j * 2.4
                    t = rng.uniform(0.21, 1.3)
                    u, v = x + 0.85 * cos(t) * cos(a), y + 0.85 * cos(t) * sin(a)
                    h = 0.21 + height * sin(t)
                    tone = rng.choice(["386949", "3c6042", "658045", "274d3c", "325b45", "405640"])
                    pts = [
                        (u - 0.13, v, h - 0.03),
                        (u, v - 0.044, h - 0.08),
                        (u + 0.12, v, h + 0.109),
                        (u, v + 0.06, h + 0.104),
                    ]
                    m.face([m.point(p, tone) for p in pts], tone)
                    if j == 2:
                        f.oval(
                            m,
                            (u, v, h + 0.079),
                            0.072,
                            0.065,
                            0.073,
                            rng.choice(["96434e", "da875f", "dda7a2"]),
                            6,
                        )


def _lamp(m, x, y, z):
    m.lamps.append((x, y, z))
    m.turn(
        (x, y, z),
        [(-0.42, 0.042), (-0.28, 0.076), (-0.24, 0.19), (-0.17, 0.165)],
        BRONZE,
        8,
    )
    m.turn((x, y, z), [(-0.17, 0.133), (0.19, 0.181)], LIGHT, 8)
    m.turn(
        (x, y, z),
        [(0.19, 0.23), (0.24, 0.221), (0.37, 0.065), (0.455, 0.042)],
        BRONZE,
        8,
    )
    for i in range(8):
        a = i * pi / 4
        m.rail(
            [(x + r * cos(a), y + r * sin(a), z + h) for r, h in [(0.145, -0.17), (0.198, 0.2)]],
            0.014,
            IRON,
            5,
        )


def _bay(m, glass, left, right, y, door):
    x = (left + right) / 2
    r = (right - left) / 2
    low = 3.46 if door else 0.66
    if not door:
        m.panel((x, y, 0.34), r * 2, 0.165, 0.68, IRON)
        m.panel((x, y - 0.023, 0.642), r * 2, 0.236, 0.101, VERDIGRIS)
        for j in range(1, 8):
            u = left + (right - left) * j / 8
            m.rail(
                [(u - 0.166, y - 0.093, 0.09), (u + 0.166, y - 0.093, 0.58)],
                0.02,
                BRONZE,
                5,
            )
            m.rail(
                [(u + 0.166, y - 0.093, 0.09), (u - 0.166, y - 0.093, 0.58)],
                0.02,
                BRONZE,
                5,
            )
    pane = [
        glass.point((u, y, z), VERDIGRIS)
        for u, z in [(left, low), (right, low), (right, HEIGHT), (left, HEIGHT)]
    ]
    glass.face(pane, VERDIGRIS)
    for z, diameter in [(1.95, 0.04), (3.46, 0.055), (5.1, 0.071), (7.46, 0.131)]:
        if z >= low:
            m.rail([(left, y, z), (right, y, z)], diameter, IRON)
    arch = [
        (x + (r - 0.09) * cos(j * pi / 24), y - 0.045, 5.1 + 2.09 * sin(j * pi / 24))
        for j in range(25)
    ]
    m.rail(arch, 0.071, VERDIGRIS, 8)
    for i in [4, 8, 12, 16, 20]:
        m.rail([(x, y - 0.045, 5.1), arch[i]], 0.03, BRONZE, 6)
    for k in [-1, 0, 1]:
        u = x + k * r / 2
        m.rail([(u, y, low), (u, y, 5.1)], 0.034, IRON, 6)
    rosette = [
        (x + 0.23 * cos(i * pi / 12), y - 0.114, 5.1 + 0.23 * sin(i * pi / 12)) for i in range(25)
    ]
    m.rail(rosette, 0.029, GOLD, 6)


def _elevation(m, glass, cuts, y, yaw=0):
    starts = [len(p.xyz) for p in (m, glass)]
    for left, right in itertools.pairwise(cuts):
        _bay(m, glass, left, right, y, left == 1.03)
    for x in cuts:
        # Push the jambs away from the opening.
        u = x + {1.03: -0.14, 2.67: 0.14}.get(x, 0)
        m.turn(
            (u, y, 0),
            [
                (0, 0.144),
                (0.61, 0.138),
                (0.72, 0.106),
                (4.96, 0.085),
                (5.02, 0.116),
                (5.22, 0.116),
                (5.29, 0.081),
                (7.21, 0.085),
                (7.44, 0.159),
                (7.61, 0.166),
            ],
            IRON,
            12,
        )
        for h in [0.65, 5.13, 7.27]:
            m.turn((u, y, h), [(0, 0.136), (0.038, 0.134)], BRONZE, 12)
    if yaw:
        for part, start in zip((m, glass), starts):
            for j in range(start, len(part.xyz)):
                u, v, z = part.xyz[j]
                part.xyz[j] = (
                    u * cos(yaw) - v * sin(yaw),
                    u * sin(yaw) + v * cos(yaw),
                    z,
                )


def _conservatory(m, glass):
    _elevation(m, glass, (-7, -3.5, 0, 3.5, 7), BACK)
    _elevation(m, glass, WEST, 7, pi / 2)
    _elevation(m, glass, tuple(-x for x in EAST[::-1]), 7, -pi / 2)
    _elevation(m, glass, (-7, -3.5, 0, 3.5, 7), 12, pi)
    for i in range(4):
        x = (i - 1.5) * 3.5
        m.rail([(x, 7.5, 4.4), (x, 7, 4.4), (x, 7, 3.758)], 0.043, BRONZE)
        _lamp(m, x, 7, 3.31)
    previous = None
    for i in range(7):
        y = BACK - 3.25 * i
        arc = [(-7 * cos(j * pi / 28), y, HEIGHT + 2.72 * sin(j * pi / 28)) for j in range(29)]
        m.rail(arc, 0.097, IRON, 8)
        row = [glass.point(p, VERDIGRIS) for p in arc]
        if previous:
            glass.strip(previous, row, VERDIGRIS, False)
        previous = row
        if i == 0 or i == 6:
            for j in range(28):
                a, b = arc[j : j + 2]
                pts = [a, b]
                if j < 27:
                    pts.append((b[0], y, HEIGHT))
                if j:
                    pts.append((a[0], y, HEIGHT))
                if i == 0:
                    pts.reverse()
                glass.face([glass.point(p, VERDIGRIS) for p in pts], VERDIGRIS)
        for j in range(2, 28, 2):
            if i:
                m.rail([arc[j], (arc[j][0], y + 3.25, arc[j][2])], 0.042, VERDIGRIS, 6)


def _tea(m, x, y):
    m.turn(
        (x, y, 0),
        [
            (0, 0.325),
            (0.06, 0.324),
            (0.14, 0.13),
            (0.22, 0.063),
            (0.63, 0.047),
            (0.69, 0.32),
            (0.72, 0.42),
            (0.759, 0.42),
        ],
        garden.WICKER,
        24,
    )
    m.turn((x, y, 0.758), [(0, 0.407), (0.015, 0.407)], BRONZE, 32)
    m.turn((x, y, 0.773), [(0, 0.381), (0.008, 0.381)], IRON, 32)
    for h, r in [(0.068, 0.31), (0.207, 0.074), (0.574, 0.06), (0.719, 0.418)]:
        m.turn((x, y, h), [(0, r), (0.014, r)], BRONZE, 24)
    # Porcelain pot with a high arched handle and fluted, jade-glazed lid.
    v = y + 0.106
    m.turn(
        (x, v, 0.781),
        [(0, 0.064), (0.058, 0.108), (0.119, 0.1), (0.162, 0.068)],
        CREAM,
        24,
        0.034,
    )
    m.turn((x, v, 0.94), [(0, 0.075), (0.034, 0.036), (0.045, 0.017)], VERDIGRIS, 16)
    f.oval(m, (x, v, 0.99), 0.022, 0.022, 0.015, GOLD, 8)
    m.rail(
        [
            (x - 0.08, v, 0.84),
            (x - 0.134, v, 0.872),
            (x - 0.17, v, 0.934),
            (x - 0.2, v, 0.942),
        ],
        0.02,
        CREAM,
    )
    m.rail(
        [
            (x + 0.083 + 0.078 * sin(i * pi / 10), v, 0.889 + 0.056 * cos(i * pi / 10))
            for i in range(11)
        ],
        0.011,
        BRONZE,
    )
    for u in [-0.16, 0.16]:
        start = len(m.xyz)
        m.turn(
            (x + u, y, 0.794),
            [
                (0, 0.079),
                (0.029, 0.135),
                (0.035, 0.114),
                (0.013, 0.065),
                (0.049, 0.067),
                (0.142, 0.082),
                (0.154, 0.07),
                (0.09, 0.066),
            ],
            CREAM,
            20,
        )
        m.turn((x + u, y, 0.932), [(0, 0.061), (0.002, 0.064)], sc.EBONY, 16)
        m.rail(
            [
                (
                    x + u + 0.072 + 0.054 * sin(i * pi / 10),
                    y,
                    0.889 + 0.04 * cos(i * pi / 10),
                )
                for i in range(11)
            ],
            0.011,
            GOLD,
            6,
        )
        # A 10 cm cup with a 16 cm saucer, handles turned outwards.
        scale = 0.61 if u > 0 else -0.61
        for i in range(start, len(m.xyz)):
            a, b, z = m.xyz[i]
            m.xyz[i] = (
                x + u + (a - x - u) * scale,
                y - 0.134 + (b - y) * scale,
                0.781 + (z - 0.794) * 0.61,
            )


def _cane_chair(m):
    # Work from seat height rather than enlarging every axis of the board prop.
    place(
        m,
        lambda p: garden._chair(p, 0, 0),
        (0, 0, -garden.FLOOR * 1.22),
        (1.24, 1.25, 1.22),
    )
    for side in (-1, 1):
        for end in (-1, 1):
            foot = (side * 0.294, end * 0.284, 0)
            m.turn(foot, [(0, 0.039), (0.043, 0.044), (0.091, 0.061)], garden.WICKER, 10)
            m.turn(foot, [(0, 0.044), (0.025, 0.044)], BRONZE, 10)
        for i in range(6):
            x = i * 0.059
            m.rail(
                [
                    (side * (x + 0.012), -0.365, 0.107),
                    (side * (x + 0.074), -0.365, 0.301),
                ],
                0.009,
                garden.CANE,
                5,
            )
        for j in range(3):
            x = (j - 1) * 0.142
            f.oval(
                m,
                (x, 0.177 - 0.017 * abs(j - 1), 0.608 + side * 0.079),
                0.017,
                0.019,
                0.017,
                BRONZE,
                6,
            )


def _hanging_basket(m, x):
    y = 6.45
    m.rail([(x, BACK, 5.1), (x, y, 5.1), (x, y, 4.24)], 0.024, BRONZE)
    for j in range(3):
        a = j * tau / 3
        m.rail(
            [(x, y, 4.24), (x + 0.37 * cos(a), y + 0.37 * sin(a), 3.53)],
            0.011,
            BRONZE,
            5,
        )
    m.turn((x, y, 3.24), [(0, 0.13), (0.09, 0.29), (0.27, 0.365)], VERDIGRIS, 24, 0.053)
    m.turn((x, y, 3.51), [(0, 0.386), (0.046, 0.386)], BRONZE, 24)
    for j in range(17):
        a = j * 2.4
        prev = underside = None
        for k in range(8):
            t = k / 7
            r = 0.12 + 0.48 * sin(t * 2.28)
            h = 3.548 + 0.34 * sin(t * pi) - (0.31 + 0.24 * sin(j)) * t**2
            row = [
                m.point(
                    (
                        x + r * cos(a) - w * sin(a),
                        y + r * sin(a) + w * cos(a),
                        h + abs(w) * 0.46,
                    ),
                    ["62843f", "37633b", "62904b"][j % 3],
                    1 - t * 0.36,
                )
                for w in (
                    -0.108 * sin(t * 3.12 + 0.01),
                    0,
                    0.108 * sin(t * 3.12 + 0.01),
                )
            ]
            bottom = [m.point((u, v, z - 0.004), IRON) for u, v, z in (m.xyz[i] for i in row)]
            if prev:
                m.strip(row, prev, VERDIGRIS, False)
                m.strip(underside, bottom, IRON, False)
            prev, underside = row, bottom
        if j % 2:
            f.oval(
                m,
                (x + 0.421 * cos(a), y + 0.421 * sin(a), 3.91),
                0.082,
                0.084,
                0.075,
                ["bf4854", "e68d73", "fae5ba"][j % 3],
                7,
            )


def _garden(m):
    place(m, sc.fountain, (0, 3.45, 0), (1.15,) * 3)
    for s in [-1, 1]:
        _hanging_basket(m, s * 3.5)
        for x, y, a in [(3.52, 5.42, 0.65), (4.94, 4.28, -1.88)]:
            place(m, _cane_chair, (x * s, y, 0), yaw=s * a)
        _tea(m, s * 4.49, 5.24)
        for x, y, h in [
            (5.97, 6.34, 1.86),
            (5.94, 4.47, 1.14),
            (1.36, 6.42, 1.22),
            (3.51, 6.82, 0.61),
        ]:
            place(m, sc.palm, (x * s, y, 0), (min(h, 1.08), min(h, 1.08), h), yaw=x * s)
        for j in range(3):
            x = s * (5.31 + 0.51 * j)
            y = 6.52
            m.rail(
                [
                    (x, y, 0.82),
                    (x - 0.15 * s, y, 1.61),
                    (x + 0.17 * s, y - 0.14, 2.17 + j * 0.253),
                ],
                0.018,
                "406140",
                5,
            )
            for k in range(6):
                a = k * tau / 6
                f.oval(
                    m,
                    (
                        x + 0.17 * s + 0.132 * cos(a),
                        y - 0.16,
                        2.17 + j * 0.253 + 0.132 * sin(a),
                    ),
                    0.107,
                    0.051,
                    0.121,
                    ["9f434a", "ffb58c", "f4e8c2"][j],
                    7,
                )


def _portico(m):
    """Pair the wooden door with the terrace's limestone balustrade."""
    for side in (-1, 1):
        y = 1.85 + side * 1.32
        m.panel((-7.33, y, 1.78), 0.86, 1.0, 3.56, trim.PLASTER)
        for z, h, w, d, col in [
            (0.16, 0.32, 1.04, 1.07, trim.STONE),
            (0.35, 0.08, 1.10, 1.12, trim.IVORY),
            (3.13, 0.12, 1.0, 1.04, trim.STONE),
            (3.43, 0.19, 1.05, 1.08, trim.IVORY),
        ]:
            m.panel((-7.29, y, z), w, d, h, col, 0.024)
        m.turn(
            (-6.86, y + side * 0.109, 0),
            [
                (0, 0.31),
                (0.4, 0.31),
                (0.52, 0.22),
                (3.02, 0.195),
                (3.2, 0.32),
                (3.55, 0.32),
            ],
            trim.IVORY,
            16,
        )
    m.panel((-7.39, 1.85, 3.36), 0.73, 1.65, 0.58, trim.STONE)
    for z, w, d, h, c in [
        (3.6, 1.43, 3.86, 0.15, trim.IVORY),
        (3.79, 1.32, 3.72, 0.24, trim.STONE),
        (3.93, 1.45, 3.86, 0.06, BRONZE),
        (4.05, 1.59, 4.02, 0.19, trim.IVORY),
    ]:
        m.panel((-7.18, 1.85, z), w, d, h, c, 0.022)
    for i in range(-7, 8):
        m.panel((-6.48, 1.85 + i * 0.236, 3.8), 0.12, 0.12, 0.18, trim.PLASTER)


def _terrace(m):
    _portico(m)
    for l, r, y, yaw in [
        (-7, 7, BACK, 0),
        (-12, 0.05, 7, pi / 2),
        (3.65, 7.5, 7, pi / 2),
        (-7.5, 12, 7, -pi / 2),
        (-7, 7, 12, pi),
    ]:
        place(
            m,
            lambda p, a=l, b=r, c=y: trim.balustrade(p, a, b, c, True),
            (0, 0, -0.072),
            (1, 1, 1.39),
            yaw,
        )
    for x in [-5.14, -1.83, 1.83, 5.14]:
        m.turn(
            (x, 7.31, 1.26),
            [
                (0, 0.205),
                (0.105, 0.19),
                (0.16, 0.078),
                (0.81, 0.052),
                (0.88, 0.123),
                (0.96, 0.051),
            ],
            BRONZE,
            12,
        )
        _lamp(m, x, 7.31, 2.61)


def _chaise(m):
    """Teak carriage, brass pivots and a reclining back. Seat at 43 cm."""
    for side in [-1, 1]:
        x = side * 0.328
        m.panel((x, -0.13, 0.274), 0.062, 1.774, 0.083, garden.WICKER)
        m.panel((x, -0.84, 0.14), 0.071, 0.074, 0.28, garden.WICKER)
        m.panel((x, -0.84, 0.027), 0.076, 0.079, 0.054, BRONZE)
        m.rail([(x, 0.476, 0.282), (x, 0.604, 0.126), (x, 0.704, 0.267)], 0.029, BRONZE)
        m.rail([(x, 0.651, 0.304), (x, 0.543, 0.638)], 0.018, BRONZE)
        for w, r, c in [
            (0.036, 0.127, IRON),
            (0.039, 0.099, garden.CANE),
            (0.048, 0.04, GOLD),
        ]:
            m.rail([(x - w, 0.604, 0.127), (x + w, 0.604, 0.127)], r, c, 20)
        f.oval(m, (x * 1.11, 0.222, 0.309), 0.017, 0.044, 0.044, GOLD)
    for y in (-0.947, -0.325, 0.185):
        m.panel((0, y, 0.28), 0.67, 0.068, 0.062, garden.WICKER)
    m.panel((0, -0.391, 0.373), 0.688, 1.247, 0.116, f.SILK, 0.038)
    for y in (-0.819, -0.684):
        m.panel((0, y, 0.377), 0.696, 0.086, 0.122, "307c7d", 0.012)

    def back(p):
        for s in (-1, 1):
            p.panel((s * 0.322, 0.376, -0.024), 0.064, 0.799, 0.055, garden.WICKER)
            p.rail([(s * 0.346, 0.078, 0.061), (s * 0.346, 0.737, 0.061)], 0.009, BRONZE)
        p.panel((0, 0.418, 0.057), 0.688, 0.731, 0.114, f.SILK, 0.043)
        p.panel((0, 0.601, 0.151), 0.59, 0.215, 0.115, "307c7d", 0.034)
        for x in (-0.209, 0.209):
            p.panel((x, 0.601, 0.166), 0.024, 0.202, 0.097, CREAM)

    place(m, back, (0, 0.222, 0.314), pitch=0.845)


def _parasol(m):
    m.turn((0, 0, 0), [(0, 0.334), (0.067, 0.334), (0.136, 0.07), (2.84, 0.029)], BRONZE)
    for i in range(12):
        c = "306a68" if i % 2 else CREAM
        prev = None
        rib = []
        for r, z, bow in [
            (0.015, 2.84, 0),
            (0.76, 2.61, 0.054),
            (1.36, 2.24, 0.051),
            (1.36, 2.134, -0.098),
        ]:
            arc = [
                (r * cos(a), r * sin(a), z + bow * sin(j * pi / 8))
                for j in range(9)
                for a in [(i + j / 8) * tau / 12]
            ]
            row = [m.point(p, c) for p in arc]
            if prev:
                m.strip(row, prev, c, False)
            prev = row
            rib.append(arc[0])
        m.rail(rib, 0.014, GOLD, 5)
        m.rail(arc, 0.01, BRONZE, 5)
        m.rail([(0, 0, 1.98), rib[1]], 0.013, BRONZE, 5)
    m.turn((0, 0, 2.83), [(0, 0.095), (0.062, 0.069), (0.157, 0.012)], GOLD, 16)


def _pool(m):
    for x in (-1.769, 0.769):
        place(m, _chaise, (x, 6.27, 0), yaw=-pi / 2)
    place(m, _parasol, (4.62, 4.25, 0))
    for y in (3.776, 4.356):
        m.turn((-3.813, y, 0.101), [(0, 0.078), (0.034, 0.056)], BRONZE, 16)
        grip = [
            (-3.596 + 0.217 * cos(k * pi / 14), y, 0.487 + 0.217 * sin(k * pi / 14))
            for k in range(15)
        ]
        m.rail([(-3.379, y, 0.033), *grip, (-3.813, y, 0.108)], 0.031, GOLD)
    m.panel((-3.379, 4.066, 0.196), 0.139, 0.593, 0.046, BRONZE)
    for side in [-1, 1]:
        for i in range(12):
            x = -3.7 + (i + 0.5) * 6.4 / 12
            m.panel((x, 3.25 + side * 1.963, 0.051), 0.532, 0.231, 0.10, trim.IVORY)
            m.panel((x, 3.25 + side * 2.093, 0.031), 0.532, 0.061, 0.063, "3e767c")
        for i in range(8):
            y = 1.173 + (i + 0.5) * 4.154 / 8
            m.panel((-0.5 + side * 3.315, y, 0.051), 0.231, 0.517, 0.10, trim.IVORY)
            m.panel((-0.5 + side * 3.451, y, 0.031), 0.061, 0.517, 0.063, "3e767c")
        for x, y, h in [(5.92, 6.34, 1.36), (3.47, 6.49, 0.82)]:
            place(m, sc.palm, (x * side, y, 0), (1, 1, h), yaw=side * 0.53)
    _tea(m, 3.67, 3.42)


def build(walls, props, glass, name):
    _landscape(walls)
    if name == "jardim_de_inverno":
        _conservatory(walls, glass)
        _garden(props)
    elif name == "area_da_piscina":
        _terrace(walls)
        _pool(props)
    else:
        raise ValueError(name)
