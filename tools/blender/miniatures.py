"""Furnishings in local room coordinates. Positive Y is toward the rear wall."""

from math import cos, pi, sin

import furniture as f
import scenery as sc
from mathutils import Matrix, Vector
from scenery import BRASS, EBONY, GOLD, OAK


def place(m, builder, pos=(0, 0, 0.067), scale=(1, 1, 1), yaw=0, pitch=0):
    start = len(m.xyz)
    builder(m)
    rot = Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(pitch, 3, "X")
    offset = Vector(pos)
    for i in range(start, len(m.xyz)):
        m.xyz[i] = tuple(offset + rot @ (Vector(m.xyz[i]) * Vector(scale)))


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
