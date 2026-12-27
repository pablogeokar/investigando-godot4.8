"""Blender 5.3. Run from the repository with blender -b -t 4 -P tools/blender/suspects.py.
Coordinates in mm, x to portrait right, y forward, z up. Export facing Godot -Z.
"""

import bpy
from math import sin, cos, pi, exp, radians
from mathutils import Vector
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
        self.colonel = name == "coronel_brandao"
        self.detective = name == "delegado_moura"
        self.white = name == "dona_branca"
        self.doctor = name == "dra_verde"
        self.violet = name == "madame_violeta"
        self.professor = name == "professor_lima"
        self.marine = name == "sr_marinho"
        self.rosa = name == "srta_rosa"
        self.woman = self.white or self.doctor or self.violet or self.rosa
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
        chin = outline[-1][0]
        skin = tuple(value**0.72 for value in tint(skin))
        center = (outline[3][1] + outline[3][2]) / 2
        scale = (246 if not self.detective else 209) / (chin - outline[0][0])

        def height(y):
            return 1500 + (chin - y) * scale

        # Model bridge, tip, eye sockets, cheeks and lips in the portrait's coordinates.
        # Vertical sections run chin to crown. Back of skull uses the hair colour.
        steps = 48
        for i in range(41):
            f = i / 40
            y = chin - f * (chin - outline[0][0])
            a, b = next((a, b) for a, b in zip(outline, outline[1:]) if a[0] <= y <= b[0])
            u = (y - a[0]) / (b[0] - a[0])
            l, r = [a[j] * (1 - u) + b[j] * u for j in (1, 2)]
            depth = min(1, (f * 5 + 0.06) ** 0.5, ((1 - f) * 4 + 0.06) ** 0.5)
            ring = []
            for j in range(steps):
                t = j * 2 * pi / steps
                x = (l + r) / 2 + (r - l) / 2 * sin(t)
                dx = (x - nose) * scale
                dy = (y - eyes) * scale

                def bump(px, py, w, h):
                    return exp(-(((dx - px) / w) ** 2) - ((dy - py) / h) ** 2)

                relief = 21 * bump(0, 37, 15, 13) + 14 * bump(0, 17, 11, 29) + 7 * bump(0, 73, 30, 14)
                for s in (-1, 1):
                    relief += 7 * bump(s * 37, 28, 20, 20) - 6 * bump(s * 33, 0, 18, 10)
                front = cos(t) > -0.001
                radius = (100 if front else 113) * depth
                z = height(y)
                yy = radius * cos(t) + max(0, cos(t)) * relief + (1 - depth) * 65 * (f < 0.2)
                color = hair if z > 1590 or self.woman else skin
                ring.append(self.point(((x - center) * scale, yy, z), color, (x / 345, 1 - y / 460)))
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
            self.oval(s * 72, -3, 1605, 14, 18, 25, skin)
            if self.woman:
                self.oval(s * 85, 11, 1572, 8, 9, 10, GOLD)
                self.oval(s * 85, 11, 1555, 8, 8, 14, PEARL if not self.violet else "ac73c3")
        if self.detective:
            self.loft([(1668, 145, 157), (1674, 149, 161), (1678, 142, 155)], "765738", 40)
            self.loft(
                [(1676, 99, 112), (1692, 97, 111), (1766, 80, 96), (1774, 71, 89), (1777, 39, 60)],
                "806242",
                32,
            )
            self.loft([(1677, 101, 115), (1703, 98, 111)], "392920", 32)
        else:
            # Swept hair follows the crown and wraps around the nape.
            self.oval(0, -48, 1645, 83, 73, 99, hair, 24)
            for k in range(-5, 6):
                x = k * 14
                self.tube(
                    [
                        (x - 8, 32, 1726 - abs(k) * 6),
                        (x, 0, 1740 - abs(k) * 6),
                        (x + 7, -61, 1720 - abs(k) * 6),
                        (x + 5, -99, 1682 - abs(k) * 4),
                        (x, -103, 1611),
                    ],
                    [6, 12, 14, 13, 4],
                    tint(hair, 1.1 + 0.18 * (k % 3)),
                )
            if self.woman:
                self.oval(0, -91, 1590, 85, 64, 64, hair, 16)
                for s in (-1, 1):
                    for j in range(4):
                        z = 1666 - 31 * j
                        self.tube(
                            [
                                (s * 71, 13, z + 24),
                                (s * (90 + 5 * sin(j)), 4, z + 9),
                                (s * 91, -34, z - 8),
                                (s * 72, -77, z - 24),
                                (s * 48, -101, z - 32),
                            ],
                            [9, 16, 21, 23, 10],
                            tint(hair, 1 + 0.3 * (j % 2)),
                            10,
                        )
            if self.violet:
                for k in range(3):
                    self.tube(
                        [
                            (72, 16, 1696),
                            (89, 9, 1751),
                            (70 + k * 16, -6, 1786),
                            (31 + k * 31, -24, 1800 - k * 7),
                        ],
                        [4, 11, 9, 1],
                        "67245b",
                    )

    def body(self):
        _, coat, hair, skin, *_ = CARDS[self.name]
        skin = tuple(value**0.72 for value in tint(skin))
        dark, light = tint(coat, 0.57), tint(coat, 1.34)
        dress = self.rosa or self.violet
        suit = "312b29" if self.detective else coat
        waist = 139 if self.woman else 176
        shoulder = 177 if self.woman else 209
        self.loft([(1360, 84, 76), (1430, 65, 66), (1501, 57, 60), (1542, 62, 68)], skin)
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
                    (1061, 130, 111),
                ],
                coat,
                60,
                0.041,
            )
        hem = 528 if self.detective else (882 if dress else 774)
        self.loft(
            [
                (hem, waist + 47, 153),
                (900, waist + 42, 146),
                (1053, waist, 117),
                (1136, waist + 8, 126),
                (1240, shoulder, 154 if self.woman else 141, 0, 9),
                (1311, shoulder + 3, 134),
                (1367, shoulder, 113),
                (1392, shoulder - 23, 100),
                (1422, 88, 80),
                (1429, 70, 72),
            ],
            skin if dress else coat,
            32,
        )
        if dress:
            self.loft(
                [
                    (866, 194, 160),
                    (1055, 146, 129),
                    (1144, 160, 143),
                    (1236, 185, 160, 0, 9),
                    (1283, 182, 154, 0, 7),
                ],
                coat,
                32,
            )
            for s in (-1, 1):
                self.tube(
                    [
                        (s * 148, -76, 1332),
                        (s * 149, -15, 1395),
                        (s * 142, 69, 1363),
                        (s * 122, 120, 1313),
                        (s * 68, 158, 1285),
                        (0, 162, 1252),
                    ],
                    [22, 21, 18, 23, 28, 14],
                    coat,
                )
                for j in range(3):
                    self.tube(
                        [
                            (s * 158, 74, 1295 - j * 14),
                            (s * 104, 136, 1291 - j * 14),
                            (s * 49, 165, 1260 - j * 14),
                            (0, 171, 1245 - j * 14),
                        ],
                        5,
                        light,
                    )
            self.loft([(1034, 154, 136), (1074, 153, 135)], dark, 32)
            self.oval(0, 131, 1054, 23, 7, 23, GOLD)
        else:
            shirt = "ceae7c" if self.colonel else "e4d1b2"
            low = 1130 if self.woman else 1090
            self.panel([(-68, 97, 1421), (68, 97, 1421), (67, 162, 1310), (-67, 162, 1310)], shirt)
            self.panel([(-67, 162, 1310), (67, 162, 1310), (0, 186, low)], shirt)
            if not self.woman:
                tie = "342722" if not self.marine else "161c2c"
                self.panel(
                    [
                        (-11, 155, 1375),
                        (11, 155, 1375),
                        (31, 193, 1225),
                        (0, 196, 1108),
                        (-31, 193, 1225),
                    ],
                    tie,
                )
                self.oval(0, 152, 1384, 22, 16, 22, tie)
            for s in (-1, 1):
                self.panel(
                    [(s * 62, 79, 1451), (s * 90, 112, 1400), (s * 47, 167, 1320), (s * 9, 132, 1400)],
                    shirt,
                )
                self.panel([(s * 67, 77, 1446), (s * 156, 91, 1370), (s * 88, 144, 1340)], light, dark)
                self.panel([(s * 88, 144, 1340), (s * 144, 134, 1314), (0, 193, low - 37)], light, dark)
                self.panel(
                    [(s * 50, 127, 991), (s * 157, 91, 1013), (s * 159, 94, 972), (s * 63, 137, 954)],
                    coat,
                    dark,
                )
                if self.colonel:
                    self.oval(s * 169, 17, 1392, 74, 43, 12, dark)
                    for j in range(3):
                        self.oval(s * (129 + 34 * j), 28, 1404, 10, 10, 5, GOLD)
                    self.panel(
                        [
                            (s * 64, 158, 1193),
                            (s * 155, 108, 1197),
                            (s * 152, 98, 1074),
                            (s * 65, 121, 1074),
                        ],
                        coat,
                        dark,
                    )
                    self.oval(s * 109, 144, 1165, 9, 6, 9, GOLD)
            for j in range(3):
                self.oval(
                    0,
                    142 if j == 0 else 129 + 9 * j,
                    low - 54 - 94 * j,
                    12,
                    8,
                    12,
                    GOLD if not self.marine else INK,
                )
            if self.colonel:
                for i, c in enumerate(["892923", "d4b047", "395788", "d9c5a0", "345641", "b54127"]):
                    x = 64 + i * 14
                    self.panel(
                        [
                            (x, 173 - i * 6, 1210),
                            (x + 14, 167 - i * 6, 1210),
                            (x + 14, 167 - i * 6, 1232),
                            (x, 173 - i * 6, 1232),
                        ],
                        c,
                    )
            if self.marine:
                self.panel([(75, 154, 1224), (133, 137, 1261), (146, 125, 1235)], "b3aca0")
            if self.doctor:
                for s in (-1, 1):
                    self.tube(
                        [
                            (s * 52, -58, 1441),
                            (s * 94, 26, 1432),
                            (s * 117, 115, 1366),
                            (s * 121, 159, 1260),
                            (s * 112, 166, 1209),
                        ],
                        7,
                        INK,
                    )
                self.oval(112, 165, 1206, 26, 10, 26, "97938c")
                self.oval(112, 174, 1206, 19, 5, 19, INK)
                self.tube(
                    [
                        (-119, 159, 1263),
                        (-144, 159, 1242),
                        (-146, 157, 1215),
                        (-132, 166, 1154),
                        (-91, 176, 1154),
                        (-79, 175, 1212),
                        (-113, 165, 1263),
                    ],
                    4,
                    "aca89b",
                )
            if self.white or self.detective:
                self.oval(99, 158, 1292, 28, 11, 34, GOLD)
                self.oval(99, 168, 1292, 15, 7, 20, PEARL if self.white else "69401e")
        if self.woman and not self.doctor:
            for row in range(2 if self.white else 1):
                for j in range(-10, 11):
                    f = j / 10
                    self.oval(
                        75 * f,
                        (157 if self.white else 141) - 71 * f * f + row * 8,
                        1349 + 68 * f * f - row * 25,
                        6,
                        6,
                        6,
                        "ac78c7" if self.violet and j % 3 == 0 else PEARL,
                        6,
                    )
            self.oval(0, 166 if self.white else 149, 1323, 13, 8, 18, GOLD)
            self.oval(0, 172 if self.white else 155, 1323, 9, 6, 14, "94202d" if self.rosa else coat)
        for side, s in enumerate((-1, 1)):
            self.bone = "arm" + str(side)
            x = shoulder * s
            raised = (side == 1 and (self.white or self.professor or self.violet or self.doctor)) or (
                side == 0 and self.detective
            )
            elbow = (x * 1.17, 25, 1090)
            wrist = (s * 129, 234, 1152 if self.violet else 994) if raised else (x * 1.19, 67, 818)
            end = (s * 94, 243, wrist[2] + 28) if raised else (wrist[0], 77, 767)
            sleeve = skin if dress else coat
            radius = 60 if dress else 73
            self.loft(
                [
                    (1088, 43 if dress else 54, 43 if dress else 54, elbow[0], 25),
                    (1240, radius - 7, radius - 7, x * 1.09, 7),
                    (1320, radius, radius, x),
                    (1351, radius * 0.90, radius * 0.91, x * 0.98),
                    (1375, radius * 0.63, radius * 0.69, x * 0.94),
                    (1386, radius * 0.27, radius * 0.41, x * 0.90),
                ],
                sleeve,
                16,
            )
            joint = 44 if dress else 55
            self.oval(*elbow, joint, joint, joint, coat if self.violet else sleeve, 14)
            self.tube(
                [elbow, Vector(elbow).lerp(Vector(wrist), 0.24), wrist],
                [54, 57, 42] if not dress else [42, 46, 30],
                coat if self.violet else sleeve,
                14,
            )
            self.tube([wrist, end], [29, 25], dark if self.violet else skin, 12)
            if not dress:
                self.tube([wrist, Vector(wrist).lerp(Vector(end), 0.33)], 40, PEARL, 12)
            glove = dark if self.violet else skin
            self.oval(*end, 42 if raised else 31, 30 if raised else 40, 40 if raised else 54, glove)
            for j in range(4):
                a, b, z = end
                if raised:
                    self.tube(
                        [(a, b + 19, z + 19 - j * 12), (a - 45 * s, b + 29, z + 12 - j * 12)],
                        [8, 6],
                        glove,
                    )
                else:
                    self.tube(
                        [
                            (a, b + 19 - j * 13, z - 21),
                            (a - s * 8, b + 15 - j * 13, z - 64 + abs(j - 1) * 5),
                        ],
                        [10, 7],
                        glove,
                    )
            self.oval(a - 26 * s, b + 14, z + 5, 13, 18, 30, glove)
            if raised:
                if self.white:
                    for j in range(11):
                        self.tube(
                            [(a, 243, z - 23), (a - 60 + j * 16, 218, z + 139 - abs(j - 5) * 7)],
                            [3, 10],
                            PEARL if j % 2 else GOLD,
                        )
                else:
                    w, h = (38, 65) if self.violet else (93, 132)
                    c = "462037" if self.violet else ("592d1b" if self.professor else "ba955e")
                    self.panel(
                        [
                            (a - w, 215, z - 44),
                            (a + w, 215, z - 44),
                            (a + w, 204, z + h),
                            (a - w, 204, z + h),
                        ],
                        c,
                        GOLD,
                    )
                    if self.professor:
                        self.panel(
                            [
                                (a - w, 215, z - 44),
                                (a - 2 * w, 197, z - 15),
                                (a - 2 * w, 191, z + h + 28),
                                (a - w, 204, z + h),
                            ],
                            c,
                            GOLD,
                        )
                        self.tube([(a - 2 * w, 191, z + h + 28), (a - w, 204, z + h)], 7, PEARL)
                    if self.professor or self.doctor:
                        self.tube([(a - w, 213, z - 44), (a - w, 202, z + h)], 9, c)
                        self.tube([(a - w, 204, z + h), (a + w, 204, z + h)], 6, PEARL)
                    self.oval(a, 216, z + h * 0.65, 14, 5, 16, GOLD)

    def build(self, scene):
        self.body()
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
        for name, (x, z) in pivots.items():
            bone = bones.new(name)
            bone.head, bone.tail = (x, 0, z * self.height_scale), (x, 0, z * self.height_scale + 0.16)
            if name == "head" or name.startswith("arm"):
                bone.parent = bones["spine"]
            obj.vertex_groups.new(name=name).add(
                [i for i, p in enumerate(self.parts) if p == name], 1, "REPLACE"
            )
        bpy.ops.object.mode_set(mode="OBJECT")
        # All clips key the same joints to allow crossfades without stale poses.
        rig.animation_data_create()
        for clip, duration, poses in [
            ("Idle", 84, [{}, dict(spine=-1, head=2), {}]),
            (
                "Walk",
                24,
                [
                    dict(arm0=-15, arm1=15, leg0=16, leg1=-16),
                    dict(arm0=15, arm1=-15, leg0=-16, leg1=16),
                    dict(arm0=-15, arm1=15, leg0=16, leg1=-16),
                ],
            ),
            ("OpenDoor", 24, [{}, dict(arm0=71, spine=-5), {}]),
            ("Suggest", 32, [{}, dict(arm1=67, head=4), {}]),
            ("React", 24, [{}, dict(spine=6, head=-12, arm0=15), {}]),
            ("Eliminated", 28, [{}, dict(spine=-7, head=-18)]),
            ("Celebrate", 36, [dict(arm0=87), dict(arm0=134, head=9), dict(arm0=87)]),
        ]:
            anim = rig.animation_data
            anim.action = bpy.data.actions.new(self.name + "_" + clip)
            for i, pose in enumerate(poses):
                for bone in rig.pose.bones:
                    bone.rotation_mode = "XYZ"
                    angle = pose.get(bone.name, 0)
                    if (self.rosa or self.white or self.violet) and bone.name.startswith("leg"):
                        angle *= 0.35
                    bone.rotation_euler = (radians(angle), 0, 0)
                    bone.keyframe_insert("rotation_euler", frame=1 + i * duration / (len(poses) - 1))
            track = anim.nla_tracks.new()
            track.name = clip + ("-loop" if clip in ("Idle", "Walk", "Celebrate") else "")
            track.strips.new(clip, 1, anim.action)
            anim.action = None
            track.mute = True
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
