"""Miniature fittings. Coordinates are relative to room centres, +Y towards windows."""

import json
import sys
from math import cos, pi, sin, tau
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
try:
    from board import HONEY, INK, gem, outline
    from scenery import (
        BRASS,
        CREAM,
        EBONY,
        GOLD,
        LIGHT,
        OAK,
        ROOT,
        WINE,
        Piece,
        leg,
        material,
    )
finally:
    sys.path.pop(0)

JADE = "176353"
SILK = "ffedcf"
RUBY = "88172e"
BLACK = "19151e"
COPPER = "b95f32"


def oval(m, p, rx, ry, rz, c, n=12):
    x, y, z = p
    prev = None
    for j in range(7):
        a = (j - 3) * 1.55 / 3
        ring = [
            m.point(
                (
                    x + rx * cos(a) * cos(i * tau / n),
                    y + ry * cos(a) * sin(i * tau / n),
                    z + rz * sin(a),
                ),
                c,
            )
            for i in range(n)
        ]
        if prev:
            m.strip(prev, ring, c)
        else:
            m.face(ring[::-1], c)
        prev = ring
    m.face(prev, c)


def hoop(m, p, r, t, c, vertical=False):
    x, y, z = p
    m.rail(
        [
            (
                x + r * cos(i * pi / 16),
                y + (0 if vertical else r * sin(i * pi / 16)),
                z + (r * sin(i * pi / 16) if vertical else 0),
            )
            for i in range(33)
        ],
        t,
        c,
        6,
    )


def bottle(m, x, y, z, c=JADE):
    m.turn(
        (x, y, z), [(0, 0.098), (0.29, 0.098), (0.35, 0.088), (0.412, 0.04), (0.55, 0.04)], c, 10
    )
    m.turn((x, y, z + 0.09), [(0, 0.101), (0.15, 0.101)], CREAM, 10)
    m.turn((x, y, z + 0.51), [(0, 0.049), (0.08, 0.049)], HONEY, 10)


def goblet(m, x, y, z):
    m.turn(
        (x, y, z),
        [
            (0, 0.082),
            (0.024, 0.082),
            (0.044, 0.017),
            (0.16, 0.017),
            (0.21, 0.094),
            (0.32, 0.102),
            (0.34, 0.094),
        ],
        GOLD,
        10,
    )
    m.turn((x, y, z + 0.34), [(0, 0.081), (0.005, 0.081)], RUBY, 10)


def bouquet(m, x, y, z):
    m.turn(
        (x, y, z),
        [(0, 0.155), (0.04, 0.16), (0.11, 0.09), (0.26, 0.19), (0.38, 0.13), (0.41, 0.15)],
        JADE,
        16,
        0.06,
    )
    for h in [0.04, 0.39]:
        m.turn((x, y, z + h), [(0, 0.155), (0.028, 0.155)], GOLD, 16)
    for i in range(9):
        a = i * tau / 9
        p = (x + 0.24 * cos(a), y + 0.24 * sin(a), z + 0.54 + 0.1 * (i % 2))
        m.rail([(x, y, z + 0.38), p], 0.03, JADE, 5)
        oval(m, p, 0.115, 0.113, 0.099, [RUBY, WINE, CREAM][i % 3], 8)
        gem(m, p[0], p[1], p[2] + 0.088, 0.035, GOLD)
    oval(m, (x, y, z + 0.7), 0.13, 0.12, 0.1, WINE)


def candles(m, x, y, z):
    m.turn(
        (x, y, z),
        [
            (0, 0.17),
            (0.04, 0.17),
            (0.1, 0.07),
            (0.26, 0.035),
            (0.34, 0.067),
            (0.45, 0.038),
            (0.55, 0.04),
        ],
        HONEY,
        12,
    )
    for s in [-1, 0, 1]:
        h = z + 0.55 - 0.16 * abs(s)
        if s:
            m.rail(
                [
                    (x, y, z + 0.31),
                    (x + s * 0.13, y, z + 0.23),
                    (x + s * 0.28, y, z + 0.28),
                    (x + s * 0.28, y, h),
                ],
                0.03,
                GOLD,
            )
        p = (x + s * 0.28, y, h)
        m.turn(p, [(0, 0.09), (0.057, 0.064)], GOLD, 10)
        m.turn(p, [(0.05, 0.044), (0.27, 0.044)], SILK, 8)
        m.turn(p, [(0.27, 0.016), (0.32, 0.052), (0.43, 0.006)], LIGHT, 8)


def hall(m):
    for s in [-1, 1]:
        x = s * 1.94
        m.turn(
            (x, -0.8, 0),
            [
                (0, 0.23),
                (0.09, 0.23),
                (0.18, 0.14),
                (0.27, 0.16),
                (0.38, 0.09),
                (0.84, 0.055),
                (0.94, 0.125),
                (1, 0.14),
            ],
            BRASS,
            16,
            0.06,
        )
        candles(m, x, -0.8, 1)
        outline(m, s * 2.04, -2.21, 0.34, 1.11, 0.54, 0.17, 0.125, HONEY)
        outline(m, s * 2.04, -2.21, 0.46, 1.08, 0.52, 0.16, 0.14, RUBY)
        for k in [-1, 1]:
            leg(m, s * 2.04 + k * 0.39, -2.21, 0.37)
            gem(m, s * 2.04 + k * 0.23, -2.21, 0.596, 0.034, GOLD)


def garden(m):
    for s in [-1, 1]:
        x = s * 2.46
        outline(m, x, 0, 0, 0.59, 1.67, 0.17, 0.28, COPPER)
        outline(m, x, 0, 0.27, 0.65, 1.73, 0.18, 0.072, HONEY)
        outline(m, x, 0, 0.332, 0.56, 1.64, 0.15, 0.04, EBONY)
        for i in range(5):
            y = (i - 2) * 0.3
            for j in range(5):
                a = j * tau / 5 + i
                dx, dy = 0.32 * cos(a), 0.29 * sin(a)
                u, v = -0.115 * sin(a), 0.115 * cos(a)
                points = [
                    m.point((x + p, y + q, h), c)
                    for p, q, h, c in [
                        (0, 0, 0.36, JADE),
                        (dx * 0.6 + u, dy * 0.6 + v, 0.61, "438547"),
                        (dx, dy, 0.75, JADE),
                        (dx * 0.6 - u, dy * 0.6 - v, 0.61, "438547"),
                        (dx * 0.6, dy * 0.6, 0.7, "94b04c"),
                    ]
                ]
                for k in range(4):
                    m.face((points[k], points[4], points[(k + 1) % 4]), JADE)
            oval(m, (x, y, 0.79), 0.115, 0.11, 0.088, WINE, 8)
            for k in range(5):
                a = k * tau / 5
                oval(
                    m,
                    (x + 0.098 * cos(a), y + 0.098 * sin(a), 0.857),
                    0.075,
                    0.075,
                    0.061,
                    [WINE, "da6590", CREAM][i % 3],
                    6,
                )
            gem(m, x, y, 0.89, 0.062, GOLD)
        for j in range(3):
            y = (j - 1) * 0.66
            m.rail(
                [
                    (x + 0.31 * cos(a * pi / 16), y, 0.35 + 1.08 * sin(a * pi / 16))
                    for a in range(17)
                ],
                0.024,
                BRASS,
                6,
            )
        m.rail([(x, -0.78, 1.43), (x, 0.78, 1.43)], 0.028, GOLD)


def pool(m, resort=False):
    for s in [1] if resort else [-1, 1]:
        y = s * 2.05
        for x in [-0.73, 0.73]:
            if s < 0:
                x += 0.36  # Keep the hatch clear.
            for b in [-1, 1]:
                for k in [-1, 1]:
                    leg(m, x + b * 0.47, y + k * 0.197, 0.21)
                m.rail(
                    [
                        (x - 0.61, y + b * 0.25, 0.22),
                        (x + 0.24, y + b * 0.25, 0.22),
                        (x + 0.56, y + b * 0.25, 0.59),
                    ],
                    0.04,
                    BRASS,
                )
            for j in range(10):
                u = j * 0.124
                m.panel(
                    (x - 0.56 + u, y, 0.27 + max(0, u - 0.76) * 1.03),
                    0.129,
                    0.44,
                    0.11,
                    SILK if j % 2 or resort else "308687",
                    0.025,
                )
            oval(m, (x + 0.42, y, 0.576), 0.124, 0.25, 0.083, CREAM)
    x, y = 2.14, -1.03
    m.turn((x, y, 0), [(0, 0.25), (0.06, 0.25), (0.14, 0.04), (1.78, 0.034)], BRASS, 12)
    for i in range(12):
        c = ("dbc394" if resort else JADE) if i % 2 else SILK
        rows = []
        for r, h in [(0.008, 1.78), (0.47, 1.61), (0.83, 1.32), (0.83, 1.235)]:
            row = []
            for j in range(5):
                a = (i + j / 4) * tau / 12
                row.append(
                    m.point(
                        (
                            x + r * cos(a),
                            y + r * sin(a),
                            h + (0.045 if h > 1.3 else -0.07) * sin(j * pi / 4),
                        ),
                        c,
                    )
                )
            if rows:
                m.strip(row, rows[-1], c, False)
            rows.append(row)
        a = i * tau / 12
        m.rail(
            [
                (x + r * cos(a), y + r * sin(a), h)
                for r, h in [(0, 1.78), (0.47, 1.61), (0.83, 1.32)]
            ],
            0.013,
            GOLD,
            5,
        )
    gem(m, x, y, 1.78, 0.074, GOLD)
    for y in [0.27, 0.84]:
        m.rail(
            [
                (-1.31, y, -0.04),
                (-1.31, y, 0.28),
                (-1.4, y, 0.4),
                (-1.68, y, 0.4),
                (-1.8, y, 0.28),
                (-1.8, y, 0),
            ],
            0.042,
            GOLD,
        )
    m.rail([(-1.31, 0.27, 0.105), (-1.31, 0.84, 0.105)], 0.047, BRASS)


def cellar(m):
    x, y = 1.66, 1.5
    for i in [-1, 1]:
        m.panel((x + i * 0.855, y, 0.68), 0.104, 0.61, 1.36, EBONY)
    for j in range(3):
        z = 0.06 + j * 0.646
        m.panel((x, y, z), 1.91, 0.68, 0.089, OAK)
        m.panel((x, y - 0.344, z), 1.92, 0.026, 0.033, GOLD)
        for i in range(5):
            if j < 2:
                bottle(m, x + (i - 2) * 0.31, y, z + 0.045, [JADE, RUBY, INK][(i + j) % 3])
    for i in [-1, 1]:
        leg(m, -1.68 + i * 0.42, -1.22, 0.62)
    outline(m, -1.68, -1.22, 0.61, 1.36, 0.64, 0.18, 0.1, OAK)
    bottle(m, -1.99, -1.22, 0.71)
    for i in range(2):
        goblet(m, -1.56 + i * 0.29, -1.2, 0.71)


def banquet(m, formal, linen=False):
    for s in [-1, 1]:
        for b in [-1, 1]:
            leg(m, 1.64 * s, b * 0.392, 0.69)
    for z, w, d, c in [
        (0.57, 3.84, 1.04, EBONY),
        (0.65, 4.22, 1.34, HONEY),
        (0.719, 4.17, 1.3, SILK if formal or linen else OAK),
    ]:
        outline(m, 0, 0, z, w, d, 0.31, 0.081, c)
    m.panel((0, 0, 0.816), 3.95, 0.38, 0.028, "d9bd91" if linen else RUBY)
    for s in [-1, 1]:
        m.panel((0, s * 0.154, 0.836), 3.94, 0.02, 0.012, GOLD)
        if formal:
            for i in range(4):
                goblet(m, s * (0.54 + 0.364 * i), -0.355, 0.8)
            for i in range(3):
                bottle(m, s * (0.83 + 0.31 * i), 0.291, 0.8, [JADE, RUBY, INK][i])
            m.turn(
                (s * 0.83, 0, 0.83),
                [(0, 0.14), (0.046, 0.14), (0.14, 0.053), (0.2, 0.25), (0.23, 0.25)],
                BRASS,
                16,
            )
            for i in range(5):
                oval(
                    m,
                    (s * 0.83 + 0.134 * cos(i * tau / 5), 0.134 * sin(i * tau / 5), 1.12),
                    0.078,
                    0.078,
                    0.077,
                    WINE,
                    8,
                )
        else:
            candles(m, s * 0.93, 0, 0.83)
            for x in [-1.43, 0, 1.43]:
                y = s * 0.393
                m.turn((x, y, 0.8), [(0, 0.18), (0.046, 0.237), (0.062, 0.234)], SILK, 20)
                hoop(m, (x, y, 0.865), 0.19, 0.012, GOLD)
                m.panel((x, y, 0.874), 0.12, 0.255, 0.02, JADE)
                for k in [-1, 1]:
                    m.rail(
                        [(x + k * 0.3, y - 0.144, 0.825), (x + k * 0.3, y + 0.144, 0.825)],
                        0.019,
                        GOLD,
                        5,
                    )
                goblet(m, x + 0.414, y * 0.73, 0.8)
    bouquet(m, 0, 0, 0.83)


def piano(m):
    for s in [-1, 1]:
        leg(m, s * 0.994, -0.41, 0.81)
        leg(m, s * 0.994, 0.26, 0.81)
    for z, w, d, h, c in [
        (0.55, 2.14, 0.51, 0.95, EBONY),
        (0.8, 2.38, 1.02, 0.11, HONEY),
        (0.85, 2.35, 1.015, 0.08, BLACK),
        (1.14, 2.29, 0.56, 0.57, BLACK),
        (1.43, 2.39, 0.646, 0.067, BRASS),
        (1.49, 2.43, 0.68, 0.076, BLACK),
    ]:
        m.panel((0, 0.13 if d < 1 else 0, z), w, d, h, c, 0.03)
    for x in [-0.72, 0, 0.72]:
        m.panel((x, -0.16, 1.18), 0.656, 0.042, 0.39, BRASS)
        m.panel((x, -0.19, 1.18), 0.61, 0.042, 0.34, EBONY)
    for i in range(21):
        x = (i - 10) * 0.099
        m.panel((x, -0.36, 0.91), 0.095, 0.29, 0.045, SILK)
        if i % 7 not in [2, 6]:
            m.panel((x + 0.049, -0.313, 0.966), 0.055, 0.185, 0.081, BLACK)
    for i in [-1, 0, 1]:
        m.rail([(i * 0.1, -0.14, 0.18), (i * 0.1, -0.37, 0.127)], 0.034, GOLD)
    for s in [-1, 1]:
        m.panel((s * 0.19, -0.243, 1.2), 0.365, 0.029, 0.445, SILK)
        for j in range(5):
            m.panel((s * 0.19, -0.265, 1.1 + 0.057 * j), 0.27, 0.011, 0.014, INK)
    for s in [-1, 1]:
        for b in [-1, 1]:
            leg(m, s * 0.39, -0.93 + b * 0.16, 0.45)
    outline(m, 0, -0.93, 0.413, 1.03, 0.51, 0.15, 0.094, HONEY)
    outline(m, 0, -0.93, 0.5, 1, 0.49, 0.143, 0.115, RUBY)


def music(m, harp_only=False):
    x, y = 1.54, 0.35
    m.turn((x, y, 0), [(0, 0.44), (0.11, 0.44), (0.23, 0.32)], BRASS, 20)
    m.rail([(x, y, 0.17), (x - 0.49, y, 1.18), (x - 0.82, y, 1.87)], 0.132, OAK)
    m.rail(
        [
            (x - 0.82, y, 1.87),
            (x - 0.41, y, 1.8),
            (x - 0.17, y, 1.82),
            (x + 0.42, y, 2.19),
            (x + 0.76, y, 2.21),
        ],
        0.106,
        HONEY,
    )
    m.rail([(x, y, 0.18), (x + 0.68, y, 0.34), (x + 0.76, y, 2.21)], 0.087, GOLD)
    for i in range(10):
        u = -0.572 + i * 0.13
        m.rail(
            [
                (x + u, y, max(0.23 - 2 * u, 0.2 + u * 0.214)),
                (x + u, y, 1.82 + 0.39 * min(1, max(0, (u + 0.17) / 0.58))),
            ],
            0.014,
            CREAM,
            5,
        )
    for z in [0.36, 0.51, 2.09, 2.24]:
        gem(m, x + 0.68 + 0.04 * (z - 0.36), y, z, 0.137, GOLD)
    if harp_only:
        return
    for s in [-1, 1]:
        for b in [-1, 1]:
            leg(m, -1.29 + s * 1.04, -0.83 + b * 0.32, 0.37)
        oval(m, (-1.29 + s * 1.12, -0.83, 0.674), 0.155, 0.497, 0.226, WINE)
    outline(m, -1.29, -0.83, 0.3, 2.56, 1, 0.231, 0.153, BRASS)
    for i in [-1, 0, 1]:
        outline(m, -1.29 + i * 0.68, -0.784, 0.446, 0.67, 0.71, 0.159, 0.18, WINE)
        oval(m, (-1.29 + i * 0.68, -1.16, 0.773), 0.403, 0.166, 0.43, RUBY)
        gem(m, -1.29 + i * 0.68, -1.17, 1.17, 0.068, GOLD)


def library(m, ladder=-2.44, globe_aspect=1):
    first = len(m.xyz)
    x, y, z = 2.14, -0.19, 1.021
    m.turn(
        (x, y, 0),
        [(0, 0.48), (0.08, 0.48), (0.14, 0.29), (0.21, 0.14), (0.31, 0.21), (0.39, 0.16)],
        OAK,
        16,
    )
    hoop(m, (x, y, z), 0.694, 0.041, GOLD, True)
    ocean = "16475e"
    m.turn(
        (x, y, z),
        [(0.59 * sin(j * pi / 32), 0.59 * cos(j * pi / 32)) for j in range(-15, 16)],
        ocean,
        32,
    )

    # Project the cartouche outlines onto the sphere in longitude and latitude.
    def chart(a, b):
        return m.point(
            (x + 0.598 * cos(a) * cos(b), y + 0.598 * sin(a) * cos(b), z + 0.598 * sin(b)), "c8a364"
        )

    for a, b, scales in [
        (-2.31, 0.79, [0.75, 0.9, 1, 0.74, 0.83, 0.6, 1, 0.68, 0.86, 0.6, 0.8, 1]),
        (-1.98, -0.12, [0.82, 0.72, 0.85, 1, 0.9, 0.6, 0.7, 0.6, 0.7, 1, 0.5, 0.7]),
        (-1.07, 0.21, [1, 0.69, 0.53, 0.66, 0.78, 0.93, 0.89, 0.48, 0.65, 1, 0.91, 0.69]),
        (-0.52, 0.85, [1, 0.83, 0.85, 0.74, 0.9, 0.75, 0.99, 0.66, 0.8, 0.78, 1, 0.64]),
        (1, 0.61, [0.94, 0.91, 0.65, 0.86, 1, 0.66, 1, 0.74, 0.8, 0.91, 0.78, 0.59]),
        (1.46, -0.51, [0.75, 0.89, 0.69, 0.87, 1, 0.78, 0.84, 0.88, 0.61, 0.83, 0.96, 0.69]),
    ]:
        rings = []
        for j in range(1, 6):
            ring = []
            for i, r in enumerate(scales):
                angle = i * tau / len(scales)
                v = r * j * 0.117 * sin(angle)
                u = r * j * (0.062 if b < 0.5 else 0.134) * cos(angle)
                ring.append(chart(a + u - v * 0.23, b + v))
            if rings:
                m.strip(ring, rings[-1], HONEY)
            else:
                m.face(ring, HONEY)
            rings.append(ring)
    for h in [-0.31, 0, 0.31]:
        hoop(m, (x, y, z + h), (0.592**2 - h * h) ** 0.5, 0.013, HONEY)
    for i in range(6):
        a = i * pi / 3
        m.rail(
            [
                (
                    x + 0.59 * cos(a) * sin(j * pi / 16),
                    y + 0.59 * sin(a) * sin(j * pi / 16),
                    z + 0.59 * cos(j * pi / 16),
                )
                for j in range(17)
            ],
            0.012,
            BRASS,
            5,
        )
    if globe_aspect != 1:
        for i in range(first, len(m.xyz)):
            u, v, h = m.xyz[i]
            m.xyz[i] = (x + (u - x) * globe_aspect, v, h)
    for i, c in enumerate([RUBY, JADE, OAK]):
        m.panel((0.82, 0.09, 0.756 + i * 0.11), 0.625, 0.485, 0.093, c)
        m.panel((0.82, -0.151, 0.76 + i * 0.11), 0.54, 0.021, 0.051, CREAM)
    for s in [-1, 1]:
        m.panel((s * 0.183, -0.136, 0.718), 0.36, 0.494, 0.046, CREAM)
        for i in range(6):
            m.panel((s * 0.183, -0.32 + 0.064 * i, 0.748), 0.268, 0.014, 0.008, OAK)
    if ladder is None:
        return
    for s in [-1, 1]:
        x = ladder + s * 0.317
        m.rail([(x, -0.12, 0), (x, 1.476, 1.4)], 0.041, HONEY)
    for i in range(7):
        y = -0.12 + i * 0.221
        m.rail(
            [(ladder - 0.32, y, 0.04 + i * 0.194), (ladder + 0.32, y, 0.04 + i * 0.194)], 0.037, OAK
        )


def office(m, mirrored=False):
    first = len(m.xyz)
    x, y = -1.86, 1.63
    for z, w, d, h, c in [
        (0.78, 1.26, 1, 1.37, INK),
        (0.1, 1.36, 1.07, 0.156, HONEY),
        (1.49, 1.36, 1.07, 0.117, BRASS),
    ]:
        m.panel((x, y, z), w, d, h, c, 0.058)
    m.panel((x, 1.094, 0.789), 1.136, 0.112, 1.164, BRASS, 0.041)
    m.panel((x, 1.024, 0.789), 1.045, 0.082, 1.075, BLACK, 0.042)
    hoop(m, (x, 0.894, 0.78), 0.285, 0.038, GOLD, True)
    for i in range(6):
        a = i * pi / 3
        m.rail([(x, 0.91, 0.78), (x + 0.31 * cos(a), 0.89, 0.78 + 0.31 * sin(a))], 0.028, BRASS)
    oval(m, (x, 0.89, 0.78), 0.1, 0.111, 0.1, GOLD)
    for s in [-1, 1]:
        m.panel((x - 0.53, 0.962, 0.78 + s * 0.34), 0.092, 0.125, 0.207, HONEY)
    if mirrored:
        for i in range(first, len(m.xyz)):
            u, v, h = m.xyz[i]
            m.xyz[i] = (u + 3.72, v + 0.26, h)
    x = 0.313
    outline(m, x, 0, 0.694, 0.984, 0.742, 0.115, 0.153, INK)
    m.panel((x, 0.191, 0.905), 0.95, 0.31, 0.23, BLACK)
    m.rail([(x - 0.56, 0.21, 1.063), (x + 0.56, 0.21, 1.063)], 0.067, BRASS)
    m.panel((x, 0.21, 1.244), 0.628, 0.038, 0.438, SILK)
    for i in range(3):
        m.panel((x, 0.186, 1.13 + i * 0.087), 0.446, 0.016, 0.022, INK)
    for i in range(3):
        for j in range(8):
            m.turn(
                (x + (j - 3.5) * 0.103, -0.295 + i * 0.122, 0.845),
                [(0, 0.045), (0.044, 0.045)],
                CREAM,
                8,
            )
    first = len(m.xyz)
    for i in range(3):
        m.panel((1.373, 1.87, 0.056 + i * 0.102), 0.98, 0.68, 0.096, [RUBY, JADE, EBONY][i])
    m.panel((1.37, 1.87, 0.314), 0.823, 0.567, 0.027, CREAM)
    gem(m, 1.52, 1.74, 0.33, 0.092, WINE)
    for s in [-1, 1]:
        leg(m, 1.85 + s * 0.37, 1.041, 0.62)
    outline(m, 1.85, 1.041, 0.59, 1.131, 0.53, 0.12, 0.09, BRASS)
    bouquet(m, 1.85, 1.041, 0.68)
    if mirrored:
        for i in range(first, len(m.xyz)):
            u, v, h = m.xyz[i]
            m.xyz[i] = (u - 3.65, v + 0.36, h)


def bedroom(m):
    outline(m, 0, 0.47, 0.137, 2.85, 2.966, 0.198, 0.32, EBONY)
    outline(m, 0, 0.47, 0.444, 2.88, 3, 0.17, 0.072, HONEY)
    outline(m, 0, 0.47, 0.514, 2.8, 2.89, 0.21, 0.255, SILK)
    outline(m, 0, -0.104, 0.768, 2.836, 1.816, 0.151, 0.107, RUBY)
    m.panel((0, -0.932, 0.66), 2.73, 0.192, 0.374, RUBY, 0.037)
    m.panel((0, -1.036, 0.53), 2.73, 0.024, 0.047, GOLD)
    m.panel((0, 1.839, 1.009), 2.732, 0.18, 1.03, OAK, 0.044)
    for i in range(9):
        x = (i - 4) * 0.289
        oval(m, (x, 1.733, 1.264), 0.178, 0.091, 0.315 + 0.006 * i * (8 - i), RUBY)
        oval(m, (x, 1.64, 1.28), 0.033, 0.033, 0.033, GOLD, 8)
    m.rail([(i * 0.145, 1.696, 1.689 - 0.00148 * i * i) for i in range(-9, 10)], 0.046, HONEY)
    for s in [-1, 1]:
        oval(m, (s * 0.635, 1.25, 0.875), 0.591, 0.384, 0.161, SILK, 16)
        for b in [-1, 1]:
            p = (s * 1.401, 0.47 + b * 1.45, 0)
            m.turn(
                p,
                [
                    (0, 0.103),
                    (0.126, 0.121),
                    (0.29, 0.072),
                    (0.73, 0.093),
                    (0.91, 0.128),
                    (1, 0.071),
                    (2.15, 0.056),
                    (2.31, 0.101),
                ],
                OAK,
                12,
            )
            for h in [0.91, 2.23, 2.36]:
                gem(m, p[0], p[1], h, 0.135, GOLD)
        m.rail([(s * 1.4, -0.98, 2.245), (s * 1.4, 1.92, 2.245)], 0.075, HONEY)
        x = s * 2.22
        m.turn(
            (x, 0.54, 0),
            [
                (0, 0.345),
                (0.072, 0.345),
                (0.144, 0.161),
                (0.464, 0.131),
                (0.59, 0.294),
                (0.62, 0.442),
                (0.707, 0.442),
            ],
            OAK,
            16,
        )
        m.turn((x, 0.54, 0.71), [(0, 0.451), (0.043, 0.451)], BRASS, 16)
        m.turn(
            (x, 0.54, 0.76), [(0, 0.18), (0.088, 0.14), (0.267, 0.057), (0.428, 0.083)], GOLD, 12
        )
        m.turn((x, 0.54, 1.128), [(0, 0.341), (0.31, 0.178)], CREAM, 24, 0.061)
        gem(m, x, 0.54, 1.439, 0.067, GOLD)


def kitchen(m):
    z = 1.147
    outline(m, -0.93, -0.53, z, 1.49, 0.86, 0.165, 0.073, "bd8045")
    for i in range(4):
        oval(m, (-1.34 + i * 0.221, -0.486, 1.337), 0.185, 0.294, 0.133, "da903c", 10)
        m.rail(
            [(-1.39 + i * 0.221, -0.61, 1.45), (-1.28 + i * 0.221, -0.401, 1.45)], 0.023, CREAM, 5
        )
    m.turn(
        (0.788, -0.55, z),
        [(0, 0.283), (0.214, 0.537), (0.297, 0.548), (0.301, 0.48), (0.066, 0.257)],
        CREAM,
        20,
    )
    hoop(m, (0.788, -0.55, z + 0.303), 0.517, 0.024, GOLD)
    for i in range(7):
        a = i * tau / 7
        x, y = 0.788 + 0.326 * sin(a), -0.55 + 0.326 * cos(a)
        oval(m, (x, y, 1.51), 0.152, 0.15, 0.154, [WINE, "62933e", "e78a2c"][i % 3], 8)
        gem(m, x, y, 1.65, 0.046, JADE)
    oval(m, (0.788, -0.55, 1.621), 0.197, 0.197, 0.181, WINE)
    for s in [-1, 1]:
        for i in range(3):
            x = s * (1.88 + i * 0.561)
            h = 0.364 + 0.117 * i
            m.turn(
                (x, 2.59, 1.03),
                [(0, 0.201), (0.062, 0.234), (h, 0.229), (h + 0.069, 0.181)],
                COPPER if s < 0 else JADE,
                16,
            )
            m.turn((x, 2.59, 1.03 + h), [(0, 0.232), (0.031, 0.244), (0.096, 0.09)], GOLD, 12)
            gem(m, x, 2.59, 1.13 + h, 0.066, EBONY)
            m.panel((x, 2.362, 1.26), 0.26, 0.03, 0.151, CREAM)


ROOMS = {
    "hall_central": hall,
    "jardim_de_inverno": garden,
    "area_da_piscina": pool,
    "adega": cellar,
    "biblioteca": library,
    "escritorio": office,
    "sala_de_jantar": lambda m: banquet(m, False),
    "salao_de_festas": lambda m: banquet(m, True),
    "sala_de_musica": music,
    "quarto_principal": bedroom,
    "cozinha": kitchen,
}


def generate():
    target = HERE / "Mobiliario.blend"
    if Path(bpy.data.filepath) == target:
        raise RuntimeError("Generate from another Blender scene")
    out = ROOT / "assets/models/furniture"
    out.mkdir(exist_ok=True, parents=True)
    layout = json.loads((ROOT / "data/board/board_layout.json").read_text())
    bounds = {r["id"]: r["bounds"] for r in layout["rooms"]}
    assert bounds.keys() == ROOMS.keys()
    window = bpy.context.window
    original = window.scene
    scene = bpy.data.scenes.new("Mobiliario")
    window.scene = scene
    mats = []
    try:
        mats = [material("Verniz"), material("Chama", True)]
        for name, build in {**ROOMS, "piano": piano}.items():
            m = Piece()
            build(m)
            obj = m.mesh(scene, name, mats)
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            assert not obj.data.validate()
            result = bpy.ops.export_scene.gltf(
                filepath=str(out / (name + ".glb")),
                use_selection=True,
                use_active_scene=True,
                export_animations=False,
                export_vertex_color="MATERIAL",
            )
            assert "FINISHED" in result
            print(name, len(obj.data.loop_triangles))
            obj.select_set(False)
            if name == "piano":
                obj.location = (8.22, 12.84, 0)
            else:
                b = bounds[name]
                obj.location = (
                    (b["x0"] + b["x1"] + 1 - layout["grid_width"]) / 2,
                    (layout["grid_height"] - b["z0"] - b["z1"] - 1) / 2,
                    0,
                )
        bpy.context.view_layer.update()
        bpy.data.libraries.write(str(target), {scene}, compress=True)
    finally:
        window.scene = original
        for obj in list(scene.objects):
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.meshes.remove(mesh)
        bpy.data.scenes.remove(scene)
        for mat in mats:
            bpy.data.materials.remove(mat)


if __name__ == "__main__":
    generate()
