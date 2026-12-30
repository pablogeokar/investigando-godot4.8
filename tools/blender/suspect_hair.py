"""Portrait coiffures. Paths run from the part to the ends, in mm above the chin."""

from math import cos, exp, pi, sin, tau

from mathutils import Vector

# Recesses, local colour and reflected light. Each has its own warm/cool balance.
PALETTE = {
    "madame_violeta": ("100c11", "291a21", "72515b"),
    "delegado_moura": ("19120e", "32261f", "92785c"),
    "dra_verde": ("100c0a", "291a14", "715346"),
    "sr_marinho": ("584d42", "b6aa9b", "fff4d9"),
    "coronel_brandao": ("2e241d", "6b5b50", "c8b396"),
    "dona_branca": ("736356", "cabaa9", "fff6e7"),
    "professor_lima": ("18100e", "38241a", "8a6240"),
    "srta_rosa": ("100b0b", "2a1914", "754836"),
}


def _mix(a, b, f):
    return tuple(x + (y - x) * f for x, y in zip(a, b))


def _path(nodes):
    """Smooth Hermite interpolation of both the centre line and the lock's width."""
    p = [Vector(node) for node in nodes]
    out = []
    for i in range(len(p) - 1):
        a, b = p[i], p[i + 1]
        da = (b - p[max(0, i - 1)]) * 0.5
        db = (p[min(i + 2, len(p) - 1)] - a) * 0.5
        n = 2 if (b - a).length < 32 else 3
        for j in range(n):
            t = j / n
            out.append(a.lerp(b, t * t * (3 - 2 * t)) + (da * (1 - t) - db * t) * t * (1 - t))
    out += p[-1:]
    for _ in range(2):
        out[1:-1] = [(a + 2 * b + c) * 0.25 for a, b, c in zip(out, out[1:], out[2:])]
    return out


class _Comb:
    def __init__(self, figure, width):
        from suspects import tint

        self.f = figure
        self.width = width
        self.dark, self.mid, self.light = [tint(hexcode) for hexcode in PALETTE[figure.name]]

    def _tone(self, f):
        if f < 0:
            return _mix(self.mid, self.dark, min(1, -f))
        return _mix(self.mid, self.light, min(1, f))

    def wave(self, path, thickness=0.60, gain=1, sides=16, sign=1):
        # The outward-facing half of a lock is wide and gently ridged. Its
        # brush strokes follow the curve, with a transverse band of reflected light.
        points = _path([(x * sign, y, z, w) for x, y, z, w in path])
        sides += 5 if sides > 14 else 0
        last = None
        radial = None
        for i, p in enumerate(points):
            t = i / (len(points) - 1)
            tangent = (
                points[min(i + 1, len(points) - 1)].xyz - points[max(0, i - 1)].xyz
            ).normalized()
            outward = p.xyz - Vector((0, -9, 128))
            normal = (outward - tangent * tangent.dot(outward)).normalized()
            if radial is None:
                radial = normal
            else:
                # Parallel transport keeps the end of a curl from flipping over.
                radial = (radial - tangent * tangent.dot(radial)).normalized()
                if radial.dot(normal) > 0:
                    radial = radial.lerp(normal, 0.34).normalized()
            across = radial.cross(tangent)
            width = max(0.75, p.w)
            ring = []
            for k in range(sides):
                # Concentrate samples along the exposed, painted side.
                angle = tau * k / sides
                angle -= 0.54 * sin(angle)
                a, b = sin(angle), cos(angle)
                phase = cos(2.85 * k + 0.45 * sin(5 * t + a))
                strand = 0.53 * phase + 0.17 * sin(k * 7.45)
                highlight = (0.18 + 0.63 * cos(9 * t + 0.45 * a) ** 4) * gain
                shine = max(0, b) * sin(pi * t) ** 0.5
                color = self._tone((highlight + strand) * shine - 0.66 * (1 - shine) - 0.14)
                h = thickness * b * (1 + 0.048 * phase)
                xyz = p.xyz + (radial * h + across * a) * width
                ring.append(self.f.point((xyz.x, xyz.y, 1500 + xyz.z), color))
            if i:
                self.f.link(last, ring)
            else:
                self.f.face(ring[::-1])
            last = ring
        self.f.face(last)

    def scalp(self):
        from suspects import section

        f, w = self.f, self.width
        contour = [
            (1490, 63, 79, -85),
            (1560, w - 6, 90, -92),
            (1600, w + 1, 91, -111),
            (1630, w + 4, 94, -115),
            (1650, w + 5, 96, -116),
            (1670, w + 5, 94, -115),
            (1690, w + 2, 85, -108),
            (1710, w * 0.85, 68, -94),
            (1727, w * 0.66, 47, -74),
            (1738, w * 0.42, 24, -49),
            (1745, 4, -9, -16),
        ]
        last = None
        for step in range(15):
            u = step / 14
            ring = []
            for j in range(64):
                t = tau * j / 64
                a, b = sin(t), cos(t)
                # The lower edge clears the ear, then drops behind it at the nape.
                if b > 0:
                    base = 1626 + b * (49 + 5 * sin(t * 4 - 0.7))
                    if f.white or f.rosa or f.violet:
                        base -= 9 * a * a
                    elif f.colonel or f.marine:
                        base += 5 * b
                    # A narrow triangular sideburn grows out of the cap.
                    base -= (36 if f.woman else 45) * exp(-(((b - 0.30) / 0.17) ** 2))
                    if f.violet or f.rosa:
                        base -= 7 * b
                    if f.white:
                        base -= 12 * a * a
                else:
                    base = 1555 + 71 * (1 + b) ** 2.4
                if f.detective:
                    base = min(1645, base - 4)
                z = base + ((1695 if f.detective else 1744) - base) * sin(u * 1.56)
                width, front, back = section(contour, z)
                phase = t * 37 - 8 * u + 3 * sin(t * 2 + u * 4)
                r = cos(phase) * (1 - u) - 11 * (1 - u) ** 24 - 2.3 * max(0, b) * a * a
                x = a * (width + r)
                y = (front + back) * 0.5 + b * ((front - back) * 0.5 + r)
                y += max(0, b) * a * a * 26 * (1 - u)
                color = self._tone(-0.33 + 0.22 * sin(phase) + 0.1 * cos(8 * t + 3 * u))
                ring.append(f.point((x, y, z), color))
            if step:
                f.link(last, ring)
            last = ring
        f.face(last)

    def tailored(self):
        f, w = self.f, self.width
        sign = -1 if f.professor else 1
        if not f.detective:
            # Side part with a rolled forelock. Lima has a deeper, looser wave
            # while Brandão wears a high, tightly brushed military cut.
            lift = 3 if f.colonel else -7 if f.professor else 0
            for j in range(4):
                u = j / 3
                self.wave(
                    [
                        (35 - 18 * u, 80 - 55 * u, 174 + 47 * u, 3),
                        (17 - 19 * u, 92 - 59 * u, 191 + 37 * u, 17),
                        (-13 - 17 * u, 92 - 52 * u, 193 + 35 * u + lift, 20),
                        (-42 - 5 * u, 81 - 44 * u, 187 + 33 * u + lift, 19),
                        (-w + 12, 58 - 39 * u, 174 + 28 * u, 17),
                        (-w - 3, 17 - 32 * u, 162 + 24 * u, 15),
                        (-w + 2, -44, 149 + 27 * u, 12),
                        (-56, -84, 136 + 22 * u, 15),
                        (-21, -108, 112 + 21 * u, 2),
                    ],
                    0.57 if f.professor else 0.46,
                    1.13 if f.marine else 0.90,
                    18,
                    sign,
                )
            for j in range(3):
                u = j / 2
                self.wave(
                    [
                        (33 - 13 * u, 81 - 51 * u, 177 + 42 * u, 2),
                        (52 - 7 * u, 73 - 49 * u, 185 + 29 * u, 15),
                        (w - 10, 49 - 36 * u, 174 + 25 * u, 20),
                        (w + 3, 7 - 34 * u, 157 + 23 * u, 17),
                        (w - 7, -56, 142 + 23 * u, 15),
                        (45, -92, 127 + 18 * u, 16),
                        (20, -108, 98 + 15 * u, 1),
                    ],
                    0.52,
                    0.89,
                    15,
                    sign,
                )
        for s in (-1, 1):
            # Greying temples recede around the brow and in front of the ear.
            self.wave(
                [
                    (w - 19, 42, 162, 3),
                    (w - 8, 42, 148, 11),
                    (w - 5, 31, 124, 11),
                    (w - 9, 24, 96, 1),
                ],
                0.50,
                0.85,
                15,
                s,
            )
            for i in range(3):
                u = i / 2
                self.wave(
                    [
                        (w - 19, 61, 146 + 27 * u, 4),
                        (w - 1, 38, 141 + 22 * u, 12),
                        (w + 2, 3, 133 + 25 * u, 13),
                        (w - 1, -39, 119 + 23 * u, 13),
                        (w - 32, -74, 85 + 40 * u, 8),
                        (w - 47, -76, 78 + 35 * u, 2),
                    ],
                    0.6,
                    0.86,
                    13,
                    s,
                )
        if f.detective:
            _fedora(f)
        else:
            self._crown(sign)

    def _crown(self, sign):
        w = self.width
        for s in (1, -1):
            self.wave(
                [
                    (27, 77, 174, 4),
                    (25 + 15 * s, 77, 195, 15),
                    (21 + 26 * s, 59, 213, 19),
                    (18 + 32 * s, 22, 223, 19),
                    (11 + 36 * s, -19, 221, 18),
                    (34 * s, -74, 211, 17),
                    (31 * s, -96, 181, 15),
                    (11 * s, -108, 147, 3),
                ],
                0.49,
                0.91,
                15,
                sign,
            )
        for s in (1, -1):
            self.wave(
                [
                    (s * 16, 23, 227, 5),
                    (s * 42, -5, 222, 15),
                    (s * (w - 16), -40, 193, 23),
                    (s * (w - 24), -79, 161, 20),
                    (s * (w - 39), -96, 129, 13),
                    (s * 15, -102, 97, 3),
                ],
                0.53,
                0.80,
                14,
                sign,
            )

    def swept(self):
        f, w = self.f, self.width
        sign = -1 if f.doctor or f.white else 1
        # The arc rises from a visible side part. Soft bends continue down the
        # cheek for the bob, and sweep back behind the ear for the pinned styles.
        for j in range(4):
            u = j / 3
            droop = (2 if f.doctor else 17 if f.white else 23) * (1 - u)
            self.wave(
                [
                    (29 - 13 * u, 72 - 46 * u, 163 + 54 * u, 7),
                    (10 - 9 * u, 94 - 54 * u, 190 + 34 * u, 22),
                    (-19, 93 - 52 * u, 189 + 37 * u, 22),
                    (-37, 91 - 48 * u, 183 + 37 * u - droop * 0.8, 18),
                    (-60, 74 - 46 * u, 175 + 36 * u - droop, 18),
                    (-w, 49 - 47 * u, 171 + 27 * u - droop * 0.8, 18),
                    (-w - 2, -15 - 20 * u, 165 + 22 * u, 13),
                    (-51, -82, 158 + 21 * u, 2),
                ],
                0.71,
                1.04,
                19,
                sign,
            )
        for j in range(3):
            u = j / 2
            self.wave(
                [
                    (29 - 11 * u, 73 - 49 * u, 167 + 50 * u, 6),
                    (47, 83 - 54 * u, 187 + 22 * u, 17),
                    (65, 68 - 56 * u, 169 + 29 * u, 18),
                    (w + 2, 43 - 52 * u, 149 + 33 * u, 17),
                    (w + 5, 4 - 47 * u, 152 + 27 * u, 15),
                    (57, -75, 152 + 9 * u, 1),
                ],
                0.70,
                0.86,
                16,
                sign,
            )
        for s in (-1, 1):
            self.wave(
                [
                    (w - 18, 58, 165, 5),
                    (w - 8, 47, 144, 18),
                    (w - 5, 32, 121, 15),
                    (w - 8, 23, 107, 2),
                ],
                0.62,
                0.49,
                12,
                s,
            )
            if f.doctor:
                for j in range(3):
                    u = j / 2
                    self.wave(
                        [
                            (56, 62, 141 + u * 38, 2),
                            (71, 47, 139 + u * 25, 10),
                            (77, 0, 131 + u * 31, 14),
                            (75, -47, 114 + u * 43, 16),
                            (61, -89, 102 + u * 29, 13),
                            (14, -121, 72 + u * 29, 2),
                        ],
                        0.66,
                        0.77,
                        14,
                        s,
                    )
            else:
                self._curls(s)
        self._crown(sign)
        if f.doctor or f.violet:
            self._bun()
        if f.rosa or f.violet:
            self.wave(
                [
                    (48, 74, 180, 3),
                    (68, 65, 168, 8),
                    (80, 54, 144, 9),
                    (70, 47, 126, 9),
                    (79, 40, 106, 8),
                    (88, 33, 94, 6),
                    (92, 27, 80, 4),
                    (85, 32, 73, 1),
                ],
                0.73,
                0.96,
                13,
                1,
            )
            self.wave(
                [
                    (54, 76, 170, 2),
                    (76, 68, 154, 9),
                    (88, 45, 151, 12),
                    (95, 14, 164, 7),
                    (89, 6, 177, 1),
                ],
                0.69,
                0.95,
                13,
                -1,
            )
        if f.violet:
            # Narrow curl falling free of the swept-up chignon.
            self.wave(
                [
                    (62, 58, 151, 4),
                    (81, 58, 129, 6),
                    (74, 61, 112, 5),
                    (80, 62, 101, 4),
                    (73, 64, 87, 2.6),
                    (80, 58, 79, 1),
                ],
                0.74,
                0.85,
                11,
            )
            _tiara(f)

    def _curls(self, s):
        f, w = self.f, self.width
        bob = f.rosa
        rise = 4 if bob else 39 if f.white else 24
        for j in range(7):
            u = j / 6
            angle = u * 1.44
            path = []
            for k, (h, radius, r) in enumerate(
                [
                    (198, -21, 5),
                    (178, 0, 18),
                    (158, 6, 21),
                    (130, -1, 18),
                    (109, 10, 20),
                    (86, 13, 21),
                    (67, 5, 18),
                    (41, 12, 20),
                    (18, 3, 17),
                    (16, -15, 8),
                    (31, -18, 2),
                ]
            ):
                t = k / 10
                v = (
                    angle
                    + (0.22 if bob else 0.1) * sin(10 * t + 3 * u + s)
                    + t * (0.15 if bob else 0.34)
                )
                wave = (12 if bob else 4) * sin(15 * t + 3 * u + s)
                length = w + radius + wave + (1 if bob else -6 if f.violet else -2)
                if bob or f.violet:
                    length = max(length, w + 7 - 175 * (t - 0.35) ** 2)
                if f.white:
                    length += 8 * sin(7 * t) - 6 * t
                x = length * cos(v)
                y = 44 - 145 * sin(v) - t * (11 if bob else 50)
                if bob:
                    zcurl = max(0, 1 - 4 * u)
                    y += (2 - 16 * cos(14 * t)) * zcurl - 48 * zcurl * exp(-(((h - 82) / 27) ** 2))
                    x += 5 * zcurl * sin(t * 6)
                    y -= 20 * zcurl * exp(-(((h - 45) / 27) ** 2))
                z = h + 7 * sin(s + u * 9) + rise * t
                path.append((x, y, z, r))
            self.wave(path, 0.79, 0.84, 12, s)
        if f.rosa:
            self.wave(
                [
                    (58, 40, 143, 4),
                    (77, 27, 132, 13),
                    (88, 38, 108, 12),
                    (83, 18, 83, 11),
                    (92, 14, 63, 12),
                    (103, 19, 66, 9),
                    (108, 32, 78, 5),
                    (103, 31, 83, 1),
                ],
                0.84,
                1.0,
                13,
                s,
            )
        if bob or f.violet:
            # A rolled-under wave closes the gap behind the earlobe.
            self.wave(
                [
                    (61, -15, 140, 8),
                    (w + 7, -6, 108, 21),
                    (w + 8, -4, 84, 22),
                    (w + 1, 4, 60, 17),
                    (w - 4, 4, 46, 13),
                    (w + 1, 9, 54, 4),
                ],
                0.91,
                0.76,
                15,
                s,
            )
        if f.white:
            self.wave(
                [
                    (51, 61, 178, 3),
                    (64, 57, 154, 16),
                    (78, 38, 135, 18),
                    (82, 12, 139, 15),
                    (73, -12, 157, 3),
                ],
                0.68,
                0.98,
                15,
                s,
            )

    def _bun(self):
        f = self.f
        f.oval(0, -103, 1572, 69, 49, 47, self.dark, 20)
        for j in range(8):
            angle = tau * j / 8
            path = []
            for k in range(8):
                t = k / 7
                a = angle + t * 1.95
                path.append(
                    (
                        73 * cos(a) * sin(pi * t),
                        -106 + 44 * cos(pi * t),
                        76 + 47 * sin(a) * sin(pi * t),
                        3 + 17 * sin(pi * t),
                    )
                )
            self.wave(path, 0.73, 0.77, 12)


def hair(self, width):
    comb = _Comb(self, width)
    comb.scalp()
    if self.woman:
        comb.swept()
    else:
        comb.tailored()


def _fedora(self):
    from suspects import tint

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
            "886643",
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
            "977551",
        ),
        ([(1674, 101, 116), (1678, 102, 117), (1702, 98, 112), (1705, 96, 111)], "493529"),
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
                            h + slope + dent - 13 + 0.082 * (h - 1670) - 0.092 * w * sin(t),
                        ),
                        tint(color, 0.97 - 0.46 * pinch + 0.11 * cos(5 * t)),
                    )
                )
            if i:
                self.link(prev, ring)
            prev = ring
        self.face(prev)


def _tiara(self):
    from suspects import GOLD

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
