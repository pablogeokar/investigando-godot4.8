"""Furnishings in local room coordinates. Positive Y is toward the rear wall."""

from math import cos, pi, sin

import board
import furniture as f
import scenery as sc
from mathutils import Matrix, Vector
from scenery import BRASS, CREAM, EBONY, GOLD, OAK, STONE, WINE


def place(m, builder, pos=(0, 0, 0.067), scale=(1, 1, 1), yaw=0, pitch=0):
    start = len(m.xyz)
    builder(m)
    rot = Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(pitch, 3, "X")
    offset = Vector(pos)
    for i in range(start, len(m.xyz)):
        m.xyz[i] = tuple(offset + rot @ (Vector(m.xyz[i]) * Vector(scale)))


def study(m, library, interior=False):
    if library:
        place(m, lambda p: f.library(p, None, 1.31 / 1.67) if interior else f.library(p, 1.19))
    else:
        place(m, lambda p: f.office(p, True))
    w = 2.65 if library else 2.81
    d = 1.13 if library else 1.4
    place(m, sc.console, (0, 0, 0.08), (w / 3, d / 0.77, 0.885))
    for side in [-1, 1]:
        x = side * (w * 0.5 - 0.32)
        m.panel((x, 0, 0.36), 0.55, d * 0.94, 0.56, OAK, 0.03)
        for j in range(3):
            m.panel((x, -d * 0.475, 0.2 + 0.17 * j), 0.49, 0.05, 0.141, EBONY)
            m.panel((x, -d * 0.5, 0.2 + 0.17 * j), 0.427, 0.029, 0.112, OAK)
            m.rail(
                [(x - 0.064, -d * 0.525, 0.2 + 0.17 * j), (x + 0.064, -d * 0.525, 0.2 + 0.17 * j)],
                0.023,
                GOLD,
            )
    m.panel((0, 0, 0.763), w * 0.96, d * 0.95, 0.008, "79462e")
    place(m, board.lamp, (-0.85, 0.05, 0.764), (0.78, 0.78, 0.78))
    place(m, lambda p: sc.chair(p, "653321"), (0, 1.06, 0.07), (0.85, 0.85, 0.87))
    if not library:
        for i in range(2):
            place(
                m,
                lambda p: p.panel((0, 0, 0), 0.375, 0.42, 0.01, CREAM),
                (1.053, -0.09 + i * 0.068, 0.771 + i * 0.015),
                yaw=0.37 - i * 0.51,
            )
        place(
            m,
            sc.palm,
            (-2.8 if interior else -2.32, -1.16 if interior else -2.14, 0.07),
            (0.39, 0.39, 0.44),
        )
    else:
        place(
            m, lambda p: sc.chair(p, "724332"), (-0.97, -1.32, 0.07), (0.83, 0.83, 0.77), pi - 0.46
        )


def gramophone(m):
    m.panel((0, 0, 0.32), 0.83, 0.74, 0.62, OAK, 0.06)
    m.panel((0, 0, 0.665), 0.91, 0.8, 0.08, BRASS, 0.024)
    m.panel((0, -0.373, 0.342), 0.62, 0.028, 0.41, EBONY)
    m.turn((0, 0, 0.7), [(0, 0.31), (0.047, 0.31)], f.BLACK)
    m.rail([(0.23, 0.25, 0.71), (0.23, 0.25, 1.06), (0.16, 0.15, 1.18)], 0.052, BRASS)

    def horn(p):
        p.turn(
            (0, 0, 0),
            [
                (0, 0.05),
                (0.2, 0.075),
                (0.32, 0.158),
                (0.41, 0.284),
                (0.46, 0.39),
                (0.48, 0.38),
                (0.421, 0.26),
                (0.34, 0.14),
                (0.2, 0.048),
            ],
            GOLD,
            36,
            0.053,
        )

    place(m, horn, (0.16, 0.15, 1.18), yaw=-0.53, pitch=0.98)


def music(m):
    place(m, lambda p: f.music(p, True), (-2.72, -0.79, 0.068), (0.89, 0.89, 0.93), -0.16)
    place(m, gramophone, (-3.12, 1.64, 0.07))
    for x, y, yaw in [
        (1.11, 1.03, -0.34),
        (2.33, 0.66, -0.89),
        (-2.68, -0.86, 0.9),
        (1.43, -1.05, pi + 0.41),
    ]:
        place(m, lambda p: sc.chair(p, WINE), (x, y, 0.067), (0.97, 0.95, 0.92), yaw)
    place(m, sc.console, (3.22, -0.43, 0.067), (0.72, 0.74, 1), pi / 2)


def grand_piano(m):
    # Bent rim, raised lid, strings and keyboard.
    outline = [
        (-0.98, -0.37),
        (0.95, -0.37),
        (0.93, 0.16),
        (0.79, 0.47),
        (0.51, 0.66),
        (0.04, 0.72),
        (-0.29, 0.9),
        (-0.5, 1.37),
        (-0.74, 1.49),
        (-0.94, 1.27),
    ]
    for x, y in [(-0.83, -0.21), (0.81, -0.21), (-0.71, 1.23)]:
        sc.leg(m, x, y, 0.83)

    def soundboard(p, h=0.17):
        a = [p.point((x, y, 0), f.BLACK) for x, y in outline]
        b = [p.point((x, y, h), f.BLACK) for x, y in outline]
        p.strip(a, b, f.BLACK)
        p.face(a[::-1], f.BLACK)
        p.face(b, f.BLACK)

    place(m, soundboard, (0, 0, 0.78))
    for j in range(11):
        x = -0.84 + j * 0.144
        m.rail([(x, -0.32, 0.96), (x, 1.27 if x < -0.55 else 0.57, 0.96)], 0.012, GOLD, 5)
    place(m, lambda p: soundboard(p, 0.06), (-0.29, 0, 1.67), yaw=0)
    # Rotate the lid about its long hinge.
    for i in range(len(m.xyz) - 20, len(m.xyz)):
        x, y, z = m.xyz[i]
        m.xyz[i] = (x * 0.72 - 0.048, y, z + 0.68 * (x + 0.29))
    m.rail([(0.68, 0.05, 0.94), (0.34, 0.05, 2.13)], 0.029, GOLD)
    m.panel((0, -0.49, 0.783), 2, 0.34, 0.138, f.BLACK)
    for i in range(23):
        x = (i - 11) * 0.081
        m.panel((x, -0.508, 0.87), 0.079, 0.27, 0.047, CREAM)
        if i % 7 not in [2, 6]:
            m.panel((x + 0.039, -0.458, 0.917), 0.045, 0.155, 0.055, f.BLACK)


def feast(m, formal):
    offset = 0.48 if formal else 0
    y = -0.48 if formal else -0.06
    place(m, lambda p: f.banquet(p, formal, True), (offset, y, 0.067))
    for side in [-1, 1]:
        for x in [-1.42, 0, 1.42]:
            place(
                m,
                lambda p: sc.chair(p, WINE),
                (x + offset, y + side * 1.007, 0.067),
                (0.8, 0.8, 0.81),
                pi if side < 0 else 0,
            )
    if formal:
        place(m, grand_piano, (-2.58, 0.71, 0.07), (0.92, 0.94, 0.95), 0.57)


def cellar(m):
    # Barrel skids keep the rows clear of the vault gate and trapdoor.
    for s in [-1, 1]:
        for j in range(2 if s < 0 else 1):
            for i in range(2):
                x = s * (1.15 + i * 0.91)
                y = 0.75 - j * 1.44
                for b in [-1, 1]:
                    m.panel((x, y + b * 0.36, 0.18), 0.736, 0.122, 0.23, EBONY)
                place(m, board.barrel, (x, y - 0.548, 0.618), (0.92, 0.92, 0.956), pitch=-pi / 2)
    place(m, lambda p: f.bottle(p, 0, 0, 0), (-0.33, 1.44, 0.07))


def kitchen(m, interior=False):
    place(m, f.kitchen)
    start = len(m.xyz)
    place(m, lambda p: board.range_hood(p, True), (0, 2.28, 0.07), (1, 1.04, 0.71))
    if interior:
        # Keep the burners at worktop height and clear the view of the hanging pots.
        for i in range(start, len(m.xyz)):
            x, y, h = m.xyz[i]
            if h > 1.18:
                m.xyz[i] = (x, y, h + 0.54)
    m.panel((0, -0.45, 0.60), 4.3, 1.65, 1.06, OAK, 0.052)
    m.panel((0, -0.45, 1.134), 4.48, 1.74, 0.101, BRASS, 0.03)
    m.panel((0, -0.45, 1.192), 4.44, 1.71, 0.046, "8a5336")
    for i in range(-2, 3):
        m.panel((i * 0.83, -1.29, 0.59), 0.75, 0.06, 0.83, EBONY)
        m.panel((i * 0.83, -1.33, 0.59), 0.64, 0.041, 0.75, OAK)
        f.oval(m, (i * 0.83, -1.38, 0.91), 0.047, 0.047, 0.047, GOLD, 8)
    # Overhead rail and hanging pans.
    for x in [-0.25, 1.47]:
        m.rail([(x, 0.243, 1.216), (x, 0.243, 2.18)], 0.026, f.INK)
    m.rail([(-0.36, 0.243, 2.16), (1.58, 0.243, 2.16)], 0.036, f.INK)
    for j in range(4):
        x = -0.04 + j * 0.42
        m.rail([(x, 0.243, 2.158), (x, 0.24, 1.91)], 0.027, BRASS)
        place(
            m,
            lambda p: p.turn((0, 0, 0), [(0, 0.175), (0.061, 0.182), (0.084, 0.137)], "a05b31", 16),
            (x, 0.28, 1.782),
            pitch=pi / 2,
        )
    if interior:
        place(m, washstand, (0.64, 0.385, 0), (1, 0.78, 1))
    else:
        washstand(m)


def washstand(m):
    m.panel((3.24, -0.44, 0.566), 0.82, 4.7, 0.99, OAK)
    m.panel((3.24, -0.44, 1.074), 0.874, 4.78, 0.09, STONE)
    for i in range(4):
        m.panel((2.82, -2.18 + i * 1.16, 0.58), 0.05, 1.07, 0.84, EBONY)
        m.panel((2.79, -2.18 + i * 1.16, 0.58), 0.05, 0.961, 0.72, OAK)
    m.panel((3.24, -1.76, 1.13), 0.71, 1.12, 0.086, CREAM)
    m.panel((3.24, -1.76, 1.18), 0.582, 1, 0.028, "85776a")
    m.rail(
        [(3.5, -1.76, 1.19), (3.5, -1.76, 1.51), (3.27, -1.76, 1.51), (3.27, -1.76, 1.43)],
        0.029,
        GOLD,
    )


def bedroom(m):
    place(m, f.bedroom)
    # Piped silk quilt, corner rosettes and a pair of gathered curtains.
    for i in range(2):
        w, d = 1.26 - i * 0.058, 0.726 - i * 0.058
        m.rail(
            [
                (x * w, -0.104 + y * d, 0.945)
                for x, y in [(1, 1), (-1, 1), (-1, -1), (1, -1), (1, 1)]
            ],
            0.013,
            "b88456",
            6,
        )
    for s in [-1, 1]:
        for k in [-1, 1]:
            x, y = s * 1.061, k * 0.528 - 0.104
            m.rail(
                [
                    (x + 0.109 * cos(i * pi / 12), y + 0.109 * sin(i * pi / 12), 0.949)
                    for i in range(25)
                ],
                0.012,
                "bb844c",
                5,
            )
            m.turn((x, y, 0.943), [(0, 0.07), (0.013, 0.06)], "d19b5d", 8)
        for i in range(6):
            path = []
            for j in range(12):
                t = j / 11
                pleat = (i - 2.5) * (0.09 - 0.071 * sin(t * pi) ** 2)
                path.append(
                    (s * (1.37 + 0.036 * sin(i * 2.47)), -0.93 + pleat + 0.2 * t, 0.56 + 1.78 * t)
                )
            m.rail(path, 0.057, ["832338", "691628"][i % 2], 7)
        m.turn((1.37 * s, -0.83, 1.41), [(0, 0.121), (0.054, 0.124)], BRASS, 12)
    place(m, sc.drapes, (0, 1.96, 0.029), (1.46, 0.53, 0.429))
    for s in [-1, 1]:
        for k in range(2):
            m.rail(
                [
                    (
                        s * (1.4 - k * 0.08),
                        1.88 - 2.84 * i / 20,
                        2.34 - 0.18 * sin(pi * i / 20) - 0.09 * k,
                    )
                    for i in range(21)
                ],
                0.061,
                f.RUBY,
            )
        m.rail([(1.39 * s, -0.98, 0.537), (1.39 * s, -0.98, 2.381)], 0.069, OAK)
    m.panel((0, -1.014, 0.646), 2.77, 0.112, 0.593, OAK, 0.04)
    m.panel((0, -1.084, 0.646), 2.53, 0.048, 0.425, EBONY, 0.024)
    m.panel((0, -1.118, 0.646), 2.38, 0.018, 0.338, OAK)
    m.rail([(-1.4, -0.98, 2.317), (1.4, -0.98, 2.317)], 0.047, BRASS)


def assemble(name):
    m = sc.Piece()
    if name in ["hall_central", "jardim_de_inverno"]:
        hall = name == "hall_central"
        place(
            m,
            sc.fountain,
            (0, -1.15 if hall else 0, 0.068),
            (0.62, 0.62, 0.53) if hall else (0.546, 0.546, 0.51),
        )
    elif name == "area_da_piscina":
        place(m, lambda p: f.pool(p, True))
        for s in [-1, 1]:
            place(m, sc.palm, (2.35 * s, 1.92, 0.07), (0.5, 0.5, 0.53))
        for s in [-1, 1]:
            m.panel((s * 1.612, 0, 0.083), 0.103, 3.12, 0.039, STONE)
            m.panel((0, s * 1.512, 0.083), 3.14, 0.107, 0.039, STONE)
    elif name == "adega":
        cellar(m)
    elif name == "quarto_principal":
        bedroom(m)
    elif name == "sala_de_musica":
        music(m)
    elif name == "cozinha":
        kitchen(m)
    elif name in ["sala_de_jantar", "salao_de_festas"]:
        feast(m, name == "salao_de_festas")
    else:
        study(m, name == "biblioteca")
    return m
