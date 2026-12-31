"""Full-height atrium, matching the miniature's paired stairs and central clock."""

from math import cos, pi, sin, tau

import grand_hall as hall
import mansion_walls as decor
import scenery as sc
from grand_hall import BRASS, GILT, IVORY, MAHOGANY, SHADE, STONE, WALNUT
from interior_walls import window
from miniatures import place

HEIGHT = 7.6
BACK = 7.5
PLASTER = "e6d2b3"
BLUE = "243e55"


def _panels(m, a, b, y):
    """Apply mouldings to one wall in its local coordinates."""
    width = b - a
    x = (a + b) / 2
    decor.box(m, x, y + 0.1, HEIGHT / 2, width, 0.2, HEIGHT, PLASTER)
    decor.box(m, x, y - 0.02, 0.68, width, 0.08, 1.36, WALNUT)
    for z, projection, height, c in [
        (0.12, 0.143, 0.24, MAHOGANY),
        (0.254, 0.112, 0.045, BRASS),
        (1.286, 0.128, 0.096, SHADE),
        (1.36, 0.172, 0.09, WALNUT),
        (1.422, 0.169, 0.04, GILT),
    ]:
        decor.box(m, x, y - projection / 2, z, width, projection, height, c)
    count = max(1, round(width / 1.32))
    pitch = width / count
    for i in range(count):
        u = a + (i + 0.5) * pitch
        for j, col in enumerate([MAHOGANY, BRASS, WALNUT, "70422d"]):
            decor.box(
                m,
                u,
                y - 0.065 - 0.018 * j,
                0.75,
                pitch - 0.12 - 0.053 * j,
                0.025,
                0.818 - 0.053 * j,
                col,
            )


def _crown(m, width, y):
    for z, size, h, col in [
        (6.94, 0.11, 0.08, STONE),
        (7.046, 0.15, 0.14, IVORY),
        (7.141, 0.2, 0.05, BRASS),
        (7.24, 0.23, 0.16, SHADE),
        (7.38, 0.3, 0.12, IVORY),
        (7.53, 0.405, 0.172, WALNUT),
    ]:
        decor.box(m, 0, y - size / 2, z, width, size, h, col)
    count = round(width / 0.31)
    for i in range(count):
        decor.box(
            m,
            width * ((i + 0.5) / count - 0.5),
            y - 0.222,
            7.24,
            0.156,
            0.073,
            0.16,
            IVORY,
        )


def _lantern(m, pos, yaw=0):
    # Retain the exact bulb centre for both the renderer and the game.
    start = len(m.lamps)
    place(m, lambda p: decor.sconce(p, 0, 0, 0), pos, (1.45, 1.45, 1.45), yaw)
    for i in range(start, len(m.lamps)):
        x, y, z = m.lamps[i]
        m.lamps[i] = (
            pos[0] + 1.45 * (x * cos(yaw) - y * sin(yaw)),
            pos[1] + 1.45 * (x * sin(yaw) + y * cos(yaw)),
            pos[2] + 1.45 * z,
        )


def _side(m, side):
    # Negative X carries the animated doorway. In local coordinates X = +Y here.
    if side < 0:
        _panels(m, -12, 1.03, 7)
        _panels(m, 2.67, BACK, 7)
        decor.box(m, 1.85, 7.1, (HEIGHT + 3.1) / 2, 1.64, 0.2, HEIGHT - 3.1, PLASTER)
    else:
        _panels(m, -BACK, 12, 7)
    for y in [-9, -5.5, -2, 1.85, 5.29]:
        x = -side * y
        low = 3.74 if y == 1.85 else 1.77
        high = 6.68
        mid = (low + high) / 2
        for j, col in enumerate([STONE, IVORY, BRASS, PLASTER]):
            decor.box(
                m,
                x,
                6.986 - 0.023 * j,
                mid,
                2.77 - 0.074 * j,
                0.03,
                high - low - 0.074 * j,
                col,
            )
        if y != 1.85:
            decor.art(m, x, 6.88, 3.68, 1.89, 2.36, side < 0)
        else:
            place(m, sc.medallion, (x, 6.88, mid), (1.51, 1.51, 0.8), pitch=pi / 2)
    place(m, lambda p: _crown(p, 19.5, 7), (-side * (-2.25), 0, 0))


def _lunette(m):
    """Leadwork and a sunburst above the stair landing."""
    y, z = BACK - 0.068, 4.975
    width = 1.69

    def arch(radius, inset):
        return [
            (radius * cos(i * pi / 32), y - inset, z + radius * sin(i * pi / 32)) for i in range(33)
        ]

    decor.box(m, 0, y, 4.04, width * 2, 0.068, 1.875, BLUE)
    m.face([m.point(p, BLUE, 1.28 - 0.43 * (p[2] - z)) for p in arch(width, 0.031)], BLUE)
    for r, rad, c in [
        (1.882, 0.105, STONE),
        (1.798, 0.068, IVORY),
        (1.727, 0.049, BRASS),
        (1.622, 0.047, MAHOGANY),
        (0.561, 0.046, GILT),
    ]:
        path = arch(r, 0.081)
        if r > 1:
            path = [(r, y - 0.081, 3.12), *path, (-r, y - 0.081, 3.12)]
        m.rail(path, rad, c)
    for i in range(-2, 3):
        decor.box(m, i * 0.552, y - 0.093, 4.04, 0.059, 0.104, 1.89, BRASS)
    for h in [3.14, 3.76, 4.38, 4.975]:
        decor.box(m, 0, y - 0.091, h, width * 2, 0.124, 0.062, BRASS)
    for j in range(1, 12):
        a = j * pi / 12
        m.rail(
            [(r * cos(a), y - 0.08, z + r * sin(a)) for r in [0.55, 1.65]],
            0.023,
            BRASS,
            6,
        )
    place(m, sc.medallion, (0, y - 0.159, z), (0.828, 0.828, 0.66), pitch=pi / 2)


def _shell(m):
    _panels(m, -7, 7, BACK)
    _crown(m, 14, BACK)
    _lunette(m)
    for s in [-1, 1]:
        place(m, lambda p, side=s: _side(p, side), (0, 0, 0), yaw=-s * pi / 2)
        place(m, window, (s * 4.31, BACK - 0.06, 2.46), (1.74, 1.3, 1.88))
        _lantern(m, (s * 2.284, 7.448, 4.83))
        _lantern(m, (s * 6.11, 3.10, 3.08), -s * pi / 4)
        _lantern(m, (s * 6.91, -1.32, 2.934), -s * pi / 2)
        for y in [3.32, 6.815]:
            place(
                m,
                lambda p: hall._column(p, 0, 0),
                (s * 6.332, y, -hall.FLOOR * 3.121),
                (1.58, 1.58, 3.121),
            )
            decor.box(m, s * 6.332, y, 7.26, 0.88, 0.88, 0.52, IVORY)
            decor.box(m, s * 6.332, y, 7.13, 0.94, 0.94, 0.062, BRASS)
        decor.box(m, s * 6.332, 4.98, 7.49, 1.04, 4.44, 0.22, WALNUT)
    place(m, lambda p: _panels(p, -7, 7, 12), (0, 0, 0), yaw=pi)
    place(m, lambda p: _crown(p, 14, 12), (0, 0, 0), yaw=pi)
    decor.box(m, 0, -2.25, HEIGHT + 0.09, 14, 19.5, 0.18, IVORY)
    for axis in range(-2, 3):
        decor.box(m, axis * 2.8, -2.25, 7.51, 0.197, 19.5, 0.18, WALNUT)
    for axis in range(-2, 4):
        decor.box(m, 0, axis * 3.25 - 3.875, 7.485, 14, 0.203, 0.172, WALNUT)
    m.turn(
        (0, 2.8, 7.253),
        [(0, 0.231), (0.081, 0.63), (0.118, 0.76), (0.155, 1.32), (0.241, 1.37)],
        BRASS,
        48,
    )
    place(m, sc.chandelier, (0, 2.8, 5.31), (1.16, 1.16, 0.99))
    m.lamps.append((0, 2.8, 5.4))


def _staircase(m):
    for side in [-1, 1]:
        hall._flight(m, side)
        # Narrow gilt braid follows the edge of the runner over each nosing.
        for i in range(hall.STEPS):
            h = hall.FLOOR + (i + 1) * hall.RISE
            for edge in [-0.426, 0.426]:
                hall._wedge(
                    m,
                    side,
                    i - 0.083,
                    i + 0.998,
                    edge - 0.009,
                    edge + 0.009,
                    h - hall.RISE,
                    h + 0.013,
                    GILT,
                )
        # Layered marble skirting tucked against the inner stair drum.
        for height, radius, color in [(0.064, 0.04, SHADE), (0.117, 0.014, BRASS)]:
            m.rail(
                [
                    (*hall._arc(side, step, -0.671), hall.FLOOR + height)
                    for step in range(1, hall.STEPS + 1)
                ],
                radius,
                color,
            )
    hall._gallery(m)
    # Inlaid gallery fascia, following the chord between the two return flights.
    span, front = hall._arc(1, hall.STEPS, -0.607)
    for h in (0.061, 0.212):
        m.panel((0, front - 0.013, hall.LANDING - h), 2 * span, 0.033, 0.018, BRASS)
    for i in range(-4, 5):
        x = i * span / 4.6
        z = hall.LANDING - 0.137
        m.rail(
            [
                (
                    x + 0.104 * cos(j * pi / 2),
                    front - 0.017,
                    z + 0.057 * sin(j * pi / 2),
                )
                for j in range(5)
            ],
            0.009,
            GILT,
            5,
        )
    place(
        m,
        sc.medallion,
        (0, front - 0.037, hall.LANDING - 0.12),
        (0.33, 0.33, 0.31),
        pitch=pi / 2,
    )
    # Capitals engage the underside of the curved gallery.
    for s in [-1, 1]:
        place(
            m,
            lambda p: hall._column(p, 0, 0),
            (s * 0.865, 2.30, hall.FLOOR * (1 - 0.681)),
            (0.526, 0.526, 0.681),
        )


def _case(m, width, depth, height, hide):
    """Two-piece travelling case with corner guards, buckles and loop handle."""
    seam = height * 0.72
    m.panel((0, 0, seam / 2), width, depth, seam, hide, 0.034)
    m.panel((0, 0, seam), width + 0.006, depth + 0.006, 0.02, MAHOGANY)
    m.panel((0, 0, (height + seam) / 2), width, depth, height - seam, hide, 0.031)
    y = -depth / 2
    for s in (-1, 1):
        x = s * width * 0.31
        m.panel((x, 0, height / 2), 0.056, depth + 0.018, height + 0.008, MAHOGANY)
        m.panel((x, y - 0.012, seam), 0.068, 0.018, 0.07, GILT)
        m.panel((x, y - 0.024, seam), 0.04, 0.009, 0.027, WALNUT)
        for h in (0.031, height - 0.031):
            m.panel((s * (width / 2 - 0.038), y + 0.041, h), 0.083, 0.093, 0.062, BRASS)
        m.panel((s * 0.102, y - 0.009, seam - 0.041), 0.036, 0.032, 0.054, GILT)
    m.rail(
        [
            (x, y - d, seam - 0.041)
            for x, d in [(-0.102, 0.02), (-0.071, 0.064), (0.071, 0.064), (0.102, 0.02)]
        ],
        0.015,
        MAHOGANY,
    )


def _bentwood(m):
    # Splayed base and curved hooks of a coat tree.
    m.turn(
        (0, 0, 0.076),
        [
            (0, 0.075),
            (0.22, 0.065),
            (0.3, 0.039),
            (1.413, 0.032),
            (1.54, 0.067),
            (1.76, 0.028),
        ],
        WALNUT,
        16,
    )
    for z in (0.28, 0.41, 1.53, 1.663, 1.833):
        m.turn((0, 0, z), [(0, 0.064), (0.024, 0.071), (0.043, 0.051)], BRASS, 16)
    for i in range(6):
        a = tau * i / 6
        for profile in [
            [(0.031, 0.324), (0.174, 0.186), (0.308, 0.118), (0.32, 0.031)],
            [(0.032, 1.672), (0.085, 1.588), (0.202, 1.583), (0.272, 1.769)],
        ]:
            path = [(r * cos(a), r * sin(a), h) for r, h in profile]
            m.rail(path, 0.023, WALNUT)
            m.turn(path[-1], [(-0.031, 0.023), (0, 0.039), (0.028, 0.024)], GILT, 10)

    def fedora(p):
        p.turn(
            (0, 0, 0),
            [
                (0, 0.173),
                (0.016, 0.179),
                (0.021, 0.106),
                (0.118, 0.089),
                (0.132, 0.065),
                (0.117, 0.043),
            ],
            BLUE,
            28,
        )
        p.turn((0, 0, 0.026), [(0, 0.108), (0.031, 0.103)], BRASS)

    place(m, fedora, (0.136, -0.247, 1.767), (0.93, 1.09, 1), yaw=pi / 6, pitch=-0.66)


def build(walls, props):
    _shell(walls)
    # 18.4 cm risers. Leave clearance under the landing for the tall case clock.
    place(walls, _staircase, (0, 1.87, -hall.FLOOR * 1.56), (1.71, 1.69, 1.56))
    for s in [-1, 1]:
        place(
            props,
            lambda p: hall._shrub(p, 0),
            (s * 1.63, 2.49, -hall.FLOOR * 1.68),
            (1.59, 1.66, 1.68),
        )
    place(props, sc.clock, (0, 6.28, 0), (0.82, 0.82, 0.82))
    place(props, _bentwood, (-2.398, 2.4, 0))
    place(
        props,
        lambda p: _case(p, 0.897, 0.524, 0.388, "864227"),
        (2.312, 2.16, 0.004),
        yaw=-0.19,
    )
    place(
        props,
        lambda p: _case(p, 0.684, 0.388, 0.245, BLUE),
        (2.291, 2.16, 0.4),
        yaw=-0.06,
    )
    place(props, sc.fountain, (0, 2.55, 0), (0.81, 0.81, 0.68))
