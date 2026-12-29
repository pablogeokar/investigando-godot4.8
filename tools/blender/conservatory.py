"""Open-front winter garden. Blender Z up, entrance at negative Y."""

from math import atan2, cos, pi, sin, tau

from scenery import LIGHT

IRON = "223e33"
VERDIGRIS = "537862"
BRONZE = "ac7841"
WICKER = "855033"
CANE = "be8c55"
LINEN = "ebcea0"
FLOOR = 0.067
EAVES = 2.08
SPAN = 2.89
BACK = 2.39
RIDGE = 3.88
OCULUS = 1.03


def _lantern(m, x):
    y = BACK - 0.24
    m.lamps.append((x, y, 1.375))
    m.rail([(x, BACK, 1.56), (x, y, 1.56), (x, y, 1.45)], 0.024, BRONZE, 6)
    m.turn((x, y, 1.21), [(0, 0.025), (0.056, 0.093), (0.092, 0.10)], BRONZE, 8)
    m.turn((x, y, 1.29), [(0, 0.088), (0.166, 0.101)], LIGHT, 8)
    m.turn((x, y, 1.45), [(0, 0.117), (0.039, 0.11), (0.094, 0.045)], BRONZE, 8)
    for s in [-1, 1]:
        m.rail([(x + s * 0.071, y - 0.05, 1.29), (x + s * 0.084, y - 0.05, 1.457)], 0.01, BRONZE, 4)


def _walls(m):
    # Four leaded fanlights. Only the rear bays have opaque backing.
    for i in range(4):
        x = SPAN * (i - 1.5) / 2
        for k in range(4):
            u = x + (k - 1.5) * SPAN / 8
            for j in range(5):
                tint = ["464831", "5f6446", "80765b", "63644d"][(k + 2 * j + i) % 4]
                strip = [
                    m.point(
                        (u + v * SPAN / 16, BACK + 0.032, 0.27 + j * 0.37 + t * 0.37),
                        tint,
                        0.63 + 0.14 * t + 0.08 * j,
                    )
                    for v, t in [(-1, 0), (1, 0), (1, 1), (-1, 1)]
                ]
                m.face(strip, tint)
        arch = [
            (x + 0.67 * cos(j * pi / 16), BACK - 0.033, 1.417 + 0.576 * sin(j * pi / 16))
            for j in range(17)
        ]
        m.rail(arch, 0.038, VERDIGRIS, 6)
        for j in [4, 8, 12]:
            m.rail([(x, BACK - 0.033, 1.417), arch[j]], 0.017, IRON, 5)
            m.rail([(arch[j][0], BACK, 0.26), (arch[j][0], BACK, 1.43)], 0.019, IRON, 5)
        _lantern(m, x)
    for i in range(5):
        x = SPAN * (i - 2) / 2
        m.turn((x, BACK, 0), [(0, 0.083), (1.96, 0.058), (EAVES, 0.097)], IRON, 8)
    for z, r in [(0.67, 0.019), (1.04, 0.019), (1.42, 0.04), (EAVES, 0.068)]:
        m.rail([(-SPAN, BACK, z), (SPAN, BACK, z)], r, IRON, 6)
    m.panel((0, BACK, 0.187), 5.94, 0.17, 0.37, IRON)
    for s in [-1, 1]:
        x = s * SPAN
        m.panel((x, 0, 0.172), 0.165, 4.84, 0.35, IRON)
        for z, r in [(0.35, 0.048), (0.98, 0.019), (1.42, 0.026), (EAVES, 0.062)]:
            m.rail([(x, -BACK, z), (x, BACK, z)], r, VERDIGRIS, 6)
        for j in range(4):
            y = (j - 2) * BACK / 2
            m.turn(
                (x, y, FLOOR),
                [(0, 0.092), (0.31, 0.091), (0.38, 0.052), (1.86, 0.051), (2.02, 0.088)],
                IRON,
                8,
            )
            arch = [
                (x, y + BACK / 4 + 0.54 * cos(k * pi / 12), 1.42 + 0.563 * sin(k * pi / 12))
                for k in range(13)
            ]
            m.rail(arch, 0.031, VERDIGRIS, 6)
    # Split the low front grille around the playable doorway, centred at x=-0.5.
    for a, b in [(-SPAN, -1.04), (0.04, SPAN)]:
        m.panel(((a + b) / 2, -BACK, 0.132), b - a, 0.16, 0.234, IRON)
        m.panel(((a + b) / 2, -BACK, 0.353), b - a, 0.188, 0.07, VERDIGRIS)
        n = round((b - a) * 4.5)
        for i in range(n):
            x = a + (b - a) * i / n
            for h in [0.085, 0.315]:
                m.rail(
                    [(x, -BACK - 0.082, h), (x + (b - a) / n, -BACK - 0.082, 0.4 - h)],
                    0.016,
                    VERDIGRIS,
                    4,
                )


def _eave(side, t, v):
    u = sin(pi * t / 2)
    x = 1.39 + 1.5 * u
    front = -0.32 - 2.07 * u * u
    return (side * x, front + (BACK - front) * v, EAVES + (RIDGE - EAVES) * cos(pi * t / 2))


def _skylight_rib(j):
    a = j * tau / 24
    depth = 1.36 if sin(a) > 0 else 1.35
    r = 1 / max(abs(cos(a)) / 1.39, abs(sin(a)) / depth)
    x, y = r * cos(a), r * sin(a)
    if j % 6 == 3:
        x = 1.39 if x > 0 else -1.39
        y = depth if y > 0 else -depth
    return [(x, OCULUS + y, RIDGE), (0.68 * cos(a), OCULUS + 0.68 * sin(a), RIDGE + 0.085)]


def _dome(i, k):
    a = i * tau / 18
    return (
        0.646 * cos(a) * cos(k * pi / 16),
        OCULUS + 0.646 * sin(a) * cos(k * pi / 16),
        RIDGE + 0.18 + 0.429 * sin(k * pi / 16),
    )


def glazing(m):
    """Outward-facing panes following the actual rafters, excluding the cutaway front."""
    for side in [-1, 1]:
        prev = None
        for j in range(7):
            row = [m.point(_eave(side, i / 12, j / 6), VERDIGRIS) for i in range(13)]
            if side < 0:
                row.reverse()
            if prev:
                m.strip(prev, row, VERDIGRIS, False)
            prev = row
    outer, inner = zip(*(_skylight_rib(j) for j in range(24)))
    m.strip(
        [m.point(p, VERDIGRIS) for p in outer], [m.point(p, VERDIGRIS) for p in inner], VERDIGRIS
    )
    prev = None
    for k in range(8):
        ring = [m.point(_dome(i, k), VERDIGRIS) for i in range(18)]
        if prev:
            m.strip(prev, ring, VERDIGRIS)
        prev = ring
    # The cap stone overlaps the last ring. A fan avoids a singular ring at the pole.
    tip = m.point(_dome(0, 8), VERDIGRIS)
    for i in range(18):
        m.face((prev[i - 1], prev[i], tip), VERDIGRIS)


def _canopy(m):
    # Quarter-ellipse shoulders, swept back towards the central skylight.
    for s in [-1, 1]:
        for j in range(7):
            m.rail(
                [_eave(s, i / 12, j / 6) for i in range(13)],
                0.054 if j in (0, 6) else 0.024,
                IRON if j in (0, 6) else VERDIGRIS,
                6,
            )
        for i in range(1, 5):
            m.rail([_eave(s, i / 5, 0), _eave(s, i / 5, 1)], 0.024, VERDIGRIS, 6)
    for y in [-0.32, BACK]:
        m.rail([(-1.39, y, RIDGE), (1.39, y, RIDGE)], 0.052, IRON, 6)
    # Radial ribs between a circular lantern and its square cornice.
    for j in range(24):
        m.rail(_skylight_rib(j), 0.022, VERDIGRIS, 6)
    m.turn(
        (0, OCULUS, RIDGE),
        [(0.029, 0.68), (0.082, 0.712), (0.17, 0.696), (0.19, 0.646)],
        IRON,
        36,
        caps=False,
    )
    m.turn((0, OCULUS, RIDGE), [(0.14, 0.709), (0.16, 0.709)], VERDIGRIS, 36, caps=False)
    for i in range(18):
        m.rail([_dome(i, k) for k in range(9)], 0.022, VERDIGRIS, 5)
    m.turn(
        (0, OCULUS, RIDGE + 0.565),
        [
            (0, 0.144),
            (0.057, 0.117),
            (0.107, 0.048),
            (0.145, 0.079),
            (0.212, 0.043),
            (0.241, 0.03),
            (0.268, 0.064),
            (0.321, 0.043),
            (0.398, 0.012),
        ],
        VERDIGRIS,
        12,
    )


def _chair(m, x, y):
    # Rounded cane backs with an inset linen cushion and piping.
    start = len(m.xyz)
    m.panel((0, 0, 0.181), 0.591, 0.58, 0.233, WICKER, 0.046)
    m.panel((0, -0.045, 0.314), 0.508, 0.455, 0.117, LINEN, 0.046)
    for s in [-1, 1]:
        m.panel((s * 0.27, -0.012, 0.387), 0.09, 0.55, 0.262, WICKER, 0.031)
        m.rail(
            [(s * 0.269, -0.267, 0.508), (s * 0.269, 0.17, 0.508), (s * 0.269, 0.194, 0.603)],
            0.043,
            CANE,
        )
    for r, h, c in [(0.316, 0.62, WICKER), (0.241, 0.57, LINEN)]:
        arcs = []
        for j in range(13):
            a = j * pi / 12
            u = r * cos(a)
            z = h + r * 0.82 * sin(a)
            v = (0.18 if c == WICKER else 0.143) - 0.063 * cos(a) ** 2
            arcs.append((u, v, z))
        m.rail(arcs, 0.045 if c == WICKER else 0.023, CANE, 6)
        prev = None
        for u, v, z in arcs:
            ring = [
                m.point((u, v + d, w), c) for d, w in [(0, 0.24), (0.112, 0.24), (0.112, z), (0, z)]
            ]
            if prev:
                m.strip(ring, prev, c)
            prev = ring
    a = atan2(-x, y)
    for i in range(start, len(m.xyz)):
        u, v, z = m.xyz[i]
        m.xyz[i] = (x + u * cos(a) - v * sin(a), y + u * sin(a) + v * cos(a), FLOOR + z)


def _palm(m, x, y, height, phase):
    m.turn(
        (x, y, FLOOR),
        [(0, 0.145), (0.051, 0.159), (0.26, 0.21), (0.283, 0.232), (0.321, 0.232), (0.347, 0.195)],
        WICKER,
        12,
    )
    m.turn((x, y, FLOOR + 0.28), [(0, 0.235), (0.031, 0.235)], CANE, 12)
    m.turn((x, y, FLOOR + 0.31), [(0, 0.061), (0.23 * height, 0.027)], "53512a", 8)
    for j in range(21):
        a = phase + 2.4 * j
        spread = (0.347 + 0.12 * height) * (1 - j / 33)
        rise = height * (0.30 + j * 0.038)
        bend = height * (0.36 - j * 0.013)
        c = ["42713b", "78963d", "31582a", "617638", "788a51"][j % 5]
        start = 0.38 + 0.16 * height
        prev = underside = None
        for k in range(6):
            t = k / 5
            w = 0.002 + 0.117 * sin(t * pi) ** 0.76
            center = (
                x + spread * t * cos(a),
                y + spread * t * sin(a),
                start + t * rise + bend * sin(pi * t),
            )
            row = [
                m.point(
                    (
                        center[0] - s * w * sin(a),
                        center[1] + s * w * cos(a),
                        center[2] + abs(s) * w * 0.438,
                    ),
                    c,
                    (0.84 + 0.21 * s) * (0.59 + 0.53 * t),
                )
                for s in (-1, 0, 1)
            ]
            bottom = [m.point((u, v, z - 0.002), c, 0.58) for u, v, z in (m.xyz[p] for p in row)]
            if prev:
                m.strip(row, prev, c, False)
                m.strip(underside, bottom, c, False)
            prev, underside = row, bottom


def build(m):
    m.lamps = []
    _walls(m)
    _canopy(m)
    for side in [-1, 1]:
        _chair(m, side * 2.022, 1.038)
        _chair(m, side * 2.15, -0.818)
        for i, (x, y, h) in enumerate(
            [
                (2.43, 1.875, 1.51),
                (0.97, 2.008, 0.929),
                (2.55, 0.114, 1.09),
                (2.472, -1.699, 0.91),
                (2.115, -2.023, 0.36),
            ]
        ):
            _palm(m, side * x, y, h, side + i)
