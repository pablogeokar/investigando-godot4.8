"""Central hall miniature, in local Blender coordinates with the entrance facing -Y."""

from math import cos, sin, tau

from scenery import clock

FLOOR = 0.067
STONE = "b6a082"
IVORY = "dac5a7"
SHADE = "7d6750"
WALNUT = "582e20"
MAHOGANY = "361d19"
BRASS = "b07a3c"
GILT = "dcac64"
RUNNER = "8b1c2a"
BORDER = "521722"
STEPS = 15
RISE = 1.77 / STEPS
LANDING = FLOOR + STEPS * RISE
RADIUS = 3.75
SWEEP = 0.825


def _cornice(m, x, y, level, width, depth):
    for z, extra, height, color in [
        (0, 0.085, 0.079, SHADE),
        (0.062, 0.148, 0.069, IVORY),
        (0.122, 0.16, 0.068, WALNUT),
    ]:
        m.panel((x, y, level + z), width + extra, depth + extra, height, color)


def _walls(m):
    m.panel((0, -3.39, 0.201), 7.96, 0.18, 0.364, STONE)
    m.panel((0, -3.39, 0.388), 7.99, 0.211, 0.091, WALNUT)
    m.panel((0, 3.32, 1.24), 7.82, 0.189, 2.46, STONE)
    _cornice(m, 0, 3.32, 2.421, 7.82, 0.189)
    for h, col in [(0.22, SHADE), (0.37, IVORY), (1.71, SHADE), (2.13, IVORY)]:
        m.panel((0, 3.202, h), 7.74, 0.096, 0.078, col)
    for s in [-1, 1]:
        x = s * 3.823
        for front in [-1, 1]:
            y = front * 1.982
            height = 2.46 if front == 1 else 0.84
            m.panel((x, y, height / 2), 0.183, 2.715, height, STONE)
            _cornice(m, x, y, height - 0.039, 0.183, 2.715)
            m.panel((x - s * 0.117, y, 0.176), 0.061, 2.705, 0.182, SHADE)
            m.panel((x - s * 0.117, y, 0.28), 0.071, 2.705, 0.058, IVORY)
        for j in range(3):
            y = 1.022 + j * 0.849
            m.panel((3.726 * s, y, 1.38), 0.037, 0.734, 1.74, SHADE)
            m.panel((3.704 * s, y, 1.38), 0.027, 0.665, 1.659, IVORY)


def _column(m, x, y):
    m.panel((x, y, FLOOR + 0.097), 0.62, 0.62, 0.194, SHADE)
    m.turn(
        (x, y, FLOOR),
        [(0.186, 0.302), (0.241, 0.302), (0.25, 0.271), (0.32, 0.239), (0.372, 0.22)],
        IVORY,
    )
    m.turn(
        (x, y, FLOOR),
        [(0.324, 0.211), (0.398, 0.203), (1.793, 0.179), (1.881, 0.195)],
        STONE,
        48,
        0.079,
    )
    for z in [0.334, 1.849]:
        m.turn((x, y, FLOOR + z), [(0, 0.228), (0.047, 0.228)], BRASS)
    m.turn(
        (x, y, FLOOR + 1.89),
        [(0, 0.187), (0.039, 0.222), (0.073, 0.21), (0.177, 0.27), (0.205, 0.28)],
        IVORY,
    )
    m.panel((x, y, FLOOR + 2.111), 0.554, 0.554, 0.067, SHADE)
    m.panel((x, y, FLOOR + 2.198), 0.593, 0.593, 0.112, IVORY, 0.025)


def _arc(side, step, offset):
    a = step * SWEEP / STEPS
    r = RADIUS + offset
    return side * (r * cos(a) - 1.172), r * sin(a) - 0.2


def _wedge(m, side, start, end, inner, outer, low, high, color):
    """Planar top and bottom of an annular sector, with the visible riser."""
    corners = [
        _arc(side, start, inner),
        _arc(side, start, outer),
        _arc(side, end, outer),
        _arc(side, end, inner),
    ]
    if side < 0:
        corners.reverse()
    _prism(m, corners, low, high, color)


def _prism(m, corners, low, high, color):
    bottom = [m.point((*p, low), color, 0.72) for p in corners]
    top = [m.point((*p, high), color) for p in corners]
    m.face(bottom[::-1], color)
    m.strip(bottom, top, color)
    m.face(top, color)


def _baluster(m, x, y, z, height):
    m.turn(
        (x, y, z),
        [
            (0, 0.045),
            (0.084, 0.043),
            (0.152, 0.027),
            (0.227, 0.043),
            (height - 0.106, 0.022),
            (height - 0.068, 0.043),
            (height, 0.043),
        ],
        WALNUT,
        8,
    )


def _newel(m, x, y, z):
    m.panel((x, y, z + 0.307), 0.159, 0.159, 0.614, MAHOGANY)
    for h in [0.114, 0.534]:
        m.panel((x, y, z + h), 0.187, 0.187, 0.043, BRASS)
    m.turn(
        (x, y, z + 0.612),
        [(0, 0.062), (0.058, 0.091), (0.104, 0.078), (0.141, 0.027)],
        GILT,
        12,
    )


def _flight(m, side):
    for i in range(STEPS):
        z = FLOOR + (i + 1) * RISE
        # The vertical stonework meets the floor on the outside of each stair.
        _wedge(m, side, i, i + 1, -0.669, 0.669, FLOOR, z - 0.037, STONE)
        _wedge(m, side, i - 0.045, i + 1, -0.689, 0.689, z - 0.041, z, WALNUT)
        for a, b, col in [(-0.439, 0.439, RUNNER), (-0.49, -0.439, BORDER), (0.439, 0.49, BORDER)]:
            _wedge(m, side, i - 0.081, i + 1, a, b, z - RISE, z + 0.011, col)
        m.rail(
            [(*_arc(side, i + 0.865, r), z + 0.021) for r in [-0.535, 0.535]],
            0.0125,
            BRASS,
            6,
        )
    for edge in [-0.607, 0.607]:
        for i in range(STEPS):
            x, y = _arc(side, i + 0.5, edge)
            _baluster(m, x, y, FLOOR + (i + 1) * RISE, 0.525)
        for h, rad, col in [(0.108, 0.049, MAHOGANY), (0.587, 0.056, MAHOGANY)]:
            m.rail(
                [(*_arc(side, i, edge), FLOOR + i * RISE + h) for i in range(STEPS + 1)],
                rad,
                col,
                9,
            )
        for i in [0, STEPS]:
            _newel(m, *_arc(side, i, edge), FLOOR + i * RISE)


def _gallery(m):
    x, y = _arc(1, STEPS, -0.607)
    # The bridge front joins the inner handrails at their exact upper endpoints.
    back = 3.24
    outer, top = _arc(1, STEPS, 0.669)
    outline = [
        (-x, y),
        (x, y),
        (outer, top),
        (outer, back),
        (-outer, back),
        (-outer, top),
    ]
    _prism(m, outline, LANDING - 0.239, LANDING - 0.044, WALNUT)
    _prism(m, outline, LANDING - 0.044, LANDING, STONE)
    for side in [-1, 1]:
        end, last = _arc(side, STEPS, 0.607)
        m.rail([(end, last, LANDING + 0.587), (end, back, LANDING + 0.587)], 0.054, MAHOGANY)
    for j in range(1, 12):
        _baluster(m, x * (j - 6) / 6, y, LANDING, 0.587)
    for h in [0.04, 0.59]:
        m.panel((0, y, LANDING + h), 2 * x + 0.08, 0.135, 0.082, MAHOGANY)


def _shrub(m, x):
    y = 1.128
    m.turn(
        (x, y, FLOOR),
        [(0, 0.254), (0.041, 0.265), (0.136, 0.137), (0.294, 0.24), (0.413, 0.24)],
        SHADE,
        16,
    )
    m.turn((x, y, FLOOR + 0.374), [(0, 0.27), (0.058, 0.27)], BRASS, 16)
    m.rail([(x, y, 0.45), (x, y, 1.055)], 0.051, WALNUT)
    for j in range(23):
        a = j * tau * 0.382
        t = j / 22
        length = 0.46 - 0.191 * t
        base = 0.531 + 0.546 * t
        col = ["456231", "5a762f", "294f26", "344e22"][j % 4]
        points = [
            m.point((x + u * cos(a) - v * sin(a), y + u * sin(a) + v * cos(a), base + z), col, k)
            for u, v, z, k in [
                (0, 0, 0, 0.61),
                (length * 0.6, -0.137, 0.122, 0.79),
                (length, 0, 0.084 + t * 0.134, 1.04),
                (length * 0.6, 0.137, 0.122, 0.76),
                (length * 0.6, 0, 0.19, 1.16),
            ]
        ]
        for i in range(4):
            m.face((points[i], points[(i + 1) % 4], points[4]), col)
        m.face(points[:4][::-1], col)


def build(m):
    _walls(m)
    for side in [-1, 1]:
        for y in [-2.936, 2.897]:
            _column(m, side * 3.38, y)
        _flight(m, side)
        _shrub(m, side * 1.039)
    _gallery(m)
    first = len(m.xyz)
    clock(m)
    scale = 0.82 * 0.58  # Same tall case clock and pawn scale as the full hall.
    for i in range(first, len(m.xyz)):
        x, y, z = m.xyz[i]
        m.xyz[i] = (scale * x, 1.508 + scale * y, FLOOR + scale * z)
