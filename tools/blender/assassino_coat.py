"""Quilted doublet, split skirts and belt furniture for the masked figure."""

from math import cos, exp, pi, sin, tau

from suspects import tint

BRASS, PATINA, GLINT = "ab8050", "765635", "d3af75"
HIDE, EDGE, WAX = "392a24", "584234", "705546"


def _panel(f, at, across, high, color, reverse=False):
    """Lay a continuous surface between two bound edges."""
    prev = None
    for j in range(high + 1):
        row = []
        for i in range(across + 1):
            u, v = i / across, j / high
            c = color(u, v) if callable(color) else color
            row.append(f.point(at(u, v), c))
        if reverse:
            row.reverse()
        if prev:
            for i in range(across):
                f.face((prev[i], prev[i + 1], row[i + 1], row[i]))
        prev = row


def _pad(f, at, width, height, radius, depth, color, flap=0):
    """Rounded moulded leather. Return the top seam in local coordinates."""
    outline = []
    for j, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for k in range(4):
            a = pi * (j + k / 3) / 2
            outline.append(
                (
                    sx * (width / 2 - radius) + radius * cos(a),
                    sz * (height / 2 - radius) + radius * sin(a),
                )
            )
        if j == 2 and flap:
            outline.extend(
                [
                    (-width * 0.19, -height / 2 - 0.7 * flap),
                    (0, -height / 2 - flap),
                    (width * 0.19, -height / 2 - 0.7 * flap),
                ]
            )
    prev = None
    for t, size, c in [(0, 0.89, HIDE), (0.2, 1, HIDE), (0.84, 1, color), (1, 0.91, color)]:
        ring = [f.point(at(x * size, depth * t, z * size), c) for x, z in outline]
        if prev:
            f.link(prev, ring)
        else:
            f.face(ring[::-1])
        prev = ring
    f.face(prev)
    return [at(0.9 * x, depth, 0.9 * z) for x, z in outline + [outline[0]]]


def _stud(f, p, radius):
    x, y, z = p
    f.oval(x, y, z, radius, radius * 0.65, radius, PATINA, 8)
    f.oval(x, y + radius * 0.49, z, radius * 0.68, radius * 0.33, radius * 0.68, BRASS, 8)


def _apron(f, side):
    # The skirts fall away from the thighs, parting below the crossed belts.
    def skirt(u, v, offset=0):
        a = (0.25 - 0.233 * v) * (1 - u) + pi * u
        z = 724 + 260 * v + 47 * (1 - v) * sin(a) ** 2
        x = side * (214 - 36 * v + offset) * sin(a)
        y = (164 - 34 * v + offset) * cos(a) * (1 + 0.23 * sin(a) ** 2)
        return x, y, z

    def tone(u, v):
        dart = exp(-(((u - 0.14) / 0.02) ** 2))
        return tint("413734", (0.87 + 0.13 * sin(pi * v) - 0.22 * dart) * (1 - 0.25 * v**7))

    _panel(f, skirt, 34, 11, tone, side < 0)
    for a, radius, color in [(0, 5, HIDE), (0.009, 2.2, EDGE), (0.017, 1, WAX), (0.14, 2.6, HIDE)]:
        f.tube([skirt(a, j / 14, 1.4) for j in range(15)], radius, color, 6)
    for v, radius, color in [(0, 4.4, HIDE), (0.02, 2.4, EDGE), (0.039, 0.92, WAX)]:
        f.tube([skirt(i / 42, v, 1.5) for i in range(43)], radius, color, 6)
    # Close the two returns so the front corners have thickness in profile.
    for j in range(20):
        f.tube([skirt(0.009, (j + t) / 20, 3.7) for t in (0.2, 0.7)], 0.8, WAX, 5)


def _bib(f, surface, side):
    def coords(u, v):
        return 10 + (89 + 39 * v**1.45) * u, 1040 + 312 * v

    def puff(x, z):
        return abs(sin((x + 0.91 * z) * pi / 75) * sin((x - 0.91 * z) * pi / 75)) ** 0.52

    def cuirass(u, v):
        x, z = coords(u, v)
        return surface(side * x, z, 4.5 + 3.1 * puff(x, z) + 1.4 * sin(pi * u))

    def tone(u, v):
        x, z = coords(u, v)
        return tint("463b36", 0.68 + 0.36 * puff(x, z))

    _panel(f, cuirass, 20, 56, tone, side < 0)
    for u, color, radius in [
        (0, HIDE, 4.4),
        (0.036, EDGE, 1.65),
        (0.948, WAX, 0.92),
        (0.985, EDGE, 1.95),
        (1, HIDE, 3.1),
    ]:
        path = []
        for i in range(21):
            x, z = coords(u, i / 20)
            path.append(surface(side * x, z, 8.5))
        f.tube(path, radius, color, 6)
    for i in range(30):
        f.tube([surface(side * 16, 1040 + 10 * (i + t), 9.5) for t in (0.14, 0.68)], 0.83, WAX, 5)


def _fastenings(f, surface):
    f.tube([surface(0, z, 2) for z in range(1030, 1361, 10)], 8, "191413", 8)
    for z in (1078, 1149, 1221, 1292):

        def at(x, y, h, level=z):
            return surface(x, level + h, 8 + y)

        welt = _pad(f, at, 87, 21, 9, 8, HIDE)
        f.tube(welt, 1.13, EDGE, 5)
        for s in (-1, 1):
            _stud(f, at(s * 32, 9, 0), 4.7)
            f.tube(
                [at(s * 18, 7, -9), at(s * 18, 10, -7), at(s * 18, 10, 7), at(s * 18, 7, 9)],
                1.55,
                PATINA,
                6,
            )
        f.tube([at(-19, 9, 0), at(0, 10, 0), at(19, 9, 0)], 2.1, EDGE, 6)


def _belt(f):
    # A scabbard strap slips behind the main belt at the left hip.
    def cross(u, v, lift=0):
        a = (u - 0.5) * pi
        x = 188 * sin(a)
        z = 926 + 51 * sin(a) + 35 * v
        y = (149 - 17 * sin(a) - 3 * v) * cos(a) * (1 + 0.27 * sin(a) ** 2)
        return x, y + lift, z

    _panel(f, cross, 44, 4, "49362d")
    for v in (0, 1):
        f.tube([cross(i / 44, v) for i in range(45)], 3.2, HIDE, 7)
        f.tube([cross(i / 44, 0.13 + 0.74 * v, 1.1) for i in range(45)], 0.88, WAX, 6)

    def belt(u, v, lift=0):
        a = tau * u
        x = (186 - 9 * v + lift) * sin(a)
        y = (135 - 8 * v + lift) * cos(a) * (1 + 0.29 * sin(a) ** 2)
        return x, y, 981 + 61 * v + 4 * sin(a)

    _panel(f, belt, 64, 5, "49352b")
    for v in (0, 1):
        f.tube([belt(i / 64, v) for i in range(65)], 4.1, HIDE, 8)
        f.tube([belt(i / 64, 0.095 + 0.81 * v, 1.1) for i in range(65)], 1.1, WAX, 6)
    for sign in (-1, 1):
        for j in range(3):
            _stud(f, belt(sign * (0.054 + 0.019 * j), 0.5, 1), 3.8)
        f.tube(
            [
                belt(sign * 0.111, v, d)
                for v, d in [(-0.03, -4), (-0.02, 5), (0.5, 7), (1, 5), (1.03, -4)]
            ],
            7,
            HIDE,
            7,
        )

    def clasp(x, y, z):
        return x + 4, 132 + y - 0.065 * z, 1011 + z

    lip = _pad(f, clasp, 74, 53, 6, 7, HIDE)
    f.tube(lip, 4.6, PATINA, 9)
    f.tube([(x, y + 4.15, z) for x, y, z in lip], 1.1, BRASS, 5)
    f.tube([clasp(-34, 11, 0), clasp(-15, 13, 0), clasp(6, 9, 0)], 2.5, BRASS)
    _stud(f, clasp(6, 8, 0), 3.6)

    def tail(x, y, z):
        return 92 + x - 0.09 * z, 141 + y - 0.08 * z - 0.28 * x, 903 + z

    edge = _pad(f, tail, 33, 129, 8, 7, "46332b", 7)
    f.tube(edge, 1.55, EDGE, 6)
    _stud(f, tail(0, 9, -47), 6)


def _pouch(f, s):
    # Tilt the bag away from the waist and rotate it along the belt tangent.
    def bag(x, y, z):
        x -= s * z * 0.114
        return (s * 150 + 0.61 * x + s * 0.79 * y, 88 - s * 0.79 * x + 0.61 * y, 929 + z)

    def flap(x, y, z):
        return bag(x, 37 + y + 0.2 * z, z + 28)

    _pad(f, lambda x, y, z: bag(x, y - 5, z + 44), 55, 74, 6, 17, HIDE)
    seam = _pad(f, bag, 93, 111, 13, 38, "44332a")
    f.tube(seam, 2.1, EDGE, 6)
    for sign in (-1, 1):
        f.tube(
            [bag(sign * 44, y, z) for y, z in [(14, -45), (16, -20), (25, 0), (16, 21), (15, 45)]],
            2.6,
            HIDE,
            6,
        )
    lip = _pad(f, flap, 97, 49, 11, 9, "523d31", 16)
    f.tube(lip, 1.65, WAX, 6)
    _pad(f, lambda x, y, z: bag(x, y + 39, z - 13), 19, 47, 6, 7, HIDE)
    _stud(f, bag(0, 47, -18), 6)
    _stud(f, bag(0, 45, 8), 4)


def tailoring(self, coat, waist, shoulder, hem):
    first = len(self.vertices)
    surface = self.coat_base(coat, waist, shoulder, hem)
    # Dark inset between the open front panels. Keep the shared armholes intact.
    for i in range(first, len(self.vertices)):
        x, y, z = self.vertices[i]
        if y > 0 and z < 0.944 * self.height_scale:
            inset = max(0, 1 - abs(x) / 0.098)
            self.vertices[i] = (x, y - 0.021 * inset, z)
            self.colors[i] = tint(coat, 0.83 - 0.43 * inset)
    self.bone = "spine"
    for s in (-1, 1):
        _bib(self, surface, s)
    _fastenings(self, surface)
    self.bone = "hips"
    for s in (-1, 1):
        _apron(self, s)
        _pouch(self, s)
    _belt(self)
    self.bone = "spine"
