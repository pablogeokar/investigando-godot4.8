"""Full-size elevations for the enclosed rooms, matched to the board's woodwork.

Z up, +Y towards the mantelpiece. The opening is on the west wall. All
positions in m.lamps follow their individual sconces through both transforms.
"""

from contextlib import contextmanager
from math import cos, pi, sin

import mansion_walls as mw
from mansion_walls import BRASS, GILT, IVORY, OAK, PLASTER, STONE, TRIM, WALNUT, box

BACK = 7.5
FRONT = -12.0
HEIGHT = 7.6
HALF = 7.0
DOOR = (1.03, 2.67)
FINISHES = {
    "salao_de_festas": (PLASTER, "bb966c"),
    "sala_de_musica": ("805137", WALNUT),
    "sala_de_jantar": ("dbbb92", "603327"),
    "cozinha": ("d9c7a6", OAK),
    "adega": ("783927", "553424"),
    "quarto_principal": ("deb993", "622f22"),
    "escritorio": ("63523c", "492920"),
    "biblioteca": ("704338", WALNUT),
}


@contextmanager
def _place(m, x, y, z, sx, sy, sz, side=0):
    """Fit an existing miniature relief, optionally rotating it onto a side wall."""

    def transform(point):
        u, v, h = point
        u, v, h = x + u * sx, y + v * sy, z + h * sz
        if side:
            return (side * v, -side * u, h)
        return (u, v, h)

    start, lamp = len(m.xyz), len(m.lamps)
    yield
    m.xyz[start:] = map(transform, m.xyz[start:])
    m.lamps[lamp:] = map(transform, m.lamps[lamp:])


def _base(m, name, l, r, y):
    """Wainscot and dado stops end flush at the two jambs."""
    if name == "adega":
        with _place(m, 0, y + 0.223, 0, 1.61, 1.30, 1.5):
            mw.masonry(m, l / 1.61, r / 1.61, 0, HEIGHT / 1.5)
        return
    plaster, wood = FINISHES[name]
    with _place(m, 0, y + 0.199, 0, 1.68, 1.30, 1.77):
        mw.paneling(m, l / 1.68, r / 1.68, 0, HEIGHT / 1.77, plaster, wood)
    x = (l + r) / 2
    for height, d, h, c in [
        (0.079, 0.097, 0.15, wood),
        (0.184, 0.09, 0.032, BRASS),
        (1.19, 0.133, 0.032, GILT),
        (1.37, 0.151, 0.049, wood),
    ]:
        box(m, x, y - d / 2, height, r - l, d, h, c)


def _frieze(m, name, l, r, y):
    """Deep coved cornice, silk frieze and gilt lozenges."""
    _, wood = FINISHES[name]
    width = r - l
    x = (l + r) / 2
    if name == "adega":
        box(m, x, y - 0.078, 3.78, width, 0.16, 0.197, "734128")
        return
    textile = {
        "salao_de_festas": "b49161",
        "cozinha": "4e6559",
        "escritorio": "355144",
        "biblioteca": "483324",
        "sala_de_musica": "763137",
    }.get(name, "77352f")
    for h, d, height, c in [
        (5.28, 0.11, 0.102, wood),
        (5.37, 0.137, 0.075, GILT),
        (5.74, 0.055, 0.72, textile),
        (6.11, 0.105, 0.057, GILT),
        (6.21, 0.145, 0.119, wood),
        (6.31, 0.173, 0.082, TRIM),
        (7.11, 0.172, 0.109, wood),
        (7.19, 0.22, 0.055, GILT),
        (7.29, 0.255, 0.154, wood),
        (7.42, 0.379, 0.147, STONE),
        (7.54, 0.425, 0.123, wood),
    ]:
        box(m, x, y - d / 2, h, width, d, height, c)
    n = round(width / 0.69)
    for i in range(n):
        u = l + (i + 0.5) * width / n
        for radius, offset, col in [
            (0.268, 0.061, BRASS),
            (0.227, 0.067, textile),
            (0.095, 0.076, GILT),
        ]:
            seq = [
                (u, y - offset, 5.74 - radius),
                (u + radius * 1.32, y - offset, 5.74),
                (u, y - offset, 5.74 + radius),
                (u - radius * 1.32, y - offset, 5.74),
            ]
            m.face([m.point(p, col) for p in seq], col)
        box(m, u, y - 0.125, 6.99, 0.21, 0.219, 0.153, wood)


def _pilaster(m, x, y, name):
    _, wood = FINISHES[name]
    box(m, x, y - 0.1, 3.57, 0.312, 0.196, 7.14, wood)
    for i in [-1, 0, 1]:
        box(m, x + i * 0.084, y - 0.203, 3.35, 0.027, 0.025, 3.43, TRIM)
    for z, w, d, h, c in [
        (0.275, 0.439, 0.274, 0.55, wood),
        (0.54, 0.465, 0.288, 0.093, TRIM),
        (1.388, 0.404, 0.24, 0.107, GILT),
        (5.19, 0.424, 0.25, 0.091, GILT),
        (5.41, 0.513, 0.31, 0.34, wood),
        (5.64, 0.582, 0.35, 0.121, STONE),
        (7, 0.51, 0.3, 0.164, BRASS),
    ]:
        box(m, x, y - d / 2, z, w, d, h, c)


def _side(m, name, side):
    # In this frame the tangent is +Y along the left wall, -Y along the right.
    l, r = (FRONT, BACK) if side == -1 else (-BACK, -FRONT)
    with _place(m, 0, 0, 0, 1, 1, 1, side):
        y = HALF
        if side == -1:
            a, b = DOOR
            _base(m, name, l, a, y)
            _base(m, name, b, r, y)
            height = HEIGHT - 3.10
            if name == "adega":
                with _place(m, 0, y + 0.223, 3.1, 1, 1.30, 1):
                    mw.masonry(m, a, b, 0, height)
            else:
                box(m, 1.85, y + 0.093, 3.1 + height / 2, b - a, 0.19, height, FINISHES[name][0])
                with _place(m, 1.85, y - 0.015, 4.21, 1.12, 1, 1.15):
                    mw.art(m, 0, 0, 0, 1.29, 1.03, False)
        else:
            _base(m, name, l, r, y)
        _frieze(m, name, l, r, y)
        if name == "adega":
            for u in [-4.4, 4.9]:
                with _place(m, -side * u, y - 0.047, 2.86, 1.51, 1.46, 1.64):
                    mw.sconce(m, 0, 0, 0)
            return
        for i in [-10.97, -7.37, -3.77, -0.17, 3.54, 6.985]:
            _pilaster(m, -side * i, y, name)
        for i, u in enumerate([-9.17, -5.57, -1.97, 1.76, 5.26]):
            if side < 0 and i == 3:
                continue
            x = -side * u
            if name == "biblioteca" and i in [1, 2, 4]:
                with _place(m, x, y + 0.25, 0, 1.45, 1.37, 1.64):
                    mw.library(m, -1.025, 1.025, 0, 3.12)
                continue
            if i in [1, 4] or (i == 2 and name in ("salao_de_festas", "cozinha")):
                with _place(m, x, y - 0.08, 0, 1.47, 1.36, 2.305):
                    mw.casement(m, 0, 0)
            else:
                with _place(m, x, y - 0.055, 3.38, 1.5, 1.26, 1.86):
                    if i == 3:
                        _portrait(m, 0, 0, 0, 1.31, 1.398, 1)
                    else:
                        mw.art(m, 0, 0, 0, 1.375, 1.332, False)
        for u in [-3.77, 3.54]:
            with _place(m, -side * u, y - 0.23, 2.83, 1.45, 1.32, 1.7):
                mw.sconce(m, 0, 0, 0)


def _books(m, x1, x2, h):
    with _place(m, x1, BACK + 0.222, 0, 1.48, 1.52, 1.63):
        mw.library(m, 0, (x2 - x1) / 1.48, 0, h / 1.63)
    for z, d, height, col in [
        (0.138, 0.68, 0.18, OAK),
        (h - 0.084, 0.712, 0.184, WALNUT),
        (h + 0.042, 0.761, 0.11, TRIM),
        (h + 0.12, 0.78, 0.06, BRASS),
    ]:
        box(m, (x1 + x2) / 2, BACK - d / 2, z, x2 - x1 + 0.158, d, height, col)


def _pantry(m):
    # Pale ceramic backsplash and a painted border above the crockery.
    for i in range(-17, 17):
        for j in range(9):
            x, z = 0.398 * (i + 0.5), 1.2 + 0.398 * j
            pigment = ["c7baa0", "e3d7b8", "ded0b1"][(i * j + 3 * j + i) % 3]
            box(m, x, BACK - 0.029, z, 0.387, 0.063, 0.388, pigment)
            if j == 7:
                points = [
                    (x + 0.147 * cos(a * pi / 2), BACK - 0.068, z + 0.147 * sin(a * pi / 2))
                    for a in range(4)
                ]
                m.face([m.point(p, "536760") for p in points], "536760")
    with _place(m, 0, 7.62, -0.062, 1.75, 1.199, 1.102):
        mw.rear_decor(m, "cozinha", 0)
    for s in [-1, 1]:
        with _place(m, 4.47 * s, BACK - 0.06, 3.24, 1.73, 1.47, 1.96):
            mw.sconce(m, 0, 0, 0)
        box(m, 4.34 * s, BACK - 0.147, 4.76, 3.881, 0.32, 0.155, OAK)
        for i in range(4):
            x = (3.08 + 0.833 * i) * s
            for r, d, col in [
                (0.671, 0.08, STONE),
                (0.605, 0.092, IVORY),
                (0.46, 0.104, "657565"),
                (0.378, 0.116, IVORY),
            ]:
                mw.oval(m, x, BACK - d, 4.434, r, r, col)


def _portrait(m, x, y, z, w, h, variant):
    """Vary the miniature silhouettes with a period hairline, cravat or pearl collar."""
    mw.art(m, x, y, z, w, h, True)

    def detail(u, v, a, b, c, layer=0):
        mw.oval(m, x + w * u, y - 0.12 - 0.005 * layer, z + h * v, a * w, b * h, c)

    hair = ("301d17", "65402c", "887567")[variant]
    for side in [-1, 1]:
        detail(0.117 * side, 0.08, 0.065, 0.131, hair)
        detail(0.081 * side, 0.173, 0.174, 0.098, hair)
        detail(-0.024 + 0.052 * side, 0.106, 0.027, 0.013, mw.INK, 1)
        detail(-0.024 + 0.052 * side, 0.134, 0.049, 0.012, hair, 1)
        if variant == 0:
            detail(0.117 * side, 0.021, 0.027, 0.043, GILT, 1)
        else:
            detail(0.042 * side, -0.086, 0.105, 0.064, mw.SILK, 1)
    detail(-0.027, 0.024, 0.079, 0.024, "773829", 1)
    if variant == 0:
        detail(0.013, 0.229, 0.189, 0.083, hair)
        for j in range(-4, 5):
            detail(j * 0.029, -0.112 + 0.003 * j * j, 0.019, 0.021, IVORY, 2)
    elif variant == 1:
        detail(-0.027, 0.044, 0.142, 0.037, hair, 2)
        detail(0, -0.091, 0.046, 0.044, GILT, 2)
    else:
        detail(-0.024, -0.009, 0.13, 0.082, hair, 2)
        detail(-0.028, 0.025, 0.06, 0.012, mw.INK, 3)


def _buffet(m):
    # The bottles on the sideboard share the satinwood top at 1.16 m.
    box(m, 0, 7.131, 0.575, 8.9, 0.604, 1.066, OAK)
    box(m, 0, 7.086, 0.098, 9.007, 0.681, 0.18, WALNUT)
    for j in range(-2, 3):
        x = j * 1.75
        for i, col in enumerate([WALNUT, TRIM, GILT, OAK]):
            box(m, x, 6.824 - i * 0.032, 0.624, 1.69 - 0.137 * i, 0.039, 0.871 - 0.088 * i, col)
        box(m, x, 6.701, 0.883, 0.127, 0.122, 0.071, BRASS)
    box(m, 0, 7.058, 1.082, 9.14, 0.81, 0.052, BRASS)
    box(m, 0, 7.058, 1.133, 9.243, 0.837, 0.054, TRIM)
    for i in range(-1, 2):
        _portrait(m, i * 3.029, BACK - 0.077, 2.967, 1.856, 2.252, i + 1)
    for x in [-4.572, -1.534, 1.534, 4.572]:
        with _place(m, x, BACK - 0.067, 2.71, 1.64, 1.448, 1.838):
            mw.sconce(m, 0, 0, 0)


def _back(m, name):
    _base(m, name, -HALF, HALF, BACK)
    _frieze(m, name, -HALF, HALF, BACK)
    if name == "adega":
        with _place(m, 0, 7.718, -0.117, 2.22, 1.553, 2.12):
            mw.rear_decor(m, name, 0)
        return
    if name == "cozinha":
        _pantry(m)
    elif name == "biblioteca":
        with _place(m, -4.18, BACK - 0.021, -0.124, 1.75, 1.69, 1.905):
            mw.fireplace(m, 0, 0)
        _books(m, -6.73, -5.831, 4.976)
        _books(m, -2.524, 6.745, 4.976)
    elif name == "escritorio":
        _books(m, -6.512, -2.92, 3.227)
        _books(m, 2.92, 6.512, 3.227)
        for s in [-1, 1]:
            with _place(m, s * 4.713, BACK - 0.058, 4.327, 1.739, 1, 1.373):
                mw.art(m, 0, 0, 0, 1.42, 0.956, False)
            with _place(m, s * 2.111, BACK - 0.09, 2.875, 1.754, 1.55, 1.894):
                mw.sconce(m, 0, 0, 0)
        with _place(m, 0, BACK - 0.056, 3.216, 2.242, 1, 2.319):
            _portrait(m, 0, 0, 0, 1.31, 1.435, 2)
    elif name == "sala_de_jantar":
        _buffet(m)
    elif name == "quarto_principal":
        for side in [-1, 1]:
            _portrait(m, side * 4.374, BACK - 0.084, 3.264, 1.852, 2.364, int(side > 0))
            with _place(m, side * 5.72, BACK - 0.077, 3.132, 1.714, 1.52, 1.958):
                mw.sconce(m, 0, 0, 0)
    else:
        for s in [-1, 1]:
            with _place(m, 3.995 * s, BACK - 0.08, 0, 1.82, 1.443, 2.287):
                mw.casement(m, 0, 0)
            for x in [1.795, 6.089]:
                with _place(m, x * s, BACK - 0.048, 3.083, 1.619, 1.45, 1.732):
                    mw.sconce(m, 0, 0, 0)
        if name == "sala_de_musica":
            with _place(m, 0, BACK - 0.021, -0.124, 1.75, 1.69, 1.905):
                mw.fireplace(m, 0, 0)
        else:
            with _place(m, 0, BACK - 0.06, 3.222, 2.07, 1.186, 2.151):
                _portrait(m, 0, 0, -0.26, 1.176, 1.232, 0)
    for s in [-1, 1]:
        _pilaster(m, s * 6.82, BACK, name)


def _chandelier(m):
    # Hang the cutaway's ten-arm chandelier from an embossed ceiling rose.
    with _place(m, 0, 4.2, 1.31, 1.79, 1.79, 1.68):
        mw.chandelier(m, 1.063)
        # Carry the miniature's bifurcating wall bracket back to a pair of rosettes.
        for side in [-1, 1]:
            x = side * 0.37
            m.rail([(x, 1.063, 2.203), (x, 1.372, 2.116), (x, 1.832, 2.116)], 0.034, BRASS)
            box(m, x, 1.828, 2.116, 0.142, 0.049, 0.21, GILT)
    m.turn(
        (0, 4.2, 5.88),
        [(0, 0.072), (0.09, 0.092), (0.14, 0.046), (1.345, 0.046), (1.445, 0.155), (1.55, 0.248)],
        GILT,
        20,
    )
    m.turn(
        (0, 4.2, 7.371),
        [
            (0, 0.258),
            (0.033, 0.512),
            (0.083, 0.566),
            (0.11, 0.815),
            (0.159, 0.871),
            (0.187, 0.86),
            (0.239, 1.019),
        ],
        STONE,
        48,
        0.044,
    )
    m.lamps.append((0, 4.2, 4.35))


def _ceiling(m, name):
    plaster, wood = FINISHES[name]
    box(m, 0, -2.25, HEIGHT + 0.099, 14.4, 0.2 + BACK - FRONT, 0.2, plaster)
    for x in [-5.388, -2.696, 0, 2.696, 5.388]:
        for d, w, h, c in [
            (0.042, 0.308, 0.099, TRIM),
            (0.127, 0.194, 0.114, wood),
            (0.19, 0.047, 0.023, BRASS),
        ]:
            box(m, x, -2.25, HEIGHT - d, w, BACK - FRONT, h, c)
    for y in [-10, -7, -4, -1, 2, 5]:
        box(m, 0, y, HEIGHT - 0.105, 14, 0.201, 0.256, wood)
        box(m, 0, y, HEIGHT - 0.243, 14, 0.062, 0.035, BRASS)
    if name in ("salao_de_festas", "sala_de_jantar"):
        _chandelier(m)


def _vault(m):
    """Stone vault with reinforced transverse ribs, tangent to each brick pier."""

    def point(angle, y, offset):
        return ((7.065 - offset) * cos(angle), y, 3.96 + (3.706 - offset) * sin(angle))

    for i in range(38):
        a, b = pi * i / 38, pi * (i + 1) / 38
        c = ["693e31", "67392a", "774938"][i % 3]
        m.face(
            [m.point(point(t, y, 0), c) for t, y in [(a, FRONT), (b, FRONT), (b, BACK), (a, BACK)]],
            c,
        )
    for y in [-9.6, -5.4, -1.2, 3.0, 6.3]:
        for s in [-1, 1]:
            box(m, s * 6.83, y, 1.988, 0.38, 0.405, 3.976, "7f5542")
            box(m, s * 6.781, y, 3.94, 0.463, 0.548, 0.193, "ae7459")
        for i in range(32):
            a, b = pi * (i + 0.027) / 32, pi * (i + 0.973) / 32
            c = ["825037", "975440", "835840"][i % 3]
            lo, hi = [
                [
                    m.point(point(t, y + d, r), c)
                    for t, d in [(a, -0.19), (b, -0.19), (b, 0.19), (a, 0.19)]
                ]
                for r in [0, 0.34]
            ]
            m.strip(lo, hi, c)
            m.face(lo[::-1], c)
            m.face(hi, c)


def build(m, name):
    _back(m, name)
    for side in [-1, 1]:
        _side(m, name, side)
    with _place(m, 0, 0, 0, -1, -1, 1):
        _base(m, name, -HALF, HALF, -FRONT)
        _frieze(m, name, -HALF, HALF, -FRONT)
    if name == "adega":
        _vault(m)
    else:
        _ceiling(m, name)
