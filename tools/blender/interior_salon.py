"""The music room and two reception rooms. Local dimensions are in metres."""

from math import cos, pi, sin, tau

import board
import furniture as f
import miniatures as mini
import scenery as sc
from mansion_walls import box
from miniatures import place
from scenery import BRASS, CREAM, EBONY, GOLD, OAK, WINE


def chair(m, cloth):
    # Carved stiles and piped medallion upholstered on both sides.
    for s in (-1, 1):
        for b in (-1, 1):
            m.rail(
                [
                    (s * 0.216, b * 0.207, 0.012),
                    (s * 0.19, b * 0.17, 0.28),
                    (s * 0.209, b * 0.18, 0.395),
                ],
                0.023,
                EBONY,
            )
            m.turn((s * 0.216, b * 0.207, 0), [(0, 0.025), (0.04, 0.028)], BRASS, 8)
        m.rail(
            [
                (s * 0.205, 0.18, 0.36),
                (s * 0.186, 0.223, 0.55),
                (s * 0.195, 0.239, 0.75),
            ],
            0.023,
            OAK,
        )
    for h, c, depth in [(0.34, OAK, 0.052), (0.385, GOLD, 0.014), (0.398, cloth, 0.07)]:
        board.outline(m, 0, 0, h, 0.492, 0.45, 0.074, depth, c)
    for offset, radius, c in [
        (0, 0.031, OAK),
        (-0.029, 0.008, GOLD),
        (0.029, 0.008, GOLD),
    ]:
        m.rail(
            [
                (
                    0.203 * cos(j * pi / 12),
                    0.242 + offset,
                    0.804 + 0.238 * sin(j * pi / 12),
                )
                for j in range(25)
            ],
            radius,
            c,
            6,
        )
    for s in (-1, 1):
        prev = None
        for k, radius in enumerate((0.98, 0.79, 0.45, 0.12)):
            row = []
            for j in range(24):
                a = s * j * pi / 12
                d = 0.025 + 0.04 * (1 - radius**2) + 0.007 * cos(8 * a)
                if k == 3:
                    d -= 0.014
                row.append(
                    m.point(
                        (
                            0.2 * radius * cos(a),
                            0.242 + s * d,
                            0.804 + 0.235 * radius * sin(a),
                        ),
                        cloth,
                        0.94 + 0.18 * cos(8 * a),
                    )
                )
            if prev:
                m.strip(row, prev, cloth)
            prev = row
        m.face(prev[::-1], cloth)
        m.rail([(0, 0.242 + s * t, 0.804) for t in (0.038, 0.06)], 0.017, GOLD)


def setting(m, napkin):
    m.turn(
        (0, 0, 0),
        [(0, 0.095), (0.018, 0.153), (0.024, 0.15), (0.008, 0.09)],
        f.SILK,
        24,
    )
    m.turn((0, 0, 0), [(0.02, 0.151), (0.025, 0.154), (0.024, 0.14)], GOLD, 24, caps=False)
    m.panel((0, 0, 0.024), 0.078, 0.217, 0.025, napkin)
    m.panel((0, 0, 0.028), 0.085, 0.027, 0.029, GOLD)
    for s in [-1, 1]:
        x = s * 0.186
        box(m, x, -0.039, 0.007, 0.013, 0.131, 0.011, GOLD)
        if s > 0:
            box(m, x, 0.065, 0.006, 0.021, 0.089, 0.007, f.SILK)
        else:
            for t in (-1, 0, 1):
                box(m, x + 0.009 * t, 0.058, 0.006, 0.005, 0.066, 0.007, GOLD)
    place(m, lambda p: f.goblet(p, 0, 0, 0), (0.235, 0.155, 0), (0.412, 0.412, 0.53))


def linen(m, half, fabric):
    # One continuous tablecloth with a scalloped gold braid and a deep shadow under the hem.
    for s in (-1, 1):
        prev = None
        for i in range(161):
            t = i / 160
            fold = cos(40 * pi * t)
            drop = 0.046 * (1 - cos(10 * pi * t))
            row = [
                m.point(
                    (half * (2 * t - 1), s * (y + ripple * fold), z),
                    c,
                    0.91 + 0.09 * fold,
                )
                for y, ripple, z, c in [
                    (0.569, 0, 0.762, fabric),
                    (0.589, 0.004, 0.74, fabric),
                    (0.6, 0.016, 0.61 - drop, fabric),
                    (0.601, 0.016, 0.604 - drop, BRASS),
                    (0.602, 0.016, 0.584 - drop, GOLD),
                    (0.604, 0.017, 0.562 - drop, fabric),
                ]
            ]
            if prev:
                m.strip(prev if s > 0 else row, row if s > 0 else prev, fabric, False)
            prev = row


def banquet(m, formal):
    half = 2.06 if formal else 2.33
    fabric, runner = ("e8d2ac", "832039") if formal else ("eee1c4", "1b5145")
    for s in (-1, 1):
        for b in (-1, 1):
            sc.leg(m, s * (half - 0.3), b * 0.43, 0.711)
    board.outline(m, 0, 0, 0.68, half * 2, 1.16, 0.058, 0.08, fabric)
    linen(m, half, fabric)
    m.panel((0, 0, 0.765), 2 * half, 0.318, 0.01, runner)
    for s in (-1, 1):
        m.panel((0, s * 0.133, 0.771), 2 * half, 0.012, 0.004, GOLD)
        yaw = 0 if s < 0 else pi
        for x in (-1.49, -0.5, 0.5, 1.49):
            place(m, lambda p: setting(p, runner), (x, s * 0.363, 0.76), yaw=yaw)
            place(m, lambda p: chair(p, "801b2e"), (x, s * 0.84, 0), yaw=pi - yaw)
        place(m, lambda p: f.candles(p, 0, 0, 0), (s * 0.976, 0, 0.77), (0.57, 0.57, 0.67))
        if formal:
            place(
                m,
                lambda p: f.bouquet(p, 0, 0, 0),
                (s * 1.8, 0, 0.77),
                (0.58, 0.58, 0.62),
            )
        else:
            place(
                m,
                lambda p: chair(p, "801b2e"),
                (s * (half + 0.28), 0, 0),
                yaw=-s * pi / 2,
            )
            place(
                m,
                lambda p: setting(p, runner),
                (s * (half - 0.22), 0, 0.77),
                yaw=s * pi / 2,
            )
    if formal:
        # Tiered celebration cake on a brass foot, with swags of icing and berries.
        m.turn((0, 0, 0.77), [(0, 0.128), (0.06, 0.04), (0.095, 0.227), (0.11, 0.23)], GOLD)
        for j, r in enumerate((0.198, 0.151, 0.104)):
            z = 0.88 + 0.127 * j
            m.turn((0, 0, z), [(0, r), (0.12, r), (0.127, r - 0.011)], f.SILK)
            m.turn((0, 0, z), [(0, r + 0.003), (0.031, r + 0.003)], WINE, caps=False)
            m.rail(
                [
                    (r * cos(a), r * sin(a), z + 0.088 + 0.023 * cos(8 * a))
                    for a in [tau * i / 64 for i in range(65)]
                ],
                0.007,
                GOLD,
                5,
            )
            for i in range(8):
                a = i * pi / 4
                f.oval(
                    m,
                    ((r - 0.02) * cos(a), (r - 0.02) * sin(a), z + 0.137),
                    0.013,
                    0.013,
                    0.016,
                    WINE,
                    6,
                )
    else:
        place(m, lambda p: f.bouquet(p, 0, 0, 0), (0, 0, 0.77), (0.76, 0.76, 0.82))


def grand(m):
    # The lid pivots about the straight bass edge and rests on a folding prop.
    black = "18151a"
    outline = [
        (-0.766, -0.32),
        (0.766, -0.32),
        (0.766, 0.19),
        (0.735, 0.41),
        (0.672, 0.55),
        (0.55, 0.644),
        (0.34, 0.704),
        (0.177, 0.786),
        (0.07, 0.94),
        (0, 1.26),
        (-0.071, 1.426),
        (-0.21, 1.549),
        (-0.396, 1.594),
        (-0.586, 1.55),
        (-0.724, 1.411),
        (-0.766, 1.269),
    ]

    def case(z, h, c, tilt=0):
        rings = []
        for d in (0, h):
            rings.append(
                [
                    m.point(
                        (
                            -0.766 + (x + 0.766) * cos(tilt) - d * sin(tilt),
                            y,
                            z + (x + 0.766) * sin(tilt) + d * cos(tilt),
                        ),
                        c,
                    )
                    for x, y in outline
                ]
            )
        m.strip(*rings, c)
        m.face(rings[0][::-1], c)
        m.face(rings[1], c)

    for x, y in [(-0.67, -0.22), (0.67, -0.22), (-0.446, 1.35)]:
        m.turn(
            (x, y, 0),
            [(0.034, 0.036), (0.52, 0.058), (0.57, 0.082), (0.65, 0.082)],
            black,
            10,
        )
        m.turn((x, y, 0), [(0, 0.048), (0.063, 0.048)], GOLD, 12)
    case(0.614, 0.245, black)
    case(0.86, 0.017, BRASS)
    case(0.878, 0.043, black, 0.61)
    m.rail([(0.66, 0.116, 0.87), (0.374, 0.116, 1.678)], 0.016, OAK)
    for i in range(27):
        x = -0.66 + i * 0.05
        m.rail(
            [(x, -0.201, 0.882), (x, 1.32 if x < -0.11 else 0.56, 0.882)],
            0.004,
            GOLD,
            4,
        )
    m.panel((0, -0.4, 0.653), 1.526, 0.239, 0.086, black)
    m.panel((0, -0.512, 0.662), 1.5, 0.017, 0.009, GOLD)
    for i in range(52):
        x = (i - 25.5) * 0.0236
        box(m, x, -0.417, 0.715, 0.0226, 0.18, 0.039, CREAM)
        if i % 7 not in (1, 4) and i < 51:
            box(m, x + 0.0118, -0.38, 0.747, 0.013, 0.106, 0.027, black)
    for s in (-1, 1):
        m.panel((s * 0.69, -0.406, 0.727), 0.149, 0.198, 0.091, black)
        m.rail([(s * 0.072, -0.11, 0.61), (s * 0.072, -0.28, 0.126)], 0.017, GOLD)
        for b in (-1, 1):
            m.turn(
                (s * 0.307, -0.89 + b * 0.132, 0),
                [(0, 0.021), (0.42, 0.036)],
                black,
                10,
            )
    m.panel((0, -0.28, 0.128), 0.22, 0.082, 0.044, black)
    for i in (-1, 0, 1):
        m.rail([(i * 0.055, -0.28, 0.132), (i * 0.055, -0.41, 0.092)], 0.015, GOLD)
    board.outline(m, 0, -0.89, 0.39, 0.734, 0.38, 0.062, 0.044, black)
    board.outline(m, 0, -0.89, 0.434, 0.73, 0.377, 0.062, 0.063, WINE)


def dining(m, formal):
    x = 0.85 if formal else 0
    place(m, lambda p: banquet(p, formal), (x, 3.37, 0))
    for s in (-1, 1):
        m.lamps.append((x + s * 0.976, 3.37, 1.407))
        if not formal:
            for j, c in enumerate([f.JADE, WINE, EBONY]):
                place(
                    m,
                    lambda p, c=c: f.bottle(p, 0, 0, 0, c),
                    (s * (2.14 + j * 0.154), 6.99, 0.91),
                    (0.45, 0.45, 0.54),
                )
            place(m, sc.palm, (s * 5.64, 5.494, 0), (0.84,) * 3)
            place(m, lambda p: f.bouquet(p, 0, 0, 0), (s * 3.99, 6.98, 0.91), (0.85,) * 3)
    if formal:
        place(m, grand, (-3.45, 3.53, 0), yaw=0.58)
        place(m, sc.palm, (5.46, 5.86, 0), (0.83,) * 3)
        place(m, sc.console, (4.62, 3.7, 0), (0.68, 0.74, 1.13), -1.05)
        for i in (-1, 0, 1):
            place(
                m,
                lambda p: f.bottle(p, 0, 0, 0),
                (4.69 + i * 0.09, 3.75 - i * 0.164, 0.868),
                (0.46, 0.46, 0.56),
            )


def music(m):
    place(m, grand, (2.42, 3.23, 0), yaw=-0.58)
    place(m, sc.palm, (5.34, 5.91, 0), (0.75,) * 3)
    place(m, lambda p: f.music(p, True), (-3.75, 2.79, 0), (0.77, 0.77, 0.812), -0.14)
    for x, y, yaw in [(-3.84, 2.3, 0.74), (-1.23, 3.58, -0.54), (4.27, 2.92, -0.78)]:
        place(m, lambda p: chair(p, "902642"), (x, y, 0), yaw=yaw)
    place(m, sc.console, (-4.18, 5.23, 0), (0.72, 0.78, 0.995))
    place(m, mini.gramophone, (-4.64, 5.2, 0.764), (0.588,) * 3, 0.57)
    for i in range(9):
        m.turn(
            (-3.8, 5.21, 0.764 + i * 0.012),
            [(0, 0.159), (0.012, 0.159)],
            f.BLACK if i % 2 else OAK,
            20,
        )
    m.turn((-3.8, 5.21, 0.872), [(0, 0.047), (0.002, 0.047)], GOLD, 16)
    # Brass music stand with two open pages.
    x, y = -0.57, 2.615
    m.turn(
        (x, y, 0),
        [(0, 0.192), (0.044, 0.19), (0.092, 0.045), (0.16, 0.021), (1.214, 0.016)],
        BRASS,
    )

    def rack(p):
        p.panel((0, 0, 0), 0.605, 0.032, 0.398, OAK)
        p.panel((0, -0.032, -0.193), 0.62, 0.125, 0.034, BRASS)
        for s in [-1, 1]:
            p.panel((s * 0.134, -0.021, 0.01), 0.26, 0.014, 0.336, CREAM)
            for i in range(4):
                for j in range(5):
                    box(
                        p,
                        s * 0.134,
                        -0.03,
                        -0.119 + i * 0.076 + j * 0.008,
                        0.218,
                        0.003,
                        0.003,
                        EBONY,
                    )
            p.panel((s * 0.191, -0.037, 0.162), 0.025, 0.027, 0.079, GOLD)

    place(m, rack, (x, y, 1.24), pitch=-0.26)
