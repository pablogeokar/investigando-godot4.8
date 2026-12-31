"""Turned leather riding boots and gathered breeches. Portrait coordinates in mm."""

from math import acos, cos, exp, pi, sin, tau

from mathutils import Matrix, Vector
from suspects import tint


def _boot(f, side, s):
    """Shape the whole last before rotating it outwards at the ankle."""
    f.bone = "ankle" + str(side)
    x = 104 * s
    start = len(f.vertices)
    n = 40

    def section(z, w, d, y, a):
        # Fuller ball of the foot, pinched medial arch and rounded toe.
        u, v = sin(a), cos(a)
        fullness = 1 + 0.27 * v * v + 0.085 * v
        if s * u < 0:
            fullness -= 0.092 * exp(-(((v + 0.23) / 0.34) ** 2))
        return x + w * u * fullness, y + d * v, z

    def leather(rows, color):
        prev = None
        for row in rows:
            ring = [f.point(section(*row, tau * j / n), color) for j in range(n)]
            if prev:
                f.link(prev, ring)
            else:
                f.face(ring[::-1])
            prev = ring
        f.face(prev)

    # Block heel, sloped sole and separate welt.
    leather([(0, 48, 41, -34), (4, 51, 43, -34), (20, 53, 44, -34)], "251e1c")
    leather([(0, 51, 67, 108), (4, 55, 73, 108), (14, 56, 77, 104)], "251e1c")
    leather([(10, 54, 126, 52), (16, 57, 131, 52), (23, 57, 131, 52)], "302522")
    leather([(20, 57, 131, 52), (22, 58, 131, 52), (24, 56, 130, 52)], "705546")
    vamp = [
        (23, 56, 128, 52),
        (30, 56, 128, 52),
        (40, 55, 126, 51),
        (48, 54, 118, 47),
        (55, 53, 104, 35),
        (63, 52, 88, 21),
        (78, 51, 73, 8),
        (97, 50, 66, 1),
        (122, 50, 61, -2),
    ]
    leather(vamp, "44332b")
    # Parallel cap-toe seam lines are sampled on the actual instep.
    for seam, color in ((105, "332722"), (109, "705546")):
        path = []
        for t in (-1, 1):
            edge = []
            for z, w, d, y in vamp:
                if y + d <= seam:
                    break
                a = t * acos((seam - y) / d)
                edge.append(section(z, w + 0.9, d, y, a))
            if t < 0:
                path.extend(edge)
                path.append((x, seam, 64 + (109 - seam) * 15 / 28))
            else:
                path.extend(edge[::-1])
        f.tube(path, 1.2, color, 6)

    # Broad instep strap and rectangular buckle on the outside of each foot.
    def strap(a, offset, lift=0):
        u, v = sin(a), cos(a)
        return (x + s * u * (56 + lift), v * (77 + lift) + 5 - 0.3 * offset, 73 + 12 * v + offset)

    first = prev = None
    for off, inset in [(-14, -6), (-14, 0), (-12, 1), (12, 1), (14, 0), (14, -6)]:
        ring = [f.point(strap(s * tau * j / n, off, inset), "362723") for j in range(n)]
        if prev:
            f.link(prev, ring)
        else:
            first = ring
        prev = ring
    f.link(prev, first)
    for off in (-12, 12):
        f.tube([strap(tau * j / n, off, 1) for j in range(n + 1)], 1.1, "705546", 5)
    frame = [
        (1.03, -16),
        (1.49, -16),
        (1.52, -13),
        (1.52, 13),
        (1.49, 16),
        (1.03, 16),
        (1, 13),
        (1, -13),
        (1.03, -16),
    ]
    f.tube([strap(a, h, 4) for a, h in frame], 2.6, "ab8050", 7)
    f.tube([strap(1.5, 0, 4), strap(1.28, 0, 7), strap(1, 0, 6)], 1.85, "d3af75", 6)
    turn = Matrix.Rotation(s * pi / 16, 3, "Z")
    axis = Vector((-x / 1000, 0, 0))
    for i in range(start, len(f.vertices)):
        f.vertices[i] = axis + turn @ (Vector(f.vertices[i]) - axis)


def _shaft(f, side, s):
    f.bone = "leg" + str(side)
    # Broken folds at the ankle. The forward seam follows their changes in depth.
    prev = None
    seam = []
    for z, w, d, m, fold in [
        (86, 48, 61, 0, 0),
        (109, 52, 64, -1, 0),
        (121, 50, 60, -2, -1),
        (134, 55, 63, -4, 3),
        (143, 52, 58, -4, -3),
        (152, 51, 57, -6, -2),
        (164, 55, 62, -6, 4),
        (177, 54, 59, -6, 1),
        (192, 51, 55, -7, -2),
        (217, 53, 59, -9, 1),
        (269, 60, 67, -11, 0),
        (317, 64, 73, -11, 0),
        (364, 61, 70, -6, 0),
        (396, 54, 61, 0, 0),
    ]:
        ring = []
        x = s * (104 - 8 * (z - 86) / 310)
        for j in range(32):
            a = j * tau / 32
            u, v = sin(a), cos(a)
            wave = fold * sin(a * 2 + s * z / 25)
            p = (x + (w + wave) * u, m + (d + wave) * v, z + 1.35 * wave)
            ring.append(f.point(p, "3e3029"))
            if j == 0:
                seam.append((p[0], p[1] + 0.3, p[2]))
        if prev:
            f.link(prev, ring)
        else:
            f.face(ring[::-1])
        prev = ring
    f.face(prev)
    f.tube(seam, 1.5, "5d493b")
    x = 102 * s
    f.loft(
        [(111, 53, 64, x, -1), (113, 55, 65, x, -1), (130, 55, 65, x, -1), (132, 53, 64, x, -1)],
        "332722",
        32,
    )
    f.oval(x + s * 54, 1, 121, 3, 4, 4, "ab8050", 8)

    # The folded cuff returns into the boot, leaving a short triangular front vent.
    def cuff(j, z, w, d, cut):
        a = tau * j / 48
        u, v = sin(a), cos(a)
        slit = max(0, 1 - abs(u) * 5.6) if v > 0 else 0
        return (s * 97 + w * u, d * v - 5, z + cut * (slit * 35 + 4 * u * s - 4 * v))

    first = prev = None
    for z, w, d, cut, ink in [
        (296, 69, 76, 1, "332722"),
        (296, 75, 83, 1, "705546"),
        (301, 77, 84, 1, "574135"),
        (314, 76, 84, 0.57, "49382f"),
        (369, 70, 76, 0.18, "49382f"),
        (391, 71, 76, 0, "49382f"),
        (397, 70, 76, 0, "705546"),
        (398, 65, 69, 0, "503b2e"),
        (386, 57, 63, 0, "332722"),
    ]:
        ring = [f.point(cuff(j, z, w, d, cut), ink) for j in range(48)]
        if prev:
            f.link(prev, ring)
        else:
            first = ring
        prev = ring
    f.link(prev, first)
    f.tube([cuff(j, 304, 77, 84, 1) for j in range(49)], 1.1, "705546", 5)


def legs(self, dress, suit):
    """Join both legs at the inseam, blending the seat into the hips."""
    thighs = []
    for side, s in enumerate((-1, 1)):
        _boot(self, side, s)
        _shaft(self, side, s)
        prev = None
        for z, w, d, y, fold in [
            (363, 52, 55, -3, 0),
            (395, 59, 64, 0, 1),
            (404, 62, 66, 1, 2),
            (413, 68, 73, 3, 6),
            (425, 69, 72, 4, 3),
            (438, 63, 67, 6, -4),
            (451, 70, 76, 7, 6),
            (462, 71, 79, 9, 4),
            (478, 68, 76, 10, -2),
            (506, 71, 80, 9, 2),
            (551, 74, 85, 6, 1),
            (645, 79, 89, 0, 1),
            (700, 83, 94, -1, 0),
            (750, 89, 96, -3, 0),
        ]:
            x = s * (89 + 13 * max(0, 1 - (z - 370) / 380))
            ring = []
            for j in range(32):
                if z == 750 and side and j == 24:
                    ring.append(thighs[0][0])
                    continue
                a = j * tau / 32
                u, v = sin(a), cos(a)
                gather = fold * cos(3 * a + s * z / 32)
                pleat = 1.8 * sin(a * 7 + z / 72) + gather
                tone = 0.93 + 0.023 * pleat - 0.19 * max(0, s * u) ** 36
                p = (x + (w + pleat) * u, y + (d + pleat) * v, z + gather * 1.3)
                idx = self.point(p, tint("312d2b", tone), cloth=True)
                if z == 750:
                    self.blends[idx] = ("hips", max(0, -s * u) ** 4)
                ring.append(idx)
            if prev:
                self.link(prev, ring)
            else:
                self.face(ring[::-1])
            prev = ring
        split = 8 + 16 * side
        thighs.append(prev[split:] + prev[:split])
    prev = thighs[0] + thighs[1]
    self.bone = "hips"
    for z, w, d in [(789, 175, 98), (844, 173, 106), (901, 167, 111), (927, 161, 109)]:
        ring = []
        for j in range(64):
            a = pi + tau * j / 64
            x, y = sin(a), cos(a)
            idx = self.point((w * x, d * y * (1 + 0.34 * x * x), z), "312d2b", cloth=True)
            self.blends[idx] = (
                "leg" + str(int(x > 0)),
                max(0, (903 - z) / 153) * min(1, abs(x) * 3),
            )
            ring.append(idx)
        self.link(prev, ring)
        prev = ring
    self.face(prev)
