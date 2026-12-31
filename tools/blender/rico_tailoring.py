"""Sr. Rico's three-piece suit in the same portrait coordinates (mm) as Figure."""

from itertools import pairwise
from math import cos, pi, sin, tau

from mathutils import Vector
from suspects import GOLD, tint


def tailoring(self, coat, waist, shoulder, hem, surface):
    """Dress the continuous body / sleeve mesh returned by Figure.coat_base."""

    def panel(rows, color, lift, side=1, roll=2, tuck=2):
        """Cut a curved panel from (height, inner edge, outer edge) stations.

        Return the selvedges into the underlying layer to give real thickness
        to the folds in profile. Reflect the cut before winding the faces.
        """
        prev = None
        rgb = tint(color)
        stations = [rows[0]]
        for a, b in pairwise(rows):
            steps = 1 + int((b[0] - a[0]) / 16)
            for k in range(1, steps + 1):
                stations.append(tuple(v + (w - v) * k / steps for v, w in zip(a, b)))
        for z, inner, outer in stations:
            left, right = (inner, outer) if side > 0 else (-outer, -inner)
            row = []
            for j in range(-1, 10):
                u = min(1, max(0, j / 8))
                x = left + (right - left) * u
                inside = j in (-1, 9)
                h = lift - tuck if inside else lift + roll * sin(pi * u)
                value = 0.39 if inside else 0.84 + 0.27 * sin(pi * u)
                c = tuple(v * value for v in rgb[:3]) + (1,)
                idx = self.point(surface(x, z, h), c, cloth=True)
                # Keep the far edge of the chest pieces attached to the
                # deforming sleeve seam, even in the arms-out pose.
                if 1190 < z < 1444 and abs(x) > 0.68 * shoulder:
                    weight = 0.17 * min(
                        1, (z - 1190) / 88, (1444 - z) / 38, (abs(x) / shoulder - 0.68) / 0.20
                    )
                    self.blends[idx] = ("arm" + str(int(x > 0)), weight)
                row.append(idx)
            if prev:
                for j in range(len(row) - 1):
                    self.face((prev[j], prev[j + 1], row[j + 1], row[j]))
            prev = row

    def piping(path, color, lift, radius=1):
        self.tube([surface(x, z, lift) for x, z in path], radius, color, 6)

    # Trace the actual centre-back vertices so the seam follows both the
    # shoulder blades and the waist. The inverted pleat opens toward the hem.
    seam = [
        (0, y * 1000 - 0.45, z * 1000 / self.height_scale)
        for (x, y, z), part in zip(self.vertices, self.parts)
        if part == "spine" and abs(x) < 1e-6 and y < 0 and z <= 1.436 * self.height_scale
    ]
    self.tube(seam, 1.25, "151523", 6)
    prev = None
    for _, y, z in seam:
        if z > 968:
            break
        opening = (968 - z) / (968 - hem)
        width = 1.5 + waist * 0.075 * opening
        row = [
            self.point((width * u, y - depth * opening, z), tint(coat, shade), cloth=True)
            for u, depth, shade in (
                (1, 0, 0.95),
                (0.4, 3, 1.24),
                (0, 0, 0.36),
                (-0.4, 3, 1.24),
                (-1, 0, 0.95),
            )
        ]
        if prev:
            for j in range(len(row) - 1):
                self.face((prev[j], prev[j + 1], row[j + 1], row[j]))
        prev = row

    # The turned collar stands above the jacket at the back of his neck.
    shirt = "f3e7d1"
    self.loft(
        [
            (1433, 72, 80, 0, -5),
            (1452, 74, 79, 0, -5),
            (1473, 64, 68, 0, -4),
            (1476, 58, 60, 0, -3),
        ],
        shirt,
        36,
    )
    self.loft(
        [
            (1429, 108, 86, 0, -10),
            (1442, 94, 82, 0, -9),
            (1460, 75, 73, 0, -9),
            (1463, 73, 70, 0, -9),
        ],
        "181a26",
        48,
    )
    panel(
        [(1240, -8, 8), (1360, -74, 74), (1424, -71, 71), (1455, -61, 61), (1473, -48, 48)],
        shirt,
        7,
    )

    # Curved silk cravat with a folded knot and a garnet in a brass bezel.
    panel(
        [(1240, -5, 5), (1280, -34, 35), (1335, -47, 43), (1374, -30, 32), (1393, -14, 16)],
        "71192b",
        9,
        roll=8,
    )
    for s in (-1, 1):
        panel([(1291, 19, 20), (1340, 22, 38), (1387, 8, 16)], "902338", 15, s, roll=3)
        panel(
            [(1360, 54, 56), (1406, 20, 71), (1447, 58, 65), (1464, 51, 55)],
            shirt,
            14,
            s,
            roll=3,
            tuck=8,
        )
        panel(
            [(1400, 18, 29), (1416, 24, 67), (1448, 58, 67), (1453, 62, 64)],
            "591022",
            19,
            s,
            roll=2,
            tuck=7,
        )
    self.loft(
        [
            (1374, 10, 6, 0, 124),
            (1386, 19, 13, 0, 122),
            (1407, 34, 17, 0, 115),
            (1416, 32, 15, 0, 111),
            (1420, 22, 11, 0, 108),
        ],
        "74172c",
        20,
    )
    self.oval(*surface(0, 1352, 20), 10, 5, 14, GOLD, 16)
    self.oval(*surface(0, 1352, 24), 7.5, 4, 11, "981834", 14)
    self.oval(*surface(-2.4, 1357, 28), 1.8, 0.8, 2.3, "ffedca", 7)

    # The two points of the waistcoat overlap the trousers. The extra cut
    # running diagonally across the chest is the double-breasted fastening.
    for s in (-1, 1):
        panel(
            [
                (923, 39, 44),
                (937, 23, 88),
                (963, -2, 96),
                (1176, -2, 92),
                (1245, -2, 91),
                (1300, 38, 99),
                (1398, 77, 85),
            ],
            "41414c",
            5,
            s,
        )
        panel(
            [(1204, 17, 20), (1234, -5, 49), (1271, 11, 61), (1350, 55, 75), (1415, 74, 80)],
            "4a4a56",
            10,
            s,
            roll=3,
        )
    panel(
        [
            (924, 40, 43),
            (935, 28, 82),
            (1003, -46, 81),
            (1180, -46, 83),
            (1202, -29, 85),
            (1250, 16, 86),
            (1319, 63, 78),
        ],
        "41414c",
        9,
    )
    panel(
        [(1183, -47, -43), (1222, -25, 27), (1277, 14, 65), (1325, 43, 76), (1400, 76, 78)],
        "51515c",
        14,
        roll=3,
        tuck=5,
    )
    piping([(-47, 1183), (-11, 1207), (27, 1230), (65, 1277), (76, 1325)], "242330", 15, 1.5)
    piping(
        [(-46, 1179), (-46, 1110), (-46, 1040), (-46, 1003), (0, 961), (40, 924)], "292935", 10, 1.2
    )

    # Dark, rolled satin lapels with a sharply notched gorge. Taper the
    # front edges away from the pockets toward the rounded tails.
    for s in (-1, 1):
        edge = [
            (hem, 127, 139),
            (hem + 5, 110, 165),
            (hem + 17, 99, 171),
            (878, 85, 169),
            (967, 76, 157),
            (1050, 73, 151),
            (1120, 74, 155),
            (1235, 76, 165),
            (1278, 76, 165),
            (1350, 72, 162),
            (1398, 72, 152),
            (1424, 73, 125),
            (1435, 76, 92),
        ]
        panel(edge, coat, 15, s, roll=3, tuck=15)
        piping([(s * x, z) for z, x, _ in edge], "121320", 15, 1.7)
        # Forward cut and upper collar meet along a sloping seam.
        panel(
            [
                (1095, 74, 76),
                (1158, 74, 91),
                (1235, 73, 112),
                (1312, 71, 130),
                (1384, 69, 145),
                (1390, 70, 145),
                (1401, 71, 116),
                (1415, 72, 77),
            ],
            "131521",
            21,
            s,
            roll=5,
            tuck=7,
        )
        panel(
            [(1378, 115, 118), (1390, 92, 138), (1415, 70, 114), (1436, 66, 86), (1458, 59, 62)],
            "181a26",
            23,
            s,
            roll=4,
            tuck=9,
        )
        piping(
            [
                (s * x, z)
                for x, z in [
                    (74, 1095),
                    (91, 1158),
                    (112, 1235),
                    (130, 1312),
                    (145, 1384),
                    (145, 1390),
                    (116, 1378),
                    (138, 1390),
                    (114, 1415),
                    (86, 1436),
                    (62, 1458),
                ]
            ],
            "3c3c47",
            22,
            1.35,
        )
        panel(
            [(946, 131, 159), (949, 123, 164), (988, 120, 160), (991, 122, 156)],
            "2d2d39",
            23,
            s,
            tuck=9,
        )
        piping([(s * 123, 949), (s * 144, 948), (s * 163, 949)], "161725", 24, 1.35)

    # Folded linen in a slanted breast welt, on the wearer's left.
    panel([(1270, 122, 164), (1282, 125, 160), (1302, 146, 149)], "d4c5b4", 22, tuck=8)
    panel([(1271, 118, 155), (1285, 128, 152), (1299, 136, 138)], "f6e7cd", 25, tuck=7)
    panel([(1274, 141, 168), (1289, 147, 165), (1306, 159, 161)], shirt, 25, tuck=7)
    panel(
        [(1252, 116, 119), (1264, 115, 169), (1274, 114, 169), (1282, 165, 168)],
        "32333e",
        29,
        tuck=12,
    )
    piping([(114, 1274), (136, 1277), (155, 1280), (168, 1282)], "171822", 30, 1.4)

    def button(x, z, lift, r):
        self.oval(*surface(x, z, lift), r + 1, 3, r + 1, "171524", 10)
        self.oval(*surface(x, z, lift + 2), r, 3, r, "b19361", 12)
        self.oval(*surface(x, z, lift + 4), 0.72 * r, 2, 0.72 * r, "51372b", 10)

    for s in (-1, 1):
        for z in (995, 1050, 1110, 1169):
            button(s * 37, z, 12, 8)
    for z in (971, 1070):
        button(-88, z, 19, 9)

    # Short watch chain. Sample by distance to space links evenly around
    # the bottom of the drape and rotate successive links through 90 degrees.
    def chain(t):
        x = -17 * (1 - t) ** 2 + 2 * (1 - t) * t * 10 + 72 * t * t
        z = 1110 * (1 - t) ** 2 + 2 * (1 - t) * t * 904 + 1012 * t * t
        return Vector(surface(x, z, 18 + 2 * t))

    button(-17, 1110, 15, 4)
    prev = chain(0)
    link = 0
    for k in range(1, 201):
        p = chain(k / 200)
        if (p - prev).length < 5.2 and k != 200:
            continue
        tangent = (p - prev).normalized()
        cross = tangent.cross(Vector((0, 1, 0))).normalized()
        if link % 2:
            cross = cross.cross(tangent)
        mid = (p + prev) * 0.5
        self.tube(
            [
                mid + tangent * (3.6 * cos(tau * j / 10)) + cross * (2.1 * sin(tau * j / 10))
                for j in range(11)
            ],
            0.92,
            GOLD,
            5,
        )
        prev = p
        link += 1
