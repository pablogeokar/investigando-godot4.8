"""Mansion cutaways. Author each elevation on the +Y wall, then turn it into place."""

from itertools import pairwise
from math import cos, pi, sin, tau

from scenery import LIGHT

OAK = "613821"
WALNUT = "452719"
TRIM = "865733"
INK = "241917"
GILT = "c18e4d"
BRASS = "916035"
SILK = "801e28"
PLASTER = "ead2ad"
STONE = "c0a381"
IVORY = "f3e2c4"
IRON = "2e2623"


# Keep small fittings on a single mesh. Flat reliefs and book spines need no bevel.
def box(m, x, y, z, w, d, h, c):
    rings = []
    for level in [-1, 1]:
        rings.append(
            [
                m.point((x + i * w * 0.5, y + j * d * 0.5, z + level * h * 0.5), c)
                for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            ]
        )
    a, b = rings
    m.face(a[::-1], c)
    m.strip(a, b, c)
    m.face(b, c)


def oval(m, x, y, z, w, h, c):
    m.face(
        [
            m.point((x + w * 0.5 * cos(t * pi / 8), y, z + h * 0.5 * sin(t * pi / 8)), c)
            for t in range(16)
        ],
        c,
    )


def art(m, x, y, z, w, h, portrait=True):
    for j, c in enumerate([WALNUT, GILT, BRASS, GILT, "38231c"]):
        box(m, x, y - 0.018 * j, z, w - 0.052 * j, 0.021, h - 0.052 * j, c)
    y -= 0.086
    if portrait:
        # Oil miniature with a lace collar, cameo and dark velvet shoulders.
        oval(m, x, y, z, w * 0.53, h * 0.65, "603a2a")
        oval(m, x, y - 0.005, z + 0.08 * h, w * 0.31, h * 0.36, INK)
        oval(m, x - w * 0.026, y - 0.01, z + 0.084 * h, w * 0.21, h * 0.23, "bd8653")
        oval(m, x, y - 0.015, z - h * 0.18, w * 0.56, h * 0.27, "181517")
        oval(m, x, y - 0.02, z - 0.075 * h, w * 0.22, h * 0.064, "deb989")
        oval(m, x, y - 0.025, z - h * 0.15, 0.045, 0.046, GILT)
    else:
        box(m, x, y, z, w - 0.225, 0.009, h - 0.246, "65716c")
        oval(m, x + 0.13 * w, y - 0.008, z + 0.09 * h, h * 0.16, h * 0.16, "ecbb71")
        for j, c in enumerate(["515342", "3f3525", "272827"]):
            base = z - (h - 0.25) / 2
            path = [
                (
                    x + (w - 0.23) * (i / 8 - 0.5),
                    y - 0.014 - 0.005 * j,
                    z + h * (0.064 * sin(i * 1.42 + j * 4) - 0.071 * j),
                )
                for i in range(9)
            ]
            for a, b in pairwise(path):
                m.face([m.point(v, c) for v in [(a[0], a[1], base), (b[0], b[1], base), b, a]], c)


def sconce(m, x, y, z):
    m.lamps.append((x, y - 0.245, z + 0.146))
    box(m, x, y, z, 0.116, 0.078, 0.38, BRASS)
    m.rail(
        [
            (x, y, z - 0.139),
            (x, y - 0.144, z - 0.183),
            (x, y - 0.245, z - 0.118),
            (x, y - 0.245, z - 0.019),
        ],
        0.029,
        GILT,
        6,
    )
    p = (x, y - 0.245, z - 0.04)
    m.turn(p, [(0, 0.038), (0.047, 0.101), (0.074, 0.091)], GILT, 8)
    m.turn(p, [(0.074, 0.06), (0.11, 0.102), (0.217, 0.079), (0.298, 0.031)], LIGHT, 8)
    m.turn(p, [(0.275, 0.043), (0.338, 0.009)], GILT, 8)


def casement(m, x, y):
    box(m, x, y, 1.23, 1.55, 0.08, 1.855, OAK)
    box(m, x, y - 0.064, 1.23, 1.4, 0.062, 1.756, "69859b")
    for b in [-1, 1]:
        box(m, x + b * 0.238, y - 0.106, 1.23, 0.029, 0.043, 1.76, STONE)
        box(m, x, y - 0.106, 1.23 + b * 0.282, 1.4, 0.042, 0.031, STONE)
    box(m, x, y - 0.124, 0.298, 1.75, 0.255, 0.094, IVORY)
    m.rail([(x - 0.977, y - 0.196, 2.15), (x + 0.977, y - 0.196, 2.15)], 0.037, BRASS)
    for s in [-1, 1]:
        m.turn(
            (x + 0.953 * s, y - 0.196, 2.11), [(0, 0.047), (0.04, 0.082), (0.091, 0.037)], GILT, 8
        )
        prev = None
        piping = []
        for i in range(11):
            t = i / 10
            row = []
            gather = sin(t * pi) ** 2
            for j in range(17):
                u = j / 16
                fold = 0.5 + 0.5 * cos(8 * pi * u)
                pt = (
                    x + s * (0.847 - u * (0.44 - 0.26 * gather + 0.34 * t**4)),
                    y - 0.217 - 0.107 * fold * (1 - 0.62 * gather),
                    0.123 + 2.01 * t + 0.053 * fold * (1 - t) ** 6,
                )
                row.append(m.point(pt, SILK, 0.42 + 0.69 * fold))
                if j == 16:
                    piping.append(pt)
            if prev:
                m.strip(prev if s < 0 else row, row if s < 0 else prev, SILK, False)
            prev = row
        m.rail(piping, 0.015, GILT, 5)
        m.rail(
            [
                (x + s * 0.865, y - 0.297, 1.072),
                (x + s * 0.744, y - 0.325, 1.045),
                (x + s * 0.634, y - 0.29, 1.015),
            ],
            0.031,
            GILT,
            6,
        )


def fireplace(m, x, y):
    box(m, x, y - 0.19, 0.137, 1.75, 0.51, 0.144, STONE)
    box(m, x, y - 0.071, 0.654, 1.53, 0.287, 1.007, STONE)
    box(m, x, y - 0.22, 0.588, 0.998, 0.071, 0.748, INK)
    for s in [-1, 1]:
        xx = x + s * 0.621
        box(m, xx, y - 0.268, 0.63, 0.219, 0.236, 0.824, PLASTER)
        for j in [-1, 0, 1]:
            box(m, xx + j * 0.055, y - 0.398, 0.64, 0.024, 0.023, 0.582, STONE)
        for z in [0.29, 1.01]:
            box(m, xx, y - 0.29, z, 0.291, 0.274, 0.139, IVORY)
    for z, w, c in [(1.107, 1.543, PLASTER), (1.182, 1.64, STONE), (1.235, 1.796, IVORY)]:
        box(m, x, y - 0.187, z, w, 0.505, 0.082, c)
    m.rail([(x - 0.39, y - 0.352, 0.266), (x + 0.39, y - 0.352, 0.266)], 0.079, OAK, 8)
    for i in range(5):
        z = 0.38 + 0.08 * cos(3 * i)
        p = (x + 0.132 * (i - 2), y - 0.346, 0.269)
        m.turn(p, [(0, 0.068), (0.12, 0.094), (z, 0.008)], "ce5722", 7)
        m.turn(
            (p[0], p[1] - 0.069, p[2]), [(0, 0.049), (0.093, 0.071), (z * 0.69, 0.008)], LIGHT, 7
        )
    for s in [-1, 1]:
        m.turn(
            (x + s * 0.657, y - 0.225, 1.27),
            [(0, 0.075), (0.093, 0.109), (0.17, 0.047), (0.21, 0.062)],
            GILT,
            10,
        )
    art(m, x, y - 0.036, 1.76, 1.252, 0.828, False)


def chandelier(m, y):
    # A pair of gilded brackets support the crown over the buffet.
    for s in [-1, 1]:
        m.rail(
            [(s * 0.37, y, 2.203), (s * 0.37, y - 0.335, 2.3), (0, y - 1.063, 2.72)],
            0.026,
            BRASS,
            6,
        )
    x = 0
    y -= 1.063
    m.turn(
        (x, y, 1.148),
        [
            (0, 0.044),
            (0.196, 0.118),
            (0.26, 0.22),
            (0.374, 0.105),
            (0.55, 0.068),
            (0.68, 0.132),
            (0.807, 0.086),
            (1.159, 0.047),
            (1.226, 0.127),
            (1.29, 0.053),
            (1.576, 0.03),
        ],
        GILT,
        12,
    )
    for i in range(10):
        a = i * tau / 10

        def ray(r, z, angle=a):
            return (r * cos(angle), y + r * sin(angle), z)

        m.rail(
            [ray(0.074, 1.54), ray(0.32, 1.42), ray(0.596, 1.478), ray(0.66, 1.67)], 0.033, BRASS, 6
        )
        m.turn(ray(0.66, 1.647), [(0, 0.082), (0.06, 0.088), (0.086, 0.039)], GILT, 8)
        m.turn(ray(0.66, 1.727), [(0, 0.041), (0.167, 0.046), (0.257, 0.005)], LIGHT, 7)
        for j in range(7):
            t = j / 7
            m.turn(
                ray(0.085 + 0.52 * t * t, 2.321 - 0.96 * t),
                [(0, 0.021), (0.045, 0.061), (0.096, 0.027)],
                "e6c58c",
                5,
            )
        m.turn(ray(0.56, 1.167), [(0, 0.011), (0.174, 0.075), (0.288, 0.008)], IVORY, 6)


def paneling(m, l, r, y, h, color, wood):
    width = r - l
    x = (l + r) / 2
    box(m, x, y - 0.078, h / 2, width, 0.15, h, color)
    if h > 0.78:
        box(m, x, y - 0.171, 0.396, width, 0.05, 0.657, wood)
        box(m, x, y - 0.196, 0.73, width, 0.094, 0.082, TRIM)
        count = max(1, round(width / 0.83))
        for i in range(count):
            dx = l + width * (i + 0.5) / count
            box(m, dx, y - 0.209, 0.394, 0.86 * width / count, 0.031, 0.452, TRIM)
            box(m, dx, y - 0.23, 0.394, 0.78 * width / count, 0.02, 0.383, wood)
        box(m, x, y - 0.179, h - 0.149, width, 0.078, 0.047, STONE if color == PLASTER else TRIM)
    box(m, x, y - 0.083, 0.118, width, 0.21, 0.137, wood)
    box(m, x, y - 0.1, h, width, 0.204, 0.094, wood)
    box(m, x, y - 0.113, h + 0.052, width, 0.239, 0.042, TRIM if color != PLASTER else STONE)


def library(m, l, r, y, h):
    # interior_walls imports the underlying masonry and hardware from this module.
    # Delay importing the shared book spines until both modules are initialized.
    from interior_walls import _place, _stacks

    with _place(m, l, y - 0.085, 0.067, 0.6, 0.88, 0.64):
        _stacks(m, 0, (r - l) / 0.6, (h - 0.067) / 0.64)
    for z, depth, height, c in [
        (0.12, 0.547, 0.106, OAK),
        (h - 0.036, 0.568, 0.068, WALNUT),
        (h, 0.573, 0.018, GILT),
        (h + 0.031, 0.61, 0.046, TRIM),
    ]:
        box(m, (l + r) / 2, y - depth / 2, z, r - l + 0.052, depth, height, c)


def balustrade(m, l, r, y, tall):
    x = (l + r) / 2
    h = 0.914 if tall else 0.389
    for z, w, c in [
        (0.113, 0.176, STONE),
        (0.213, 0.213, PLASTER),
        (h - 0.054, 0.185, STONE),
        (h, 0.227, IVORY),
    ]:
        box(m, x, y - 0.114, z, r - l, w, 0.093, c)
    if not tall:
        box(m, x, y - 0.113, 0.219, r - l, 0.149, 0.294, STONE)
        return
    count = max(1, round((r - l) / 0.29))
    for j in range(count):
        t = l + (r - l) * (j + 0.5) / count
        if j % 5 == 0 or j == count - 1:
            box(m, t, y - 0.114, 0.549, 0.185, 0.18, 0.65, PLASTER)
            box(m, t, y - 0.114, h + 0.045, 0.247, 0.237, 0.11, IVORY)
        else:
            m.turn(
                (t, y - 0.114, 0.244),
                [
                    (0, 0.093),
                    (0.102, 0.093),
                    (0.194, 0.054),
                    (0.259, 0.055),
                    (0.386, 0.102),
                    (0.477, 0.059),
                    (0.51, 0.092),
                    (0.591, 0.094),
                ],
                PLASTER,
                7,
            )


def masonry(m, l, r, y, h):
    box(m, (l + r) / 2, y - 0.074, h / 2, r - l, 0.14, h, "593125")
    rows = max(1, round(h / 0.174))
    pigment = ["7d422e", "8f4931", "773f2c", "824f34", "a35837", "633529"]
    for j in range(rows):
        x = l
        while x < r - 0.005:
            w = min(0.184 if j % 2 and x == l else 0.368, r - x)
            if w > 0.025:
                c = pigment[(j * 7 + round(x * 8)) % len(pigment)]
                box(
                    m,
                    x + w / 2,
                    y - 0.087,
                    h * (j + 0.5) / rows,
                    w - 0.012,
                    0.17,
                    h / rows - 0.012,
                    c,
                )
            x += w
    box(m, (r + l) / 2, y - 0.093, h, r - l, 0.198, 0.072, "693923")


def cellar_door(m, y):
    # Round arch with individually keyed voussoirs and a dark recess.
    y -= 0.193
    n = 20
    path = [(-0.72, 0.068), (0.72, 0.068)] + [
        (0.72 * cos(j * pi / n), 1.315 + 0.72 * sin(j * pi / n)) for j in range(n + 1)
    ]
    m.face([m.point((x, y, z), "110f0c") for x, z in path], "110f0c")
    for j in range(n):
        p = []
        for r, t in [(0.723, 0.03), (0.903, 0.03), (0.903, 0.97), (0.723, 0.97)]:
            a = (j + t) * pi / n
            p.append(
                m.point((r * cos(a), y - 0.01, 1.315 + r * sin(a)), ("ad6546", "8f523b")[j % 2])
            )
        m.face(p, TRIM)
    for s in [-1, 1]:
        box(m, 0.812 * s, y - 0.02, 0.697, 0.174, 0.052, 1.27, "88432d")
    for i in range(-4, 5):
        x = i * 0.155
        h = 1.314 + (0.72**2 - x * x) ** 0.5
        box(m, x, y - 0.072, h / 2, 0.048, 0.065, h, "504039")
    for z in [0.232, 0.93, 1.3]:
        box(m, 0, y - 0.106, z, 1.532, 0.047, 0.071, IRON)
    box(m, 0, y - 0.123, 1.005, 0.18, 0.057, 0.243, BRASS)


FLOOR = 0.067
SCALE = 0.58
COUNTER = FLOOR + 0.91 * SCALE


def bottle_rack(m, x, y):
    from interior_walls import _place, _wine_rack

    # Two narrow bays flanking the gate, each with two sets of five shelves.
    for side in (-1, 1):
        for level in (0, 1):
            with _place(m, x + 0.345 * side, y - 0.089, 0.043 + level * 0.745, 0.47, 0.51, 0.419):
                _wine_rack(m)
    box(m, x, y - 0.309, 0.102, 1.405, 0.326, 0.075, OAK)
    box(m, x, y - 0.311, 1.574, 1.414, 0.334, 0.044, TRIM)
    box(m, x, y - 0.311, 1.603, 1.412, 0.339, 0.014, GILT)


def kitchen(m, y):
    """Enamel splashback and pantry flanking the stove. Leave a 1.58-square opening."""
    for s in (-1, 1):
        x = s * 2.277
        box(
            m,
            x,
            y - 0.489,
            (COUNTER + FLOOR - 0.043) / 2,
            2.931,
            0.413,
            COUNTER - FLOOR - 0.043,
            WALNUT,
        )
        m.panel((x, y - 0.50, COUNTER - 0.0215), 2.974, 0.466, 0.043, IVORY)
        for i in range(8):
            u = x + (i - 3.5) * 0.365
            box(m, u, y - 0.698, 0.332, 0.353, 0.026, 0.40, OAK)
            box(m, u, y - 0.715, 0.332, 0.304, 0.015, 0.342, TRIM)
            box(m, u, y - 0.735, 0.465, 0.046, 0.038, 0.029, GILT)
        # A single face per glazed tile keeps the rear elevation economical.
        box(m, x, y - 0.244, 1.326, 2.974, 0.028, 1.505, STONE)
        for i in range(12):
            u = x + (i - 5.5) * 0.246
            for j in range(6):
                z = 0.719 + 0.246 * j
                color = ["c7baa0", "e3d7b8", "ded0b1"][(i * j + 3 * j + i) % 3]
                corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
                m.face(
                    [m.point((u + a * 0.12, y - 0.26, z + b * 0.12), color) for a, b in corners],
                    color,
                )
                if j == 4:
                    m.face(
                        [
                            m.point(
                                (
                                    u + 0.085 * cos(k * pi / 2),
                                    y - 0.264,
                                    z + 0.085 * sin(k * pi / 2),
                                ),
                                "536760",
                            )
                            for k in range(4)
                        ],
                        "536760",
                    )
        for z in [1.644, 2.211]:
            h = FLOOR + SCALE * z
            box(m, x, y - 0.372, h, 2.823, 0.23, 0.028, OAK)
            for j in range(9):
                u = x + (j - 4) * 0.293
                # Closed stack with rolled rims, no hidden bases between plates.
                profile = [(0, 0.053)]
                for k in range(2 + j % 3):
                    profile.extend([(k * 0.021 + 0.016, 0.088), (k * 0.021 + 0.021, 0.074)])
                m.turn((u, y - 0.38, h + 0.014), profile, IVORY if j % 2 else "597376", 8)
        sconce(m, x, y - 0.285, 1.757)
        for i in (-2, -1, 1, 2):
            for j, (r, c) in enumerate(
                [(0.332, STONE), (0.298, IVORY), (0.229, "657565"), (0.171, IVORY)]
            ):
                oval(m, x + 0.55 * i, y - 0.275 - j * 0.005, 1.95, r, r, c)


def _buffet(m, y):
    from interior_walls import BACK, _place, _sideboard

    with _place(m, 0, y - 0.205 - BACK * SCALE, FLOOR, SCALE, SCALE, SCALE * 0.91 / 1.16):
        _sideboard(m)
    for side in (-1, 1):
        for i, color in enumerate(["223f34", "682832", INK]):
            x = side * (1.241 + 0.09 * i)
            p = (x, y - 0.464, COUNTER)
            m.turn(p, [(0, 0.024), (0.115, 0.024), (0.141, 0.009), (0.178, 0.009)], color, 8)
            m.turn(p, [(0.041, 0.025), (0.091, 0.025)], IVORY, 8, caps=False)
            m.turn(p, [(0.163, 0.01), (0.185, 0.011)], GILT, 8)
        p = (2.314 * side, y - 0.464, COUNTER)
        m.turn(p, [(0, 0.079), (0.039, 0.063), (0.136, 0.105), (0.198, 0.063)], "184639", 12)
        m.turn(p, [(0.19, 0.073), (0.208, 0.075)], GILT, 12)
        for j in range(7):
            a = j * tau / 7
            m.turn(
                (p[0] + 0.097 * cos(a), p[1] + 0.097 * sin(a), COUNTER + 0.188),
                [(0, 0.035), (0.083, 0.069), (0.135, 0.029)],
                [SILK, IVORY, "9f3548"][j % 3],
                7,
            )
        m.turn(p, [(0.197, 0.071), (0.33, 0.085), (0.39, 0.037)], SILK, 8)


def _sunburst(m, y):
    for i, c in enumerate([WALNUT, GILT, TRIM, "643038"]):
        box(m, 0, y - 0.204 - 0.017 * i, 1.504, 2.935 - i * 0.061, 0.018, 1.31 - i * 0.061, c)
    z = 1.683
    for i in range(32):
        a = i * tau / 32
        r = 0.379 if i % 2 else 0.304
        m.face(
            [
                m.point((rad * cos(t), y - 0.281, z + rad * sin(t)), GILT)
                for rad, t in [(0.148, a - 0.08), (r, a), (0.148, a + 0.08)]
            ],
            GILT,
        )
    for i, (d, c) in enumerate([(0.379, BRASS), (0.338, GILT), (0.281, "9e8870")]):
        oval(m, 0, y - 0.288 - i * 0.007, z, d, d, c)


def rear_decor(m, key, y):
    from interior_walls import _place, _portrait, window

    if key in ("salao_de_festas", "sala_de_musica"):
        for s in [-1, 1]:
            with _place(m, 2.245 * s, y - 0.18, 0, 1, 1, 1):
                window(m)
            for x in [1.07, 3.43]:
                sconce(m, x * s, y - 0.19, 1.461)
        if key == "sala_de_musica":
            fireplace(m, 0, y - 0.201)
        else:
            _portrait(m, 0, y - 0.204, 1.454, 1.16, 1.086, 0)
            chandelier(m, y - 0.18)
    elif key == "biblioteca":
        fireplace(m, -2.39, y - 0.199)
        # Leave the full 1.24-wide door header and the hinge sweep clear.
        for l, r in [(-3.779, -3.317), (-1.454, -1.18), (0.18, 3.825)]:
            library(m, l, r, y, 2.277)
    elif key == "sala_de_jantar":
        for i in range(-1, 2):
            _portrait(m, 1.412 * i, y - 0.183, 1.548, 0.897, 1.084, i + 1)
        for x in [-2.13, -0.713, 0.713, 2.13]:
            sconce(m, x, y - 0.18, 1.355)
        _buffet(m, y)
    elif key == "escritorio":
        library(m, 0.18, 2.699, y, 1.446)
        art(m, 1.486, y - 0.17, 1.838, 1.413, 0.604, False)
        library(m, -2.691, -1.18, y, 1.446)
        _portrait(m, -1.88, y - 0.188, 1.82, 0.64, 0.564, 2)
    elif key == "quarto_principal":
        _sunburst(m, y)
        for s in [-1, 1]:
            _portrait(m, s * 2.319, y - 0.221, 1.393, 0.879, 1.059, int(s > 0))
            sconce(m, s * 2.976, y - 0.177, 1.41)
    elif key == "adega":
        cellar_door(m, y)
        for s in [-1, 1]:
            bottle_rack(m, s * 1.966, y)
        for s in [-1, 1]:
            sconce(m, 1.112 * s, y - 0.193, 1.48)
    elif key == "cozinha":
        kitchen(m, y)


def build(m, room):
    """Generate four elevations with actual doorway gaps from the layout."""
    m.lamps = []
    key = room["id"]
    bounds = room["bounds"]
    rx = (bounds["x1"] - bounds["x0"] + 1) / 2
    ry = (bounds["z1"] - bounds["z0"] + 1) / 2
    cream = key in ("salao_de_festas", "sala_de_jantar", "quarto_principal", "cozinha")
    plaster = PLASTER if cream else OAK
    wood = "b58962" if key == "salao_de_festas" else WALNUT
    for nx, ny in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
        # Wall tangent = (ny,-nx). Shorten side runs where they meet the cornice.
        radius = rx if ny else ry - 0.166
        y = ry if ny else rx
        rear = ny == 1
        outside = bool(nx and (bounds["x0"] == 0 if nx < 0 else bounds["x1"] == 27))
        high = rear or outside
        height = 2.292 if high else 0.34
        if outside and key == "cozinha":
            height = 1.14
        if outside and key == "quarto_principal":
            height = 1.394
        cuts = []
        for door in room["doors"]:
            if door["normal"] == [nx, -ny]:
                x = door["cell"][0] - bounds["x0"] - rx + 0.5
                v = ry - 0.5 - door["cell"][1] + bounds["z0"]
                cuts.append(x * ny - v * nx)
        starts = [-radius] + [p + 0.517 for p in sorted(cuts)]
        ends = [p - 0.517 for p in sorted(cuts)] + [radius]
        first = len(m.xyz)
        for l, r in zip(starts, ends):
            if r - l < 0.03:
                continue
            if key == "area_da_piscina":
                balustrade(m, l, r, y, high)
            elif key == "adega":
                masonry(m, l, r, y, height)
            else:
                paneling(m, l, r, y, height, plaster, wood)
        first_light = len(m.lamps)
        if rear:
            rear_decor(m, key, y)
        elif outside and key in ("salao_de_festas", "sala_de_musica", "sala_de_jantar"):
            art(m, 0, y - 0.212, 1.476, 1.31, 0.946, False)
            for x in [-1.021, 1.021]:
                sconce(m, x, y - 0.181, 1.357)
        elif outside and key == "biblioteca":
            library(m, -2.13, 1.663, y, 2.22)
        for j in range(first_light, len(m.lamps)):
            x, v, z = m.lamps[j]
            m.lamps[j] = (ny * x + nx * v, -nx * x + ny * v, z)
        for j in range(first, len(m.xyz)):
            x, v, z = m.xyz[j]
            m.xyz[j] = (ny * x + nx * v, -nx * x + ny * v, z)
