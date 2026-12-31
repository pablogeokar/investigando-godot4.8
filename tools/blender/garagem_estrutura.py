"""Brick coach house, hammer beams, leaded fanlights and hinged carriage doors."""

import itertools
from math import atan, cos, exp, pi, radians, sin, sqrt, tau
from random import Random

from garagem_materiais import laje, madeira, mat, tijolos
from garagem_pecas import Part, rotation

HALF = 3.70
END = 12.85
EAVE = 3.96
RIDGE = 5.40
WINDOW = 6.62
GATE = 2.055
HINGE_X = GATE - 0.048
HINGE_Y = END - 0.19


def metal():
    return (
        mat("Ferro forjado", "302b29", 0.48, 0.7),
        mat("Latão envelhecido", "bc884a", 0.34, 0.74),
        mat("Aço brunido", "655b50", 0.38, 0.77),
    )


def floor():
    iron, _, steel = metal()
    slab = Part("Lajes • faixa livre")
    slab.face(
        [
            slab.point(p, uv)
            for p, uv in [
                ((-HALF, -0.75, 0), (0, 0)),
                ((HALF, -0.75, 0), (1, 0)),
                ((HALF, END, 0), (1, 1)),
                ((-HALF, END, 0), (0, 1)),
            ]
        ],
        laje(),
    )
    slab.finish()
    grates = Part("Ralos de ferro")
    black = mat("Fundo dos ralos", "0f1012")
    for x, y in [(0, 8.14), (-1.55, 4.86), (1.55, 4.86)]:
        grates.box((x, y, 0.001), (0.417, 0.304, 0.004), steel)
        grates.box((x, y, 0.003), (0.39, 0.278, 0.003), black)
        for i in range(-6, 7):
            grates.box((x + i * 0.030, y, 0.005), (0.011, 0.281, 0.005), iron, 0.001)
        for s in (-1, 1):
            for t in (-1, 1):
                grates.lathe(
                    (x + 0.194 * s, y + 0.14 * t, 0.003), [(0, 0.006), (0.002, 0.005)], steel, 6
                )
    grates.finish()


def walls():
    # Stretcher bond with separate, chipped clay faces and light recessed mortar.
    brick = tijolos()
    mortar = mat("Argamassa", "877366", 0.96)
    dark = madeira("nogueira")
    oak = madeira("carvalho")
    iron, brass, _ = metal()
    rng = Random(64)
    for wall in (-1, 1, 0):
        span = END + 0.75 if wall else HALF * 2

        def at(d, h, z, s=wall):
            return (s * (HALF - h), d - 0.75, z) if s else (d - HALF, END - h, z)

        def size(w, d, z, s=wall):
            return (d, w, z) if s else (w, d, z)

        finish = Part("Lambris • " + str(wall))
        shell = Part("Alvenaria • " + str(wall))
        # Leave real openings behind the frosted windows and both gate leaves.
        if wall:
            center = WINDOW + 0.75
            for a, b in [(0, center - 0.96), (center + 0.96, span)]:
                shell.box(at((a + b) / 2, -0.135, 1.98), size(b - a, 0.246, 3.96), mortar, 0)
            shell.box(at(center, -0.135, 1.18), size(1.92, 0.246, 2.36), mortar, 0)
            for i in range(32):
                offset = (i - 15.5) * 0.06
                sill = 2.814 + 0.65 * sqrt(1 - (offset / 0.96) ** 2)
                shell.box(
                    at(center + offset, -0.135, (sill + EAVE) / 2),
                    size(0.06, 0.246, EAVE - sill),
                    mortar,
                    0,
                )
            intervals = [(0, span)] if wall < 0 else [(0, 10.12), (11.52, span)]
        else:
            intervals = [(0, HALF - GATE), (HALF + GATE, span)]
            for a, b in intervals:
                shell.box(at((a + b) / 2, -0.135, 1.98), size(b - a, 0.246, 3.96), mortar, 0)
            for side in (-1, 1):
                shell.box((side * HALF, END, 1.98), (0.17, 0.17, 3.96), mortar)
            shell.box(at(HALF, -0.135, 3.695), size(2 * GATE, 0.246, 0.53), mortar, 0)
            shell.face(
                [
                    shell.point(p)
                    for p in [
                        (-HALF, END + 0.025, 3.93),
                        (HALF, END + 0.025, 3.93),
                        (0, END + 0.025, RIDGE),
                    ]
                ],
                mortar,
            )
            shell.bar((-3.7, END + 0.06, EAVE), (3.7, END + 0.06, EAVE), 0.16, 0.15, dark)
        for a, b in intervals:
            w = b - a
            finish.box(at((a + b) / 2, 0.017, 0.51), size(w, 0.058, 1.02), dark, 0.006)
            for z, d, h, m in [
                (0.086, 0.107, 0.167, dark),
                (0.18, 0.082, 0.042, dark),
                (0.207, 0.065, 0.012, oak),
                (0.96, 0.059, 0.037, dark),
                (1.006, 0.092, 0.076, dark),
                (1.053, 0.107, 0.026, oak),
                (1.074, 0.075, 0.022, dark),
            ]:
                finish.box(at((a + b) / 2, d / 2, z), size(w, d, h), m, 0.005)
            count = max(1, round(w / 0.81))
            for i in range(count):
                center = a + w / count * (i + 0.5)
                width = w / count - 0.117
                finish.box(at(center, 0.049, 0.574), size(width, 0.021, 0.634), madeira("viga"))
                for s in (-1, 1):
                    finish.box(
                        at(center + s * width / 2, 0.061, 0.574),
                        size(0.036, 0.037, 0.688),
                        dark,
                        0.005,
                    )
                    finish.box(
                        at(center, 0.061, 0.574 + s * 0.337),
                        size(width + 0.033, 0.037, 0.035),
                        dark,
                        0.005,
                    )
                    finish.box(
                        at(center + s * (width / 2 - 0.024), 0.061, 0.574),
                        size(0.01, 0.013, 0.625),
                        oak,
                    )
                    finish.box(
                        at(center, 0.061, 0.574 + s * 0.311), size(width - 0.045, 0.013, 0.01), oak
                    )
        for j in range(38 if not wall else 26):
            z = 1.05 + 0.119 * (j + 0.5)
            if z > EAVE and wall:
                break
            k = -0.17 * (j % 2)
            while k < span:
                a, b = max(k, 0), min(k + 0.333, span)
                k += 0.333
                if wall and 2.36 < z < 3.509:
                    radius = 1.01 * sqrt(1 - (max(0, z - 2.814) / 0.695) ** 2)
                    if (a + b) / 2 < center:
                        b = min(b, center - radius)
                    else:
                        a = max(a, center + radius)
                if not wall:
                    if z > RIDGE - abs((a + b) / 2 - HALF) * 0.37:
                        continue
                    if z < 3.43:
                        if a < HALF - GATE:
                            b = min(b, HALF - GATE)
                        elif b > HALF + GATE:
                            a = max(a, HALF + GATE)
                        else:
                            continue
                if b - a < 0.027:
                    continue
                shell.box(
                    at((a + b) / 2, -0.014 + rng.uniform(-0.002, 0.002), z),
                    size(b - a - 0.009, 0.061, 0.111),
                    rng.choice(brick),
                    0.005,
                )
        shell.finish()
        finish.finish()
        piers = Part("Pilastras e eletrodutos • " + str(wall))
        for d in [2.5, 5.58, 9.12, 12.32] if wall else [0.27, span - 0.27]:
            piers.box(at(d, 0.033, 2.42), size(0.26, 0.161, 3.07), mortar)
            for i in range(25):
                piers.box(
                    at(d, 0.093, 1.07 + 0.119 * (i + 0.5)),
                    size(0.28, 0.083, 0.112),
                    rng.choice(brick),
                    0.005,
                )
            piers.box(at(d, 0.076, 0.54), size(0.29, 0.132, 1.08), dark, 0.008)
            for z in (0.1, 1.035):
                piers.box(at(d, 0.084, z), size(0.33, 0.15, 0.096), dark, 0.008)
            for z in (0.196, 1.10):
                piers.box(at(d, 0.081, z), size(0.313, 0.15, 0.026), oak)
        for d in [5.16, 10.02] if wall else [0.83, span - 0.83]:
            piers.rod(at(d, 0.042, 1.2), at(d, 0.042, 3.87), 0.013, brass)
            for z in (1.27, 1.93, 2.69, 3.4):
                piers.box(at(d, 0.043, z), size(0.066, 0.043, 0.021), iron)
            normal = (-wall, 0, 0) if wall else (0, -1, 0)
            piers.lathe(
                at(d, 0.03, 1.21), [(0, 0.064), (0.042, 0.064), (0.05, 0.05)], brass, 16, normal
            )
            piers.rod(at(d, 0.09, 1.21), at(d, 0.115, 1.217), 0.024, iron)
        piers.finish()


def timber():
    wood = madeira("viga")
    edge = madeira("nogueira")
    iron, _, steel = metal()
    yoke = Part("Forro de tábuas e cumeeira")
    yoke.box((0, 6.08, RIDGE - 0.068), (0.17, 14, 0.19), wood, 0.01)
    for s in (-1, 1):
        yoke.box((3.57 * s, 6.08, EAVE - 0.073), (0.22, 14, 0.226), wood, 0.009)
        for i in range(24):
            x = (i + 0.5) * HALF / 24
            yoke.box(
                (s * x, 6.08, RIDGE - (RIDGE - EAVE) * x / HALF + 0.02),
                (0.165, 14, 0.064),
                wood if i % 5 else edge,
                0.005,
                rotation("Y", s * 0.371),
            )
        for i in range(17):
            y = -0.5 + i * 0.855
            yoke.bar((0.01 * s, y, RIDGE - 0.09), (3.68 * s, y, EAVE - 0.086), 0.101, 0.134, wood)
        for t in (0.38, 0.79):
            yoke.box(
                (s * HALF * t, 6.06, RIDGE - (RIDGE - EAVE) * t - 0.19),
                (0.165, 14, 0.16),
                wood,
                0.007,
                rotation("Y", s * 0.371),
            )
    yoke.finish()
    for j, y in enumerate([1.75, 4.83, 8.37, 11.57]):
        p = Part(f"Tesoura {j + 1:02d}")
        p.box((0, y, 3.63), (7.27, 0.216, 0.206), wood, 0.009)
        p.box((0, y, 4.41), (0.159, 0.16, 1.67), wood, 0.007)
        for s in (-1, 1):
            p.box((3.49 * s, y, 3.205), (0.161, 0.215, 1.39), wood, 0.006)
            p.bar((3.52 * s, y, 2.81), (2.66 * s, y, 3.57), 0.152, 0.154, wood)
            p.bar((0, y, 3.638), (1.84 * s, y, 4.45), 0.134, 0.135, wood)
            p.box((2.03 * s, y, 4.039), (0.15, 0.157, 0.873), wood)
            p.bar((0, y, 5.19), (3.6 * s, y, 3.785), 0.18, 0.159, wood)
            for x, z, w, h in [
                (3.46, 3.635, 0.267, 0.19),
                (3.49, 2.648, 0.166, 0.227),
                (2.03, 3.636, 0.11, 0.249),
            ]:
                p.box((s * x, y - 0.115, z), (w, 0.033, h), iron)
                for f in (-1, 1):
                    for g in (-1, 1):
                        p.lathe(
                            (s * x + f * (w / 2 - 0.028), y - 0.133, z + g * (h / 2 - 0.042)),
                            [(0, 0.014), (0.013, 0.014)],
                            steel,
                            6,
                            (0, -1, 0),
                        )
        for z, w, h in [(3.634, 0.50, 0.177), (3.797, 0.173, 0.178)]:
            p.box((0, y - 0.118, z), (w, 0.028, h), steel, 0.007)
        for x in (-0.21, 0.21):
            for z in (3.582, 3.69):
                p.rod((x, y - 0.134, z), (x, y - 0.151, z), 0.014, iron, 6)
        p.finish()


def window(s):
    iron, brass, steel = metal()
    wine = mat("Veludo bordô", "630f20", 0.96)
    wood = madeira("nogueira")
    glass = mat("Vidraça azulada", "7794b5", 0.31, alpha=0.68)
    stone = mat("Tijolo de arco", "824c37")
    frame = Part("Arco e vitral " + str(s))
    w = 0.96

    def at(t, z, d=0.125):
        return (s * (HALF - d), WINDOW + t, z)

    def arc(t):
        return 2.814 + 0.635 * sqrt(max(0, 1 - (t / w) ** 2))

    verts = [
        frame.point(at(t, z, 0.057))
        for t, z in [(-w, 2.36), (w, 2.36)]
        + [(w * cos(i * pi / 42), 2.814 + 0.635 * sin(pi * i / 42)) for i in range(43)]
    ]
    frame.face(verts[::-1] if s > 0 else verts, glass)
    for i in range(23):
        a = pi * (i + 0.5) / 23
        slope = -(0.724 / 1.055) * cos(a) / sin(a)
        span = pi / 23 * sqrt((1.055 * sin(a)) ** 2 + (0.724 * cos(a)) ** 2)
        frame.box(
            at(1.055 * cos(a), 2.814 + 0.724 * sin(a), 0.081),
            (0.134, span - 0.006, 0.159),
            stone,
            0.006,
            rotation("X", atan(slope)),
        )
    arch = [at(w * cos(i * pi / 50), 2.814 + 0.635 * sin(i * pi / 50)) for i in range(51)]
    frame.chain(arch, 0.039, wood, 10)
    frame.box(at(0, 2.344), (0.271, 2.24, 0.089), wood, 0.009)
    frame.box(at(0, 2.392), (0.078, 1.969, 0.04), iron)
    for k in range(-4, 5):
        t = w * k / 4
        frame.box(at(t, (arc(t) + 2.37) * 0.5), (0.049, 0.029, arc(t) - 2.37), iron)
    frame.box(at(0, 2.814), (0.042, 1.926, 0.026), iron)
    for sign in (-1, 1):
        for i in range(-7, 8):
            pts = []
            for j in range(121):
                t = w * (j / 60 - 1)
                z = 2.85 + sign * 1.83 * t + i * 0.48
                if 2.38 < z < arc(t):
                    pts.append(at(t, z, 0.086))
            if len(pts) > 1:
                frame.rod(pts[0], pts[-1], 0.005, steel, 5)
    frame.rod(at(-1.235, 3.662, 0.268), at(1.235, 3.662, 0.268), 0.024, brass)
    for side in (-1, 1):
        frame.box(at(side * 0.991, 2.59), (0.08, 0.097, 0.442), wood)
        frame.lathe(
            at(side * 1.20, 3.662, 0.268),
            [(-0.041, 0.018), (0, 0.052), (0.045, 0.022)],
            brass,
            14,
            (0, side, 0),
        )

        def curtain(t, h, direction=side):
            gathered = exp(-(((h - 0.36) / 0.214) ** 2))
            width = 0.423 + 0.117 * h - 0.263 * gathered
            u = direction * (1.22 - width * (1 - t))
            depth = (
                0.249
                + (0.065 - 0.031 * gathered) * sin(tau * (4.5 * t + 0.06 * sin(5 * h)))
                + 0.05 * (1 - t)
            )
            return at(u, 2.205 + 1.439 * h + 0.026 * sin(28 * t) * (1 - h) ** 4, depth)

        prev = None
        for j in range(32):
            row = [frame.point(curtain(i / 44, j / 31)) for i in range(45)]
            if prev:
                for i in range(1, 45):
                    quad = (prev[i - 1], prev[i], row[i], row[i - 1])
                    frame.face(quad if side * s < 0 else quad[::-1], wine, True)
            prev = row
        for j in range(9):
            t = (j + 0.5) / 9
            frame.rod(curtain(t, 1), at(side * (1.22 - 0.54 * (1 - t)), 3.678, 0.263), 0.012, brass)
        frame.chain(
            [
                at(
                    side * (1.21 - 0.21 * t / 14),
                    2.775 - 0.083 * sin(pi * t / 18),
                    0.312 + 0.04 * t / 14,
                )
                for t in range(15)
            ],
            0.009,
            brass,
        )
    frame.finish()


def gate():
    iron, brass, steel = metal()
    wood = madeira("portao")
    oak = madeira("carvalho")
    dark = madeira("nogueira")
    glass = mat("Vidro do portão", "486d8e", 0.35, alpha=0.67)
    arch = Part("Portal • caixilho e guias")
    arch.box((0, END - 0.020, 3.461), (4.417, 0.279, 0.183), dark, 0.011)
    arch.box((0, END - 0.099, 3.385), (4.18, 0.122, 0.048), wood)
    # Overhead torsion spring, take-up drums and ceiling guides.
    arch.rod((-2.157, END - 0.19, 3.748), (2.157, END - 0.19, 3.748), 0.034, steel, 16)
    for s in (-1, 1):
        arch.box((s * (GATE + 0.06), END - 0.012, 1.731), (0.158, 0.286, 3.46), dark, 0.012)
        arch.box((s * (GATE + 0.011), END - 0.154, 1.689), (0.056, 0.042, 3.378), oak)
        arch.box((s * 2.016, END + 0.012, 1.67), (0.093, 0.075, 3.34), dark)
        for z in (0.174, 0.942, 1.782, 2.46, 3.25):
            arch.box((s * 2.053, END - 0.17, z), (0.091, 0.032, 0.091), steel)
            arch.rod((s * 2.076, END - 0.182, z), (s * 2.076, END - 0.194, z), 0.016, brass, 6)
        arch.lathe(
            (s * 0.146, END - 0.19, 3.748),
            [
                (0, 0.072),
                (0.028, 0.072),
                (0.041, 0.064),
                (1.009, 0.064),
                (1.02, 0.067),
                (1.036, 0.067),
            ],
            iron,
            18,
            (s, 0, 0),
        )
        for i in range(40):
            arch.lathe(
                (s * (0.193 + 0.0239 * i), END - 0.19, 3.748),
                [(0, 0.063), (0.008, 0.073), (0.019, 0.063)],
                steel,
                12,
                (s, 0, 0),
            )
        arch.lathe(
            (s * 2.04, END - 0.19, 3.748),
            [
                (-0.06, 0.106),
                (-0.022, 0.106),
                (-0.022, 0.082),
                (0.05, 0.082),
                (0.05, 0.105),
                (0.082, 0.105),
            ],
            iron,
            20,
            (1, 0, 0),
        )
        for t in [0, 0.048]:
            path = [(s * (2.125 + t), END - 0.15, 0.09), (s * (2.125 + t), END - 0.15, 3.102)]
            path.extend(
                (
                    s * (2.125 + t),
                    END - 0.15 - 0.433 * (1 - cos(k * pi / 32)),
                    3.102 + 0.433 * sin(k * pi / 32),
                )
                for k in range(1, 17)
            )
            path.append((s * (2.125 + t), 9.14, 3.535))
            arch.chain(path, 0.021, steel)
        for yy in [9.14, 11.26]:
            arch.box((s * 2.15, yy, 3.832), (0.055, 0.06, 0.62), iron)
            arch.box((s * 2.15, yy, 3.548), (0.19, 0.084, 0.042), steel)
    arch.finish()
    for s, key in [(-1, "Portao_E"), (1, "Portao_D")]:
        leaf = Part(key)

        # Local origin runs through the centre of the brass hinge pins.
        def at(u, d, z, sign=s):
            return (-u * sign, 0.119 - d, z)

        length = HINGE_X - 0.013
        leaf.box(at(length / 2, 0, 1.226), (length, 0.063, 2.425), dark)
        for i in range(12):
            x = (i + 0.5) * length / 12
            leaf.box(at(x, 0.023, 1.246), (length / 12 - 0.004, 0.051, 2.455), wood, 0.004)
        for x in (0.08, length - 0.071):
            leaf.box(at(x, 0.034, 1.682), (0.142, 0.125, 3.335), oak, 0.007)
        for z in (0.131, 0.975, 1.768, 2.472, 3.281):
            leaf.box(at(length / 2, 0.058, z), (length, 0.103, 0.154), wood, 0.008)
        for a, b in [(0.20, 0.90), (1.051, 1.69), (1.846, 2.397)]:
            lo = 0.23 + (a - 0.22) * 0.75
            hi = 0.23 + (b - 0.22) * 0.75
            leaf.bar(at(lo, 0.077, a), at(hi, 0.077, b), 0.079, 0.149, dark)
            for u, z in ((lo + 0.079, a + 0.106), (hi - 0.079, b - 0.106)):
                leaf.rod(at(u, 0.116, z), at(u, 0.125, z), 0.015, steel, 8)

        # Curved top rail above four windows, looking out onto the blue yard.
        def height(u, length=length):
            return 3.197 - 0.297 * (1 - u / length) ** 2

        path = []
        for k in range(27):
            x = 0.139 + k * (length - 0.28) / 26
            top = height(x)
            path.append(at(x, 0.081, top))
            leaf.box(at(x, 0.031, (top + 3.286) / 2), (0.08, 0.083, 3.29 - top + 0.007), wood)
        for a, b in itertools.pairwise(path):
            leaf.bar(a, b, 0.079, 0.061, oak, 0.002)
        for i in range(4):
            a = 0.138 + (length - 0.277) * i / 4
            b = a + (length - 0.277) / 4
            coords = [
                at(a, 0.007, 2.53),
                at(b, 0.007, 2.53),
                at(b, 0.007, height(b)),
                at(a, 0.007, height(a)),
            ]
            leaf.face([leaf.point(p) for p in coords[::-s]], glass)
            leaf.box(at(a, 0.041, (2.53 + height(a)) / 2), (0.035, 0.072, height(a) - 2.509), oak)
            leaf.box(at(a, 0.082, (2.53 + height(a)) / 2), (0.009, 0.012, height(a) - 2.513), steel)
        for z in (0.174, 0.942, 1.782, 2.46, 3.25):
            leaf.box(at(0.433, 0.119, z), (0.824, 0.026, 0.069), steel, 0.006)
            leaf.box(at(0.433, 0.134, z), (0.73, 0.008, 0.021), brass)
            leaf.lathe(
                at(0, 0.119, z),
                [(-0.101, 0.036), (-0.062, 0.04), (0.065, 0.04), (0.105, 0.034)],
                brass,
                12,
            )
            for d in (0.11, 0.39, 0.75, 0.844):
                leaf.rod(at(d, 0.135, z), at(d, 0.155, z), 0.016, brass, 6)
        for z in (1.128, 1.468):
            leaf.lathe(
                at(length - 0.09, 0.104, z),
                [(0, 0.051), (0.027, 0.048), (0.047, 0.022)],
                brass,
                18,
                (0, -1, 0),
            )
            leaf.rod(at(length - 0.09, 0.14, z), at(length - 0.09, 0.206, z), 0.018, brass)
        leaf.rod(at(length - 0.09, 0.206, 1.128), at(length - 0.09, 0.206, 1.468), 0.023, brass, 16)
        obj = leaf.finish()
        obj.location = (s * HINGE_X, HINGE_Y, 0)
        obj.rotation_euler.z = radians(39 if s > 0 else 0)
        obj["abertura_graus"] = 90 * s


def service_door():
    oak = madeira("carvalho")
    wood = madeira("nogueira")
    iron, brass, _ = metal()
    p = Part("Acesso à mansão")
    y = 10.079
    p.box((3.654, y, 1.18), (0.073, 1.26, 2.36), wood, 0.006)
    for s in (-1, 1):
        p.box((3.601, y + s * 0.685, 1.199), (0.176, 0.133, 2.399), oak, 0.011)
        p.box((3.516, y + s * 0.61, 1.166), (0.036, 0.041, 2.332), wood)
    p.box((3.598, y, 2.376), (0.187, 1.498, 0.152), oak, 0.01)
    p.box((3.553, y, 2.455), (0.199, 1.584, 0.039), wood)
    for h, t in [(0.475, 0.65), (1.59, 1.06)]:
        p.box((3.609, y, h), (0.048, 0.924, t), oak)
        for s in (-1, 1):
            p.box((3.579, y + s * 0.46, h), (0.041, 0.044, t + 0.05), wood)
            p.box((3.579, y, h + s * t / 2), (0.041, 0.932, 0.05), wood)
    p.box((3.574, y - 0.494, 0.977), (0.035, 0.064, 0.226), iron)
    p.lathe(
        (3.569, y - 0.494, 1.015),
        [(0, 0.046), (0.066, 0.024), (0.095, 0.044), (0.12, 0.034)],
        brass,
        14,
        (-1, 0, 0),
    )
    p.finish()


def fixtures():
    """The lamp bodies are inert props. Lighting belongs to the cutscene."""
    iron, brass, steel = metal()
    glass = mat("Cristal fosco", "eed9ad", 0.255)
    # Six wall lanterns with hexagonal frames and stepped finials.
    for j, (anchor, normal) in enumerate(
        [
            *(((s * 3.66, y, 2.127), (-s, 0, 0)) for s in [-1, 1] for y in [5.70, 9.09]),
            *(((s * 2.87, 12.8, 2.24), (0, -1, 0)) for s in [-1, 1]),
        ]
    ):
        p = Part(f"Arandela {j + 1:02d}")
        x, y, z = [v + 0.277 * d for v, d in zip(anchor, normal)]
        p.lathe(
            anchor, [(0, 0.11), (0.028, 0.118), (0.072, 0.086), (0.093, 0.04)], brass, 18, normal
        )
        p.rod(anchor, (x, y, z), 0.023, brass, 12)
        p.lathe(
            (x, y, z),
            [(-0.058, 0.017), (-0.02, 0.038), (0.055, 0.034), (0.069, 0.082), (0.088, 0.086)],
            brass,
            12,
        )
        p.lathe((x, y, z), [(0.088, 0.073), (0.314, 0.118)], glass, 6)
        p.lathe(
            (x, y, z),
            [
                (0.31, 0.139),
                (0.34, 0.14),
                (0.416, 0.035),
                (0.432, 0.025),
                (0.459, 0.026),
                (0.485, 0.006),
            ],
            brass,
            6,
        )
        p.lathe((x, y, z), [(0.312, 0.143), (0.321, 0.143)], iron, 6)
        for i in range(6):
            a = tau * i / 6
            p.rod(
                (x + 0.074 * cos(a), y + 0.074 * sin(a), z + 0.074),
                (x + 0.124 * cos(a), y + 0.124 * sin(a), z + 0.317),
                0.008,
                brass,
            )
        p.finish()
    for i, y in enumerate([4.83, 8.37]):
        p = Part(f"Pendente de oficina {i + 1:02d}")
        p.lathe(
            (0, y, 3.127),
            [
                (0, 0.019),
                (0.241, 0.019),
                (0.26, 0.047),
                (0.35, 0.036),
                (0.385, 0.094),
                (0.409, 0.098),
            ],
            brass,
        )
        p.lathe(
            (0, y, 3.127),
            [(-0.044, 0.18), (-0.038, 0.185), (0.017, 0.064), (0.088, 0.046), (0.092, 0.051)],
            brass,
            32,
        )
        p.lathe(
            (0, y, 3.127),
            [(-0.183, 0.03), (-0.154, 0.059), (-0.092, 0.064), (-0.033, 0.039)],
            glass,
            18,
        )
        for z, r in [(-0.104, 0.078), (-0.167, 0.067)]:
            p.lathe((0, y, 3.127 + z), [(0, r), (0.008, r)], steel, 20)
        for j in range(8):
            a = tau * j / 8
            p.chain(
                [
                    (cos(a) * r, y + sin(a) * r, 3.127 + z)
                    for z, r in [(-0.01, 0.077), (-0.103, 0.078), (-0.174, 0.066), (-0.202, 0.02)]
                ],
                0.0045,
                iron,
                6,
            )
        p.finish()


def entrance():
    # Reverse-angle wall, behind the principal camera. Keep the paving
    # outside the doors level with the set for an uninterrupted walk.
    p = Part("Soleira de pedra")
    p.box((0, 14.58, -0.092), (5.44, 3.46, 0.182), mat("Pedra de soleira", "726e65", 0.73), 0.006)
    p.finish()
    p = Part("Parede junto à câmera")
    wood = madeira("nogueira")
    p.box((0, -0.87, 2), (7.46, 0.215, 4.04), mat("Argamassa", "877366"))
    p.face(
        [p.point(v) for v in [(HALF, -0.814, 3.93), (-HALF, -0.814, 3.93), (0, -0.814, RIDGE)]],
        mat("Argamassa", "877366"),
    )
    bricks = tijolos()
    rng = Random(125)
    for j in range(37):
        z = 1.05 + 0.119 * (j + 0.5)
        for k in range(24):
            x = (k - 11 - (j % 2) * 0.5) * 0.333
            if abs(x) < 3.85 and z < RIDGE - abs(x) * 0.38:
                p.box((x, -0.768, z), (0.324, 0.061, 0.11), rng.choice(bricks), 0.005)
    p.box((0, -0.728, 0.525), (7.42, 0.063, 1.05), wood)
    for z in (0.08, 1.02):
        p.box((0, -0.687, z), (7.40, 0.098, 0.125), wood)
    for i in range(11):
        p.box((0.731 * (i - 5), -0.688, 0.55), (0.068, 0.066, 0.91), wood)
    p.finish()


def shell():
    floor()
    walls()
    entrance()
    timber()
    for s in (-1, 1):
        window(s)
    gate()
    service_door()
