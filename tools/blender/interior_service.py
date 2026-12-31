"""Working kitchens and wine cellar. Freestanding pieces in metres, facing -Y."""

from math import cos, pi, sin, tau

import board
import furniture as f
import scenery as sc
from mansion_walls import box
from miniatures import place
from scenery import BRASS, CREAM, EBONY, GOLD, OAK, WINE

IRON = "292729"
SAGE = "456357"
WALNUT = "572d1d"


def _bottle(m, x, y, z, color, foil):
    # A Bordeaux bottle, with a foil capsule and printed label.
    m.turn(
        (x, y, z),
        [(0, 0.038), (0.194, 0.04), (0.22, 0.036), (0.24, 0.016), (0.302, 0.014)],
        color,
        10,
    )
    m.turn((x, y, z), [(0.052, 0.041), (0.146, 0.041)], CREAM, 10)
    m.turn(
        (x, y, z),
        [(0.265, 0.016), (0.30, 0.016), (0.302, 0.019), (0.313, 0.019)],
        foil,
        10,
    )
    m.rail([(x, y - 0.038, z + 0.11), (x, y - 0.043, z + 0.11)], 0.018, foil)


def _island(m):
    # 90 cm counter. Inset enamel doors, shallow drawers, brass bail pulls.
    m.panel((0, 0, 0.066), 3.57, 1.04, 0.132, WALNUT)
    m.panel((0, 0, 0.47), 3.69, 1.12, 0.73, "1e342e")
    for s in (-1, 1):
        for t in (-1, 1):
            x, y = s * 1.8, t * 0.54
            m.turn(
                (x, y, 0),
                [
                    (0, 0.084),
                    (0.12, 0.096),
                    (0.164, 0.063),
                    (0.68, 0.06),
                    (0.735, 0.091),
                    (0.835, 0.084),
                ],
                OAK,
                12,
            )
            for z in (0.124, 0.722):
                m.turn((x, y, z), [(0, 0.093), (0.022, 0.093)], BRASS, 12)
    for i in range(6):
        x = (i - 2.5) * 0.563
        m.panel((x, -0.572, 0.389), 0.548, 0.042, 0.49, SAGE)
        box(m, x, -0.598, 0.389, 0.462, 0.018, 0.406, "263e36")
        m.panel((x, -0.611, 0.389), 0.415, 0.028, 0.363, "527668")
        m.panel((x, -0.575, 0.724), 0.548, 0.048, 0.144, SAGE)
        u = x + (0.191 if i % 2 == 0 else -0.191)
        m.rail([(u, -0.618, 0.529), (u, -0.661, 0.529)], 0.022, GOLD)
        m.rail(
            [
                (x + j, -0.597 - h, 0.731 - h * 0.65)
                for j, h in [(-0.092, 0), (-0.084, 0.047), (0.084, 0.047), (0.092, 0)]
            ],
            0.012,
            GOLD,
        )
    m.panel((0, 0, 0.819), 3.86, 1.267, 0.041, BRASS)
    board.outline(m, 0, 0, 0.838, 3.91, 1.326, 0.08, 0.062, "e1cda8")

    # Brass gantry and graduated copper frying pans. The rolled edges catch the light.
    for x in (-1.58, 1.58):
        m.turn(
            (x, 0.496, 0.9),
            [
                (0, 0.069),
                (0.028, 0.075),
                (0.074, 0.022),
                (1.238, 0.022),
                (1.27, 0.041),
                (1.32, 0.008),
            ],
            BRASS,
            12,
        )
    m.rail([(-1.69, 0.496, 2.1), (1.69, 0.496, 2.1)], 0.024, IRON, 12)
    for j in range(-3, 4):
        x = j * 0.41
        r = 0.182 - abs(j) * 0.023
        z = 1.79 - r
        m.rail(
            [
                (x, 0.505, 2.086),
                (x, 0.454, 2.117),
                (x, 0.423, 2.058),
                (x, 0.448, z + r * 0.94),
            ],
            0.017,
            GOLD,
        )
        place(
            m,
            lambda p, r=r: p.turn((0, 0, 0), [(0, r), (0.045, r), (0.073, r * 0.83)], f.COPPER, 20),
            (x, 0.48, z),
            pitch=pi / 2,
        )
        for h, rad, c in [(0.005, r, GOLD), (0.074, r * 0.75, "7e3b1e")]:
            m.rail(
                [
                    (x + rad * cos(i * pi / 8), 0.48 - h, z + rad * sin(i * pi / 8))
                    for i in range(17)
                ],
                0.007,
                c,
                5,
            )


def _provisions(m):
    board.outline(m, -0.83, -0.17, 0.9, 0.83, 0.503, 0.069, 0.038, "ac663d")
    for i in (-1, 0, 1):
        x = -0.83 + 0.212 * i
        f.oval(m, (x, -0.164, 0.998), 0.101, 0.202, 0.076, "d68c36")
        for y in (-0.256, -0.17, -0.084):
            m.rail(
                [
                    (x - 0.053, y - 0.025, 1.049),
                    (x, y, 1.073 - abs(y + 0.17) * 0.166),
                    (x + 0.053, y + 0.025, 1.05),
                ],
                0.008,
                CREAM,
                5,
            )
    # Bowl with a blue foot and lip.
    m.turn(
        (0.745, -0.112, 0.9),
        [
            (0, 0.11),
            (0.049, 0.155),
            (0.13, 0.274),
            (0.154, 0.271),
            (0.15, 0.254),
            (0.031, 0.106),
        ],
        f.SILK,
        20,
    )
    for z, r in [(0.904, 0.121), (1.038, 0.275)]:
        m.turn((0.745, -0.112, z), [(0, r), (0.014, r)], "354865", 20)
    for i in range(10):
        a = i * tau / 7
        r = 0.157 if i < 7 else 0.067
        x, y, z = 0.745 + r * sin(a), -0.112 + r * cos(a), 1.047 if i < 7 else 1.113
        f.oval(m, (x, y, z), 0.061, 0.062, 0.056, [WINE, "799442", "db7524"][i % 3], 8)
        m.rail([(x, y, z + 0.05), (x + 0.013, y, z + 0.073)], 0.005, WALNUT, 5)
    for i in range(3):
        _bottle(m, -1.582 + i * 0.127, -0.03 + 0.069 * (i % 2), 0.9, f.JADE, BRASS)
    for i in range(2):
        m.turn(
            (1.38 + i * 0.25, 0.04, 0.9),
            [
                (0, 0.085),
                (0.023, 0.089),
                (0.134 + i * 0.075, 0.089),
                (0.152 + i * 0.075, 0.062),
                (0.17 + i * 0.075, 0.065),
            ],
            "b66737",
            14,
        )
        m.turn(
            (1.38 + i * 0.25, 0.04, 1.07 + i * 0.075),
            [(0, 0.08), (0.022, 0.085), (0.054, 0.021), (0.077, 0.022)],
            GOLD,
            14,
        )


def _pot(m, x, y, z, h, c):
    m.turn((x, y, z), [(0, 0.126), (0.022, 0.162), (h, 0.171)], c, 16)
    m.turn(
        (x, y, z + h),
        [(0, 0.177), (0.02, 0.178), (0.054, 0.077), (0.059, 0.023)],
        BRASS,
        16,
    )
    m.turn((x, y, z + h + 0.057), [(0, 0.021), (0.035, 0.031)], EBONY, 10)
    for s in (-1, 1):
        m.rail(
            [
                (x + s * d, y + t, z + h - 0.037)
                for d, t in [
                    (0.161, -0.05),
                    (0.227, -0.057),
                    (0.227, 0.057),
                    (0.161, 0.05),
                ]
            ],
            0.012,
            GOLD,
        )


def kitchen(m, *, island_y=2.62, sink=(5.69, 3.81), chimney=7.57):
    place(m, _island, (0, island_y, 0))
    place(m, _provisions, (0, island_y, 0))
    # The range and suspended hood reuse the board design, separating them vertically
    # so the hob remains at 90 cm and the extractor lip clears the cook's head.
    start = len(m.xyz)
    place(m, lambda p: board.range_hood(p, True), (0, 6.81, 0), (1.035, 0.889, 0.614))
    for i in range(start, len(m.xyz)):
        x, y, h = m.xyz[i]
        if h > 1:
            m.xyz[i] = (x, y, h + 0.781)
    m.panel((0, 7.04, (2.85 + chimney) / 2), 1.174, 0.643, chimney - 2.85, "352e27", 0.026)
    for z in (2.92, 4.14, 5.34, 7.07):
        if z > chimney:
            break
        m.panel((0, 7.04, z), 1.235, 0.71, 0.061, BRASS)
    for i in range(-2, 3):
        x = 0.483 * i
        m.rail([(x, 6.342, 0.769), (x, 6.21, 0.769)], 0.042, GOLD)
    _pot(m, -0.652, 6.534, 0.903, 0.246, f.COPPER)
    for s in (-1, 1):
        for i, c in enumerate([f.COPPER, "3c5549", "b86635"]):
            _pot(m, s * (3.23 + i * 0.561), 6.92, 0.91, 0.204 + i * 0.051, c)
    place(m, _sink, (*sink, 0), yaw=-pi / 2)


def _sink(m):
    m.panel((0, 0, 0.418), 2.72, 0.76, 0.836, WALNUT)
    for i in range(5):
        x = (i - 2) * 0.531
        m.panel((x, -0.397, 0.424), 0.51, 0.05, 0.709, OAK)
        m.panel((x, -0.428, 0.424), 0.426, 0.034, 0.618, WALNUT)
        m.rail([(x, -0.441, 0.65), (x, -0.484, 0.65)], 0.024, GOLD)
    m.panel((0, 0, 0.873), 2.82, 0.863, 0.074, CREAM)
    board.outline(m, 0, -0.055, 0.91, 0.912, 0.603, 0.081, 0.034, f.SILK)
    board.outline(m, 0, -0.055, 0.944, 0.795, 0.499, 0.074, 0.004, "68605a")
    m.rail(
        [
            (0, 0.31, 0.91),
            (0, 0.31, 1.19),
            (0, 0.263, 1.258),
            (0, 0.11, 1.258),
            (0, 0.041, 1.197),
            (0, 0.041, 1.16),
        ],
        0.022,
        BRASS,
        10,
    )
    for x in (-0.157, 0.157):
        m.turn((x, 0.31, 0.91), [(0, 0.046), (0.061, 0.03), (0.094, 0.016)], BRASS, 10)
        m.rail([(x - 0.059, 0.31, 1.007), (x + 0.059, 0.31, 1.007)], 0.012, GOLD)
    for i in range(6):
        m.turn(
            (0.86, 0, 0.91 + i * 0.023),
            [(0, 0.09), (0.031, 0.151), (0.036, 0.149)],
            f.SILK,
            14,
        )


def _cask(m):
    """Oak staves share a profile. Bands and end boards sit on top of the wood."""
    profile = [
        (0, 0.369),
        (0.23, 0.419),
        (0.553, 0.445),
        (0.896, 0.419),
        (1.122, 0.369),
    ]
    for i in range(18):
        c = [OAK, "854422", "905329", "723419", "84421b"][i % 5]
        edges = []
        for u in (0.016, 0.984):
            a = tau * (i + u) / 18
            edges.append([m.point((r * cos(a), r * sin(a), h), c) for h, r in profile])
        m.strip(edges[1], edges[0], c, False)
    m.turn((0, 0, 0), [(z, r - 0.005) for z, r in profile], WALNUT, 18)
    for h, r, slope in [
        (0.044, 0.397, 0.014),
        (0.305, 0.439, 0.005),
        (0.751, 0.444, -0.005),
        (1.016, 0.412, -0.014),
    ]:
        m.turn((0, 0, h), [(0, r), (0.059, r + slope)], IRON, 18, caps=False)
    m.turn(
        (0, 0, 1.122),
        [(0, 0.37), (0.023, 0.363), (0.023, 0.316), (-0.005, 0.316)],
        BRASS,
        18,
        caps=False,
    )
    m.turn((0, 0, 1.111), [(0, 0.317), (0.009, 0.317)], "b1703d", 18)
    for i in range(-2, 3):
        x = i * 0.123
        dy = (0.318**2 - x**2) ** 0.5
        box(m, x, 0, 1.122, 0.007, dy * 2, 0.007, WALNUT)
    for i in range(9):
        a = tau * i / 9
        m.turn(
            (0.337 * cos(a), 0.337 * sin(a), 1.144),
            [(0, 0.011), (0.008, 0.009)],
            GOLD,
            6,
        )
    # Gilt winery stamp.
    m.turn((0, 0.093, 1.124), [(0, 0.11), (0.012, 0.108)], WALNUT, 12)
    for x, y in [(-0.034, 0.125), (0.034, 0.125), (0, 0.065)]:
        m.turn((x, y, 1.136), [(0, 0.03), (0.005, 0.027)], GOLD, 8)
    m.turn(
        (0, -0.155, 1.124),
        [(0, 0.053), (0.045, 0.044), (0.06, 0.022), (0.15, 0.022)],
        BRASS,
        10,
    )
    m.rail([(0, -0.21, 1.251), (0, -0.09, 1.251)], 0.019, GOLD)
    m.rail([(-0.048, -0.091, 1.251), (0.048, -0.091, 1.251)], 0.012, EBONY)


def _row(m, x, y, stacked):
    for s in (-1, 1):
        m.panel((x, y + s * 0.319, 0.109), 3.039, 0.17, 0.218, WALNUT)
    for j in (-1, 0, 1):
        u = x + 0.969 * j
        for s in (-1, 1):
            for t in (-1, 1):
                box(m, u + s * 0.321, y + t * 0.319, 0.254, 0.137, 0.159, 0.145, OAK)
        place(m, _cask, (u, y + 0.56, 0.628), pitch=pi / 2)
    if stacked:
        # Contact at both shoulders, rather than floating above a gap.
        height = 0.628 + ((2 * 0.445) ** 2 - 0.4845**2) ** 0.5
        for s in (-1, 1):
            place(m, _cask, (x + s * 0.4845, y + 0.56, height), pitch=pi / 2)


def _crate(m):
    box(m, 0, 0, 0.037, 0.64, 0.387, 0.074, WALNUT)
    for s in (-1, 1):
        for y in (-0.153, 0.153):
            box(m, s * 0.28, y, 0.174, 0.05, 0.05, 0.32, WALNUT)
        for z in (0.116, 0.251):
            box(m, s * 0.318, 0, z, 0.028, 0.401, 0.102, OAK)
            box(m, 0, s * 0.192, z, 0.62, 0.028, 0.102, "a26939")
    for i in range(-2, 3):
        for j in (-1, 1):
            _bottle(m, i * 0.103, j * 0.066, 0.074, "26352a", WINE if i % 2 else BRASS)


def cellar(m, *, front_row=(-3.34, 2.63)):
    for side in (-1, 1):
        _row(m, side * 3.21, 5.156, True)
    _row(m, *front_row, False)
    place(m, _crate, (-1.184, 2.601, 0), yaw=-0.21)
    place(m, _crate, (-1.655, 2.011, 0), yaw=0.104)
    # 84 cm tasting counter, with a service shelf and raised-edge tray.
    place(m, sc.console, (2.531, 2.973, 0), (0.94, 1.084, 0.84 / 0.768))
    m.panel((2.531, 2.973, 0.149), 2.557, 0.719, 0.045, WALNUT)
    for i in range(4):
        x = 1.485 + i * 0.165
        _bottle(m, x, 3.092 - (i % 2) * 0.158, 0.84, ["183328", WALNUT][i % 2], WINE)
    board.outline(m, 2.66, 2.933, 0.84, 0.797, 0.468, 0.067, 0.022, BRASS)
    board.outline(m, 2.66, 2.933, 0.862, 0.763, 0.442, 0.048, 0.008, "512021")
    m.turn(
        (2.498, 2.954, 0.87),
        [
            (0, 0.09),
            (0.026, 0.103),
            (0.09, 0.083),
            (0.177, 0.022),
            (0.24, 0.021),
            (0.259, 0.042),
        ],
        "792232",
        16,
    )
    f.oval(m, (2.498, 2.954, 1.147), 0.037, 0.038, 0.039, GOLD)
    for y in (2.817, 3.046):
        place(m, lambda p: f.goblet(p, 0, 0, 0), (2.829, y, 0.87), (0.57, 0.57, 0.566))
    place(m, lambda p: f.candles(p, 0, 0, 0), (3.49, 2.969, 0.84), (0.89, 0.77, 0.831))
    m.lamps.append((3.49, 2.969, 1.581))
