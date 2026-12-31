"""The garage's mechanic bay. Positions in metres, +Y towards the entrance."""

from math import cos, pi, sin, tau

from garagem_materiais import madeira
from garagem_materiais import mat as surface
from garagem_pecas import Part
from mathutils import Matrix, Vector


def _metal(name, rgb, metal, roughness):
    return surface("Oficina · " + name, rgb, rough=roughness, metal=metal)


class _Part(Part):
    """Use the garage joinery with open rings for spanners and tyre beads."""

    def __init__(self, palette):
        super().__init__("Oficina")
        self.palette = palette

    def face(self, indices, material, smooth=False):
        super().face(indices, self.palette.get(material, material), smooth)

    def box(self, p, size, material, bevel=0.002, rot=None):
        super().box(p, size, self.palette[material], bevel, rot)

    def lathe(self, p, profile, material, n=16, axis=(0, 0, 1), loop=False):
        if not loop:
            return super().lathe(p, profile, material, n, axis)
        offset = Vector(p)
        rotation = Vector((0, 0, 1)).rotation_difference(Vector(axis).normalized()).to_matrix()
        first = prev = None
        for h, r in profile:
            row = []
            for j in range(n):
                a = tau * j / n
                row.append(self.point(offset + rotation @ Vector((r * cos(a), r * sin(a), h))))
            if prev is None:
                first = row
            else:
                self.join(prev, row, material)
            prev = row
        self.join(prev, first, material)

    def join(self, before, after, material):
        for i in range(len(before)):
            self.face((before[i - 1], before[i], after[i], after[i - 1]), material, True)

    def finish_part(self, name):
        self.name = name
        obj = self.finish()
        if obj.data.validate():
            raise ValueError(name)


def _bench(m):
    # Three pairs of bolted trestle legs and a mortised stretcher.
    for y in (5.12, 6.93, 8.64):
        for x in (2.858, 3.48):
            m.box((x, y, 0.438), (0.095, 0.10, 0.876), "oak", 0.006)
            m.box((x, y, 0.023), (0.101, 0.105, 0.046), "iron")
            for z in (0.184, 0.785):
                m.rod((x - 0.055, y, z), (x - 0.044, y, z), 0.012, "iron", 6)
        m.box((3.17, y, 0.148), (0.64, 0.078, 0.072), "walnut")
    for x in (2.87, 3.48):
        m.box((x, 6.88, 0.80), (0.074, 3.61, 0.12), "walnut")
        m.box((x, 6.88, 0.713), (0.056, 3.59, 0.05), "oak")
    for i in range(4):
        m.box((2.976 + i * 0.13, 6.88, 0.207), (0.126, 3.61, 0.05), "oak")
    for i in range(5):
        m.box((2.842 + i * 0.164, 6.88, 0.902), (0.163, 3.76, 0.084), "oak", 0.003)
    for y in (5.035, 8.725):
        m.box((3.17, y, 0.796), (0.73, 0.08, 0.13), "walnut", 0.005)
        for x in (2.81, 3.53):
            m.box((x, y, 0.902), (0.091, 0.083, 0.088), "iron")
            m.rod((x, y, 0.943), (x, y, 0.951), 0.011, "steel", 6)
    for y in (5.66, 6.51, 7.37, 8.21):
        m.box((2.815, y, 0.778), (0.036, 0.845, 0.128), "oak", 0.004)
        m.box((2.794, y, 0.785), (0.012, 0.101, 0.044), "brass")
        m.chain(
            [
                (2.79, y - 0.065, 0.78),
                (2.75, y - 0.065, 0.78),
                (2.75, y + 0.065, 0.78),
                (2.79, y + 0.065, 0.78),
            ],
            0.009,
            "iron",
        )
    m.finish_part("Bancada · marcenaria")


def _crate(m, x, y, z, w, d, h):
    for i in range(3):
        level = z + h * (i + 0.5) / 3
        for sign in (-1, 1):
            m.box((x + sign * (w / 2 - 0.015), y, level), (0.028, d, h / 3 - 0.004), "oak")
            m.box((x, y + sign * (d / 2 - 0.015), level), (w - 0.056, 0.027, h / 3 - 0.004), "oak")
    for a in (-1, 1):
        for b in (-1, 1):
            m.box(
                (x + a * (w / 2 - 0.046), y + b * (d / 2 - 0.046), z + h / 2),
                (0.046, 0.046, h),
                "walnut",
            )
            for c in (0.18, 0.82):
                m.rod(
                    (x + a * w / 2, y + b * (d / 2 - 0.046), z + h * c),
                    (x + a * (w / 2 + 0.004), y + b * (d / 2 - 0.046), z + h * c),
                    0.006,
                    "iron",
                    6,
                )
    m.box((x, y, z + 0.01), (w - 0.04, d - 0.04, 0.02), "walnut")
    for k in (-1, 1):
        m.box(
            (x - w / 2 - 0.006 + k * 0.002, y, z + h / 2),
            (0.02, d * 0.95, 0.044),
            "walnut",
            rot=Matrix.Rotation(k * 0.39, 3, "X"),
        )


def _oil(m, x, y, z, r, h, mat):
    m.lathe(
        (x, y, z),
        [(0, r * 0.92), (0.012, r), (0.77 * h, r), (0.84 * h, r * 0.89), (0.91 * h, r * 0.37)],
        mat,
        20,
    )
    for level in (0.035, 0.76):
        m.rod((x, y, z + h * level), (x, y, z + h * level + 0.009), r * 1.03, "iron", 20)
    m.rod((x, y, z + h * 0.90), (x, y, z + h), r * 0.365, "brass", 10)
    m.chain(
        [
            (x, y + r * 0.32, z + h * 0.91),
            (x, y + r * 0.74, z + h * 1.11),
            (x, y + r * 1.38, z + h * 1.11),
            (x, y + r * 1.48, z + h * 0.72),
        ],
        r * 0.073,
        "brass",
    )


def _storage(m):
    _crate(m, 3.17, 5.67, 0.232, 0.451, 0.704, 0.254)
    _crate(m, 3.2, 7.35, 0.232, 0.49, 0.56, 0.275)
    for y in (6.23, 6.47, 6.71):
        _oil(m, 3.093, y, 0.232, 0.089, 0.29, "brass")
    for z in (0.232, 0.41):
        m.box((3.175, 8.15, z + 0.086), (0.449, 0.674, 0.168), "green", 0.012)
        m.box((3.175, 8.15, z + 0.148), (0.45, 0.675, 0.019), "iron")
        for y in (7.988, 8.312):
            m.box((2.947, y, z + 0.126), (0.014, 0.056, 0.048), "brass")
        m.box((2.94, 8.15, z + 0.080), (0.022, 0.179, 0.027), "iron")
    m.finish_part("Estiva · caixotes e almotolias")


def _vise(m):
    x, y, z = 2.938, 8.086, 0.944
    m.lathe(
        (x, y, z),
        [(0, 0.131), (0.016, 0.131), (0.019, 0.092), (0.045, 0.102), (0.062, 0.101)],
        "iron",
        24,
    )
    for sign in (-1, 1):
        m.rod((x, y + sign * 0.108, z + 0.015), (x, y + sign * 0.108, z + 0.032), 0.015, "steel", 6)
    m.box((x, y, z + 0.106), (0.312, 0.102, 0.084), "iron", 0.014)
    m.box((x - 0.05, y, z + 0.114), (0.382, 0.079, 0.051), "steel")
    for sign in (-1, 1):
        xx = x + 0.082 * sign - 0.067
        m.box((xx, y, z + 0.144), (0.073, 0.128, 0.134), "iron", 0.014)
        m.box((xx, y, z + 0.205), (0.081, 0.15, 0.047), "iron", 0.007)
        m.box((xx - sign * 0.043, y, z + 0.204), (0.013, 0.147, 0.043), "steel")
    m.rod((x - 0.31, y, z + 0.105), (x - 0.17, y, z + 0.105), 0.02, "iron", 16)
    m.rod((x - 0.292, y, z + 0.105), (x - 0.263, y, z + 0.105), 0.035, "steel", 16)
    m.rod((x - 0.278, y - 0.04, z + 0.202), (x - 0.278, y + 0.089, z - 0.106), 0.008, "steel")
    for dy, dz in ((-0.04, 0.202), (0.089, -0.106)):
        m.rod(
            (x - 0.278, y + dy, z + dz), (x - 0.278, y + dy + 0.003, z + dz - 0.013), 0.017, "iron"
        )
    m.finish_part("Torno de bancada")


def _press(m):
    x, y, z = 3.36, 5.442, 0.944
    m.box((x - 0.151, y, z + 0.017), (0.502, 0.32, 0.034), "green", 0.012)
    m.lathe(
        (x, y, z + 0.028), [(0, 0.092), (0.032, 0.092), (0.047, 0.062), (0.086, 0.051)], "green"
    )
    m.rod((x, y, z + 0.098), (x, y, z + 0.705), 0.034, "steel", 20)
    for dy in (-0.084, 0.084):
        m.box((x - 0.221, y + dy, z + 0.034), (0.215, 0.017, 0.006), "iron")
    m.rod((x, y, z + 0.225), (x, y, z + 0.297), 0.061, "green", 18)
    m.box((x - 0.141, y, z + 0.259), (0.321, 0.061, 0.041), "green")
    xx = x - 0.289
    m.rod((xx, y, z + 0.274), (xx, y, z + 0.305), 0.126, "iron", 28)
    m.rod((xx, y, z + 0.304), (xx, y, z + 0.311), 0.119, "steel", 28)
    for d in (-0.035, 0.035):
        m.box((xx, y + d, z + 0.311), (0.151, 0.012, 0.002), "iron", 0.0005)
    # Motor housing, rounded cast-iron belt guard and its rolled lip.
    m.lathe(
        (x + 0.092, y, z), [(0.433, 0.058), (0.456, 0.078), (0.613, 0.078), (0.632, 0.056)], "iron"
    )
    for i in range(6):
        m.rod(
            (x + 0.092, y, z + 0.468 + i * 0.022),
            (x + 0.092, y, z + 0.474 + i * 0.022),
            0.084,
            "steel",
            16,
        )
    m.box((x - 0.13, y, z + 0.579), (0.375, 0.151, 0.174), "green", 0.019)
    for level, height, radius, mat in (
        (0.647, 0.022, 0.109, "iron"),
        (0.669, 0.068, 0.105, "green"),
        (0.737, 0.009, 0.099, "green"),
    ):
        m.box((x - 0.097, y, z + level + height / 2), (0.39, radius * 2, height), mat, 0.001)
        for dx in (-0.292, 0.098):
            m.rod((x + dx, y, z + level), (x + dx, y, z + level + height), radius, mat, 24)
    m.lathe((xx, y, z), [(0.49, 0.077), (0.515, 0.084), (0.657, 0.084)], "green", 20)
    m.box((xx - 0.083, y, z + 0.58), (0.008, 0.081, 0.034), "brass")
    m.lathe(
        (xx, y, z),
        [(0.399, 0.019), (0.428, 0.038), (0.471, 0.038), (0.482, 0.045), (0.512, 0.045)],
        "steel",
        16,
    )
    m.rod((xx, y, z + 0.428), (xx, y, z + 0.451), 0.041, "iron", 16)
    m.rod((xx, y, z + 0.344), (xx, y, z + 0.417), 0.006, "steel")
    hub = Vector((x - 0.175, y - 0.122, z + 0.574))
    m.rod(hub, hub + Vector((0, 0.070, 0)), 0.041, "iron", 16)
    for i in range(3):
        a = tau * i / 3 + 0.55
        delta = Vector((cos(a), -0.32, sin(a)))
        m.rod(hub, hub + delta * 0.151, 0.007, "steel")
        m.lathe(
            hub + delta * 0.153,
            [(-0.026, 0.012), (-0.013, 0.021), (0.012, 0.022), (0.025, 0.009)],
            "walnut",
            12,
            delta,
        )
    m.finish_part("Furadeira de coluna · ferro esmaltado")


def _tyre(m, center, rotation):
    # Recessed bead and three parallel runs of diagonal tread blocks.
    p = Vector(center)
    axis = rotation @ Vector((0, 0, 1))
    profile = [
        (-0.075, 0.212),
        (-0.076, 0.247),
        (-0.066, 0.291),
        (-0.052, 0.315),
        (0.052, 0.315),
        (0.066, 0.291),
        (0.076, 0.247),
        (0.075, 0.212),
        (0.065, 0.208),
        (0.042, 0.259),
        (-0.042, 0.259),
        (-0.065, 0.208),
    ]
    m.lathe(p, profile, "rubber", 48, axis, True)
    for sign in (-1, 1):
        m.lathe(
            p,
            [
                (0.070 * sign, 0.253),
                (0.070 * sign, 0.261),
                (0.078 * sign, 0.261),
                (0.078 * sign, 0.253),
            ][::sign],
            "tread",
            48,
            axis,
            True,
        )
    for i in range(44):
        for k in (-1, 0, 1):
            rot = rotation @ Matrix.Rotation(tau * (i + 0.36 * k) / 44, 3, "Z")
            q = p + rot @ Vector((0.316, 0, 0.034 * k))
            m.box(
                q,
                (0.013, 0.039, 0.031),
                "tread",
                0,
                rot @ Matrix.Rotation(0.184 if k else -0.22, 3, "X"),
            )


def _wrench(m, y, length, r):
    # Offset ring spanner on a short peg, tapering down to an open jaw.
    x, z = 3.521, 1.834
    m.rod((3.562, y, z + 0.009), (3.483, y, z + 0.009), 0.007, "iron")
    m.lathe(
        (x, y, z),
        [
            (-0.01, 0.021),
            (-0.007, 0.027),
            (0.008, 0.027),
            (0.01, 0.021),
            (0.01, 0.014),
            (-0.01, 0.014),
        ],
        "steel",
        16,
        (1, 0, 0),
        True,
    )
    m.box((x, y, z - length / 2), (0.015, 0.026, length - 0.036), "steel", 0.003)
    m.box((x - 0.0075, y, z - length / 2), (0.003, 0.013, length - 0.068), "iron", 0.001)
    # Extruded C-shaped ends in the YZ plane.
    rot = Matrix.Rotation(0.38, 3, "X")
    center = Vector((x, y, z - length))
    prev = None
    for i in range(15):
        a = -0.68 + i * (pi + 1.36) / 14
        row = []
        for dx, s in [(-0.011, 0.60), (-0.011, 1), (0.011, 1), (0.011, 0.60)]:
            row.append(m.point(center + rot @ Vector((dx, r * s * cos(a), r * s * sin(a)))))
        if prev:
            m.join(prev, row, "steel")
        else:
            m.face(row[::-1], "steel")
        prev = row
    m.face(prev, "steel")


def _rack(m):
    for i in range(12):
        m.box((3.627, 6.153 + 0.204 * i, 1.532), (0.042, 0.202, 0.811), "oak")
    for y in (6.089, 8.455):
        m.box((3.59, y, 1.535), (0.07, 0.074, 0.816), "walnut")
        m.rod((3.60, y, 1.711), (3.363, y, 1.93), 0.023, "walnut")
    for z in (1.151, 1.856):
        m.box((3.58, 7.272, z), (0.048, 2.33, 0.048), "walnut")
    m.box((3.473, 7.272, 1.951), (0.391, 2.45, 0.041), "oak", 0.005)
    for i in range(8):
        _wrench(m, 6.204 + 0.122 * i, 0.442 - i * 0.024, 0.051 - 0.003 * i)
    for i in range(4):
        y = 7.287 + i * 0.093
        m.rod((3.613, y, 1.348), (3.545, y, 1.348), 0.01, "brass")
        m.lathe(
            (3.571, y, 1.329),
            [(0, 0.012), (0.022, 0.022), (0.095, 0.021), (0.115, 0.012)],
            "red",
            10,
        )
        m.rod((3.571, y, 1.200), (3.571, y, 1.332), 0.0065, "steel")
    for i in range(3):
        y = 7.802 + i * 0.245
        m.rod((3.514, y, 1.338 + i * 0.045), (3.514, y, 1.818), 0.019, "walnut", 10)
        m.box((3.514, y, 1.79), (0.055, 0.174, 0.054), "iron", 0.009)
        m.box((3.514, y + 0.081, 1.79), (0.057, 0.027, 0.058), "steel")
        for dy in (-0.059, 0.059):
            m.rod((3.612, y + dy, 1.751), (3.486, y + dy, 1.751), 0.008, "brass")
    for i in range(2):
        z = 1.569 + i * 0.127
        m.rod((3.527, 7.155, z), (3.527, 7.632, z), 0.009, "steel")
        m.rod((3.527, 7.45, z), (3.527, 7.662, z), 0.024, "walnut")
        for y in (7.232, 7.502):
            m.rod((3.557, y, z - 0.016), (3.484, y, z - 0.016), 0.008, "iron")
    for y, mat, h in ((6.31, "brass", 0.16), (6.56, "green", 0.201), (6.937, "brass", 0.183)):
        m.rod((3.454, y, 1.972), (3.454, y, 1.972 + h), 0.08, mat, 20)
        m.rod((3.454, y, 1.962 + h), (3.454, y, 1.979 + h), 0.082, "iron", 20)
    m.box((3.446, 7.953, 2.043), (0.23, 0.465, 0.14), "green", 0.013)
    m.box((3.446, 7.953, 2.106), (0.255, 0.485, 0.033), "iron", 0.008)
    m.chain(
        [
            (3.446, 7.862, 2.121),
            (3.446, 7.862, 2.166),
            (3.446, 8.044, 2.166),
            (3.446, 8.044, 2.121),
        ],
        0.009,
        "steel",
    )
    for y in (7.809, 8.096):
        m.box((3.318, y, 2.075), (0.028, 0.035, 0.055), "brass")
    m.finish_part("Quadro de ferramentas · chaves e martelos")


def _drawers(m):
    m.box((3.363, 7.231, 1.114), (0.362, 0.667, 0.340), "walnut", 0.007)
    for i in range(4):
        z = 0.994 + i * 0.072
        m.box((3.172, 7.231, z), (0.022, 0.633, 0.065), "oak")
        m.rod((3.129, 7.02, z), (3.129, 7.442, z), 0.008, "steel")
        for y in (7.045, 7.417):
            m.rod((3.122, y, z), (3.166, y, z), 0.009, "steel")
    m.box((3.355, 7.231, 1.300), (0.409, 0.714, 0.039), "walnut", 0.005)
    for y, h, mat in ((6.052, 0.193, "brass"), (6.363, 0.217, "brass"), (6.634, 0.236, "green")):
        _oil(m, 3.296, y, 0.944, 0.078, h, mat)
    # Open tins and a loose cross-peen hammer by the vice.
    m.rod((2.937, 7.466, 0.966), (3.245, 7.768, 0.966), 0.021, "walnut")
    m.box(
        (2.937, 7.466, 0.973), (0.064, 0.154, 0.056), "iron", 0.008, Matrix.Rotation(pi / 4, 3, "Z")
    )
    for i in range(3):
        y = 6.51 + 0.082 * i
        m.rod((2.86, y, 0.957), (3.14, y, 0.957), 0.008, "steel")
        m.rod((2.823, y, 0.962), (2.962, y, 0.962), 0.018, "red")
    m.finish_part("Gaveteiro · jogo de limas")


def build():
    palette = {
        "oak": madeira("carvalho"),
        "walnut": madeira("nogueira"),
        "steel": _metal("Aço escovado", "a9ada9", 0.79, 0.28),
        "iron": _metal("Ferro fundido", "484444", 0.71, 0.45),
        "brass": _metal("Latão envelhecido", "bb8747", 0.72, 0.31),
        "green": _metal("Esmalte verde", "394d46", 0.37, 0.29),
        "red": _metal("Baquelite", "702b21", 0.07, 0.4),
        "rubber": _metal("Borracha", "201f1e", 0, 0.76),
        "tread": _metal("Banda de rodagem", "302f2d", 0, 0.81),
    }
    for furniture in (_bench, _storage, _vise, _press, _rack, _drawers):
        furniture(_Part(palette))
    m = _Part(palette)
    _crate(m, 3.205, 4.662, 0, 0.654, 0.736, 0.318)
    m.box((3.205, 4.662, 0.322), (0.654, 0.736, 0.025), "oak")
    m.finish_part("Caixa de sobressalentes")
    m = _Part(palette)
    for i in range(2):
        _tyre(m, (3.21 - 0.014 * i, 4.663, 0.411 + 0.152 * i), Matrix.Identity(3))
    _tyre(
        m,
        (2.732, 4.61, 0.3268),
        Matrix.Rotation(-0.203, 3, "Z") @ Matrix.Rotation(pi / 2 + 0.195, 3, "Y"),
    )
    m.finish_part("Pneus · três sobressalentes")
