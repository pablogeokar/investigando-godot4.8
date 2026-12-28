"""Blender 5.3. Run from the repository with blender -b -t 4 -P tools/blender/suspects.py.
Coordinates in mm, x to portrait right, y forward, z up. Export facing Godot -Z.
"""

from itertools import pairwise
from math import cos, exp, pi, radians, sin
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets/models/characters"
# Height, tailoring, hair, complexion, eyes y, portrait silhouette
# measured on a 345 x 460 reference grid. The final point is the chin.
CARDS = {
    "coronel_brandao": (
        1800,
        "594b31",
        "736556",
        "b98769",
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
        "997246",
        "37261d",
        "ab7455",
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
        "e3b396",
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
        "d7a17e",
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
        "481c3d",
        "251623",
        "dfaa86",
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
        "68432a",
        "3c281e",
        "c69473",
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
        "192539",
        "a69b8d",
        "c49476",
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
        "82151b",
        "311c17",
        "e0ab89",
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
    def __init__(self, name):
        self.name = name
        complexion = CARDS[name][3]
        self.skin = tint(complexion)
        self.polished = set()
        self.tweed = set()
        self.lapel = tint(CARDS[name][1], 1.17)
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
        self.height_scale = CARDS[name][0] / (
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

    def point(self, v, color, uv=(0, 0)):
        x, y, z = v
        if self.bone == "head":
            z = 1478 + (z - 1500) * 1.04
            y += 10
        self.vertices.append((-x * 0.001, y * 0.001, z * self.height_scale * 0.001))
        if self.professor and color in (CARDS[self.name][1], self.lapel):
            self.tweed.add(len(self.uv))
            uv = ((x + 0.55 * y) / 44, (z + 0.65 * y) / 44)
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
            elif indices[0] in self.tweed:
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

    def portrait(self, image):
        self.bone = "head"
        _, _, hair, _, eyes, outline = CARDS[self.name]
        # Each feature has its own axis on the three-quarter portraits. Preserve
        # the interocular distance and lip width independently of the silhouette.
        # left and right pupils, nose (u,v), mouth (u,v), chin, half-width, jaw ratio
        left, right, tip, lip, chin, width, jaw = {
            "srta_rosa": (173, 201, (189, 193), (185, 205), (183, 221), 73, 0.82),
            "madame_violeta": (173, 195, (185, 179), (182, 189), (180, 203), 74, 0.86),
            "dona_branca": (149, 177, (162, 178), (164, 191), (165, 209), 75, 0.90),
            "dra_verde": (172, 195, (183, 155), (181, 164), (180, 179), 73, 0.84),
            "sr_marinho": (155, 176, (164, 149), (165, 161), (166, 178), 77, 0.94),
            "professor_lima": (173, 201, (189, 163), (185, 175), (183, 195), 76, 0.91),
            "delegado_moura": (175, 196, (186, 172), (184, 183), (183, 199), 80, 0.98),
            "coronel_brandao": (150, 178, (162, 180), (163, 195), (164, 216), 81, 0.99),
        }[self.name]
        eye_x = (left + right) / 2
        forehead = outline[0][0]
        # Longitudinal stations (rise from chin, width, front, back).
        # Keep the jaw hinge higher than the chin. No flat shelf below the ears.
        profile = [
            (0, 0.22, 76, 43),
            (4, 0.46, 84, 23),
            (11, 0.61, 89, 1),
            (19, 0.72, 89, -18),
            (32, 0.79, 89, -35),
            (48, 0.86, 92, -50),
            (67, 0.92, 92, -66),
            (90, 0.98, 90, -83),
            (110, 1, 89, -98),
            (131, 1, 92, -105),
            (151, 1, 91, -109),
            (169, 0.98, 87, -108),
            (187, 0.93, 78, -101),
            (204, 0.83, 65, -91),
            (219, 0.66, 47, -74),
            (231, 0.44, 26, -53),
            (240, 0.08, -6, -20),
        ]
        photo = [
            (0, *chin, 0.41),
            (15, chin[0], chin[1] - (chin[1] - lip[1]) * 0.34, 0.77),
            (43, *lip, 0.95),
            (70, *tip, 1.0),
            (111, eye_x, eyes, 1.0),
            (146, eye_x, eyes - (eyes - forehead) * 0.26, 1.02),
            (190, eye_x, eyes - (eyes - forehead) * 0.57, 1.04),
            (240, (outline[0][1] + outline[0][2]) * 0.5, forehead + 2, 1.0),
        ]
        # Nasion, tip height, tip projection, bridge, alar width, lip fullness,
        # chin projection, cheek prominence and brow relief in profile (mm).
        root, apex, tip_depth, bridge, wing, lips, chin_depth, cheekbone, brow_depth = {
            "coronel_brandao": (109, 68, 21, 16, 14, 4, 6, 6, 7),
            "delegado_moura": (108, 68, 19, 15, 15, 4, 8, 4, 8),
            "dona_branca": (112, 72, 16, 10, 12, 4, 3, 6, 3),
            "dra_verde": (111, 71, 16, 12, 11, 5, 2, 5, 4),
            "madame_violeta": (110, 70, 15, 10, 11, 6, 4, 7, 4),
            "professor_lima": (113, 67, 21, 16, 12, 3, 3, 5, 5),
            "sr_marinho": (111, 71, 17, 14, 13, 4, 6, 5, 5),
            "srta_rosa": (112, 73, 15, 9, 10, 7, 2, 6, 3),
        }[self.name]
        skin = self.skin
        ear_z = 1599
        n = 80
        # For the wire frames, retain the sampled face surface in local space.
        face_grid = []
        # Outside the painted cheeks, bake a narrow transition to the skin
        # and sideburn colours. Use scene-linear samples so the edge matches
        # the sRGB texture in Blender and glTF without a second UV layer.
        iw, ih = image.size
        pixels = np.empty((ih, iw, 4), dtype=np.float32)
        image.pixels.foreach_get(pixels.ravel())

        def temple(u, v, h, b):
            shade = 0.70 + 0.18 * min(1, h / 75)
            skin_color = tint(CARDS[self.name][3], shade)
            hairline = max(0, min(1, (h - 102 - 47 * max(0, b)) / 19))
            tone = tuple(c + (d - c) * hairline for c, d in zip(skin_color, tint(hair, 0.91)))
            if not -0.20 < b < 0.50:
                return tone
            x, y = u * iw - 0.5, v * ih - 0.5
            i, j = int(x), int(y)
            sample = pixels[j : j + 2, i : i + 2]
            rgb = (1 - x + i) * sample[:, 0] + (x - i) * sample[:, 1]
            paint = (1 - y + j) * rgb[0] + (y - j) * rgb[1]
            # Byte-backed JPEG pixels are returned in the original sRGB space.
            paint = np.where(paint <= 0.04045, paint / 12.92, ((paint + 0.055) / 1.055) ** 2.4)
            t = min(1, (b + 0.20) / 0.65)
            t = t * t * (3 - 2 * t)
            return tuple(c + (d - c) * t for c, d in zip(tone, paint))

        prev = None
        for i in range(61):
            h = i * 4
            w, front, back = section(profile, h)
            w *= width * (1 - (1 - jaw) * max(0, 1 - h / 108))
            cu, cy, k = section(photo, h)
            # Shrink only the last few pixels next to the painted ears. The
            # central face stays on an undistorted grid all the way to the brow.
            l, r = section(outline, cy)
            if self.rosa or self.violet or self.professor or self.doctor or self.detective:
                l += 4 * exp(-(((h - 103) / 37) ** 2))
            else:
                r -= 3 * exp(-(((h - 103) / 37) ** 2))
            if self.colonel:
                # Exclude the painted ear from the cheek next to the modelled ear.
                r -= 3.5 * exp(-(((h - 86) / 19) ** 2))
            if h < 85:
                l += 3 * max(0, 1 - abs(h - 42) / 44)
                r -= 1.8 * max(0, 1 - abs(h - 42) / 44)
            ring = []
            face_grid.append([])
            for j in range(n):
                angle = 2 * pi * j / n
                a, b = sin(angle), cos(angle)
                x = w * a
                depth = (front - back) * 0.5
                y = back + depth * (1 + b)
                z = 1500 + h + (1 - b) * max(0, 1 - h / 91) ** 2 * 6
                if b > 0:
                    # Flatten the facial plane. Round the jaw into the
                    # masseter, projecting the zygoma and recessing the eyes.
                    y += depth * 0.34 * b * a * a

                    def sculpt(u, v, sx, sy, x=x, h=h):
                        return exp(-(((x - u) / sx) ** 2) - ((h - v) / sy) ** 2)

                    # Round the bridge into a distinct tip and recess the
                    # underside of the nose before the two philtrum ridges.
                    y += tip_depth * sculpt(0, apex, wing * 0.96, 10)
                    y += bridge * sculpt(0, (apex + root) / 2, 10, 23)
                    y += 4 * sculpt(0, root, 13, 16) - 2.5 * sculpt(0, apex - 10, 12, 4)
                    y += lips * (sculpt(0, 47, 20, 5.5) + 0.94 * sculpt(0, 39, 17, 5))
                    y -= 1.6 * sculpt(0, 43, 18, 2.7)
                    y += chin_depth * sculpt(0, 17, 24, 12) - 2 * sculpt(0, 30, 20, 5)
                    for side in (-1, 1):
                        y += 6 * sculpt(side * wing, 67, 7, 7) + 1.4 * sculpt(side * 4, 54, 3, 7)
                        y += cheekbone * sculpt(side * 40, 88, 20, 16)
                        y += brow_depth * sculpt(side * 29, 126, 24, 10)
                        y -= 6 * sculpt(side * 31, 111, 19, 11)
                        y += 2.8 * sculpt(side * 31, 109, 12, 6)
                        if not self.woman:
                            y -= 3 * sculpt(side * 48, 62, 16, 17)
                        if self.colonel or self.detective or self.marine:
                            y += (4 if self.marine else 7) * sculpt(side * 16, 52, 18, 8)
                face_grid[-1].append((x, y, z))
                # Separate the central features from the contour. The nearer
                # and farther cheeks occupy different widths in the painting.
                far = (
                    1
                    if self.rosa or self.violet or self.professor or self.doctor or self.detective
                    else -1
                )
                distance = abs(a)
                full = abs(x) * (right - left) / 63 * k
                if self.white:
                    cu2 = cu + 2 * exp(-(((h - 114) / 23) ** 2))
                    span = max(0.2, cu2 - l if x < 0 else r - cu2)
                    raw = full + (span - w * (right - left) / 63 * k) * distance**2.5
                    u = cu2 + (-raw if x < 0 else raw)
                    if h > 145:
                        alpha = min(1, (h - 145) / 48)
                        u = (1 - alpha) * u + alpha * ((r + l) / 2 + (r - l) * a * 0.5)
                else:
                    # The temple on the far side is hidden by perspective.
                    # Reuse the unobscured side rather than stretching an eye.
                    brow = exp(-(((h - 129) / 17) ** 2))
                    cheek = exp(-(((h - 60) / 29) ** 2))
                    mouth_offset = {
                        "srta_rosa": 1.7,
                        "madame_violeta": 1.4,
                        "dra_verde": 1.7,
                        "professor_lima": 1,
                        "delegado_moura": 1.8,
                        "sr_marinho": 0.6,
                        "coronel_brandao": 0.65,
                    }[self.name]
                    cu2 = cu + far * (
                        mouth_offset * cheek + (1.4 if self.detective else 2.3) * brow
                    )
                    span = cu2 - l if far > 0 else r - cu2
                    raw = full
                    outer = max(0, (distance - 0.31) / 0.69) ** 2.6
                    raw += (span - (right - left) / 63 * k * w) * outer
                    u = cu2 - far * raw
                    if h > 151:
                        alpha = min(1, (h - 151) / 47)
                        u = (1 - alpha) * u + alpha * ((r + l) / 2 - far * (r - l) * distance * 0.5)
                if self.woman:
                    # Soften the parting over the brow and break perfect symmetry.
                    cy2 = cy + 3.8 * exp(-(((h - 171) / 16) ** 2)) * exp(-(((x + 6) / 18) ** 2))
                    cy2 += 0.55 * sin(x / 25) * exp(-(((h - 105) / 53) ** 2))
                else:
                    cy2 = cy + 0.48 * sin(x / 24) * exp(-(((h - 110) / 64) ** 2))
                uv = u / 345, 1 - cy2 / 460
                ring.append(self.point((x, y, z), temple(*uv, h, b), uv))
            if i:
                for j in range(n):
                    self.face(
                        (prev[j - 1], prev[j], ring[j], ring[j - 1]),
                        int(cos((j - 0.5) * 2 * pi / n) > 0.425),
                    )
            else:
                self.face(ring[::-1])
            prev = ring
        self.face(prev)
        for s in (-1, 1):
            x = s * (width - 2)
            self.oval(x, -2, ear_z, 13, 16, 28, skin)
            if not self.woman:
                for j in range(4):
                    self.lock(
                        [
                            (x * 0.8, 54 - j * 6, 1692),
                            (x * 0.96, 45 - j * 5, 1659),
                            (x * 0.98, 36 - j * 4, 1636),
                            (x, 26 - j * 3, 1615),
                            (x * 0.99, 24 - j * 2, 1599 + j * 2),
                        ],
                        [2, 6, 5, 4, 1],
                        tint(hair, 0.75 + 0.12 * (j % 2)),
                        6,
                    )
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
            # Lobule, tragus and an inner antihelix.
            self.oval(x + s * 10, 8, ear_z - 4, 4, 5, 7, skin)
            self.tube(
                [
                    (x + s * 13, y, ear_z + z)
                    for y, z in [(1, -11), (-5, -4), (-6, 7), (0, 14), (4, 12)]
                ],
                [1, 2.3, 2.2, 1.7, 0.8],
                skin,
            )
            if self.woman:
                px = x + s * 7
                py = 36 if self.rosa else 26 if not self.white else 24
                self.oval(x, 15, ear_z - 14, 9, 11, 13, skin)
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
        if self.professor or self.doctor:
            self.spectacles(face_grid)
        self.hair(hair, width, ear_z)

    def spectacles(self, grid):
        # Follow the rim already visible in the portrait. The bridge bows
        # forward over the nose, and the stems tuck behind the helix.
        wire = "5b3a25" if self.professor else "997149"

        def depth(x, rise):
            row = grid[round(rise / 4)]
            return section(row[: len(row) // 4 + 1], abs(x))[0]

        for s in (-1, 1):
            rim = []
            for j in range(33):
                angle = j * pi / 16
                x = s * (29 + (21.5 if self.professor else 20) * cos(angle))
                h = 109 + (21 if self.professor else 20) * sin(angle) + 3 * cos(angle)
                y = max(depth(x, h) + 2, 96 - 0.006 * x * x)
                rim.append((x, y, 1500 + h))
            self.tube(rim, 1.6 if self.professor else 1.25, wire)
            self.oval(*rim[0], 3, 3, 3, GOLD, 7)
            self.tube(
                [
                    rim[0],
                    (s * 60, 78, 1615),
                    (s * 73, 52, 1619),
                    (s * 81, 10, 1622),
                    (s * 82, -16, 1612),
                ],
                1.7,
                wire,
            )
            self.tube([rim[16], (s * 6, 105, 1613), (0, 106, 1614)], 1.6, wire)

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
            # Fedora: dipped front brim, raised sides, pinched felt and a
            # recessed crown. The band follows the same asymmetric block.
            for rows, color in [
                (
                    [
                        (1668, 95, 107),
                        (1667, 139, 154),
                        (1670, 145, 160),
                        (1674, 145, 159),
                        (1675, 139, 153),
                        (1677, 94, 105),
                    ],
                    "654832",
                ),
                (
                    [
                        (1670, 99, 113),
                        (1696, 95, 109),
                        (1728, 89, 103),
                        (1755, 82, 96),
                        (1768, 78, 90),
                        (1773, 69, 83),
                        (1770, 58, 71),
                        (1750, 46, 59),
                        (1746, 22, 38),
                    ],
                    "72543b",
                ),
                ([(1674, 101, 116), (1678, 102, 117), (1702, 98, 112), (1705, 96, 111)], "32231d"),
            ]:
                prev = None
                for i, (h, w, d) in enumerate(rows):
                    ring = []
                    for j in range(48):
                        t = j * pi / 24
                        pinch = exp(-(((abs(sin(t)) - 0.57) / 0.23) ** 2) - ((h - 1750) / 29) ** 2)
                        pinch *= 0.25 + max(0, cos(t))
                        slope = max(0, (w - 100) / 45) * (11 * sin(t) ** 2 - 7 * cos(t))
                        dent = max(0, (h - 1705) / 70) * (5 * sin(t) - 9 * cos(t) ** 4)
                        ring.append(
                            self.point(
                                (
                                    (w - 14 * pinch) * sin(t),
                                    (d - 10 * pinch) * cos(t),
                                    h + slope + dent,
                                ),
                                tint(color, 1 - 0.35 * pinch),
                            )
                        )
                    if i:
                        self.link(prev, ring)
                    prev = ring
                self.face(prev)
            self.panel([(-95, 47, 1677), (-84, 65, 1703), (-102, 7, 1693)], "261917")
        # A continuous scalp, stroked from hairline to crown. Sweep the part
        # diagonally rather than stacking horizontal rings over the temples.
        shades = {"coronel_brandao": "615349", "dona_branca": "c2b5a2", "sr_marinho": "a59684"}
        hair = shades.get(self.name, hair)
        top = 1696 if self.detective else 1746
        n = 88
        for step in range(19):
            f = step / 18
            ring = []
            for j in range(n):
                t = j * 2 * pi / n
                a, b = sin(t), cos(t)
                wave = sin(3 * t + 0.2)
                base = 1592 + max(0, b) ** 0.85 * (120 + 7 * wave) + min(0, b) * 26
                if self.woman:
                    base -= max(0, 1 - b * 1.5) * 12
                elif self.detective:
                    base = min(1674, base - 15)
                z = base + (top - base) * sin(f * 1.55)
                w, y1, y2 = section(
                    [
                        (1490, 66, 79, -95),
                        (1570, width - 1, 88, -105),
                        (1610, width + 5, 95, -116),
                        (1655, width + 6, 96, -117),
                        (1680, width + 5, 92, -114),
                        (1700, width, 84, -105),
                        (1720, width * 0.82, 68, -92),
                        (1737, width * 0.55, 40, -66),
                        (1747, 2, -10, -14),
                    ],
                    z,
                )
                phase = 28 * t - 7 * f + sin(5 * t + 4 * f) * 0.6
                ripple = (2.8 if self.woman else 1.4) * cos(phase) * (1 - f)
                ring.append(
                    self.point(
                        (
                            a * (w + ripple - 17 * (1 - f) ** 9) + 7 * f,
                            (y1 + y2) / 2 + b * ((y1 - y2) / 2 + ripple - 21 * (1 - f) ** 9),
                            z,
                        ),
                        tint(hair, 0.95 + 0.17 * cos(phase) + 0.1 * wave),
                    )
                )
            if step:
                self.link(prev, ring)
            prev = ring
        self.face(prev)
        if not self.detective:
            # Locks follow the swept part, tapering into the scalp.
            part = -1 if self.rosa or self.doctor or self.violet or self.professor else 1
            for s in (-1, 1):
                long = s == part
                for j in range(5):
                    t = j / 4
                    path = [
                        (-part * 24, 64 - 23 * t, 1704 + 23 * t),
                        (s * (7 if long else 46), 78 - 32 * t, 1716 + 20 * t),
                        (s * 46, 70 - 32 * t, 1705 + 18 * t),
                        (s * 67, 44 - 16 * t, 1686 + 25 * t),
                        (s * (width + 1), 7, 1659 + 37 * t),
                        (s * (width - 2), -42, 1641 + 49 * t),
                        (s * 46, -95, 1619 + 58 * t),
                        (s * 12, -107, 1599 + 48 * t),
                    ]
                    if not long:
                        path = path[1:]
                    path = [
                        (x, y, z + 6 * sin(index * 2.2 + 1.4 * t))
                        for index, (x, y, z) in enumerate(path)
                    ]
                    radius = 11 if self.woman else 7
                    if long:
                        # Left parting on the three-quarter portraits. The top
                        # locks overlap the painted hairline, swept off the brow.
                        wave = 16 if self.rosa or self.violet else 8 if self.woman else 4
                        path[0:4] = [
                            (-part * 34, 68 - 26 * t, 1691 + 25 * t),
                            (-part * 15, 82 - 26 * t, 1700 + 24 * t),
                            (part * 12, 88 - 24 * t, 1703 + 26 * t),
                            (part * 41, 80 - 20 * t, 1698 - wave + 31 * t),
                            (part * 62, 57 - 16 * t, 1687 - wave + 28 * t),
                            (part * 72, 40 - 14 * t, 1692 + 23 * t),
                        ]
                    else:
                        path[0] = (s * 31, 68 - 24 * t, 1690 + 27 * t)
                    self.lock(
                        path,
                        [2] + [radius] * (len(path) - 2) + [1],
                        tint(hair, 0.74 + 0.18 * (j % 3)),
                        9,
                    )
        if self.rosa or self.violet or self.white:
            # A soft finger wave over one temple breaks the mirrored hairline.
            for j in range(5):
                f = j / 4
                self.lock(
                    [
                        (28, 69, 1697),
                        (16, 85, 1701 + 7 * f),
                        (-8, 90, 1693 + 12 * f),
                        (-19, 94, 1668 + 12 * f),
                        (-44, 81, 1652 + 10 * f),
                        (-62, 66, 1656 + 12 * f),
                        (-66, 46, 1673 + 8 * f),
                        (-54, 51, 1678 + 9 * f),
                    ],
                    [2, 5, 6, 6, 6, 6, 4, 1],
                    tint(hair, 0.8 + 0.28 * (j % 2)),
                    7,
                )
        if self.woman:
            # Nape and side curls are continuous vertical waves. Vary the cut
            # between the pinned hair, the short silver waves and the long bob.
            bob = self.rosa
            self.oval(0, -90, 1570 if bob else 1586, 79, 42, 69 if bob else 55, hair, 20)
            if self.doctor:
                self.oval(0, -118, 1577, 61, 36, 51, hair, 18)
            for s in (-1, 1):
                for j in range(8):
                    a = j * 0.202
                    path = []
                    for k in range(10):
                        f = k / 9
                        pa = a + 0.22 * sin(f * 8 + 0.28 * j) + 0.26 * f
                        curl = sin(f * 12 + 1.5 * a)
                        dx = (
                            width
                            + (3 if self.doctor else 9)
                            + curl * (12 if bob else 8)
                            - 15 * f**4
                        )
                        x = s * dx * cos(pa)
                        y = 40 - (122 if bob else 116) * sin(pa) - (29 if bob else 52) * f
                        height = (
                            1696 - 13 * j / 8 - f * (166 if bob else 139) + 7 * cos(a * 3 + f * 3)
                        )
                        path.append((x * (0.68 + 0.32 * min(f * 4, 1)), y, height))
                    self.lock(
                        path,
                        [2, 11, 15, 16, 17, 19, 19, 17, 13, 3],
                        tint(hair, 0.87 + 0.12 * (j % 3)),
                        9,
                    )

        if self.violet:
            # Velvet headband and two tapered, curved plumes with a gold rachis.
            self.lock(
                [
                    (-83, 10, 1647),
                    (-79, 39, 1689),
                    (-51, 50, 1726),
                    (0, 51, 1742),
                    (52, 45, 1725),
                    (79, 34, 1688),
                    (82, 9, 1652),
                ],
                [5, 8, 8, 9, 9, 7, 4],
                "4e2346",
                9,
            )
            for k in (0, 1):
                stem = []
                for i in range(19):
                    f = i / 18
                    x = 74 + 32 * f - (105 - 60 * k) * f * f
                    z = 1691 + (111 - 6 * k) * sin(f * 1.87)
                    p = Vector((x, 44 - 31 * f - k * 9, z))
                    stem.append(p)
                    if i:
                        tangent = (p - stem[-2]).normalized()
                        across = Vector((tangent.z, 0, -tangent.x))
                        for side in (-1, 1):
                            size = (14 if k == 0 else 11) * sin(f * pi) ** 0.72
                            self.tube(
                                [
                                    p,
                                    p + (side * across + tangent) * size * 0.65,
                                    p + (side * across + tangent * 1.7) * size,
                                ],
                                [2.6, 3.5, 0.35],
                                "54204e" if (i + side) % 3 else "733364",
                                5,
                            )
                self.tube(stem, 1.35, "ac7184", 5)
            self.oval(76, 52, 1695, 11, 7, 15, GOLD)
            self.oval(76, 58, 1695, 8, 5, 11, "7c3685")

    def tailoring(self, coat, waist, shoulder, hem):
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
            (1472, 56, 59, 63),
            (1490, 53, 56, 59),
            (1510, 54, 56, 59),
            (1530, 54, 55, 62),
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
                if z >= 1456 or (dress and z >= 1240):
                    shadow = 0.97 - 0.27 * max(0, min(1, (z - 1444) / 48))
                    color = tuple(c * shadow for c in self.skin[:3]) + (1,)
                else:
                    seam = 1 - 0.20 * exp(-(((abs(a) - 0.68) / 0.067) ** 2)) * max(
                        0, 1 - abs(z - 1060) / 425
                    )
                    color = (
                        coat
                        if self.professor
                        else tint(coat, shade * (1 + 0.28 * pleat * fold) * seam)
                    )
                # Skip interior vertices of the arm openings. Only the boundary
                # is shared between the chest and the first ring of the sleeve.
                if 1278 < z < 1424 and (12 <= j <= 20 or 44 <= j <= 52):
                    ring.append(None)
                    continue
                ring.append(self.point((x * scale, depth * scale, level), color))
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
        dark = tint(coat, 0.57)

        def trim(coords, c, offset=5, radius=2):
            self.tube([surface(x, z, offset) for x, z in coords], radius, c, 6)

        def weave(rows, c, lift, texture=None):
            # Crosswise strips follow the underlying garment at a fixed offset.
            # Sample between anchor rows so a lapel never slices through
            # the chest, even where the curvature changes at the collarbone.
            dense = [rows[0]]
            for a, b in pairwise(rows):
                count = 1 if texture else 1 + int((b[0] - a[0]) / 18)
                for k in range(1, count + 1):
                    dense.append(tuple(v + (w - v) * k / count for v, w in zip(a, b)))
            prev = None
            for i, (z, l, r) in enumerate(dense):
                ring = []
                for j in range(9):
                    u = j / 8
                    uv = (0, 0)
                    if texture:
                        a, b, h = texture[i]
                        uv = ((a + (b - a) * u) / 345, 1 - h / 460)
                    rgb = tint(c) if isinstance(c, str) else c
                    shadow = 0.78 + 0.28 * sin(u * pi)
                    if c == self.skin:
                        shadow = 0.97 - 0.27 * max(0, min(1, (z - 1444) / 48))
                    fabric = tuple(v * shadow for v in rgb[:3]) + (1,)
                    if self.professor and c == self.lapel:
                        fabric = c
                    ring.append(
                        self.point(
                            surface(l + (r - l) * u, z, lift + 2.5 * sin(u * pi)), fabric, uv
                        )
                    )
                if i:
                    for j in range(8):
                        self.face((prev[j], prev[j + 1], ring[j + 1], ring[j]), int(bool(texture)))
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
                            (s * 168, -74, 1325 - 13 * k),
                            (s * 211, -33, 1320 - 13 * k),
                            (s * 220, 22, 1310 - 13 * k),
                            (s * 196, 64, 1299 - 13 * k),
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
                        (1120, -16, 16),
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
                tie = "292735" if self.marine else "36261f"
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
                    [(1381, 14, 10, 0, 116), (1408, 25, 13, 0, 108), (1420, 20, 10, 0, 102)],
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
                        sample = None
                        if self.professor:
                            sample = [
                                (183, 192, 297),
                                (183, 192, 289),
                                (183, 192, 281),
                                (180, 187, 272),
                                (178, 181, 268),
                            ]
                        weave(layers, vest, 12, sample)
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
                # Retain the exact order and colours of the ribbon bar on the card.
                weave(
                    [(1184, 75, 156), (1198, 75, 156), (1210, 75, 156)],
                    coat,
                    23,
                    [(185, 229, 292), (185, 229, 285), (185, 229, 280)],
                )
                weave(
                    [(1210, 98, 133), (1219, 98, 133)], coat, 24, [(199, 217, 281), (199, 217, 276)]
                )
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

    def body(self):
        coat = CARDS[self.name][1]
        skin = self.skin
        dress = self.rosa or self.violet
        suit = "312b29" if self.detective else coat
        waist = (131 if dress else 147) if self.woman else (173 if self.colonel else 164)
        shoulder = 174 if self.woman else 193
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
            nail = "8d292b" if self.rosa else tint(CARDS[self.name][3], 1.17)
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
            self.face(
                [
                    self.point(p, IVORY, (u / 345, 1 - v / 460))
                    for p, (u, v) in zip(label, [(140, 310), (170, 332), (180, 319), (150, 297)])
                ],
                1,
            )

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
            fabric = coat if not bare or self.violet and k >= 3 else skin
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
        image_id = self.name.replace("professor", "prof")
        card = bpy.data.images.load(
            str(ROOT / f"assets/images/suspeitos/carta_suspeito_{image_id}.jpeg")
        )
        card.pack()
        self.portrait(card)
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
        materials = ["fabric", "portrait", "jewellery"]
        if self.tweed:
            materials.append("tweed")
        for m in materials:
            mat = bpy.data.materials.new(self.name + "_" + m)
            mat.use_nodes = True
            nodes = mat.node_tree.nodes
            bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
            bsdf.inputs["Roughness"].default_value = 0.27 if m == "jewellery" else 0.72
            if m == "jewellery":
                bsdf.inputs["Metallic"].default_value = 0.48
            if m == "portrait":
                tex = nodes.new("ShaderNodeTexImage")
                tex.image = card
            elif m == "tweed":
                # A packed, seamless herringbone weave for Lima's jacket.
                # Texture coordinates follow the cloth in the rest pose.
                tex = nodes.new("ShaderNodeTexImage")
                tex.image = bpy.data.images.new("espinha_peixe", width=96, height=96, alpha=False)
                pixels = []
                for y in range(96):
                    for x in range(96):
                        diagonal = y + abs(x % 48 - 24)
                        yarn = 0.91 + 0.13 * cos(diagonal * pi / 4) + 0.05 * sin(x * pi / 2)
                        pixels.extend([0.46 * yarn, 0.32 * yarn, 0.21 * yarn, 1])
                tex.image.pixels.foreach_set(pixels)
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
