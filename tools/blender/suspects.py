"""Blender 5.3. Run from the repository with blender -b -t 4 -P tools/blender/suspects.py.
Coordinates in mm, x to portrait right, y forward, z up. Export facing Godot -Z.
"""

import bpy
from math import sin, cos, pi, exp, radians
from mathutils import Vector, Quaternion
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets/models/characters"
# Height, tailoring, hair, complexion, nose x, eyes y, portrait silhouette
# measured on a 345 x 460 reference grid. The final point is the chin.
CARDS = {
    "coronel_brandao": (
        1800,
        "665537",
        "736556",
        "c28963",
        162,
        162,
        [
            (104, 161, 181),
            (109, 147, 194),
            (123, 136, 207),
            (151, 135, 211),
            (175, 139, 207),
            (198, 143, 199),
            (210, 150, 187),
            (216, 157, 173),
        ],
    ),
    "delegado_moura": (
        1780,
        "ac865a",
        "37261d",
        "bb7b55",
        186,
        157,
        [
            (126, 157, 196),
            (139, 150, 204),
            (153, 150, 203),
            (171, 154, 201),
            (187, 164, 198),
            (197, 175, 192),
            (199, 180, 188),
        ],
    ),
    "dona_branca": (
        1700,
        "ecd9b6",
        "c6b7a4",
        "daa27d",
        163,
        161,
        [
            (102, 159, 180),
            (108, 146, 197),
            (126, 131, 213),
            (145, 127, 220),
            (162, 133, 217),
            (175, 141, 203),
            (195, 144, 195),
            (206, 152, 181),
            (209, 159, 170),
        ],
    ),
    "dra_verde": (
        1720,
        "215237",
        "291b19",
        "d29973",
        182,
        140,
        [
            (91, 165, 183),
            (97, 150, 196),
            (111, 139, 205),
            (131, 136, 205),
            (148, 144, 200),
            (164, 153, 196),
            (177, 165, 188),
            (179, 177, 186),
        ],
    ),
    "madame_violeta": (
        1740,
        "512046",
        "251623",
        "d29573",
        184,
        165,
        [
            (116, 157, 179),
            (124, 145, 195),
            (143, 136, 205),
            (158, 138, 206),
            (178, 151, 198),
            (195, 161, 192),
            (202, 173, 187),
            (203, 178, 184),
        ],
    ),
    "professor_lima": (
        1770,
        "754c32",
        "3c281e",
        "c58b64",
        188,
        143,
        [
            (82, 162, 191),
            (90, 147, 202),
            (110, 135, 213),
            (131, 137, 209),
            (156, 144, 208),
            (180, 154, 201),
            (192, 169, 194),
            (195, 177, 188),
        ],
    ),
    "sr_marinho": (
        1790,
        "202e49",
        "a69b8d",
        "c78b65",
        165,
        133,
        [
            (87, 161, 178),
            (92, 150, 190),
            (106, 140, 199),
            (130, 141, 199),
            (148, 145, 194),
            (165, 149, 187),
            (176, 156, 179),
            (178, 161, 171),
        ],
    ),
    "srta_rosa": (
        1710,
        "8e1d22",
        "311c17",
        "da976c",
        188,
        175,
        [
            (118, 161, 180),
            (125, 147, 199),
            (142, 135, 213),
            (165, 129, 214),
            (180, 142, 208),
            (198, 153, 204),
            (216, 165, 196),
            (221, 178, 191),
        ],
    ),
}
GOLD, PEARL, INK = "d7a352", "ffedca", "20191a"


def tint(c, scale=1):
    return tuple(min(1, (int(c[i : i + 2], 16) / 255) ** 1.78 * scale) for i in (0, 2, 4)) + (1,)


class Figure:
    def __init__(self, name):
        self.name = name
        self.links = {}
        self.axes = {}
        self.blends = {}
        self.raised = set()
        self.colonel = name == "coronel_brandao"
        self.detective = name == "delegado_moura"
        self.white = name == "dona_branca"
        self.doctor = name == "dra_verde"
        self.violet = name == "madame_violeta"
        self.professor = name == "professor_lima"
        self.marine = name == "sr_marinho"
        self.rosa = name == "srta_rosa"
        self.woman = self.white or self.doctor or self.violet or self.rosa
        self.holder = (
            0
            if self.white or self.detective
            else 1 if self.violet or self.professor or self.doctor else None
        )
        self.height_scale = CARDS[name][0] / (1790 if self.violet else 1764 if self.detective else 1731)
        self.vertices, self.faces, self.uv, self.colors, self.parts, self.materials = (
            [],
            [],
            [],
            [],
            [],
            [],
        )
        self.bone = "spine"

    def point(self, v, color, uv=(0, 0)):
        x, y, z = v
        if self.bone == "head":
            z = 1465 + (z - 1500) * 1.08
            y += 10
        self.vertices.append((-x * 0.001, y * 0.001, z * self.height_scale * 0.001))
        self.uv.append(uv)
        self.colors.append(tint(color) if isinstance(color, str) else color)
        self.parts.append(self.bone)
        return len(self.vertices) - 1

    def face(self, indices, material=0):
        self.faces.append(indices)
        self.materials.append(material)

    def link(self, a, b, material=0):
        for j in range(len(a)):
            self.face((a[j - 1], a[j], b[j], b[j - 1]), material)

    def loft(self, rows, c, n=16, pleat=0):
        # Each ring stores altitude, half-width, half-depth and optional center.
        for i, (z, w, d, *off) in enumerate(rows):
            x, y = (off + [0, 0])[:2]
            ring = []
            for j in range(n):
                t = j * 2 * pi / n
                r = 1 + pleat * cos(10 * t)
                ring.append(self.point((x + w * sin(t) * r, y + d * cos(t) * r, z), c))
            if i:
                self.link(prev, ring)
            else:
                self.face(ring[::-1])
            prev = ring
        self.face(prev)

    def oval(self, x, y, z, w, d, h, c, n=10):
        self.loft(
            [
                (z + h * sin(t), w * cos(t), d * cos(t), x, y)
                for t in (-1.48, -0.93, -0.45, 0, 0.45, 0.93, 1.48)
            ],
            c,
            n,
        )

    def tube(self, path, r, c, n=7):
        path = list(map(Vector, path))
        for i, p in enumerate(path):
            axis = (path[min(i + 1, len(path) - 1)] - path[max(0, i - 1)]).normalized()
            u = axis.orthogonal().normalized() if not i else (u - axis * u.dot(axis)).normalized()
            v = u.cross(axis)
            radius = r[i] if isinstance(r, list) else r
            ring = [
                self.point(p + radius * (u * cos(2 * pi * j / n) + v * sin(2 * pi * j / n)), c)
                for j in range(n)
            ]
            if i:
                self.link(prev, ring)
            else:
                self.face(ring[::-1])
            prev = ring
        self.face(prev)

    def panel(self, pts, c, trim=None):
        indices = [self.point(p, c) for p in pts]
        for i in range(2, len(indices)):
            self.face((indices[0], indices[i - 1], indices[i]))
        if trim:
            self.tube(pts + [pts[0]], 1.8, trim)

    def portrait(self):
        self.bone = "head"
        _, _, hair, skin, nose, eyes, outline = CARDS[self.name]
        # Landmarks on the card, followed by widths and projection in millimeters.
        tip, mouth, width, projection, jaw = {
            "srta_rosa": (193, 205, 76, 20, 0.79),
            "madame_violeta": (179, 189, 75, 21, 0.80),
            "dona_branca": (179, 191, 78, 22, 0.88),
            "dra_verde": (155, 164, 73, 21, 0.80),
            "sr_marinho": (150, 162, 79, 26, 0.92),
            "professor_lima": (164, 175, 76, 29, 0.87),
            "delegado_moura": (172, 183, 80, 30, 0.91),
            "coronel_brandao": (181, 196, 82, 29, 0.96),
        }[self.name]
        chin = outline[-1][0]
        scale = (246 if not self.detective else 209) / (chin - outline[0][0])
        skin = tuple(value**0.72 for value in tint(skin))
        ear_z = 1500 + (chin - eyes) * scale - 14
        # Contours from chin to crown. Move the hinge of the jaw upward
        # towards the ear and roll the portrait around both cheekbones.
        steps = 60
        for i in range(55):
            f = i / 54
            y = chin - f * (chin - outline[0][0])
            a, b = next((a, b) for a, b in zip(outline, outline[1:]) if a[0] <= y <= b[0])
            u = (y - a[0]) / (b[0] - a[0])
            l, r = [a[j] * (1 - u) + b[j] * u for j in (1, 2)]
            # Remove painted ears before adding the sculpted outer ear.
            if self.professor or self.detective or self.rosa or self.doctor:
                l += (9 if self.professor else 5) * exp(-(((y - eyes - 3) * scale / 36) ** 2))
            elif self.colonel or self.marine:
                r -= 5 * exp(-(((y - eyes - 3) * scale / 36) ** 2))
            offset = (nose - (l + r) / 2) * min(1, f * 7) * min(1, (1 - f) * 4)
            ring = []
            for j in range(steps):
                t = 2 * pi * j / steps
                front = max(0, cos(t))
                sx = sin(t)
                # The reference is turned slightly. Recenter the nose without
                # mirroring the asymmetric hairline or the mouth.
                tx = (l + r) / 2 + (r - l) * 0.5 * sx + offset * (1 - sx * sx) * 0.68
                z = 1500 + f * scale * (chin - outline[0][0])
                z += max(0, 1 - f / 0.43) ** 2 * (1 - cos(t)) * 12
                x = (
                    width
                    * sx
                    * min(1, (0.075 + f * 3.75) ** 0.5)
                    * min(1, (0.03 + (1 - f) * 3.9) ** 0.5)
                )
                x *= jaw + (1 - jaw) * min(1, f * 3.5)

                def bump(px, py, w, h):
                    return exp(-(((x - px) / w) ** 2) - (((y - py) * scale) / h) ** 2)

                relief = projection * 0.72 * bump(0, tip, 15, 13) + 9 * bump(0, (eyes + tip) / 2, 10, 26)
                relief += 8 * bump(0, mouth - 1, 24, 5) + 6 * bump(0, mouth + 2, 20, 5)
                relief += 7 * bump(0, chin - 4, 25, 12) - 3 * bump(0, mouth + 5, 19, 6)
                for s in (-1, 1):
                    relief += 6 * bump(s * 11, tip + 1, 7, 6) + 6 * bump(s * 38, eyes + 10, 19, 20)
                    relief += 5 * bump(s * 30, eyes - 5, 24, 9) - 7 * bump(s * 31, eyes, 17, 10)
                # Keep a continuous tangent across the temples. The nape
                # tucks into the neck while the lips project beyond the chin.
                taper = min(1, ((1 - f) * 3.7 + 0.02) ** 0.5)
                depth = min(1, (f * 3.4 + 0.06) ** 0.5)
                yy = cos(t) * (96 if front else 104) * depth * taper
                yy += (1 - depth) * 66 + front * relief
                yy -= max(0, f - 0.68) ** 2 * 280
                color = hair if z > ear_z - 31 else skin
                ring.append(self.point((x, yy, z), color, (tx / 345, 1 - y / 460)))
            if i:
                for j in range(steps):
                    self.face(
                        (prev[j - 1], prev[j], ring[j], ring[j - 1]),
                        int(cos((j - 0.5) * 2 * pi / steps) > 0),
                    )
            else:
                self.face(ring[::-1], 1)
            prev = ring
        self.face(prev)
        for s in (-1, 1):
            x = s * (width - 2)
            self.oval(x, -2, ear_z, 13, 16, 28, skin)
            self.oval(x + s * 11, 0, ear_z, 3, 10, 17, tint(CARDS[self.name][3], 0.68))
            self.tube(
                [
                    (x + s * 9, 10, ear_z + 5),
                    (x + s * 9, 9, ear_z + 19),
                    (x + s * 8, -4, ear_z + 24),
                    (x + s * 9, -14, ear_z + 10),
                    (x + s * 10, -10, ear_z - 9),
                    (x + s * 9, 1, ear_z - 19),
                ],
                [2, 4, 4, 4, 3, 2],
                skin,
            )
            if self.woman:
                self.oval(x + s * 9, 8, ear_z - 21, 7, 7, 7, GOLD)
                if not self.doctor:
                    self.tube([(x + s * 9, 8, ear_z - 22), (x + s * 9, 8, ear_z - 36)], 2, GOLD)
                    self.oval(x + s * 9, 8, ear_z - 39, 6, 6, 10, PEARL if not self.violet else "ab67b1")
            if self.professor or self.doctor:
                self.tube(
                    [
                        (s * 61, 68, ear_z + 13),
                        (s * 75, 47, ear_z + 15),
                        (s * 83, 1, ear_z + 22),
                        (s * 82, -16, ear_z + 13),
                    ],
                    2.4,
                    "775332",
                )
        self.hair(hair, width, ear_z)

    def lock(self, points, widths, color, sides):
        curve = []
        radii = []
        for i in range(len(points) - 1):
            for t in (0.2, 0.8):
                curve.append(Vector(points[i]).lerp(Vector(points[i + 1]), t))
                radii.append(widths[i] * (1 - t) + widths[i + 1] * t)
        self.tube(curve, radii, color, sides)

    def hair(self, hair, width, ear_z):
        if self.detective:
            self.oval(0, -52, 1607, 76, 55, 46, hair, 18)
            self.loft([(1668, 145, 157), (1674, 149, 161), (1678, 142, 155)], "765738", 40)
            self.loft(
                [
                    (1676, 99, 112),
                    (1692, 97, 111),
                    (1766, 80, 96),
                    (1774, 71, 89),
                    (1777, 39, 60),
                    (1762, 22, 35),
                ],
                "806242",
                32,
            )
            self.loft([(1677, 101, 115), (1703, 98, 111)], "392920", 32)
            self.tube(
                [(145 * sin(j * pi / 20), 158 * cos(j * pi / 20), 1674) for j in range(41)], 3, "46301e"
            )
            self.panel([(-91, 53, 1677), (-80, 70, 1705), (-99, 8, 1694)], "251b17")
        # Layered strands bridge the hairline at the temples and wrap to the back.
        top = 1677 if self.detective else 1740
        self.oval(
            0,
            -46,
            top - 70 if self.detective else top - 84,
            width + 2,
            71,
            70 if self.detective else 85,
            hair,
            24,
        )
        self.oval(0, -57, ear_z + 13, width - 6, 58, 63, hair, 18)
        if self.woman:
            self.oval(0, -94, 1583, 76, 52, 59, hair, 18)
        for s in (-1, 1):
            for k in range(9):
                f = k / 9
                w = width - 1
                z = ear_z + 15 + (top - ear_z - 25) * f
                path = [
                    (s * w * 0.65, 34, z + 1),
                    (s * w * 0.92, 21, z + 4),
                    (s * w, 0, z),
                    (s * w * 0.94, -42, z - 13),
                    (s * w * 0.7, -87, z - 27),
                    (s * w * 0.22, -109, z - 37),
                ]
                if self.woman:
                    wave = 7 * sin(k * 1.5)
                    path = [
                        (s * (x * s + wave), y, h + 7 * cos(k + j)) for j, (x, y, h) in enumerate(path)
                    ]
                path = [(x * (1 - 0.56 * f**4), y, h) for x, y, h in path]
                # Arc from the temple to the nape, tilted towards the crown.
                path = [
                    (x, y, h + sin(j * pi / 5) * 11 - 6 * (j == 0)) for j, (x, y, h) in enumerate(path)
                ]
                self.lock(path, [4, 10, 12, 13, 12, 5], tint(hair, 0.82 + 0.09 * (k % 4)), 8)
            for k in range(6):
                f = k / 6
                path = [
                    (s * (width - 8), 24, ear_z + 23 + f * 48),
                    (s * (width + 2), 8, ear_z + 31 + f * 51),
                    (s * (width + 3), -39, ear_z + 9 + f * 54),
                    (s * (width - 6), -71, ear_z - 11 + f * 59),
                    (s * 35, -107, ear_z - 32 + f * 65),
                ]
                self.lock(path, [1, 3, 4, 4, 1], tint(hair, 0.61 + 0.19 * (k % 3)), 5)
            if self.woman:
                for j in range(5):
                    z = ear_z + 44 - j * 23
                    path = [
                        (s * 57, 19, z + 10),
                        (s * 74, 8, z + 7),
                        (s * (86 + 5 * sin(j)), -23, z - 16),
                        (s * 76, -67, z - 3),
                        (s * 52, -102, z - 12),
                        (s * 14, -131, z - 14),
                    ]
                    self.lock(path, [2, 9, 15, 20, 18, 6], tint(hair, 0.82 + 0.21 * (j % 3)), 10)

        if self.violet:
            for k in range(3):
                curve = [
                    (65, 22, 1694),
                    (81, 14, 1744),
                    (63 + k * 15, 1, 1781),
                    (21 + k * 30, -15, 1801 - k * 9),
                ]
                self.tube(curve, [4, 10, 8, 1], "67245b")
                for j in range(9):
                    p = Vector(curve[1]).lerp(Vector(curve[2]), j / 9)
                    self.tube(
                        [p, p + Vector((9, 0, 13)), p + Vector((13, 0, 22))], [2, 3, 0.4], "833365", 5
                    )

    def tailoring(self, coat, waist, shoulder, hem):
        # Four horizontal sections from waist to neckline. The three abscissas
        # follow each portrait's perspective: left seam, closure, right seam.
        panels = {
            "coronel_brandao": [
                (98, 148, 236, 309),
                (99, 154, 236, 279),
                (108, 159, 228, 241),
                (144, 164, 202, 226),
            ],
            "delegado_moura": [
                (127, 194, 221, 288),
                (127, 191, 218, 265),
                (121, 182, 215, 224),
                (155, 178, 201, 208),
            ],
            "dona_branca": [
                (115, 149, 209, 301),
                (115, 149, 221, 272),
                (129, 158, 224, 236),
                (155, 172, 198, 217),
            ],
            "dra_verde": [
                (133, 192, 210, 289),
                (132, 191, 211, 276),
                (125, 179, 209, 220),
                (152, 169, 189, 192),
            ],
            "madame_violeta": [
                (140, 171, 185, 287),
                (124, 191, 210, 273),
                (121, 174, 199, 244),
                (152, 169, 185, 218),
            ],
            "professor_lima": [
                (116, 187, 220, 290),
                (112, 188, 225, 267),
                (114, 180, 219, 218),
                (144, 172, 197, 201),
            ],
            "sr_marinho": [
                (121, 150, 205, 279),
                (122, 155, 225, 252),
                (123, 161, 222, 202),
                (151, 170, 196, 183),
            ],
            "srta_rosa": [
                (136, 196, 222, 323),
                (138, 197, 219, 293),
                (131, 179, 212, 264),
                (151, 170, 190, 237),
            ],
        }[self.name]
        dress = self.rosa or self.violet
        sections = [
            (1062, waist, 119),
            (1238, shoulder, 163 if self.woman else 149),
            (1360, shoulder, 117),
            (1432, 71, 77),
        ]
        # The painted front is part of the same manifold as the tailored back.
        # Vary the shoulder slope and the curvature of the bust between rings.
        n = 48
        for i in range(13):
            row = min(2, i // 4)
            f = i / 4 - row

            def between(data):
                return [a + (b - a) * f for a, b in zip(data[row], data[row + 1])]

            z, w, d = between(sections)
            l, mid, r, v = between(panels)
            if row == 2:
                w += (shoulder - 71) * f * (1 - f) * 0.95
            ring = []
            for j in range(n):
                t = j * 2 * pi / n
                a, b = sin(t), cos(t)
                x = mid + a * (r - mid if a > 0 else mid - l)
                y = v + abs(a) ** 2 * (8 if i > 8 else 0)
                front = b > 0
                depth = d * b
                if front and self.woman:
                    depth += 10 * exp(-(((abs(a) - 0.43) / 0.28) ** 2) - ((z - 1230) / 58) ** 2)

                color = (
                    coat
                    if not dress or z < 1300
                    else tuple(value**0.72 for value in tint(CARDS[self.name][3]))
                )
                ring.append(self.point((w * a, depth, z), color, (x / 345, 1 - y / 460)))
            if i:
                for j in range(n):
                    self.face(
                        (prev[j - 1], prev[j], ring[j], ring[j - 1]),
                        int(cos((j - 0.5) * 2 * pi / n) > 0),
                    )
            else:
                self.face(ring[::-1])
            prev = ring
        self.face(prev)
        dark = tint(coat, 0.58)
        if dress:
            for s in (-1, 1):
                # Shoulder straps, or the low, pleated shawl on Violeta.
                if self.violet:
                    for k in range(3):
                        self.tube(
                            [
                                (s * 131, -87, 1313 - k * 17),
                                (s * 214, -8, 1314 - k * 17),
                                (s * 216, 62, 1298 - k * 16),
                                (s * 142, 105, 1282 - k * 16),
                                (s * 75, 156, 1256 - k * 14),
                                (0, 164, 1225 - k * 10),
                            ],
                            [15, 24, 21, 19, 15, 8],
                            tint(coat, 1.22 - k * 0.16),
                            10,
                        )
                    self.oval(0, 171, 1226, 22, 8, 28, GOLD)
                    self.oval(0, 178, 1226, 16, 9, 22, "8b4798")
                else:
                    self.tube(
                        [
                            (s * 139, -74, 1350),
                            (s * 140, 1, 1397),
                            (s * 144, 51, 1376),
                            (s * 144, 72, 1337),
                        ],
                        [12, 12, 9, 3],
                        coat,
                        10,
                    )
            self.loft([(1043, 150, 129), (1067, 145, 125)], dark, 36)
            self.oval(0, 131, 1055, 21, 6, 13, GOLD)
            self.oval(0, 137, 1055, 14, 4, 9, coat)
        else:
            for s in (-1, 1):
                if self.colonel or self.detective:
                    self.tube(
                        [(s * 102, 9, 1421), (s * 162, 10, 1400), (s * 216, 12, 1376)],
                        [14, 21, 14],
                        dark,
                    )
                    for j in range(3 if self.colonel else 1):
                        self.oval(s * (129 + 32 * j), 26, 1412 - 12 * j, 9, 7, 7, GOLD)
                # Back princess seams and the edge of the vent.
                self.tube(
                    [
                        (s * 104, -132, hem),
                        (s * 93, -130, 925),
                        (s * 72, -104, 1062),
                        (s * 87, -132, 1230),
                        (s * 111, -98, 1360),
                    ],
                    2,
                    dark,
                )

            if self.doctor:
                self.tube(
                    [
                        (-106, 131, 1181),
                        (-140, 108, 1324),
                        (-91, 39, 1420),
                        (-55, -59, 1427),
                        (54, -60, 1427),
                        (95, 41, 1417),
                        (125, 108, 1312),
                        (124, 127, 1235),
                    ],
                    6,
                    INK,
                    8,
                )
                self.tube(
                    [(-106, 131, 1181), (-143, 125, 1190), (-155, 109, 1240), (-141, 108, 1270)],
                    4,
                    "aba89c",
                )
                self.oval(124, 134, 1235, 21, 8, 22, "aaaca9")
                self.oval(124, 141, 1235, 15, 5, 16, "474b48")
            if self.professor:
                self.tube([(133, 108, 1158), (129, 111, 1234)], 4, INK)
                self.oval(129, 113, 1234, 5, 5, 7, GOLD)
        if not dress:
            # Lower panels are cut from plain cloth. The cards stop at the waist.
            self.loft(
                [
                    (hem, waist + 42, 148),
                    (hem + 21, waist + 41, 148),
                    (915, waist + 32, 139),
                    (1032, waist + 4, 122),
                    (1064, waist, 119),
                ],
                coat,
                40,
                0.015,
            )
            for side in (-1, 1):
                self.tube([(side * 52, 146, hem + 2), (side * 12, 144, 910), (0, 124, 1061)], 2, dark)
                if not self.detective and not self.white:
                    self.panel(
                        [
                            (side * 56, 135, 965),
                            (side * 157, 93, 990),
                            (side * 157, 96, 958),
                            (side * 56, 141, 935),
                        ],
                        coat,
                        dark,
                    )
            for z, d in [(1019, 125), (923, 142), (828, 151)]:
                self.oval(0, d + 3, z, 10, 6, 10, GOLD if self.colonel else dark, 8)
            if self.detective:
                for side in (-1, 1):
                    self.tube([(side * 107, 130, 893), (side * 161, 104, 761)], 7, dark)
                self.loft([(937, 207, 143), (981, 200, 139)], dark, 32)
                self.panel(
                    [(-26, 151, 980), (26, 151, 980), (26, 151, 949), (-26, 151, 949)], coat, GOLD
                )
        if self.violet:
            self.oval(0, 139, 1336, 8, 7, 11, "85366d")

    def body(self):
        _, coat, _, skin, *_ = CARDS[self.name]
        skin = tuple(value**0.72 for value in tint(skin))
        dark = tint(coat, 0.57)
        dress = self.rosa or self.violet
        suit = "312b29" if self.detective else coat
        waist = 139 if self.woman else 176
        shoulder = 177 if self.woman else 209
        self.loft([(1360, 84, 76), (1430, 62, 66), (1501, 51, 57), (1542, 61, 67)], skin)
        for side, s in enumerate((-1, 1)):
            self.bone = "leg" + str(side)
            x = 89 * s
            self.loft(
                [
                    (0, 62, 127, x, 38),
                    (16, 63, 131, x, 39),
                    (44, 58, 124, x, 37),
                    (68, 54, 91, x, 14),
                    (111, 48, 64, x),
                ],
                INK,
            )
            if not (dress or self.white):
                self.loft(
                    [
                        (69, 76, 83, x),
                        (98, 78, 84, x),
                        (122, 71, 76, x),
                        (398, 70, 82, x),
                        (473, 76, 85, x, 9),
                        (510, 72, 78, x, 10),
                        (810, 89, 104, x),
                        (943, 92, 107, x),
                    ],
                    tint(suit, 0.65),
                )
                self.tube([(x, 84, 104), (x, 95, 475), (x, 106, 797)], 2, dark)
        self.bone = "spine"
        if dress or self.white:
            self.loft(
                [
                    (62, 279, 244, 0, -28),
                    (84, 275, 243, 0, -28),
                    (328, 224, 190, 0, -13),
                    (637, 185, 148),
                    (845, 197, 148),
                    (918, 181, 142),
                    (1064, 142 if dress else 134, 120),
                ],
                coat,
                60,
                0.041,
            )
        hem = 528 if self.detective else (882 if dress else 774)
        self.tailoring(coat, waist, shoulder, hem)
        # Arm and hand poses are authored in the same local space as their props.
        self.elbows = {}
        self.arms(coat, skin, shoulder)

    def joint(self, name, start, end, parent):
        """Convert a pair of portrait landmarks into a Blender rest bone."""

        def world(point):
            x, y, z = point
            return Vector((-x, y, z * self.height_scale)) * 0.001

        self.links[name] = (world(start), world(end), parent)

    def digit(self, name, points, radii, glove, normal, sides=8):
        # Five cross sections: palm overlap, knuckle, two hinges and tip.
        # Blend the shared vertices at each hinge instead of separating the skin.
        start = len(self.vertices)
        self.tube(points, radii, glove, sides)
        parent = self.palm
        for k in range(3):
            key = f"{name}_{k}"
            self.joint(key, points[k + 1], points[k + 2], parent)
            a, b, _ = self.links[key]
            inward = Vector((normal.x, -normal.y, -normal.z * self.height_scale))
            direction = (b - a).normalized()
            self.axes[key] = (direction.cross(inward).normalized(), inward.normalized())
            for i in range(start + (k + 1) * sides, start + (k + 2) * sides):
                self.parts[i] = key
                self.blends[i] = (parent, 0.45)
            parent = key
        self.parts[start + 4 * sides : start + 5 * sides] = [parent] * sides
        # The nail is rigidly attached to the distal phalanx.
        self.bone = parent

    def hand(self, wrist, s, raised, glove):
        # A local frame follows the palm, with the thumb on the radial side.
        # Curl individual phalanges around the prop or into a relaxed fist.
        origin = Vector(wrist)
        if raised:
            reach = Vector((-s, 0, 0.29 if self.violet else 0.17)).normalized()
            across = Vector((reach.z * s, 0, abs(reach.x)))
            normal = Vector((0, 1, 0))
        else:
            reach = Vector((-s * 0.12, 0.1, -1)).normalized()
            across = Vector((0, 1, 0.1)).normalized()
            normal = Vector((s, 0, -0.12)).normalized()

        def local(a, b, d):
            return origin + reach * a + across * b + normal * d

        side = int(s > 0)
        self.palm = f"wrist{side}"
        if raised:
            self.raised.add(side)
        self.joint(self.palm, wrist, local(66, 0, 0), self.bone)
        self.bone = self.palm
        for k, (a, w, h) in enumerate(
            [(-14, 26, 21), (7, 30, 18), (39, 38, 20), (68, 36, 14), (77, 30, 9)]
        ):
            ring = [
                self.point(local(a, w * sin(j * pi / 6), h * cos(j * pi / 6)), glove) for j in range(12)
            ]
            if k:
                self.link(prev, ring)
            else:
                self.face(ring[::-1])
            prev = ring
        self.face(prev)
        nail = "a14337" if self.rosa else "ecc5a7"
        for j, length in enumerate([65, 73, 67, 53]):
            base = 24 - j * 16
            spread = (1.5 - j) * 3
            bend = (14 if self.holder == side else 19) if raised else 24
            if self.white and side == 0:
                bend = 11
            if self.professor and side == 1:
                bend = 9
            if self.professor and s < 0 and j == 0:
                length, bend = 78, 8
            finger = [
                local(58, base, 3),
                local(76, base, 6),
                local(72 + length * 0.43, base + spread, 7),
                local(71 + length * 0.78, base + spread, 4 - bend * 0.35),
                local(67 + length, base + spread, -bend),
            ]
            digit = ("index", "middle", "ring", "little")[j]
            self.bone = self.palm
            self.digit(f"{digit}{side}", finger, [9, 9, 8, 7, 4], glove, normal)
            if not self.violet:
                p = finger[-2].lerp(finger[-1], 0.48) + normal * 5
                self.tube([p - reach * 5, p + reach * 4 - normal * 3], [4, 3], nail, 6)
        self.bone = self.palm
        self.digit(
            f"thumb{side}",
            [
                local(12, 16, -3),
                local(31, 31, -5),
                local(46, 43, -14),
                local(62, 47, -25),
                local(76, 39, -31),
            ],
            [16, 15, 12, 10, 6],
            glove,
            across,
            9,
        )
        if self.white or self.violet or self.rosa:
            self.bone = f"ring{side}_0"
            p = local(82, -8, 6)
            self.tube([p - reach * 3, p + reach * 3], 10, GOLD, 9)
            self.oval(*(p + normal * 10), 4, 4, 4, PEARL if self.white else "a53d59", 6)

    def prop(self):
        # Rigid grip. A fan opens around its rivet independently of the palm.
        self.bone = "accessory"
        grip = self.links[self.palm][1]
        self.links[self.bone] = (grip, grip + Vector((0, 0, 0.06)), self.palm)
        if self.white:
            for j in range(13):
                self.bone = f"rib_{j}"
                self.joint(self.bone, (15, 231, 1002), (15, 231, 1092), "accessory")
                theta = 0.08 + j * 0.074
                edge = (15 + 185 * sin(theta), 225, 1002 + 185 * cos(theta))
                grip = (15, 231, 1002)
                if j:
                    start = len(self.parts)
                    self.panel([grip, prev, edge], PEARL if j % 2 else "dbc29b")
                    self.parts[start + 1] = f"rib_{j-1}"
                    self.tube([prev, edge], 3, GOLD)
                    self.parts[start + 3 : start + 10] = [f"rib_{j-1}"] * 7
                self.tube([grip, edge], [3, 1.7], GOLD if j in (0, 12) else "b19361")
                prev = edge
            self.bone = "accessory"
            self.oval(16, 236, 1003, 8, 6, 8, GOLD)
        elif self.professor:
            # Open book, gold tooling and two page blocks.
            for side in (-1, 1):
                for i in range(4):
                    a = (0, 225 - i * 3, 946 + i * 2)
                    b = (151 * side, 187 - i * 6, 983 + i * 4)
                    c = (151 * side, 162 - i * 6, 1151 + i * 4)
                    d = (0, 200 - i * 3, 1114 + i * 2)
                    self.panel([a, b, c, d], "542916" if not i else PEARL, GOLD if not i else "b8966e")
                self.tube([(side * 8, 227, 952), (side * 8, 202, 1113)], 3, GOLD)
                self.tube([(side * 21, 205, 1098), (side * 142, 172, 1129)], 2, GOLD)
            self.tube([(0, 222, 946), (0, 198, 1116)], 10, "4a2819")
        elif self.doctor:
            self.panel(
                [(-8, 215, 953), (141, 198, 1012), (197, 156, 1245), (51, 173, 1187)], "593b25", INK
            )
            self.panel([(2, 218, 968), (135, 204, 1020), (186, 162, 1229), (57, 179, 1177)], PEARL, GOLD)
            for j in range(6):
                self.tube(
                    [
                        (58 - 4 * j, 188 + 4 * j, 1150 - 16 * j),
                        (157 - 4 * j, 177 + 4 * j, 1189 - 16 * j),
                    ],
                    1.6,
                    "916d50",
                )
            self.tube([(94, 178, 1197), (148, 172, 1219)], 6, "968878")
        elif self.violet:
            self.panel(
                [(35, 205, 1197), (119, 205, 1181), (140, 190, 1312), (56, 190, 1328)], "402435", GOLD
            )
            for r in (14, 23):
                self.tube(
                    [(90 + r * cos(j * pi / 8), 201, 1256 + r * sin(j * pi / 8)) for j in range(17)],
                    1.5,
                    GOLD,
                )
            self.oval(90, 205, 1256, 6, 4, 8, "e8c27e")
        elif self.detective:
            # Slanted case file with the original CASO label projected onto it.
            pts = [(-203, 195, 1026), (-62, 224, 931), (48, 192, 1089), (-93, 163, 1184)]
            self.panel(pts, "b88c57", "59351b")
            self.tube([(-198, 195, 1023), (-90, 166, 1177)], 6, PEARL)
            label = [(-104, 192, 1077), (-35, 204, 1031), (-12, 198, 1064), (-81, 187, 1110)]
            self.face(
                [
                    self.point(p, PEARL, (u / 345, 1 - v / 460))
                    for p, (u, v) in zip(label, [(138, 312), (169, 335), (181, 319), (150, 297)])
                ],
                1,
            )

    def arms(self, coat, skin, shoulder):
        dress = self.rosa or self.violet
        for side, s in enumerate((-1, 1)):
            self.bone = "arm" + str(side)
            x = shoulder * s
            raised = (
                side == 1 and (self.white or self.professor or self.violet or self.doctor or self.marine)
            ) or (
                side == 0
                and (self.professor or self.detective or self.white or self.doctor or self.violet)
            )
            elbow = Vector((x * 1.23, 51 if raised else 15, 1081))
            wrist = Vector((x * 1.23, 68, 824))
            if raised:
                wrist = Vector((s * 151, 246, 1006))
                if self.violet:
                    wrist = Vector((s * 152, 227, 1178 if side else 1080))
                if self.marine:
                    wrist = Vector((141, 211, 1087))
                if self.professor:
                    wrist = Vector((s * 155, 224, 982 if side else 1090))
                if self.white:
                    wrist = Vector((144, 213, 959) if side else (-104, 248, 988))
                if self.doctor and not side:
                    wrist = Vector((-96, 244, 981))
                if self.detective:
                    wrist = Vector((-146, 223, 990))
                if self.doctor and side:
                    wrist = Vector((197, 221, 1044))
            sleeve = skin if dress else coat
            radius = 59 if dress else 73
            joint = 44 if dress else 54
            self.loft(
                [
                    (elbow.z - 22, joint * 0.86, joint * 0.85, elbow.x, elbow.y),
                    (elbow.z + 5, joint, joint, elbow.x, elbow.y),
                    (1150, joint + 4, joint + 6, x * 1.17, elbow.y * 0.73),
                    (1240, radius - 4, radius, x * 1.09, 9),
                    (1320, radius, radius, x),
                    (1352, radius * 0.93, radius * 0.96, x * 0.98),
                    (1378, radius * 0.67, radius * 0.7, x * 0.94),
                    (1392, radius * 0.29, radius * 0.36, x * 0.87),
                ],
                sleeve,
                18,
            )
            self.bone = "forearm" + str(side)
            self.elbows[self.bone] = (-elbow.x * 0.001, elbow.y * 0.001, elbow.z * 0.001)
            fore = coat if self.violet else sleeve
            direction = (wrist - elbow).normalized()
            self.oval(*elbow, joint, joint, joint, fore, 14)
            f = [0, 0.11, 0.22, 0.35, 0.57, 0.83, 0.93, 1]
            widths = [
                joint,
                joint + 3,
                joint + 5,
                joint + 2,
                joint - 4,
                joint - 11,
                joint - 14,
                joint - 16,
            ]
            self.tube([elbow.lerp(wrist, v) for v in f], widths, fore, 16)
            if not dress:
                for u in (0.14, 0.24):
                    p = elbow.lerp(wrist, u)
                    self.tube(
                        [p - direction * 13, p - direction * 4, p + direction * 7],
                        [56, 61, 56],
                        coat,
                        14,
                    )
                self.tube(
                    [wrist - direction * 34, wrist - direction * 19, wrist - direction * 8],
                    [45, 46, 45],
                    coat,
                    16,
                )
                self.tube([wrist - direction * 9, wrist + direction * 6], [38, 36], PEARL, 16)
                for j in range(3):
                    p = wrist - direction * (28 + j * 17) + Vector((s * 40, 15, 0))
                    self.oval(*p, 5, 6, 6, GOLD if self.colonel or self.doctor else INK, 7)
            if self.violet:
                self.tube([elbow, elbow + Vector((-16 * s, -5, 56))], [47, 54], coat, 16)
                self.tube(
                    [elbow + Vector((-16 * s, -5, 56)), elbow + Vector((-16 * s, -5, 63))],
                    50,
                    "68295d",
                    16,
                )
            self.hand(wrist, s, raised, tint(coat, 0.77) if self.violet else skin)
            if side == self.holder:
                self.prop()

    def pose(self, clip, t):
        """Angles in Blender world axes, converted to each joint's rest frame on export."""
        q = {}

        def rotate(name, pitch=0, roll=0, yaw=0):
            q[name] = (
                Quaternion((0, 0, 1), radians(yaw))
                @ Quaternion((0, 1, 0), radians(roll))
                @ Quaternion((1, 0, 0), radians(pitch))
            )

        def ease(a, b):
            f = max(0, min(1, (t - a) / (b - a)))
            return f * f * (3 - 2 * f)

        def pulse(a, b, c, d):
            return ease(a, b) * (1 - ease(c, d))

        phase = 2 * pi * t
        breath = 0.5 - 0.5 * cos(phase)
        stride = sin(phase) if clip == "Walk" else 0
        idle = breath if clip == "Idle" else 0
        push = pulse(0.06, 0.48, 0.68, 0.98) if clip == "OpenDoor" else 0
        point = pulse(0.10, 0.46, 0.69, 0.97) if clip == "Suggest" else 0
        react = pulse(0, 0.28, 0.39, 0.98) if clip == "React" else 0
        bow = ease(0.06, 0.89) if clip == "Eliminated" else 0
        cheer = (0.7 - 0.25 * cos(phase)) if clip == "Celebrate" else 0
        intent = push + point
        # Choose the free hand, preferring an uncrossed arm for a long reach.
        active = 1 if clip == "Suggest" else 0
        if self.holder is not None:
            active = 1 - self.holder
        elif self.marine:
            active = 0
        sign = 1 if active else -1
        rotate(
            "spine",
            -1.25 * idle - 4 * push - 2 * point + 4 * react - 7 * bow + 3 * cheer,
            1.6 * stride + sign * intent,
            3 * stride + sign * 5 * intent,
        )
        rotate(
            "head",
            1.5 * idle + 1.2 * stride - 5 * point + 7 * react - 18 * bow + 7 * cheer,
            -3 * react,
            -sign * 9 * point + 6 * react + 2 * sin(phase) * idle,
        )
        for side in (0, 1):
            s = 2 * side - 1
            raised = side in self.raised
            holds = side == self.holder
            # The elbow leads, followed by the palm and finally the fingers.
            action = intent if side == active else 0
            lag = pulse(0.20, 0.53, 0.72, 1) if side == active and clip in ("Suggest", "OpenDoor") else 0
            support = self.white or self.professor or self.doctor
            swing = (0.7 if support else 2 if raised else 17) * s * stride
            if holds:
                lift = idle * (4 if self.violet else 1.5) + 5 * react + 7 * cheer - 3 * bow
                rotate(f"arm{side}", swing + lift * 0.34 + 2 * intent, 0, -s * 2 * react)
                rotate(f"forearm{side}", lift + 2.7 * intent, 0, s * react)
                tilt = sin(phase) * idle * (8 if self.white else 3)
                rotate(f"wrist{side}", tilt + 2 * react, -s * (lift * 0.48 + tilt), s * 2 * point)
            elif raised:
                rotate(f"arm{side}", swing + 17 * action + 3 * react + 9 * cheer, -s * 7 * action, 0)
                rotate(
                    f"forearm{side}",
                    15 * action + 3 * intent + 9 * react + 11 * cheer - 6 * bow + 1.2 * idle,
                    0,
                    s * (39 * action + 9 * cheer),
                )
                rotate(f"wrist{side}", -4 * lag + 2 * idle, s * 4 * react, s * (43 * lag + 8 * cheer))
            else:
                rotate(
                    f"arm{side}",
                    swing + 58 * action + 12 * react + 76 * cheer - 4 * bow,
                    s * (3 + 6 * action + 14 * cheer),
                    0,
                )
                rotate(
                    f"forearm{side}",
                    4 + 5 * max(0, s * stride) + 23 * action + 5 * lag + 15 * react + 43 * cheer + idle,
                )
                rotate(
                    f"wrist{side}",
                    -4 * stride + 5 * point * lag + 12 * push * lag,
                    -s * 4 * lag,
                    s * 37 * push * lag,
                )
            scale = 0.32 if self.white or self.violet or self.rosa else 1
            swing_phase = phase + side * pi
            knee = max(0, cos(swing_phase)) ** 2 if clip == "Walk" else 0
            thigh = scale * (-s * 17 * stride + 12 * knee)
            rotate(f"leg{side}", thigh)
            rotate(f"knee{side}", -scale * 28 * knee)
            rotate(f"ankle{side}", -thigh + scale * 19 * knee)
            for j, name in enumerate(("thumb", "index", "middle", "ring", "little")):
                # Sequential finger closure, with reduced travel under load.
                delay = 0.021 * j
                close = pulse(0.15 + delay, 0.41 + delay, 0.70, 0.94 + delay) if action else 0
                if holds:
                    curl = (1.8 + 0.38 * j) * (idle + 0.36 * stride + react + intent + cheer)
                    spread = 0
                else:
                    curl = (
                        (1 + j * 0.55) * (idle + 0.6 * stride)
                        + react * (4 + j)
                        + cheer * (11 + 3 * j)
                        + bow * 2
                    )
                    if clip == "Suggest":
                        curl += close * ([6, -14, 26, 29, 31][j])
                    if clip == "OpenDoor":
                        curl -= close * [6, 12, 13, 12, 11][j]
                    spread = (2 - j) * close * (3 if clip == "OpenDoor" else 1.4)
                for k, amount in enumerate((0.72, 1, 0.63)):
                    key = f"{name}{side}_{k}"
                    axis, out = self.axes[key]
                    q[key] = Quaternion(axis, radians(curl * amount))
                    if k == 0:
                        q[key] @= Quaternion(out, radians(s * spread))
        if self.white:
            aperture = 0.17 * idle + 0.46 * react + 0.33 * intent + 0.60 * bow + 0.12 * cheer
            for j in range(13):
                rotate(f"rib_{j}", 0, (j - 6) * 4.2 * aperture)
        return q

    def animate(self, rig):
        rig.animation_data_create()
        anim = rig.animation_data
        basis = {b.name: b.matrix_local.to_quaternion() for b in rig.data.bones}
        for clip, duration in [
            ("Idle", 84),
            ("Walk", 22),
            ("OpenDoor", 25),
            ("Suggest", 25),
            ("React", 24),
            ("Eliminated", 30),
            ("Celebrate", 36),
        ]:
            anim.action = bpy.data.actions.new(self.name + "_" + clip)
            # Equal endpoints on cyclic clips keep wrist and grip poses continuous.
            for frame in range(13):
                for name, rotation in self.pose(clip, frame / 12).items():
                    bone = rig.pose.bones[name]
                    bone.rotation_mode = "QUATERNION"
                    bone.rotation_quaternion = basis[name].inverted() @ rotation @ basis[name]
                    bone.keyframe_insert("rotation_quaternion", frame=1 + duration * frame / 12)
            track = anim.nla_tracks.new()
            track.name = clip + ("-loop" if clip in ("Idle", "Walk", "Celebrate") else "")
            track.strips.new(clip, 1, anim.action)
            anim.action = None
            track.mute = True

    def build(self, scene):
        self.body()
        for side in (0, 1):
            x = 89 * (2 * side - 1)
            self.joint(f"knee{side}", (x, 9, 478), (x, 0, 90), f"leg{side}")
            self.joint(f"ankle{side}", (x, 0, 90), (x, 120, 38), f"knee{side}")
        for i, part in enumerate(self.parts):
            if not part.startswith("leg"):
                continue
            z = self.vertices[i][2] * 1000 / self.height_scale
            knee = "knee" + part[-1]
            if z <= 111:
                self.parts[i] = "ankle" + part[-1]
                if z >= 68:
                    self.blends[i] = (knee, (z - 60) / 60)
            elif z < 530:
                self.parts[i] = knee
                if z > 410:
                    self.blends[i] = (part, (z - 410) / 120)
        self.portrait()
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        scene.collection.objects.link(obj)
        uv = mesh.uv_layers.new()
        color = mesh.color_attributes.new(name="paint", type="FLOAT_COLOR", domain="POINT")
        for v, c in zip(color.data, self.colors):
            v.color = c
        for loop in mesh.loops:
            uv.data[loop.index].uv = self.uv[loop.vertex_index]
        for m in ("fabric", "portrait"):
            mat = bpy.data.materials.new(self.name + "_" + m)
            mat.use_nodes = True
            nodes = mat.node_tree.nodes
            bsdf = nodes.get("Principled BSDF")
            bsdf.inputs["Roughness"].default_value = 0.72
            if m == "portrait":
                tex = nodes.new("ShaderNodeTexImage")
                image_id = self.name.replace("professor", "prof")
                tex.image = bpy.data.images.load(
                    str(ROOT / f"assets/images/suspeitos/carta_suspeito_{image_id}.jpeg")
                )
                tex.image.pack()
            else:
                tex = nodes.new("ShaderNodeVertexColor")
                tex.layer_name = "paint"
            mat.node_tree.links.new(tex.outputs[0], bsdf.inputs[0])
            mesh.materials.append(mat)
        for p, i in zip(mesh.polygons, self.materials):
            p.material_index = i
            p.use_smooth = True
        rig = bpy.data.objects.new("rig_" + self.name, bpy.data.armatures.new(self.name))
        scene.collection.objects.link(rig)
        obj.parent = rig
        obj.modifiers.new("skin", "ARMATURE").object = rig
        bpy.context.view_layer.objects.active = rig
        rig.select_set(True)
        obj.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bones = rig.data.edit_bones
        pivots = dict(
            spine=(0, 1),
            head=(0, 1.46),
            arm0=(0.195, 1.335),
            arm1=(-0.195, 1.335),
            leg0=(0.089, 0.86),
            leg1=(-0.089, 0.86),
        )
        pivots.update(self.elbows)
        for name, coords in pivots.items():
            x, y, z = coords if len(coords) == 3 else (coords[0], 0, coords[1])
            bone = bones.new(name)
            bone.head, bone.tail = (x, y, z * self.height_scale), (x, y, z * self.height_scale + 0.16)
            if name == "head" or name.startswith("arm"):
                bone.parent = bones["spine"]
            if name.startswith("forearm"):
                bone.parent = bones["arm" + name[-1]]
        for name, (head, tail, parent) in self.links.items():
            bone = bones.new(name)
            bone.head, bone.tail = head, tail
            bone.parent = bones[parent]
        bpy.ops.object.mode_set(mode="OBJECT")
        groups = {bone.name: obj.vertex_groups.new(name=bone.name) for bone in rig.data.bones}
        batches = {}
        for index, name in enumerate(self.parts):
            other, weight = self.blends.get(index, (None, 0))
            batches.setdefault((name, 1 - weight), []).append(index)
            if other:
                batches.setdefault((other, weight), []).append(index)
        for (name, weight), indices in batches.items():
            groups[name].add(indices, weight, "REPLACE")
        self.animate(rig)
        return rig, obj


def generate():
    window = bpy.context.window
    previous = window.scene
    scene = bpy.data.scenes.new("Investigando")
    window.scene = scene
    try:
        OUT.mkdir(parents=True, exist_ok=True)
        for i, name in enumerate(CARDS):
            rig, obj = Figure(name).build(scene)
            result = bpy.ops.export_scene.gltf(
                filepath=str(OUT / (name + ".glb")),
                use_selection=True,
                use_active_scene=True,
                export_animation_mode="NLA_TRACKS",
                export_force_sampling=True,
                export_yup=True,
                export_image_format="AUTO",
                export_vertex_color="MATERIAL",
                export_cameras=False,
            )
            assert "FINISHED" in result
            print(name, len(obj.data.loop_triangles))
            obj.select_set(False)
            rig.select_set(False)
            rig.location.x = (i - 3.5) * 0.8
            # Face Blender front view in the editable lineup, after the Godot export.
            rig.rotation_euler.z = pi
            rig.data.display_type = "STICK"
    finally:
        window.scene = previous


if __name__ == "__main__":
    generate()
