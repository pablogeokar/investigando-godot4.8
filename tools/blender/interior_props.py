"""Furniture and door hardware for the playable, human-scale mansion interiors."""

from math import cos, pi

import board
import furniture as f
import miniatures as mini
import scenery as sc
from miniatures import place
from scenery import BRASS, CREAM, EBONY, GOLD, OAK, WINE

FLOOR = 0.067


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
        p.panel((0, 0.33, 1.54), 1.62, 0.08, 3.08, sc.LIGHT)
        p.panel((0, 0, 0.024), 1.77, 0.52, 0.049, BRASS)

    place(m, frame, (-6.96, 1.85, 0), yaw=pi / 2)
    leaf.panel((0.81, 0, 1.57), 1.62, 0.136, 3.05, "4e2519", 0.027)
    for z, h in [(0.62, 0.86), (1.42, 0.43), (2.373, 1.151)]:
        for x in [0.483, 1.137]:
            for y, w, d, c in [
                (-0.079, 0.592, 0, BRASS),
                (-0.099, 0.548, 0.055, OAK),
                (-0.11, 0.48, 0.142, EBONY),
                (-0.124, 0.443, 0.189, "713c27"),
            ]:
                leaf.panel((x, y, z), w, 0.035, h - d, c)
    leaf.panel((1.496, -0.09, 1.39), 0.11, 0.082, 0.43, BRASS)
    f.oval(leaf, (1.496, -0.155, 1.49), 0.081, 0.095, 0.081, GOLD, 16)
    for z in (0.56, 1.48, 2.5):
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
        for s in (-1, 1):
            f.oval(m, (x + s * 0.257, -0.426, 0.589), 0.038, 0.036, 0.037, GOLD, 8)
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


def palm(m, x, y, s):
    place(m, sc.palm, (x, y, 0), (s, s, s))


def dining(m, formal):
    x = 0.96 if formal else 0
    y = 3.8
    sx = 1.46 if formal else 1.66
    place(m, lambda p: f.banquet(p, formal, True), (x, y, 0), (sx, 1.62, 1.32))
    # Draped linen with scalloped folds and a woven border.
    for side in (-1, 1):
        last = None
        for i in range(121):
            t = i / 120
            fold = cos(28 * pi * t)
            row = [
                m.point(
                    (
                        x + sx * 4.04 * (t - 0.5),
                        y + side * (1.025 + 0.027 * fold),
                        height + 0.025 * fold,
                    ),
                    color,
                    0.89 + 0.075 * fold,
                )
                for height, color in [
                    (1.027, "ecdbbd"),
                    (0.855, "dfceb1"),
                    (0.817, "ba8a51"),
                    (0.793, "dfceb1"),
                ]
            ]
            if last:
                if side == 1:
                    m.strip(last, row, CREAM, False)
                else:
                    m.strip(row, last, CREAM, False)
            last = row
        for chair in (-1, 0, 1):
            place(
                m,
                lambda p: sc.chair(p, "821d2b"),
                (x + sx * 1.42 * chair, y + side * 1.582, 0),
                (1.18, 1.19, 1.16),
                pi if side < 0 else 0,
            )
    if formal:
        place(m, mini.grand_piano, (-4.35, 4.1, 0), (1.42, 1.41, 1.32), 0.46)

        def bench(p):
            for u in (-0.5, 0.5):
                for v in (-0.232, 0.232):
                    sc.leg(p, u, v, 0.49)
            p.panel((0, 0, 0.5), 1.235, 0.636, 0.14, EBONY)
            board.outline(p, 0, 0, 0.56, 1.26, 0.664, 0.123, 0.096, WINE)

        place(m, bench, (-3.56, 2.47, 0), yaw=0.46)
    else:
        for side in [-1, 1]:
            f.bottle(m, side * 2.25, 6.995, 1.16)
            palm(m, side * 5.64, 5.494, 0.87)


def desk(m, library):
    x, y = (0.18, 3.45) if library else (0, 3.474)
    # Keep the miniature writing sets and fit the freestanding ladder to the tall bookcases.
    place(
        m,
        lambda p: mini.study(p, library, interior=True),
        (x, y, -FLOOR * 1.31),
        (1.67, 1.33, 1.31),
    )
    if library:
        # The mobile ladder is placed separately from the desk in the full room.
        for side in [-1, 1]:
            u = 4.74 + side * 0.382
            m.rail([(u, 5.03, 0.041), (u, 6.529, 3.934)], 0.058, OAK)
            m.rail([(u, 5.032, 0.078), (u, 5.09, 0.231)], 0.073, BRASS)
            f.oval(m, (u, 6.529, 3.934), 0.094, 0.094, 0.094, GOLD)
        for j in range(11):
            m.panel((4.74, 5.1 + 0.131 * j, 0.23 + 0.339 * j), 0.795, 0.162, 0.063, OAK)
        place(m, lambda p: sc.chair(p, "62362a"), (-3.36, 2.41, 0), (1.14, 1.11, 1.16), 0.71)
    else:
        place(m, lambda p: sc.chair(p, "632f25"), (-2.64, 2.13, 0), (1.06, 1.1, 1.06), 0.68)
        place(m, sc.console, (-5.38, 5.05, 0), (1, 1, 1.2), pi / 2)
        f.candles(m, -5.34, 5.43, 0.92)
        f.bottle(m, -5.32, 4.31, 0.92, f.INK)
    m.lamps.append((x - 1.42, y + 0.058, 1.405))


def music(m):
    place(m, mini.music, (0, 3.63, -FLOOR * 1.21), (1.63, 1.52, 1.21))
    palm(m, 5.34, 5.91, 0.85)
    # Curved music rack with two ivory pages, ruled staves and brass clips.
    x, y = -0.678, 3.45
    m.turn(
        (x, y, 0), [(0, 0.307), (0.06, 0.315), (0.135, 0.082), (0.189, 0.038), (1.23, 0.025)], BRASS
    )

    def rack(p):
        p.panel((0, 0, 0), 1.09, 0.071, 0.761, OAK)
        p.panel((0, -0.053, -0.366), 1.13, 0.184, 0.055, BRASS)
        for s in [-1, 1]:
            p.panel((s * 0.245, -0.044, 0.01), 0.478, 0.022, 0.641, CREAM)
            for i in range(3):
                for j in range(5):
                    p.panel(
                        (s * 0.245, -0.058, -0.21 + i * 0.189 + j * 0.021),
                        0.394,
                        0.008,
                        0.006,
                        "584233",
                    )
            p.panel((s * 0.39, -0.073, 0.315), 0.041, 0.057, 0.135, GOLD)

    place(m, rack, (x, y, 1.35), pitch=-0.26)


def bedroom(m):
    place(m, mini.bedroom, (0, 3.86, -FLOOR * 1.38), (1.61, 1.55, 1.38))
    for s in (-1, 1):
        m.lamps.append((s * 3.574, 4.7, 1.68))
    # Cheval mirror with wooden feet and pivoting brass pins.
    x, y = 5.36, 4.28
    for s in (-1, 1):
        m.panel((x + s * 0.77, y, 0.104), 0.145, 0.939, 0.208, OAK, 0.052)
        m.turn(
            (x + s * 0.77, y, 0.18),
            [
                (0, 0.103),
                (0.193, 0.095),
                (0.36, 0.048),
                (1.33, 0.049),
                (1.42, 0.094),
                (1.56, 0.061),
            ],
            OAK,
            16,
        )
        m.rail([(x + s * 0.622, y, 1.625), (x + s * 0.87, y, 1.625)], 0.054, BRASS)
    for radius, col in [(1, OAK), (0.917, GOLD), (0.862, "708486")]:
        f.oval(
            m, (x, y - 0.06 * (1 - radius) * 8, 1.626), 0.71 * radius, 0.088, 1.24 * radius, col, 28
        )
    palm(m, -5.45, 4.66, 0.96)


def kitchen(m):
    # The island and crockery retain their arrangement from the board.
    place(m, lambda p: mini.kitchen(p, interior=True), (0, 3.29, -0.065), (1.51, 1.26, 1.083))
    # Tall chimney above the hood, a pot and matching brass lids.
    m.panel((0, 6.508, 5.085), 1.41, 0.901, 5.13, "332d25", 0.044)
    for z in (3.55, 5.36, 7.02):
        m.panel((0, 6.508, z), 1.53, 1, 0.077, BRASS)
    for j in range(2):
        x = -5.79 + j * 0.635
        m.turn(
            (x, 6.53, 1.15),
            [
                (0, 0.242),
                (0.29, 0.264),
                (0.322, 0.286),
                (0.369, 0.238),
                (0.403, 0.069),
                (0.439, 0.06),
            ],
            "90542e",
            24,
        )
        for s in [-1, 1]:
            m.rail([(x + 0.207 * s, 6.53, 1.41), (x + 0.338 * s, 6.53, 1.43)], 0.027, BRASS)


def cellar(m):
    for s in [-1, 1]:
        for j in range(2 if s < 0 else 1):
            for i in range(3):
                x = s * (1.91 + 1.38 * i)
                y = 5.11 - j * 2.21
                for b in [-1, 1]:
                    m.panel((x, y + b * 0.61, 0.235), 1.243, 0.211, 0.46, OAK)
                place(m, board.barrel, (x, y + 0.84, 0.923), (1.403, 1.403, 1.47), pitch=pi / 2)
        for i in range(2):
            place(
                m,
                board.barrel,
                (s * (2.6 + 1.38 * i), 5.95, 2.04),
                (1.403, 1.403, 1.47),
                pitch=pi / 2,
            )
    place(m, sc.console, (2.94, 3.06, 0), (1, 1.15, 1.24))
    for i, c in enumerate((f.JADE, WINE, f.INK)):
        f.bottle(m, 2.06 + 0.289 * i, 3.07, 0.953, c)
    for x in (3.25, 3.62):
        f.goblet(m, x, 3.08, 0.953)
    f.candles(m, 4.024, 3.05, 0.953)
    m.lamps.append((4.024, 3.05, 1.61))


def build(m, name):
    if name in ("salao_de_festas", "sala_de_jantar"):
        dining(m, name == "salao_de_festas")
    elif name in ("biblioteca", "escritorio"):
        desk(m, name == "biblioteca")
    else:
        {"cozinha": kitchen, "adega": cellar, "quarto_principal": bedroom, "sala_de_musica": music}[
            name
        ](m)
