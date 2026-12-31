"""Lined wool hood, shoulder mantle and articulated cloak. Dimensions in mm."""

from itertools import pairwise
from math import cos, exp, pi, sin, tau

from mathutils import Vector
from suspects import tint

WOOL = "413937"
LINING = "521521"
RIM = "281f1e"


def _smooth(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def _skin(f, i, parent, other, w):
    f.parts[i] = parent
    f.blends[i] = (other, w)


def _neck(f, i, p):
    _skin(f, i, "spine", "head", _smooth((p[2] - 1405) / 155))


def _cape(f, i, p):
    levels = [("spine", 1340), ("capa_alta", 1100), ("capa_meio", 824), ("capa_barra", 538)]
    for (a, high), (b, low) in pairwise(levels):
        if p[2] >= low or b == "capa_barra":
            _skin(f, i, a, b, _smooth((high - p[2]) / (high - low)))
            return


def _edge(f, path, size, color, weight, sides=6):
    start = len(f.vertices)
    f.tube(path, size, color, sides)
    for j, p in enumerate(path):
        for k in range(sides):
            weight(f, start + j * sides + k, p)


def _layer(f, rows, weight, thickness, lining=LINING):
    """Double the cut cloth and turn the wine-coloured lining in at its edges.

    UVs are in rest space. Both sides and every bound edge share skin weights.
    """
    outer, inner = [], []
    for row in rows:
        a, b = [], []
        for p, n, value, inset, uv in row:
            f.fabric = "lã"
            a.append(f.point(p, tint(WOOL, value), uv))
            f.fabric = "forro"
            b.append(f.point(Vector(p) - Vector(n) * thickness, tint(lining, inset), uv))
            for index in (a[-1], b[-1]):
                weight(f, index, p)
        if outer:
            for j in range(1, len(row)):
                f.face((outer[-1][j - 1], outer[-1][j], a[j], a[j - 1]))
                f.face((inner[-1][j], inner[-1][j - 1], b[j - 1], b[j]))
            for j in (0, -1):
                quad = (outer[-1][j], a[j], b[j], inner[-1][j])
                f.face(quad if j == 0 else quad[::-1])
        outer.append(a)
        inner.append(b)
    for j in (0, -1):
        for k in range(1, len(outer[j])):
            quad = (outer[j][k], outer[j][k - 1], inner[j][k - 1], inner[j][k])
            f.face(quad if j == 0 else quad[::-1])
    f.fabric = None


def train(f):
    # Three controls below the shoulder. The hem curves down at centre back.
    for joint, top, bottom, parent in [
        ("capa_alta", (0, -128, 1340), (0, -182, 1070), "spine"),
        ("capa_meio", (0, -182, 1070), (0, -226, 792), "capa_alta"),
        ("capa_barra", (0, -226, 792), (0, -280, 482), "capa_meio"),
    ]:
        f.joint(joint, top, bottom, parent)
    rows = []
    for j in range(37):
        t = j / 36
        row = []
        for i in range(89):
            u = 1 - i / 44
            side = abs(u)
            z = 460 + 82 * side**1.68 + (920 - 155 * side**1.68) * t
            x = u * (337 - 58 * t - 44 * t**5)
            phase = 5.45 * pi * u + 0.33 * sin(9 * u + t * 4) + 0.41 * cos(5 * u - 2.8 * t)
            # Rounded ridges and pinched valleys with a faint bias to one side.
            fold = (
                0.78 * cos(phase) + 0.25 * cos(2 * phase + 0.6) + 0.18 * sin(8.4 * pi * u + 2 * t)
            )
            fullness = 1 - 0.59 * side**3
            y = -55 - (115 * (1 - t) + 72) * fullness - 48 * (1 - u * u)
            y += 51 * t**4 + (20 - 8 * t**2) * fold
            y += 30 * _smooth((t - 0.35) / 0.37) * (1 - 0.7 * side)
            z += (4 * sin(18 * u) + 3 * fold + 2 * sin(10 * u)) * (1 - t)
            value = 0.86 - 0.17 * fold - 0.07 * t - 0.1 * exp(-(((side - 0.978) / 0.012) ** 2))
            n = Vector((u**3, -1, 0)).normalized()
            row.append(((x, y, z), n, value, 0.76 + 0.12 * fold, (u * 1.96, z / 210)))
        rows.append(row)
    _layer(f, rows, _cape, 5.6)
    for i in (0, -1):
        _edge(f, [row[i][0] for row in rows], 3.6, "352925", _cape)
    _edge(f, [r[0] for r in rows[0]], 3.3, "392d28", _cape)
    _edge(f, [(p[0], p[1] - 2, p[2] + 8) for p, *_ in rows[0]], 0.94, "60504a", _cape, 5)


def mantle(f):
    # Rolled folds radiate from the clasp across the deltoids. The back
    # sinks into a second, deeper cowled fold above the long cape.
    rows = []
    for j in range(29):
        t = j / 28
        row = []
        for i in range(97):
            a = tau * i / 96
            x, y = sin(a), cos(a)
            front, back = max(0, y), max(0, -y)
            fall = 1 - t
            folds = sin(5 * pi * t + 0.83 * cos(2 * a) + 0.37 * sin(3 * a))
            wave = sin(pi * t) ** 0.65 * folds
            slope = 1 - front**3
            b = 1336 - 110 * slope - 120 * back**10
            top = 1433 - 61 * front**5 + 15 * back
            z = b + (top - b) * t**0.72
            z += 11 * wave * slope + 16 * sin(a * 3 + 0.2) * t * fall - 17 * back**8 * fall
            # Ease the side over the true sleeve silhouette, then let it
            # turn down over the upper arm without a sharp shoulder pad.
            weight = x**4
            z = z * (1 - weight) + (1237 + 198 * (1 - fall**1.69) + 5 * wave) * weight
            span = 115 + 244 * (1 - t**1.78) + 6 * wave
            d = 116 + 53 * fall + 15 * wave
            # Gather tightly at the throat, hold clear of both sleeve caps.
            px = x * span * (1 - 0.32 * front**4)
            py = y * (d + 42 * back + 26 * x * x - 31 * back * t**6) + front**3 * (12 + 13 * t)
            drape = sin(6 * pi * t + 1.05 + 0.65 * abs(x))
            py -= back**4 * (20 * sin(pi * t) * drape + 8 * fall)
            py += front**2 * 8 * wave
            value = 0.92 + 0.125 * folds - 0.16 * t**3 - 0.11 * front**9 + 0.20 * back**3 * drape
            n = Vector((x, y, 0.6)).normalized()
            row.append(((px, py, z), n, value, 0.69, (a * 0.92, (z - 0.3 * abs(px)) / 210)))
        rows.append(row)

    def shoulders(f, i, p):
        w = 0.48 * _smooth((abs(p[0]) - 155) / 170)
        _skin(f, i, "spine", "arm" + str(int(p[0] > 0)), w)

    _layer(f, rows, shoulders, 6)
    for j in (0, -1):
        path = [r[0] for r in rows[j]]
        _edge(f, path, 4.3, RIM, shoulders, 8)
    _edge(f, [(p[0], p[1], p[2] - 4) for p, *_ in rows[0]], 2.6, "45131c", shoulders)
    _edge(
        f,
        [(Vector(p) + Vector(n) * 2 + Vector((0, 0, 7))) for p, n, *_ in rows[0]],
        1.1,
        "756355",
        shoulders,
        5,
    )


def hood(f):
    # The ends of each horseshoe describe the lip of the hood. Above the
    # brow they meet in a single seam which continues over the crown.
    # z, breadth, front arc, nape, cut angle, projection of the front lip
    knots = [
        (1368, 100, 113, -92, 0.06, 137),
        (1397, 120, 116, -112, 0.56, 136),
        (1426, 133, 119, -128, 0.76, 131),
        (1454, 141, 123, -140, 0.87, 124),
        (1479, 133, 126, -136, 0.86, 117),
        (1510, 121, 128, -131, 0.80, 115),
        (1546, 114, 131, -127, 0.72, 125),
        (1584, 105, 138, -124, 0.58, 143),
        (1615, 99, 143, -117, 0.37, 161),
        (1634, 94, 145, -111, 0.16, 172),
        (1642, 92, 145, -109, 0, 174),
        (1659, 84, 132, -101, 0, 147),
        (1682, 70, 106, -92, 0, 112),
        (1702, 54, 82, -77, 0, 84),
        (1719, 34, 55, -55, 0, 55),
        (1729, 13, 22, -28, 0, 22),
        (1731, 2, 2, -5, 0, 2),
    ]
    rows = []
    for k in range(len(knots) - 1):
        for j in range(3 if k < len(knots) - 2 else 4):
            t = j / 3
            col = zip(
                knots[max(0, k - 1)], knots[k], knots[k + 1], knots[min(len(knots) - 1, k + 2)]
            )
            z, w, front, back, angle, peak = [
                b
                + t
                * 0.5
                * ((c - a) + t * ((2 * a - 5 * b + 4 * c - d) + t * (3 * (b - c) + d - a)))
                for a, b, c, d in col
            ]
            angle = max(0, angle)
            row = []
            for m in range(73):
                a = angle + (tau - 2 * angle) * m / 72
                x, y = sin(a), cos(a)
                lip = exp(-((min(m, 72 - m) / 7) ** 2))
                crease = exp(-(((z - 1454 - 9 * sin(3 * a)) / 55) ** 2))
                wrinkle = sin(9 * a + 0.015 * z + 0.8 * sin(a * 3)) + 0.31 * sin(14 * a + 0.06 * z)
                fold = (3.5 * wrinkle + 9 * crease * sin((z - 1441) / 10 + 2 * cos(a * 3))) * min(
                    1, w / 70
                )
                px = (w + fold) * x
                py = (front + back) / 2 + (front - back) * y / 2 + y * fold
                py += lip * (peak - (front + back) / 2 - (front - back) * cos(angle) / 2)
                shade = 0.89 + 0.019 * fold - 0.15 * crease - 0.09 * lip
                wine = 0.21 + (0.77 + 0.25 * crease) * lip * _smooth((1600 - z) / 133)
                row.append(
                    (
                        (px, py, z),
                        Vector((x, y, max(0, (z - 1615) / 85))).normalized(),
                        shade,
                        wine,
                        ((a - pi) * 0.56, z / 210),
                    )
                )
            rows.append(row)
    _layer(f, rows, _neck, 5)
    apex = 30
    rim = [r[0][0] for r in rows[: apex + 1]] + [r[-1][0] for r in rows[apex - 1 :: -1]]
    _edge(f, rim, 3.5, "332421", _neck, 8)
    _edge(f, [(x * 0.982, y - 1, z - 2) for x, y, z in rim], 2.65, "511925", _neck)
    # French seam, with two lines of topstitching.
    seam = [r[0][0] for r in rows[apex:]] + [r[36][0] for r in rows[::-1]]
    _edge(f, seam, 2.1, "342926", _neck, 7)
    for s in (-1, 1):
        _edge(f, [(x + s * 3.5, y, z) for x, y, z in seam], 0.85, "68554a", _neck, 5)
    # Behind the ruby edge is a matte veil, modelled all the way around.
    # A low ridge and a soft chin catch just enough light to imply a face.
    f.bone = "head"
    f.fabric = "sombra"
    prev = None
    for z, w, d, cy in [
        (1385, 41, 65, 14),
        (1420, 54, 70, 13),
        (1450, 62, 75, 9),
        (1460, 62, 78, 9),
        (1471, 66, 88, 10),
        (1486, 72, 88, 10),
        (1507, 78, 85, 9),
        (1520, 81, 86, 8),
        (1530, 83, 86, 8),
        (1548, 85, 86, 6),
        (1560, 85, 87, 5),
        (1578, 84, 87, 5),
        (1596, 84, 90, 4),
        (1630, 77, 87, 3),
        (1660, 62, 72, 0),
        (1691, 35, 43, 0),
    ]:
        ring = []
        for j in range(56):
            a = tau * j / 56
            x = w * sin(a)
            front = max(0, cos(a))
            bridge = 13 * exp(-((x / 19) ** 2) - ((z - 1533) / 27) ** 2)
            orbit = 5 * exp(-(((abs(x) - 32) / 19) ** 2) - ((z - 1561) / 11) ** 2)
            y = cy + d * cos(a) + front * (bridge - orbit)
            value = (0.32 + 0.6 * front) * (0.16 + 0.84 * _smooth((1602 - z) / 77))
            i = f.point((x, y, z), tint("110f10", value))
            _neck(f, i, (x, y, z))
            ring.append(i)
        if prev:
            f.link(prev, ring)
        else:
            f.face(ring[::-1])
        prev = ring
    f.face(prev)
    f.fabric = None
    f.bone = "spine"


def clasp(f):
    """A two-part brass foliate clasp with a dark enamel recess and hook."""
    for s in (-1, 1):
        x = s * 40
        f.oval(x, 165, 1363, 25, 13, 21, "765635", 20)
        f.oval(x, 173, 1363, 22, 5, 18, "392a24", 20)
        for w, h, r, col in [(21, 17, 2.5, "ab8050"), (18, 14, 1, "d3af75")]:
            f.tube(
                [(x + w * cos(a * pi / 16), 178, 1363 + h * sin(a * pi / 16)) for a in range(33)],
                r,
                col,
                7,
            )
        for k in range(6):
            a = k * pi / 3
            f.tube(
                [
                    (x + cos(a) * r + sin(a) * d, 179, 1363 + 0.86 * (sin(a) * r - cos(a) * d))
                    for r, d in [(4, 0), (10, 3.6), (16, 0), (10, -3.6), (4, 0)]
                ],
                1.3,
                "ab8050",
            )
        f.oval(x, 180, 1363, 5.5, 4, 5.5, "d3af75", 10)
        f.oval(x - 1, 182, 1365, 1.5, 2, 1.5, "d3af75", 7)
    f.tube([(-21, 177, 1363), (-13, 181, 1363), (13, 181, 1363), (21, 177, 1363)], 4, "ab8050", 10)
    for x in (-13, 13):
        f.tube([(x - 2, 181, 1363), (x + 2, 181, 1363)], 5, "d3af75", 10)


def cloak(f):
    f.bone = "spine"
    train(f)
    mantle(f)
    hood(f)
    clasp(f)
