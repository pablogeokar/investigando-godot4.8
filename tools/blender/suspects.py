"""Blender 5.3. Run from the repository with blender -b --factory-startup -P tools/blender/suspects.py.
Append -- --save-blend to also regenerate the editable lineup.
Coordinates in mm, x to portrait right, y forward, z up. Export facing Godot -Z.
"""

import sys
from itertools import pairwise
from math import cos, exp, pi, radians, sin
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import suspect_fabrics
import suspect_faces
import suspect_hair
import suspect_tailoring

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets/models/characters"
# Height, tailoring and complexion. Face profiles are in suspect_faces.
CARDS = {
    "coronel_brandao": (1800, "554933", "af7859"),
    "delegado_moura": (1780, "917859", "aa7054"),
    "dona_branca": (1700, "ecd9b6", "e3b396"),
    "dra_verde": (1720, "215237", "d7a17e"),
    "madame_violeta": (1740, "481c3d", "dfaa86"),
    "professor_lima": (1770, "77553a", "bd8869"),
    "sr_marinho": (1790, "192539", "bf8c6c"),
    "srta_rosa": (1710, "82151b", "e0ab89"),
}
GOLD, PEARL, INK, IVORY = "ce9b52", "ffedca", "20191a", "f0dfbf"


def tint(c, scale=1):
    return tuple(min(1, (int(c[i : i + 2], 16) / 255) ** 1.78 * scale) for i in (0, 2, 4)) + (1,)


def section(rows, z):
    """Interpolate a profile stored as (height, ...values) rows."""
    for a, b in pairwise(rows):
        if z <= b[0]:
            f = max(0, (z - a[0]) / (b[0] - a[0]))
            return tuple(x + f * (y - x) for x, y in zip(a[1:], b[1:]))
    return rows[-1][1:]


class Figure:
    def __init__(self, name, spec=None):
        self.name = name
        # Standalone cinematic characters use the same body without a suspect card.
        self.spec = CARDS[name] if spec is None else spec
        complexion = self.spec[2]
        self.skin = tint(complexion)
        self.polished = set()
        self.cloth = set()
        self.lapel = tint(self.spec[1], 1.17)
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
            else 1
            if self.violet or self.professor or self.doctor
            else None
        )
        self.height_scale = self.spec[0] / (
            1790 if self.violet else 1764 if self.detective else 1731
        )
        self.vertices, self.faces, self.uv, self.colors, self.parts, self.materials = (
            [],
            [],
            [],
            [],
            [],
            [],
        )
        self.bone = "spine"

    def point(self, v, color, uv=(0, 0), cloth=False):
        x, y, z = v
        if self.bone == "head":
            z = 1478 + (z - 1500) * 1.04
            y += 10
        self.vertices.append((-x * 0.001, y * 0.001, z * self.height_scale * 0.001))
        if self.bone != "head" and (cloth or color == self.spec[1]):
            self.cloth.add(len(self.uv))
            # Rest-space weave follows the animated garment, even on slanted lapels.
            uv = ((x + 0.32 * y) / 96, (z + 0.16 * y) / 96)
        self.uv.append(uv)
        if color in (
            GOLD,
            PEARL,
            "b19361",
            "aba89b",
            "aba699",
            "968878",
            "85442a",
            "7c3685",
            "981834",
        ):
            self.polished.add(len(self.colors))
        self.colors.append(tint(color) if isinstance(color, str) else color)
        self.parts.append(self.bone)
        return len(self.vertices) - 1

    def face(self, indices, material=0):
        self.faces.append(indices)
        if not material:
            if indices[0] in self.polished:
                material = 2
            elif all(i in self.cloth for i in indices):
                material = 3
        self.materials.append(material)

    def link(self, a, b, material=0):
        for j in range(len(a)):
            self.face((a[j - 1], a[j], b[j], b[j - 1]), material)

    def loft(self, rows, c, n=16, pleat=0):
        # Each ring stores altitude, half-width, half-depth and optional center.
        prev = None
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
        prev = u = None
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

    def ears(self, width, ear_z):
        skin = self.skin
        for s in (-1, 1):
            x = s * (width - 2)
            # Helix, scapha and concha share a dished surface turned towards the cheek.
            contour = [(6, -23), (12, -14), (16, 1), (18, 14), (14, 24), (6, 29),
                       (-3, 28), (-11, 24), (-15, 15), (-15, 5), (-12, -6),
                       (-9, -18), (-5, -24), (1, -26)]

            def pinna(u, z, depth, x=x, s=s):
                return (x + s * (.48 * u + .88 * depth + .09 * z),
                        -.88 * u + .48 * depth + 2, ear_z + z)

            prev = None
            for scale, depth, tone in [
                (.56, -7, .68), (.92, -2, .85), (1, 5, .93), (.95, 10, 1.02),
                (.84, 12, 1.04), (.74, 9, .75), (.58, 10, .87), (.42, 8, .71), (.25, 5, .50),
            ]:
                ring = []
                for u, z in contour:
                    lobule = max(0, min(1, (-z - 7) / 12))
                    d = depth + (12 - depth) * lobule * .48
                    col = tuple(v * tone * warmth for v, warmth in zip(skin, (1, .88, .84))) + (1,)
                    ring.append(self.point(pinna(u * scale, z * scale, d), col))
                if s < 0:
                    ring.reverse()
                if prev:
                    self.link(prev, ring)
                else:
                    self.face(ring[::-1])
                prev = ring
            self.face(prev)
            self.oval(*pinna(-9, -4, 11), 3, 4, 6, skin, 8)
            self.tube(
                [pinna(u, z, 9) for u, z in [(-10, 4), (-6, 8), (-2, 9), (4, 5)]],
                [1.1, 2.5, 2.3, .85], skin, 6,
            )
            self.tube(
                [pinna(u, z, 11) for u, z in [(0, -13), (5, -8), (6, 4), (2, 11), (-3, 15)]],
                [1.1, 2.1, 2.2, 1.9, .8], skin, 6,
            )
            if self.woman:
                px = x + s * 7
                py = 34 if self.rosa else 26 if self.violet else 19
                self.oval(x, 12, ear_z - 16, 7, min(17, py - 8), 10, skin)
                self.tube([(x, 5, ear_z - 20), (px, py, ear_z - 21)], 2, GOLD)
                self.oval(px, py, ear_z - 21, 7, 5, 7, GOLD)
                self.oval(px, py + 4, ear_z - 21, 5, 4, 5, PEARL if not self.violet else "7c3685")
                if not self.doctor:
                    self.tube([(px, py, ear_z - 25), (px, py, ear_z - 37)], 1.6, GOLD)
                    self.loft(
                        [
                            (ear_z + h, w, w, px, py)
                            for h, w in [
                                (-50, 2),
                                (-48, 5),
                                (-44, 6.5),
                                (-40, 6),
                                (-34, 3),
                                (-31, 1),
                            ]
                        ],
                        PEARL if not self.violet else "7c3685",
                    )
                    if self.violet:
                        edge = [
                            (px + dx, py + 3, ear_z + dz)
                            for dx, dz in [(0, -30), (4, -35), (7, -41), (7, -46),
                                           (4, -50), (0, -51), (-4, -50), (-7, -46),
                                           (-7, -41), (-4, -35), (0, -30)]
                        ]
                        self.tube(edge, .98, GOLD, 5)
                        self.oval(px - 1.7, py + 6.3, ear_z - 40, 1.3, .8, 2, "e2a5cf", 6)

    def lock(self, points, widths, color, sides):
        curve = []
        radii = []
        for i in range(len(points) - 1):
            for t in (0.2, 0.8):
                curve.append(Vector(points[i]).lerp(Vector(points[i + 1]), t))
                radii.append(widths[i] * (1 - t) + widths[i + 1] * t)
        self.tube(curve, radii, color, sides)

    def coat_base(self, coat, waist, shoulder, hem):
        dress = self.rosa or self.violet
        skirt = dress or self.white
        # One envelope from hem to neck. The back of the rib cage is flatter
        # than the chest. The collar flares over the trapezius at shoulder level.
        rows = [
            (1030, waist + 3, 114, 111),
            (1070, waist, 115, 112),
            (1110, waist + 4, 119, 114),
            (1150, waist + 11, 127, 118),
            (1190, waist + 22, 140, 122),
            (1235, shoulder - 7, 153 if self.woman else 141, 125),
            (1278, shoulder - 5, 151 if self.woman else 138, 122),
            (1312, shoulder - 3, 131, 118),
            (1350, shoulder - 3, 118, 112),
            (1378, shoulder - 6, 110, 106),
            (1398, shoulder - 10, 101, 102),
            (1411, shoulder - 19, 95, 97),
            (1424, shoulder - 39, 90, 91),
            (1435, 111, 83, 85),
            (1444, 82, 75, 79),
            (1456, 65, 65, 70),
            (1472, 50 if self.woman else 55, 57, 63),
            (1490, 46 if self.woman else 52, 53, 59),
            (1510, 47 if self.woman else 53, 54, 59),
            (1530, 49 if self.woman else 54, 55, 62),
            (1550, 52, 50, 64),
            (1570, 47, 43, 62),
            (1584, 39, 39, 55),
        ]
        if skirt:
            rows = [
                (56, 259, 187, 244),
                (72, 258, 186, 242),
                (110, 250, 182, 237),
                (275, 214, 164, 199),
                (446, 183, 140, 167),
                (610, 174, 130, 154),
                (727, 183, 131, 157),
                (791, 188, 131, 160),
                (854, 184, 130, 154),
                (918, 169, 124, 142),
                (980, waist + 14, 118, 121),
            ] + rows
        else:
            rows = [
                (hem, waist + 24, 143, 148),
                (hem + 16, waist + 24, 143, 148),
                (827, waist + 24, 139, 148),
                (903, waist + 21, 134, 143),
                (967, waist + 10, 122, 124),
            ] + rows

        def surface(x, z, margin=0):
            w, d, _ = section(rows, z)
            a = x / w
            b = max(0, 1 - a * a) ** 0.5
            y = d * b * (1 + 0.32 * a * a)
            if self.woman:
                y += 10 * exp(-(((abs(a) - 0.43) / 0.29) ** 2) - ((z - 1240) / 58) ** 2)
            return (x, y + margin, z)

        if dress:
            # The close pair of rings meets the neckline without interpolating
            # skin across the bodice. The armhole perimeter stays at 1278.
            rows += [(z, *section(rows, z)) for z in (1210, 1240, 1260)]
            rows.sort()
        rings = []
        n = 64
        prev = None
        for i, (z, *_) in enumerate(rows):
            ring = []
            shade = 0.87 + 0.13 * min(1, abs(z - 1050) / 160)
            for j in range(n):
                t = j * 2 * pi / n
                a, b = sin(t), cos(t)
                level = z
                if dress and z in (1235, 1240, 1260):
                    cutoff = (1220 if self.rosa else 1238) + (53 if self.rosa else 35) * min(
                        1, (abs(a) / 0.71) ** 0.7
                    )
                    if b < 0:
                        cutoff = 1273
                    level = cutoff + (
                        0 if z == 1235 else 2 if z == 1240 else (1278 - cutoff) * 0.68
                    )
                span, _, back_depth = section(rows, level)
                x = span * a
                depth = surface(x, level)[1] if b >= 0 else back_depth * b * (1 + 0.20 * a * a)
                pleat = max(0, 1 - z / 1100) if skirt else 0
                fold = cos(12 * t + 0.3 * sin(z / 180 + 3 * t))
                scale = 1 + pleat * (0.05 * fold + 0.015 * cos(24 * t))
                bare = z >= 1456 or (dress and z >= 1240)
                if bare:
                    shadow = 0.92 - 0.34 * max(0, min(1, (z - 1444) / 48))
                    if dress and b > 0:
                        # Clavicle and the two tendons that lead from jaw to sternum.
                        tendon = abs(x) - 14 - (z - 1410) * .34
                        shadow += .065 * exp(-(tendon / 10) ** 2 - ((z - 1440) / 55) ** 2)
                        shadow -= .126 * exp(-((z - 1407 - abs(x) * .10) / 7) ** 2)
                        shadow += .084 * exp(-((z - 1394 - abs(x) * .12) / 9) ** 2)
                    color = tuple(c * shadow for c in self.skin[:3]) + (1,)
                else:
                    seam = 1 - 0.20 * exp(-(((abs(a) - 0.68) / 0.067) ** 2)) * max(
                        0, 1 - abs(z - 1060) / 425
                    )
                    color = tint(coat, shade * (1 + 0.28 * pleat * fold) * seam)
                # Skip interior vertices of the arm openings. Only the boundary
                # is shared between the chest and the first ring of the sleeve.
                if 1278 < z < 1424 and (12 <= j <= 20 or 44 <= j <= 52):
                    ring.append(None)
                    continue
                ring.append(self.point((x * scale, depth * scale, level), color, cloth=not bare))
                if 1190 < z < 1444 and abs(a) > 0.68:
                    amount = 0.17 * min(1, (z - 1190) / 88, (1444 - z) / 38, (abs(a) - 0.68) / 0.20)
                    self.blends[ring[-1]] = ("arm" + str(int(a > 0)), amount)
                if z >= 1472:
                    self.blends[ring[-1]] = ("head", min(0.91, (z - 1460) / 95))
            if 1278 <= z <= 1424:
                rings.append(ring)
            if i:
                for j in range(n):
                    if 1278 < z <= 1424 and (12 <= j <= 21 or 44 <= j <= 53):
                        continue
                    self.face((prev[j - 1], prev[j], ring[j], ring[j - 1]))
            else:
                self.face(ring[::-1])
            prev = ring
        self.face(prev)
        # Sew the sleeves to two openings in the chest. Follow the perimeter
        # from the front of the armscye, around the armpit and over the shoulder.
        self.armholes = {}
        for side in (0, 1):
            center = 16 if side else 48
            step = 1 if side else -1
            boundary = (
                [(z, -5) for z in range(3, 6)]
                + [(6, j) for j in range(-5, 5)]
                + [(z, 5) for z in range(6, 0, -1)]
                + [(0, j) for j in range(5, -5, -1)]
                + [(z, -5) for z in range(3)]
            )
            indices = [rings[z][center + j * step] for z, j in boundary]
            if side:
                indices = [indices[0]] + indices[:0:-1]
            self.armholes[side] = indices
        return surface

    def tailoring(self, coat, waist, shoulder, hem):
        surface = self.coat_base(coat, waist, shoulder, hem)
        dress = self.rosa or self.violet
        dark = tint(coat, 0.57)

        def trim(coords, c, offset=5, radius=2):
            self.tube([surface(x, z, offset) for x, z in coords], radius, c, 6)

        def weave(rows, c, lift):
            # Crosswise strips follow the underlying garment at a fixed offset.
            # Sample between anchor rows so a lapel never slices through
            # the chest, even where the curvature changes at the collarbone.
            dense = [rows[0]]
            for a, b in pairwise(rows):
                count = 1 + int((b[0] - a[0]) / 18)
                for k in range(1, count + 1):
                    dense.append(tuple(v + (w - v) * k / count for v, w in zip(a, b)))
            prev = None
            for i, (z, l, r) in enumerate(dense):
                ring = []
                for j in range(9):
                    u = j / 8
                    rgb = tint(c) if isinstance(c, str) else c
                    shadow = 0.78 + 0.28 * sin(u * pi)
                    if c == self.skin:
                        shadow = 0.92 - 0.34 * max(0, min(1, (z - 1444) / 48))
                    fabric = tuple(v * shadow for v in rgb[:3]) + (1,)
                    ring.append(
                        self.point(
                            surface(l + (r - l) * u, z, lift + 2.5 * sin(u * pi)),
                            fabric,
                            cloth=c == self.lapel,
                        )
                    )
                if i:
                    for j in range(8):
                        self.face((prev[j], prev[j + 1], ring[j + 1], ring[j]))
                prev = ring

        def stud(x, z, radius, base, face, lift):
            self.oval(*surface(x, z, lift), radius, 4, radius, base, 10)
            self.oval(*surface(x, z, lift + 3), radius * 0.72, 2.8, radius * 0.72, face, 8)

        if dress:
            if self.rosa:
                # Raised embroidered edge and velvet shoulder straps.
                for s in (-1, 1):
                    self.lock(
                        [
                            (s * 100, -98, 1258),
                            (s * 111, -112, 1344),
                            (s * 112, -86, 1394),
                            (s * 112, -58, 1424),
                            (s * 112, -21, 1437),
                            (s * 111, 24, 1435),
                            (s * 111, 59, 1422),
                            surface(s * 112, 1396, 9),
                            surface(s * 114, 1361, 10),
                            surface(s * 118, 1310, 12),
                            surface(s * 117, 1275, 8),
                        ],
                        [10, 12, 12, 11, 10, 11, 11, 11, 11, 11, 9],
                        coat,
                        12,
                    )
                    trim(
                        [
                            (s * x, z)
                            for x, z in [
                                (0, 1220),
                                (16, 1233),
                                (32, 1241),
                                (68, 1256),
                                (94, 1265),
                                (122, 1274),
                            ]
                        ],
                        tint(coat, 1.33),
                        5,
                        5,
                    )
                    # Scalloped lace, vine and seed beads.
                    for j in range(7):
                        x = j * 16 + 8
                        z = 1219 + 53 * (x / 119) ** 0.7
                        self.oval(*surface(s * x, z - 5, 8), 2.8, 2, 3.1, "d58d66", 6)
                        for direction in (-1, 1):
                            trim(
                                [
                                    (s * (x + direction * dx), z + dz + direction * dx * 0.36)
                                    for dx, dz in [(0, -5), (7, -8), (6, -15), (0, -20)]
                                ],
                                "ad4233",
                                7,
                                1.65,
                            )
                        trim(
                            [(s * x, z - 11), (s * (x + 4), z - 18), (s * x, z - 28)],
                            "b65140",
                            6,
                            1.1,
                        )
                    trim(
                        [
                            (s * x, z)
                            for x, z in [(57, 1213), (63, 1190), (70, 1150), (72, 1110), (70, 1050)]
                        ],
                        dark,
                        3,
                        1.35,
                    )
                    for j in range(8):
                        self.oval(
                            *surface(s * (117 - j * 0.55), 1281 + 12 * j, 21), 2, 2, 2, "d07a50", 6
                        )
            else:
                for k in range(3):
                    for s in (-1, 1):
                        path = [
                            (-s * 45, -130, 1304 - 13 * k),
                            (s * 97, -114, 1319 - 13 * k),
                            (s * 179, -74, 1325 - 13 * k),
                            (s * 229, -39, 1320 - 13 * k),
                            (s * 244, 17, 1310 - 13 * k),
                            (s * 216, 66, 1299 - 13 * k),
                        ]
                        path.extend(
                            surface(s * x, z - 13 * k, 10)
                            for x, z in [
                                (143, 1295),
                                (108, 1276),
                                (65, 1258),
                                (32, 1249),
                                (0, 1238),
                            ]
                        )
                        begin = len(self.parts)
                        self.lock(
                            path,
                            [12, 13, 17, 18, 19, 17, 14, 12, 12, 9, 8],
                            tint(coat, 1.18 - k * 0.18),
                            10,
                        )
                        for idx in range(begin, len(self.parts)):
                            w = max(0, min(1, (abs(self.vertices[idx][0]) - 0.13) / 0.085))
                            if w:
                                self.blends[idx] = ("arm" + str(int(s > 0)), w * 0.83)
                for s in (-1, 1):
                    trim(
                        [
                            (s * 62, 1411),
                            (s * 69, 1378),
                            (s * 57, 1338),
                            (s * 38, 1293),
                            (s * 16, 1260),
                            (0, 1249),
                        ],
                        GOLD,
                        16,
                        1.45,
                    )
                    for j in range(3):
                        trim(
                            [
                                (s * x, z - 18 * j)
                                for x, z in [
                                    (0, 1126),
                                    (30, 1131),
                                    (75, 1149),
                                    (100, 1160),
                                    (129, 1183),
                                ]
                            ],
                            tint(coat, 1.32 - 0.11 * j),
                            3,
                            2.3,
                        )
                self.oval(0, 172, 1228, 22, 10, 29, GOLD)
                self.oval(0, 181, 1228, 15, 8, 21, "7c3685")
                for j in range(14):
                    a = j * pi / 7
                    self.oval(19 * cos(a), 180, 1228 + 26 * sin(a), 3, 3, 3, PEARL, 6)
            self.loft(
                [(1023, waist + 13, 126), (1034, waist + 13, 126), (1056, waist + 11, 125)],
                dark,
                40,
            )
            self.oval(0, 127, 1041, 17, 6, 11, GOLD)
            self.oval(0, 133, 1041, 12, 4, 8, coat)
        else:
            shirt = "af9468" if self.colonel else "e9dabc"
            for side in (-1, 1):
                # Long darts follow the taper into the waist and hip pockets.
                trim(
                    [
                        (side * x, z)
                        for x, z in [
                            (125, 1231),
                            (117, 1190),
                            (103, 1110),
                            (97, 1060),
                            (96, 1030),
                            (97, 968),
                        ]
                    ],
                    tint(coat, 0.65),
                    2,
                    1.25,
                )
            # Rolled collar follows the nape and joins the front lapels. Keep the
            # throat open and use the same shoulder profile as the underlying coat.
            prev = None
            for i, (z, width, depth) in enumerate(
                [(1430, 131, 94), (1446, 98, 88), (1462, 78, 80), (1471, 67, 73), (1470, 58, 64)]
            ):
                ring = []
                for j in range(33):
                    angle = 0.84 + (2 * pi - 1.68) * j / 32
                    ring.append(
                        self.point(
                            (width * sin(angle), depth * cos(angle), z),
                            tint(coat, [0.83, 0.97, 1.16, 1.27, 0.72][i]),
                        )
                    )
                if i:
                    for j in range(32):
                        self.face((prev[j], prev[j + 1], ring[j + 1], ring[j]))
                prev = ring
            if self.white or self.doctor:
                weave(
                    [
                        (1067, -2, 2),
                        (1120, -24, 24),
                        (1278, -61, 61),
                        (1350, -68, 68),
                        (1405, -81, 81),
                        (1430, -64, 64),
                    ],
                    shirt,
                    3,
                )
                low = 1329 if self.white else 1341
                weave(
                    [(low, -1, 1), (1405, -39, 39), (1435, -46, 46), (1459, -51, 51)], self.skin, 7
                )
                if self.doctor:
                    trim(
                        [(-47, 1380), (0, 1328), (14, 1302), (14, 1242), (13, 1197)],
                        "ab956e",
                        8,
                        1.6,
                    )
                    for z in (1301, 1254, 1207):
                        stud(4, z, 5, "a98d63", IVORY, 9)
            else:
                weave(
                    [
                        (1080, -4, 4),
                        (1235, -60, 60),
                        (1312, -70, 70),
                        (1400, -71, 71),
                        (1434, -63, 63),
                        (1456, -53, 53),
                    ],
                    shirt,
                    4,
                )
                # The two leaves of the turned collar frame a small V at the throat.
                weave([(1411, -3, 3), (1435, -26, 26), (1454, -46, 46),
                       (1462, -51, 51)], self.skin, 6)
                tie = "222335" if self.marine else "2e211b"
                weave(
                    [
                        (1124, -3, 3),
                        (1235, -28, 28),
                        (1312, -24, 24),
                        (1384, -14, 14),
                        (1407, -16, 16),
                    ],
                    tie,
                    8,
                )
                self.loft(
                    [(1381, 14, 10, 0, 116), (1390, 17, 12, 0, 115),
                     (1408, 24, 13, 0, 108), (1416, 22, 12, 0, 106), (1424, 13, 8, 0, 101)],
                    tie,
                    12,
                )
                for s in (-1, 1):
                    trim(
                        [(s * x, z) for x, z in [(4, 1381), (10, 1364), (12, 1338), (13, 1313)]],
                        tint(tie, 0.54),
                        12,
                        1.6,
                    )
                if self.professor or self.marine or self.detective:
                    vest = tint(coat, 0.52) if not self.detective else "312b29"
                    for s in (-1, 1):
                        layers = [
                            (1060, 0, 24 * s),
                            (1120, 0, 48 * s),
                            (1200, 0, 62 * s),
                            (1252, 41 * s, 76 * s),
                            (1298, 66 * s, 78 * s),
                        ]
                        weave(layers, "9a7350" if self.professor else vest, 12)
                        trim(
                            [
                                (s * x, z)
                                for x, z in [(0, 1203), (22, 1231), (41, 1253), (66, 1296)]
                            ],
                            "98704a" if self.professor else dark,
                            15,
                            2.8,
                        )
                    for z in [1086, 1139, 1191]:
                        stud(0, z, 7, INK, "785335" if self.professor else "3b3432", 17)
            for s in (-1, 1):
                if not self.white:
                    inner = 39 if self.doctor else 14
                    weave(
                        [
                            (1367, 43 * s, 44 * s),
                            (1405, inner * s, 69 * s),
                            (1435, (47 if self.doctor else 24) * s, 76 * s),
                            (1466, 52 * s, 64 * s),
                        ],
                        shirt,
                        12,
                    )
                    trim(
                        [
                            (43 * s, 1367),
                            (inner * s, 1405),
                            ((47 if self.doctor else 24) * s, 1435),
                            (52 * s, 1466),
                        ],
                        tint(shirt, 0.68),
                        14,
                        1.6,
                    )
                # Notched lapels, supported all the way around the collar.
                lapel = self.lapel
                layers = [
                    (1067, 1 * s, 4 * s),
                    (1148, 29 * s, 63 * s),
                    (1235, 53 * s, 106 * s),
                    (1283, 64 * s, 128 * s),
                    (1312, 68 * s, 139 * s),
                    (1343, 73 * s, 101 * s),
                    (1398, 76 * s, 103 * s),
                    (1430, 63 * s, 80 * s),
                    (1462, 53 * s, 66 * s),
                ]
                weave(layers, lapel, 15)
                if not self.white and not self.colonel:
                    trim([(s * 92, 1300), (s * 108, 1313)], dark, 21, 1.65)
                trim([(l, z) for z, l, r in layers], dark, 16, 2)
                trim([(r, z) for z, l, r in layers[:6]], dark, 16, 2)
                weave(
                    [
                        (1336, 79 * s, 80 * s),
                        (1355, 78 * s, 136 * s),
                        (1405, 68 * s, 102 * s),
                        (1430, 61 * s, 82 * s),
                        (1464, 53 * s, 65 * s),
                    ],
                    lapel,
                    19,
                )
                trim(
                    [
                        (79 * s, 1336),
                        (136 * s, 1355),
                        (102 * s, 1405),
                        (82 * s, 1430),
                        (65 * s, 1464),
                    ],
                    dark,
                    20,
                    2,
                )
                self.tube(
                    [(s * 59, 32, 1462), (s * 58, 54, 1453), surface(s * 74, 1410, 8)], 12, coat
                )
                if self.colonel or self.detective:
                    self.tube(
                        [(s * 86, 6, 1443), (s * 150, 9, 1429), (s * 194, 8, 1410)],
                        [12, 16, 10],
                        dark,
                    )
                    for j in range(3 if self.colonel else 1):
                        x, z = s * (119 + 29 * j), 1449 - 10 * j
                        if self.colonel:
                            for k in range(5):
                                a = k * 2 * pi / 5
                                self.tube(
                                    [(x, 18, z), (x + 9 * sin(a), 21, z + 7 * cos(a))],
                                    [4, 0.7],
                                    "aba89b",
                                    5,
                                )
                        else:
                            self.oval(x, 17, z, 8, 6, 6, "85442a")
                if self.detective:
                    trim([(s * 107, 893), (s * 130, 828), (s * 156, 759)], dark, 6, 6)
                elif not self.white:
                    weave(
                        [(932, s * 56, s * 142), (948, s * 56, s * 143), (967, s * 55, s * 141)],
                        tint(coat, 1.06),
                        5,
                    )
                    trim([(s * 56, 932), (s * 97, 932), (s * 142, 932)], dark, 6, 2)
            if self.colonel:
                for s in (-1, 1):
                    weave(
                        [(1080, 63 * s, 146 * s), (1125, 63 * s, 146 * s), (1174, 68 * s, 144 * s)],
                        tint(coat, 0.94),
                        5,
                    )
                    trim(
                        [(64 * s, 1080), (99 * s, 1080), (146 * s, 1080), (146 * s, 1174)],
                        dark,
                        6,
                        2,
                    )
                    weave(
                        [(1140, 64 * s, 148 * s), (1158, 64 * s, 148 * s), (1175, 64 * s, 148 * s)],
                        tint(coat, 1.19),
                        9,
                    )
                    stud(s * 106, 1144, 8, "85442a", GOLD, 13)
                    for x in (96, 114):
                        trim([(s * x, 1081), (s * x, 1112), (s * x, 1141)], dark, 7, 1.4)
                    for direction in (-1, 1):
                        trim(
                            [
                                (s * 88 + direction * dx, z)
                                for dx, z in [(0, 1361), (6, 1371), (9, 1383)]
                            ],
                            GOLD,
                            26,
                            1.3,
                        )
                        for k in range(3):
                            self.oval(
                                *surface(s * 88 + direction * (4 + k * 2), 1369 + 5 * k, 27),
                                2,
                                2,
                                4,
                                GOLD,
                                6,
                            )
                    trim([(s * 82, 1362), (s * 94, 1362)], GOLD, 26, 1.6)
                trim(
                    [
                        (75, 1184),
                        (113, 1184),
                        (156, 1184),
                        (156, 1210),
                        (113, 1210),
                        (75, 1210),
                        (75, 1184),
                    ],
                    dark,
                    24,
                    1.4,
                )
            if self.marine or self.professor:
                if self.marine:
                    for j in range(3):
                        weave(
                            [
                                (1217, 93 + 13 * j, 140 + 8 * j),
                                (1231, 105 + 13 * j, 136 + 8 * j),
                                (1250 - j * 5, 118 + 13 * j, 120 + 13 * j),
                            ],
                            tint("c6bca7", 1 - 0.13 * j),
                            10 + j * 3,
                        )
                else:
                    self.tube(
                        [surface(137, z, 12) for z in (1214, 1240, 1260, 1277)],
                        [5, 5, 5, 3],
                        INK,
                        10,
                    )
                    self.oval(*surface(137, 1279, 13), 3, 4, 5, GOLD)
                    trim([(137, 1268), (135, 1263), (134, 1238)], GOLD, 19, 1.7)
                weave([(1203, 99, 154), (1219, 97, 157), (1226, 97, 157)], tint(coat, 1.08), 18)
                trim([(97, 1226), (124, 1226), (157, 1226)], dark, 20, 2)
            if self.white:
                self.oval(*surface(96, 1296, 22), 20, 8, 25, GOLD)
                self.oval(*surface(96, 1296, 29), 13, 8, 16, PEARL)
                for j in range(12):
                    a = j * pi / 6
                    stud(96 + 19 * cos(a), 1296 + 24 * sin(a), 4.6, GOLD, PEARL, 27)
                trim([(89, 1275), (84, 1267), (78, 1261)], GOLD, 22, 1.7)
                self.oval(*surface(78, 1257, 22), 4, 5, 7, PEARL)
            if self.detective:
                # Shield, raised border and central star on the inner coat.
                outline = [(62, 1249), (82, 1259), (102, 1249), (99, 1212), (82, 1198), (65, 1212)]
                self.panel([surface(x, z, 28) for x, z in outline], "855329", GOLD)
                stud(82, 1232, 15, GOLD, "704623", 31)
                for j in range(5):
                    a = j * 2 * pi / 5
                    self.tube(
                        [surface(82, 1232, 38), surface(82 + 12 * sin(a), 1232 + 12 * cos(a), 38)],
                        [4, 0.6],
                        GOLD,
                        6,
                    )
                weave(
                    [(1192, -175, -140), (1211, -174, -100), (1314, -161, -98), (1380, -129, -93)],
                    tint(coat, 1.08),
                    7,
                )
                trim([(-175, 1192), (-140, 1192), (-100, 1211)], dark, 10, 2.5)
                for side in (-1, 1):
                    for z in (1152, 1053, 864):
                        stud(side * 102, z, 10, INK, "614331", 11)
            trim([(0, z) for z in [hem + 2, 915, 967, 1030, 1070]], dark, 4, 2)
            for z in [1059, 965, 871]:
                face = GOLD if self.colonel or self.doctor else IVORY if self.white else "302522"
                stud(0, z, 10, dark, face, 7)
            if self.detective:
                self.loft([(941, waist + 27, 147), (979, waist + 26, 144)], dark, 48)
                self.panel(
                    [(-25, 150, 974), (25, 150, 974), (25, 150, 945), (-25, 150, 945)], coat, GOLD
                )
            if self.doctor:
                # Stethoscope. Keep the rubber tube above the rolled collar,
                # with separate metal ear tubes, tips and a recessed diaphragm.
                left = [(-119, 1257), (-125, 1303), (-123, 1342), (-104, 1386), (-84, 1421)]
                right = [(84, 1421), (106, 1387), (116, 1348), (124, 1303), (120, 1264)]
                path = [surface(x, z, 31) for x, z in left]
                path += [
                    (-76, 42, 1451),
                    (-68, 0, 1461),
                    (-52, -63, 1451),
                    (0, -90, 1447),
                    (52, -63, 1451),
                    (68, 0, 1461),
                    (76, 42, 1451),
                ]
                path += [surface(x, z, 31) for x, z in right]
                self.tube(path, 5.8, INK, 9)
                arch = [
                    (-144, 1223),
                    (-143, 1243),
                    (-133, 1254),
                    (-119, 1257),
                    (-101, 1254),
                    (-90, 1242),
                    (-83, 1220),
                ]
                self.tube([surface(x, z, 31) for x, z in arch], 5, INK)
                for branch in [
                    [
                        (-144, 1223),
                        (-143, 1192),
                        (-133, 1164),
                        (-118, 1144),
                        (-97, 1136),
                        (-86, 1140),
                    ],
                    [(-83, 1220), (-75, 1186), (-77, 1167), (-88, 1152), (-103, 1149)],
                ]:
                    self.tube([surface(x, z, 31) for x, z in branch], 3.6, "aba89b")
                    self.oval(*surface(*branch[-1], 31), 7, 5, 5, IVORY)
                stud(120, 1264, 21, "aba699", "474b48", 31)
                self.oval(*surface(120, 1264, 39), 11, 6, 11, "aba89b")
        if dress or self.white:
            for row in range(2 if self.white else 1):
                path = []
                for k in range(-10, 11):
                    f = k / 10
                    x = f * 73
                    z = (1378 if self.white else 1355) + 74 * f * f - 19 * row
                    p = surface(x, z, 12)
                    path.append(p)
                    if self.violet and k % 3 == 0:
                        self.oval(*p, 8, 6, 9, "7e3c80", 8)
                    else:
                        self.oval(*p, 5, 5, 5, PEARL if not self.violet else GOLD, 6)
                self.tube(path, 2, GOLD, 5)
            if not self.white:
                self.oval(*surface(0, 1333, 10), 12, 8, 17, GOLD)
                self.oval(*surface(0, 1333, 16), 8, 6, 12, "981834" if self.rosa else "7c3685")

        suspect_tailoring.detail(self, surface, coat)

    def legs(self, dress, suit):
        for side, s in enumerate((-1, 1)):
            self.bone = "leg" + str(side)
            x = 89 * s
            foot = x + s * 15
            # Taper at instep and ankle, with a discrete sole and heel.
            self.loft(
                [(0, 54, 119, foot, 47), (9, 56, 122, foot, 47), (18, 56, 121, foot, 47)],
                "171316",
                24,
            )
            self.loft(
                [
                    (15, 55, 119, foot, 47),
                    (31, 56, 117, foot, 47),
                    (43, 54, 108, foot, 42),
                    (57, 51, 85, foot, 26),
                    (76, 48, 68, foot, 9),
                    (104, 44, 58, foot, 3),
                    (142, 42, 52, foot, 1),
                ],
                INK,
                24,
            )
            if not (dress or self.white):
                fit = 0.89 if self.woman else 1.0
                self.loft(
                    [
                        (h, w * fit, d * fit, x + s * max(0, 1 - h / 520) * 17, y)
                        for h, w, d, y in [
                            (77, 69, 79, 6),
                            (97, 69, 80, 6),
                            (118, 65, 72, 1),
                            (144, 64, 70, 0),
                            (205, 64, 72, -6),
                            (285, 71, 81, -10),
                            (375, 70, 78, -5),
                            (425, 67, 74, -2),
                            (459, 67, 76, 6),
                            (480, 69, 78, 9),
                            (502, 70, 79, 9),
                            (532, 72, 82, 8),
                            (670, 78, 91, 0),
                            (750, 84, 99, -2),
                            (840, 91, 106, -5),
                            (915, 91, 107, -5),
                        ]
                    ],
                    tint(suit, 0.71),
                    24,
                )

    def body(self):
        coat = self.spec[1]
        skin = self.skin
        dress = self.rosa or self.violet
        suit = "312b29" if self.detective else coat
        waist = (131 if dress else 147) if self.woman else (173 if self.colonel else 164)
        shoulder = 174 if self.woman else 193
        self.legs(dress, suit)
        self.bone = "spine"
        hem = 542 if self.detective else 786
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

    def digit(self, name, points, radii, glove, normal, sides=9):
        # The finger shares a weighted ring at each hinge. Intermediate
        # sections narrow the shaft, leaving a soft pad over the joint.
        parent = self.palm
        for k in range(3):
            key = f"{name}_{k}"
            self.joint(key, points[k + 1], points[k + 2], parent)
            a, b, _ = self.links[key]
            inward = Vector((normal.x, -normal.y, -normal.z * self.height_scale))
            direction = (b - a).normalized()
            self.axes[key] = (direction.cross(inward).normalized(), inward.normalized())
            parent = key

        samples = [
            (0, 0),
            (0, 0.65),
            (1, 0),
            (1, 0.5),
            (2, 0),
            (2, 0.56),
            (3, 0),
            (3, 0.45),
            (3, 0.78),
            (3, 0.94),
            (3, 1),
        ]
        prev = None
        for index, (j, t) in enumerate(samples):
            center = points[j].lerp(points[j + 1], t)
            axis = (points[j + 1] - points[j]).normalized()
            if t == 0 and j:
                axis = (axis + (points[j] - points[j - 1]).normalized()).normalized()
            across = normal.cross(axis).normalized()
            outward = axis.cross(across).normalized()
            r = radii[j] * (1 - t) + radii[j + 1] * t
            if j == 3:
                r = radii[3] * [1, 0.98, 0.88, 0.58, 0.22][index - 6]
            elif j:
                r *= 1 - 0.09 * sin(pi * t)
            self.bone = self.palm if j == 0 else f"{name}_{j - 1}"
            ring = []
            for i in range(sides):
                a = 2 * pi * i / sides
                v = center + r * (sin(a) * across + 0.90 * cos(a) * outward)
                idx = self.point(v, glove)
                if t == 0 and j:
                    self.blends[idx] = (self.links[self.bone][2], 0.46)
                ring.append(idx)
            if index:
                self.link(prev, ring)
            else:
                self.face(ring[::-1])
            prev = ring
        self.face(prev)

        if not self.violet:
            # Nail plate tangent to the distal pad, including the rotated thumb.
            nail = "8d292b" if self.rosa else tint(self.spec[2], 1.17)
            center = points[3].lerp(points[4], 0.57)
            r = radii[3]
            for k, scale in enumerate((1, 0.68, 0.18)):
                ring = []
                for i in range(10):
                    a = -i * pi / 5
                    p = center + r * (axis * cos(a) * 0.76 + across * sin(a) * 0.57) * scale
                    ring.append(self.point(p + outward * r * (0.97 - 0.22 * scale**2), nail))
                if k:
                    self.link(prev, ring)
                prev = ring
            self.face(prev)

    def hand(self, wrist, s, raised, glove):
        # A local frame follows the palm, with the thumb on the radial side.
        # Curl individual phalanges around the prop or into a relaxed fist.
        origin = Vector(wrist)
        if raised:
            slope = 0.29 if self.violet else 0.17
            if self.professor and s < 0:
                slope = -0.11
            reach = Vector((-s, 0, slope)).normalized()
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
        # Fanned metacarpals. Recess the little finger side, round the
        # thenar eminence and continue the knuckles into the finger roots.
        prev = None
        bulk = 0.94 if self.woman else 1.05
        for k, (a, w, h) in enumerate(
            [
                (-15, 25, 20),
                (0, 27, 18),
                (19, 33, 19),
                (35, 37, 20),
                (51, 37, 17),
                (65, 36, 14),
                (73, 33, 11),
                (78, 27, 7),
            ]
        ):
            ring = []
            for j in range(24):
                t = s * j * pi / 12
                b = sin(t)
                d = h * cos(t)
                d += max(0, cos(t)) * (1.5 * cos(4 * pi * b) + 1.5) * exp(-(((a - 59) / 17) ** 2))
                d -= 5 * b * b + 5 * max(0, b) * exp(-(((a - 28) / 20) ** 2))
                ring.append(
                    self.point(local(a - 9 * max(0, -b) ** 2, w * b * bulk, d * bulk), glove)
                )
            if k:
                self.link(prev, ring)
            else:
                self.face(ring[::-1])
            prev = ring
        self.face(prev)

        holds = self.holder == side
        for j, length in enumerate([67, 73, 66, 54]):
            base = (25 - j * 16.7) * bulk
            spread = (1.5 - j) * (0.55 if raised else 1.3)
            bend = (13 if holds else 20) + j * 2 if raised else 27 + j * 3
            if self.white and holds:
                bend = 10 + 2 * j
            if self.professor:
                if holds:
                    bend = 10 + j
                elif j == 0:
                    length, bend, spread = 85, 5, 8
                else:
                    length, bend = length - 11, 24 + j * 2
            if self.marine:
                bend += 9
            if self.doctor and not holds:
                bend += j * 4
            root = 74 - (0, 0, 3, 10)[j]
            length *= bulk
            knuckle = 5 - abs(j - 1) * 1.6
            finger = [
                local(root - 19, base * 0.91, 1),
                local(root, base, knuckle),
                local(root + length * 0.44, base + spread, knuckle + 1 - bend * 0.12),
                local(root + length * 0.74 - bend * 0.09, base + spread, 3 - bend * 0.48),
                local(root + length - bend * 0.43, base + spread * 1.1, 1 - bend),
            ]
            digit = ("index", "middle", "ring", "little")[j]
            r = bulk * (0.87 if j == 3 else 1)
            self.digit(
                f"{digit}{side}", finger, [a * r for a in (10.5, 9, 8.2, 7.1, 6)], glove, normal
            )
            if j == 2 and (self.white or self.violet or self.rosa):
                self.bone = f"ring{side}_0"
                p = finger[1].lerp(finger[2], 0.35)
                self.tube([p - reach * 2.3, p + reach * 2.3], r * 9.6, GOLD, 12)
                gem = PEARL if self.white else "7c3685" if self.violet else "981834"
                self.oval(*(p + normal * 9), 4, 4, 5, gem, 7)

        # Oppose the thumb behind thin props, or rest it above the index
        # finger when the palm is relaxed or pinching the lapel.
        opposition = 30 if holds else 17
        if self.detective and holds:
            opposition = 5
        if holds and self.professor:
            opposition = 43
        thumb = [
            local(10, 14, -4),
            local(26, 26, -5),
            local(46, 39, -opposition * 0.48),
            local(68, 46, -opposition * 0.78),
            local(88, 40 if raised else 32, -opposition),
        ]
        self.digit(f"thumb{side}", thumb, [16, 16, 12, 10, 8], glove, across)

    def prop(self):
        # Rigid grip. A fan opens around its rivet independently of the palm.
        self.bone = "accessory"
        grip = self.links[self.palm][1]
        self.links[self.bone] = (grip, grip + Vector((0, 0, 0.06)), self.palm)
        if self.white:
            prev = None
            for j in range(13):
                self.bone = f"rib_{j}"
                self.joint(self.bone, (15, 231, 1002), (15, 231, 1092), "accessory")
                theta = 0.08 + j * 0.074
                edge = (15 + 185 * sin(theta), 225, 1002 + 185 * cos(theta))
                grip = (15, 231, 1002)
                if j:
                    start = len(self.parts)
                    self.panel([grip, prev, edge], IVORY if j % 2 else "dbc29b")
                    self.parts[start + 1] = f"rib_{j - 1}"
                    self.tube([prev, edge], 3, GOLD)
                    self.parts[start + 3 : start + 10] = [f"rib_{j - 1}"] * 7
                self.tube([grip, edge], [3, 1.7], GOLD if j in (0, 12) else "b19361")
                # Folded guards cover the bottom of the fan down to the hinge.
                inset = Vector(grip).lerp(Vector(edge), 0.35)
                self.tube([grip, inset], [2.6, 2.0], "88552e", 6)
                self.oval(*(Vector(grip).lerp(Vector(edge), 0.94)), 2.7, 3, 3, GOLD, 6)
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
                    self.panel(
                        [a, b, c, d], "542916" if not i else IVORY, GOLD if not i else "b8966e"
                    )
                self.tube([(side * 8, 227, 952), (side * 8, 202, 1113)], 3, GOLD)
                self.tube([(side * 21, 205, 1098), (side * 142, 172, 1129)], 2, GOLD)
            self.tube([(0, 222, 946), (0, 198, 1116)], 10, "4a2819")
            for z in (966, 981, 1077, 1091):
                y = 222 - (z - 946) * 24 / 170
                self.tube([(0, y, z), (0, y - 0.5, z + 4)], 10.7, GOLD, 10)
            # Curl loose leaves up from the right-hand page block.
            for j in range(3):
                edge = [
                    (0, 191, 1120),
                    (58, 169, 1141 + 4 * j),
                    (105, 151, 1163 + 11 * j),
                    (147 - 12 * j, 141 - 8 * j, 1167 + 16 * j),
                ]
                for a, b in pairwise(edge):
                    self.panel(
                        [a, b, (b[0], b[1] + 22, b[2] - 151), (a[0], a[1] + 22, a[2] - 151)],
                        "ebd9b5" if j % 2 else IVORY,
                    )
                self.tube(edge, 1.25, "b99968", 5)
        elif self.doctor:
            self.panel(
                [(-8, 215, 953), (141, 198, 1012), (197, 156, 1245), (51, 173, 1187)], "593b25", INK
            )
            self.panel(
                [(2, 218, 968), (135, 204, 1020), (186, 162, 1229), (57, 179, 1177)], IVORY, GOLD
            )
            for j in range(6):
                self.tube(
                    [
                        (58 - 4 * j, 188 + 4 * j, 1150 - 16 * j),
                        (157 - 4 * j, 177 + 4 * j, 1189 - 16 * j),
                    ],
                    1.6,
                    "916d50",
                )
            self.panel(
                [(87, 182, 1181), (143, 175, 1204), (150, 169, 1225), (93, 175, 1202)],
                "968878",
                "aba699",
            )
            self.tube([(94, 178, 1197), (148, 172, 1219)], 4, "474b48")
            self.tube(
                [(110, 176, 1202), (116, 172, 1222), (127, 171, 1227), (132, 174, 1210)],
                3,
                "aba89b",
            )
            for j in range(3):
                self.tube(
                    [
                        (58 - 3 * j, 187 + 4 * j, 1150 - 16 * j),
                        (48 - 3 * j, 188 + 4 * j, 1146 - 16 * j),
                    ],
                    2,
                    "783d31",
                )
        elif self.violet:
            # Card and filigree share the same inclined plane above the glove.
            def card(x, z, d=0):
                return (
                    100 + 0.985 * x + 0.17 * z,
                    198 - 0.112 * z + d,
                    1312 + 0.985 * z - 0.17 * x,
                )

            border = [(-42, -66), (42, -66), (42, 66), (-42, 66)]
            self.panel([card(x, z) for x, z in border], "46243f", GOLD)
            self.tube(
                [card(x * 0.88, z * 0.92, 1) for x, z in border + [border[0]]], 1, "b19361", 5
            )
            for k in range(8):
                a = k * pi / 4
                path = []
                for x, z in [(0, 10), (-6, 18), (0, 30), (6, 18), (0, 10)]:
                    path.append(card(x * cos(a) + z * sin(a), z * cos(a) - x * sin(a), 1.3))
                self.tube(path, 1.05, "b19361", 5)
            for sx, sz in border:
                self.oval(*card(sx * 0.68, sz * 0.78, 1), 4, 2, 4, GOLD, 6)
            self.oval(*card(0, 0, 2), 9, 3, 9, GOLD)
            self.oval(*card(0, 0, 5), 6, 2, 6, "7c3685")
        elif self.detective:
            # Slanted case file with the original CASO label projected onto it.
            pts = [(-203, 195, 1026), (-62, 224, 931), (48, 192, 1089), (-93, 163, 1184)]
            for depth in (10, 6, 3):
                back = [(x + 2, y - depth, z + depth * 0.55) for x, y, z in pts]
                self.panel(back, IVORY, "704323" if depth == 10 else "e4c69a")
            self.panel(pts, "b88c57", "59351b")
            self.tube([(-89, 168, 1177), (42, 195, 1088)], 1.3, "8f6539", 6)
            self.tube([(-198, 195, 1023), (-90, 166, 1177)], 6, IVORY)
            label = [(-104, 192, 1077), (-35, 204, 1031), (-12, 198, 1064), (-81, 187, 1110)]
            suspect_tailoring.case_label(self, label)

    def sleeve(self, side, shoulder, elbow, wrist, coat, skin):
        """Sweep one surface through each bent arm, weighting the elbow arc."""
        s = 2 * side - 1
        bare = self.violet or self.rosa
        radius = (55 if bare else 63) if self.woman else 69
        joint = (37 if bare else 49) if self.woman else 52
        cap = Vector((s * (shoulder - 3), 0, 1351))
        upper = (elbow - cap).normalized()
        lower = (wrist - elbow).normalized()
        # Each station contains a center, radius and forearm influence.
        stations = [
            (cap.lerp(elbow, 0.36), radius * 0.94, 0),
            (cap.lerp(elbow, 0.55), radius * 0.87, 0),
        ]
        start = elbow - upper * 92
        stop = elbow + lower * 92
        for j in range(9):
            f = j / 8
            center = start.lerp(elbow, f).lerp(elbow.lerp(stop, f), f)
            # Narrow the inner fold while allowing the outside of the joint to round.
            width = joint + 4 * (2 * f - 1) ** 2
            if not bare:
                width += 1.2 * sin(3 * pi * f)
            stations.append((center, width, f * f * (3 - 2 * f)))
        wrist_width = 26 if bare else 40
        for f, r in [
            (0.55, joint + 1),
            (0.68, joint - 3),
            (0.83, wrist_width + 3),
            (0.91, wrist_width + 2),
            (0.97, wrist_width + 1),
            (1, wrist_width),
        ]:
            stations.append((elbow.lerp(wrist, f), r, 1))
        up = "arm" + str(side)
        down = "forearm" + str(side)
        self.elbows[down] = (-elbow.x * 0.001, elbow.y * 0.001, elbow.z * 0.001)
        n = 32
        prev = self.armholes[side]
        self.bone = up
        shoulder_rings = [prev]
        for cx, h, dx, dz, depth in [
            (shoulder - 4, 1341, 28, 69, 67),
            (shoulder + 6, 1325, radius * 0.74, 66, radius * 1.07),
            (shoulder + 14, 1297, radius * 0.91, 46, radius * 1.05),
            (shoulder + 19, 1264, radius * 0.94, 21, radius),
        ]:
            ring = []
            for j in range(n):
                angle = 2 * pi * j / n
                a, b = -s * sin(angle), cos(angle)
                color = skin if bare else coat
                idx = self.point((s * (cx + dx * a), depth * b + 8, h + dz * a), color)
                ring.append(idx)
            self.link(prev, ring)
            prev = ring
            shoulder_rings.append(ring)
        for k, (center, r, weight) in enumerate(stations[1:], 1):
            axis = (
                stations[min(k + 1, len(stations) - 1)][0] - stations[max(0, k - 1)][0]
            ).normalized()
            if k == 1:
                u = Vector((0, 1, 0))
            u = (u - axis * u.dot(axis)).normalized()
            v = u.cross(axis)
            ring = []
            # The satin glove shares the arm's vertex-colour material. Sending
            # it to the dress weave splits the forearm into a separate GLB primitive.
            fabric = coat if not bare else skin
            if self.violet and k >= 3:
                fabric = tint(coat)
            for j in range(n):
                angle = j * 2 * pi / n
                fold = 0
                if not bare:
                    fold = 1.7 * sin(2.4 * k + 1.8 * cos(angle)) * exp(-(((k - 7) / 5) ** 2))
                offset = (u * cos(angle) + v * sin(angle) * 0.94) * (r + fold)
                self.bone = up if weight < 1 else down
                idx = self.point(center + offset, fabric)
                if 0 < weight < 1:
                    self.blends[idx] = (down, weight)
                ring.append(idx)
            self.link(prev, ring)
            if k <= 2:
                shoulder_rings.append(ring)
            prev = ring
        self.face(prev)
        # Short edges on the inside bend need smaller weight changes than
        # the broad outside of the deltoid. Divide each step by the lever arm.
        pivot = Vector((-s * (0.17 if self.woman else 0.19), 0, 1.35 * self.height_scale))

        def relative_length(a, b):
            p, q = Vector(self.vertices[a]), Vector(self.vertices[b])
            lever = ((p + q) * 0.5 - pivot).length
            return (p - q).length / max(0.07, lever)

        for column in zip(*shoulder_rings):
            arc = [0]
            for a, b in pairwise(column):
                arc.append(arc[-1] + relative_length(a, b))
            base = self.blends[column[0]][1]
            for idx, dist in zip(column[1:-1], arc[1:-1]):
                influence = base + (1 - base) * dist / arc[-1]
                self.blends[idx] = ("spine", 1 - influence)
        # The exporter triangulates the sleeve. Limit weight gradients across
        # either diagonal without changing the attachment to the chest or elbow.
        for first, second in pairwise(shoulder_rings[1:-1]):
            for j, a in enumerate(first):
                for b in (second[j - 1], second[(j + 1) % n]):
                    wa, wb = self.blends[a][1], self.blends[b][1]
                    excess = wa - wb - 0.88 * relative_length(a, b)
                    if excess > 0:
                        self.blends[a] = ("spine", wa - excess / 2)
                        self.blends[b] = ("spine", wb + excess / 2)
        if not bare:
            self.tube(
                [wrist - lower * 34, wrist - lower * 22, wrist - lower * 6], [44, 45, 43], coat, 16
            )
            self.tube([wrist - lower * 7, wrist + lower * 7], [37, 35], IVORY, 20)
            self.tube([wrist - lower * 12, wrist - lower * 9], [44, 44], tint(coat, 0.68), 20)
            if self.white and not side:
                for j in range(20):
                    a = j * pi / 10
                    p = wrist + lower * 10 + (u * cos(a) + v * sin(a)) * 35
                    self.oval(*p, 5.6, 5.6, 5.6, PEARL, 7)
            if self.detective:
                self.tube(
                    [
                        wrist - lower * 76,
                        wrist - lower * 72,
                        wrist - lower * 51,
                        wrist - lower * 48,
                    ],
                    [46, 47, 47, 46],
                    tint(coat, 0.8),
                    20,
                )
                self.oval(*(wrist - lower * 62 + u * 46), 8, 6, 8, "85442a")
            for j in range(3):
                p = wrist - lower * (26 + j * 16) - v * s * 40
                self.oval(*p, 5, 5, 5, GOLD if self.colonel or self.doctor else INK, 7)
        else:
            self.oval(*wrist, 24, 24, 24, coat if self.violet else skin, 12)
            if self.violet:
                for j in range(4):
                    p = wrist - lower * (15 + j * 14)
                    r = 29 + j * 1.8
                    self.tube(
                        [p - lower * 6, p + u * 1.5, p + lower * 6],
                        [r, r + 1.8, r - 1],
                        tint(coat, 0.81 + j * 0.07),
                        18,
                    )

    def arms(self, coat, skin, shoulder):
        for side, s in enumerate((-1, 1)):
            self.bone = "arm" + str(side)
            x = shoulder * s
            raised = (
                side == 1
                and (self.white or self.professor or self.violet or self.doctor or self.marine)
            ) or (
                side == 0
                and (self.professor or self.detective or self.white or self.doctor or self.violet)
            )
            elbow = Vector((x * 1.22, 50 if raised else 14, 1082))
            wrist = Vector((x * 1.14, 63, 814))
            if raised:
                wrist = Vector((s * 151, 246, 1006))
                if self.violet:
                    wrist = Vector((172, 224, 1234) if side else (-122, 208, 1097))
                if self.marine:
                    wrist = Vector((132, 169, 1087))
                if self.professor:
                    wrist = Vector((153, 223, 981) if side else (-139, 211, 1104))
                if self.white:
                    wrist = Vector((117, 205, 934) if side else (-94, 248, 993))
                if self.doctor and not side:
                    wrist = Vector((-90, 220, 984))
                if self.detective:
                    wrist = Vector((-147, 222, 979))
                if self.doctor and side:
                    wrist = Vector((197, 221, 1044))
            self.sleeve(side, shoulder, elbow, wrist, coat, skin)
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
        rotate("hips", 0, 0, 2 * stride)
        rotate(
            "spine",
            -1.25 * idle - 4 * push - 2 * point + 4 * react - 7 * bow + 3 * cheer,
            1.6 * stride + sign * intent,
            3 * stride + sign * 5 * intent + 2 * idle,
        )
        rotate(
            "head",
            1.5 * idle + 1.2 * stride - 5 * point + 7 * react - 18 * bow + 7 * cheer,
            -3 * react,
            -sign * 9 * point + 6 * react + 2 * sin(phase) * idle - 5 * idle,
        )
        for side in (0, 1):
            s = 2 * side - 1
            raised = side in self.raised
            holds = side == self.holder
            # The elbow leads, followed by the palm and finally the fingers.
            action = intent if side == active else 0
            lag = (
                pulse(0.20, 0.53, 0.72, 1)
                if side == active and clip in ("Suggest", "OpenDoor")
                else 0
            )
            support = self.white or self.professor or self.doctor
            swing = (0.7 if support else 2 if raised else 17) * s * stride
            relaxed = (1 - action) * (1 - cheer) if not raised else 0
            if holds:
                lift = idle * (4 if self.violet else 1.5) + 5 * react + 7 * cheer - 3 * bow
                rotate(f"arm{side}", swing + lift * 0.34 + 2 * intent, 0, -s * 2 * react)
                rotate(f"forearm{side}", lift + 2.7 * intent, 0, s * react)
                tilt = sin(phase) * idle * (8 if self.white else 3)
                rotate(f"wrist{side}", tilt + 2 * react, -s * (lift * 0.48 + tilt), s * 2 * point)
            elif raised:
                rotate(
                    f"arm{side}", swing + 17 * action + 3 * react + 9 * cheer, -s * 7 * action, 0
                )
                rotate(
                    f"forearm{side}",
                    15 * action + 3 * intent + 9 * react + 11 * cheer - 6 * bow + 1.2 * idle,
                    0,
                    s * (39 * action + 9 * cheer),
                )
                rotate(
                    f"wrist{side}", -4 * lag + 2 * idle, s * 4 * react, s * (43 * lag + 8 * cheer)
                )
            else:
                rotate(
                    f"arm{side}",
                    swing + 58 * action + 12 * react + 70 * cheer - 4 * bow - relaxed * (3 + 2 * s),
                    s * (3 + 6 * action + 14 * cheer),
                    0,
                )
                rotate(
                    f"forearm{side}",
                    4
                    + 5 * max(0, s * stride)
                    + 23 * action
                    + 5 * lag
                    + 15 * react
                    + 48 * cheer
                    + idle
                    + relaxed * (9 + 5 * s),
                )
                rotate(
                    f"wrist{side}",
                    -4 * stride + 5 * point * lag + 12 * push * lag,
                    -s * 4 * lag,
                    s * (37 * push * lag + relaxed * 14),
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

    def head(self):
        sheet = bpy.data.images.load(
            str(ROOT / "assets/images/suspeitos/fotos_3x4.jpeg"), check_existing=True
        )
        face = suspect_faces.portrait(self, sheet)
        width = suspect_faces.STUDIES[self.name].skull[0]
        self.ears(width, 1599)
        suspect_hair.hair(self, width)
        return face

    def surface_materials(self, face):
        materials = ["fabric", "portrait", "jewellery", "cloth", "hair"]
        assert materials[suspect_hair.HAIR] == "hair"
        maps = {"portrait": face, "cloth": suspect_fabrics.weave(self), "hair": suspect_hair.fibres()}
        return materials, maps

    def build(self, scene):
        self.body()
        # The hips carry the hem, buttons and belt while the upper body bows.
        for i, name in enumerate(self.parts):
            if name == "spine" and i not in self.blends:
                z = self.vertices[i][2] * 1000 / self.height_scale
                if z < 1100:
                    self.blends[i] = ("hips", min(1, (1100 - z) / 230))
        for side in (0, 1):
            x = 89 * (2 * side - 1)
            foot = 104 * (2 * side - 1)
            self.joint(f"knee{side}", (x, 9, 478), (foot, 0, 90), f"leg{side}")
            self.joint(f"ankle{side}", (foot, 0, 90), (foot, 120, 38), f"knee{side}")
        for i, part in enumerate(self.parts):
            if not part.startswith("leg"):
                continue
            z = self.vertices[i][2] * 1000 / self.height_scale
            knee = "knee" + part[-1]
            if z <= 118:
                self.parts[i] = "ankle" + part[-1]
                if z >= 68:
                    self.blends[i] = (knee, (z - 60) / 60)
            elif z < 530:
                self.parts[i] = knee
                if z > 410:
                    self.blends[i] = (part, (z - 410) / 120)
        face = self.head()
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
        materials, maps = self.surface_materials(face)
        for m in materials:
            mat = bpy.data.materials.new(self.name + "_" + m)
            mat.use_nodes = True
            nodes = mat.node_tree.nodes
            bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
            bsdf.inputs["Roughness"].default_value = 0.27 if m == "jewellery" else 0.72
            if m == "jewellery":
                bsdf.inputs["Metallic"].default_value = 0.48
            if m in maps:
                if m == "hair":
                    bsdf.inputs["Roughness"].default_value = 0.68
                elif m == "cloth":
                    bsdf.inputs["Roughness"].default_value = 0.48 if self.violet or self.rosa else 0.81
                tex = nodes.new("ShaderNodeTexImage")
                tex.image = maps[m]
                tex.location = (-830, 140)
                vertex = nodes.new("ShaderNodeVertexColor")
                vertex.layer_name = "paint"
                vertex.location = (-830, -210)
                # glTF exports a vertex-colour multiplier from the modern Mix
                # node. Legacy MixRGB bakes a white border instead.
                mul = nodes.new("ShaderNodeMix")
                mul.data_type = "RGBA"
                mul.blend_type = "MULTIPLY"
                mul.location = (-480, 70)
                mul.inputs[0].default_value = 1
                colors = [s for s in mul.inputs if s.type == "RGBA"]
                mat.node_tree.links.new(tex.outputs[0], colors[0])
                mat.node_tree.links.new(vertex.outputs[0], colors[1])
                mat.node_tree.links.new(
                    next(s for s in mul.outputs if s.type == "RGBA"), bsdf.inputs[0]
                )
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
        pivots = {
            "hips": (0, 0.85),
            "spine": (0, 1),
            "head": (0, 1.52),
            "arm0": (0.17 if self.woman else 0.19, 1.35),
            "arm1": (-0.17 if self.woman else -0.19, 1.35),
            "leg0": (0.089, 0.86),
            "leg1": (-0.089, 0.86),
        }
        pivots.update(self.elbows)
        for name, coords in pivots.items():
            x, y, z = coords if len(coords) == 3 else (coords[0], 0, coords[1])
            bone = bones.new(name)
            bone.head, bone.tail = (
                (x, y, z * self.height_scale),
                (x, y, z * self.height_scale + 0.16),
            )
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
        # Present the beginning of Idle when no NLA track is enabled.
        for name, rotation in self.pose("Idle", 0).items():
            bone = rig.pose.bones[name]
            basis = bone.bone.matrix_local.to_quaternion()
            bone.rotation_quaternion = basis.inverted() @ rotation @ basis
        return rig, obj


def generate(save_blend=False):
    if save_blend and (not bpy.app.background or bpy.data.filepath):
        raise RuntimeError(
            "Save the lineup only from a fresh --factory-startup background session."
        )
    window = bpy.context.window
    previous = window.scene
    scene = bpy.data.scenes.new("Suspeitos")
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
    if save_blend:
        window.scene = scene
        bpy.data.scenes.remove(previous)
        for area in bpy.context.screen.areas:
            if area.type == "VIEW_3D":
                view = area.spaces.active
                view.overlay.show_overlays = False
                view.shading.type = "MATERIAL"
                view.region_3d.view_perspective = "ORTHO"
                view.region_3d.view_rotation = Quaternion((1, 0, 0), pi / 2)
                view.region_3d.view_location = (0, 0, 0.90)
                view.region_3d.view_distance = 4.75
        bpy.context.view_layer.update()
        bpy.ops.wm.save_as_mainfile(
            filepath=str(Path(__file__).with_name("Personagens.blend")), compress=True
        )


if __name__ == "__main__":
    generate(save_blend="--save-blend" in sys.argv)
