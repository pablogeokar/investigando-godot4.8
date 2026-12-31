"""The coach house's fitted cabinet, service parts and cleaning equipment."""

from math import cos, pi, sin, tau

import bpy
from garagem_materiais import madeira
from mathutils import Matrix, Vector


def _alloy(name, color, metal=0.6, rough=0.42, alpha=1):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = next(node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    rgba = tuple((v / 255) ** 2.2 for v in bytes.fromhex(color)) + (1,)
    shader.inputs[0].default_value = rgba
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Alpha"].default_value = alpha
    return mat


class Stock:
    """Batch the many turned steel parts, brass fittings and moulded boards."""

    def __init__(self):
        self.v, self.faces, self.finish = [], [], []
        self.mat = {
            "oak": madeira("carvalho"),
            "wood": madeira("nogueira"),
            "iron": _alloy("Ferro fundido", "43403e", 0.75, 0.41),
            "edge": _alloy("Aro polido", "948e85", 0.76, 0.29),
            "tin": _alloy("Chapa galvanizada", "898379", 0.55, 0.52),
            "gold": _alloy("Latão de oficina", "b98945", 0.77, 0.3),
            "brass": _alloy("Latão envelhecido", "81603c", 0.75, 0.43),
            "red": _alloy("Óleo âmbar", "612915", 0.16, 0.22),
            "enamel": _alloy("Esmalte verde", "31403a", 0.35, 0.3),
            "rubber": _alloy("Borracha preta", "252122", 0.02, 0.62),
            "wick": _alloy("Palha", "a48150", 0, 0.92),
            "glass": _alloy("Vidro fumê", "deb978", 0.12, 0.12, 0.26),
        }
        self.index = {m: i for i, m in enumerate(self.mat)}

    def face(self, indices, c, smooth=False):
        self.faces.append(indices)
        self.finish.append((self.index[c], smooth))

    def ring(self, points, c, prev=None, smooth=True, cap=True):
        ids = list(range(len(self.v), len(self.v) + len(points)))
        self.v.extend(points)
        if prev is None:
            if cap:
                self.face(ids[::-1], c)
        else:
            for j in range(len(ids)):
                self.face((prev[j - 1], prev[j], ids[j], ids[j - 1]), c, smooth)
        return ids

    def box(self, pos, dims, c="wood", b=0.004, rot=None):
        x, y, z = [m * 0.5 for m in dims]
        center = Vector(pos)
        r = min(b, min(x, y, z) * 0.55)
        prev = None
        for h, cut in [(-z, 0.85 * r), (-z + r, 0), (z - r, 0), (z, 0.85 * r)]:
            points = []
            for a, d in [(1, 1), (-1, 1), (-1, -1), (1, -1)]:
                pair = [(x - cut, y - r), (x - r, y - cut)]
                for u, v in pair if a * d > 0 else pair[::-1]:
                    p = Vector((a * u, d * v, h))
                    points.append(center + (rot @ p if rot is not None else p))
            prev = self.ring(points, c, prev, False)
        self.face(prev, c)

    def turn(self, pos, profile, c, n=16, axis="Z"):
        rot = Matrix.Rotation(pi / 2, 3, "Y") if axis == "X" else Matrix.Identity(3)
        prev = None
        for h, r in profile:
            prev = self.ring(
                [
                    Vector(pos) + rot @ Vector((r * cos(tau * j / n), r * sin(tau * j / n), h))
                    for j in range(n)
                ],
                c,
                prev,
            )
        self.face(prev, c)

    def pipe(self, path, r, c, n=6):
        path = [Vector(p) for p in path]
        ring = None
        for j, p in enumerate(path):
            tangent = (path[min(j + 1, len(path) - 1)] - path[max(0, j - 1)]).normalized()
            if j == 0:
                u = tangent.orthogonal().normalized()
            else:
                u = (u - u.dot(tangent) * tangent).normalized()
            v = tangent.cross(u)
            ring = self.ring(
                [p + r * (u * cos(tau * k / n) + v * sin(tau * k / n)) for k in range(n)], c, ring
            )
        self.face(ring, c)

    def finish_part(self, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.v, [], self.faces)
        mesh.update()
        used = sorted({i for i, _ in self.finish})
        mats = list(self.mat.values())
        for i in used:
            mesh.materials.append(mats[i])
        for poly, (i, smooth) in zip(mesh.polygons, self.finish):
            poly.material_index = used.index(i)
            poly.use_smooth = smooth
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        self.v.clear()
        self.faces.clear()
        self.finish.clear()


def _cabinet(s):
    mid = 6.535
    s.box((-3.56, mid, 1.1), (0.044, 2.25, 2.0))
    for z, d, l, h, col in [
        (0.043, 0.488, 2.32, 0.086, "wood"),
        (0.106, 0.5, 2.34, 0.04, "oak"),
        (1.025, 0.486, 2.32, 0.038, "wood"),
        (1.057, 0.505, 2.37, 0.035, "oak"),
        (1.404, 0.419, 2.23, 0.032, "wood"),
        (1.747, 0.419, 2.23, 0.032, "wood"),
        (2.086, 0.437, 2.31, 0.066, "wood"),
        (2.13, 0.477, 2.34, 0.03, "oak"),
        (2.161, 0.504, 2.37, 0.034, "wood"),
    ]:
        s.box((-3.587 + d / 2, mid, z), (d, l, h), col, 0.007)
    for y in (5.421, mid, 7.649):
        s.box((-3.357, y, 1.074), (0.445, 0.076, 2.053))
        s.box((-3.128, y, 1.556), (0.018, 0.052, 0.98), "oak", 0.006)
        s.box((-3.148, y, 1.114), (0.058, 0.096, 0.078))
    # Small brass label holders and turned pulls on the tool drawers.
    for y in (5.71, 6.26, 6.81, 7.36):
        for h in (0.235, 0.444, 0.653, 0.862):
            s.box((-3.33, y, h), (0.353, 0.54, 0.202))
            s.box((-3.14, y, h), (0.03, 0.515, 0.178), "oak", 0.009)
            s.box((-3.122, y, h + 0.036), (0.009, 0.128, 0.046), "brass", 0.002)
            s.box((-3.117, y, h + 0.036), (0.004, 0.113, 0.031), "iron", 0.001)
            s.turn(
                (-3.127, y, h - 0.027),
                [
                    (0, 0.034),
                    (0.008, 0.037),
                    (0.014, 0.028),
                    (0.021, 0.012),
                    (0.031, 0.022),
                    (0.039, 0.023),
                    (0.046, 0.013),
                ],
                "gold",
                14,
                "X",
            )
    for side in (-1, 1):
        y = mid + side * 1.154
        for z, h in [(0.571, 0.857), (1.561, 0.924)]:
            s.box((-3.349, y, z), (0.373, 0.026, h))
            for x in (-3.512, -3.184):
                s.box((x, y + side * 0.015, z), (0.027, 0.015, h - 0.027), "oak")
            for dz in (-1, 1):
                s.box(
                    (-3.348, y + side * 0.015, z + dz * (h / 2 - 0.028)),
                    (0.31, 0.015, 0.026),
                    "oak",
                )


def _gear(s, y, z, r, spokes=6):
    p = (-3.223, y, z + r * 1.0615)
    # Open spoked wheel with an annular rim, keyed hub and individual teeth.
    prev = None
    for d, k in [
        (-0.024, 0.73),
        (-0.024, 0.94),
        (-0.019, 1),
        (0.019, 1),
        (0.024, 0.94),
        (0.024, 0.73),
        (-0.024, 0.73),
    ]:
        prev = s.ring(
            [
                (p[0] + d, y + r * k * cos(a * pi / 14), p[2] + r * k * sin(a * pi / 14))
                for a in range(28)
            ],
            "edge" if d > 0.02 else "iron",
            prev,
            cap=False,
        )
    for j in range(spokes):
        a = tau * j / spokes
        s.box(
            (p[0], y + 0.445 * r * cos(a), p[2] + 0.445 * r * sin(a)),
            (0.024, r * 0.71, r * 0.123),
            "iron",
            0.003,
            Matrix.Rotation(a, 3, "X"),
        )
    for j in range(16):
        a = tau * j / 16
        s.box(
            (p[0], y + r * cos(a), p[2] + r * sin(a)),
            (0.035, 0.123 * r, r * 0.154),
            "tin",
            0.002,
            Matrix.Rotation(a, 3, "X"),
        )
    s.turn(
        p,
        [(-0.052, r * 0.25), (0.034, r * 0.25), (0.043, r * 0.215), (0.052, r * 0.215)],
        "tin",
        16,
        "X",
    )
    s.turn(p, [(0.051, r * 0.117), (0.053, r * 0.117)], "rubber", 12, "X")


def _lamp(s, x, y, z, k):
    def spin(rows, c):
        s.turn((x, y, z), [(a * k, r * k) for a, r in rows], c, 18)

    spin(
        [
            (0, 0.098),
            (0.012, 0.099),
            (0.017, 0.089),
            (0.04, 0.09),
            (0.057, 0.067),
            (0.065, 0.046),
            (0.085, 0.041),
            (0.09, 0.08),
            (0.102, 0.087),
        ],
        "brass",
    )
    spin([(0.102, 0.052), (0.119, 0.071), (0.15, 0.077), (0.26, 0.054), (0.279, 0.06)], "glass")
    spin([(0.101, 0.032), (0.116, 0.018), (0.127, 0.018)], "gold")
    spin([(0.127, 0.008), (0.143, 0.007)], "rubber")
    spin(
        [
            (0.275, 0.081),
            (0.29, 0.08),
            (0.299, 0.059),
            (0.321, 0.057),
            (0.333, 0.075),
            (0.344, 0.074),
            (0.351, 0.041),
            (0.377, 0.039),
            (0.384, 0.054),
            (0.393, 0.034),
        ],
        "iron",
    )
    for h in (0.014, 0.082, 0.284, 0.34):
        spin([(h, 0.096 if h < 0.08 else 0.082), (h + 0.006, 0.096 if h < 0.08 else 0.082)], "gold")
    for sign in (-1, 1):
        s.pipe(
            [
                (x, y + sign * k * d, z + k * h)
                for d, h in [
                    (0.067, 0.04),
                    (0.114, 0.098),
                    (0.118, 0.265),
                    (0.103, 0.3),
                    (0.064, 0.322),
                ]
            ],
            0.012 * k,
            "brass",
            8,
        )
        s.pipe(
            [
                (x + k * 0.078, y + sign * k * 0.052, z + 0.094 * k),
                (x + k * 0.079, y - sign * k * 0.052, z + 0.275 * k),
            ],
            k * 0.0032,
            "iron",
        )
    s.pipe(
        [
            (x, y + k * 0.121 * cos(t * pi / 12), z + k * (0.27 + 0.219 * sin(t * pi / 12)))
            for t in range(13)
        ],
        0.004 * k,
        "iron",
    )


def _can(s, x, y, z, h, c):
    r = 0.29 * h

    def spin(rows, material):
        s.turn((x, y, z), [(h * t, r * v) for t, v in rows], material, 16)

    spin(
        [
            (0, 0.91),
            (0.04, 1),
            (0.08, 0.965),
            (0.62, 0.965),
            (0.74, 0.88),
            (0.8, 0.42),
            (0.86, 0.355),
            (0.94, 0.355),
        ],
        c,
    )
    spin([(0.94, 0.45), (0.965, 0.46), (1, 0.43)], "brass")
    for t in (0.064, 0.622):
        spin([(t, 1), (t + 0.029, 1)], "gold" if c == "brass" else "tin")
    if c in ("enamel", "red"):
        spin([(0.218, 0.973), (0.526, 0.973)], "wick")


def _parts(s):
    _gear(s, 5.827, 1.0745, 0.135, 6)
    _gear(s, 5.728, 1.42, 0.139, 7)
    _gear(s, 5.793, 1.763, 0.118, 5)
    _gear(s, 6.088, 1.42, 0.082, 5)
    _gear(s, 6.312, 1.42, 0.107)
    _gear(s, 6.855, 1.763, 0.119)
    _lamp(s, -3.254, 6.178, 1.0745, 0.64)
    _lamp(s, -3.257, 6.949, 2.178, 0.72)
    for x, y, z, h, c in [
        (-3.25, 6.059, 1.763, 0.192, "brass"),
        (-3.263, 6.228, 1.763, 0.256, "brass"),
        (-3.27, 6.813, 1.42, 0.211, "red"),
        (-3.233, 7.01, 1.42, 0.287, "tin"),
        (-3.237, 7.216, 1.42, 0.248, "enamel"),
        (-3.228, 7.407, 1.42, 0.192, "red"),
        (-3.23, 6.823, 1.0745, 0.192, "enamel"),
        (-3.259, 7.217, 1.763, 0.21, "red"),
        (-3.265, 7.435, 1.763, 0.273, "brass"),
        (-3.233, 5.088, 0, 0.405, "brass"),
    ]:
        _can(s, x, y, z, h, c)
    for y, z, w, h in [(7.282, 1.0745, 0.50, 0.194), (5.932, 2.178, 0.57, 0.137)]:
        s.box((-3.317, y, z + 0.5 * h), (0.30, w, h), "oak", 0.005)
        s.box((-3.317, y, z + h), (0.324, w + 0.023, 0.024), "wood")
        s.box((-3.161, y, z + h - 0.033), (0.025, 0.064, 0.069), "brass")
        s.turn((-3.146, y, z + h - 0.039), [(0, 0.012), (0.008, 0.01)], "iron", 10, "X")
    s.box((-3.237, 7.349, 2.231), (0.185, 0.344, 0.106), "enamel")
    s.pipe(
        [(-3.225, y, z) for y, z in [(7.28, 2.28), (7.28, 2.327), (7.422, 2.327), (7.422, 2.28)]],
        0.009,
        "iron",
    )


def _hose(s):
    for y in (10.405, 10.795):
        s.box((-3.622, y, 1.858), (0.134, 0.064, 0.104), "iron")
        s.pipe([(-3.582, y, 1.85), (-3.504, y, 1.85), (-3.487, y, 1.901)], 0.016, "brass", 8)
    path = []
    for j in range(121):
        t = tau * j / 30
        path.append(
            (
                -3.62 + 0.00091 * j,
                10.60 + (0.249 + 0.004 * cos(3 * t)) * sin(t),
                1.425 + (0.469 + 0.012 * sin(t * 0.25)) * cos(t),
            )
        )
    path.extend(
        [
            (-3.499, 10.796, 1.88),
            (-3.488, 10.879, 1.802),
            (-3.49, 10.956, 1.569),
            (-3.489, 10.967, 1.473),
        ]
    )
    s.pipe(path, 0.014, "rubber", 8)
    s.turn(
        (-3.489, 10.967, 1.4), [(0, 0.013), (0.036, 0.019), (0.044, 0.021), (0.079, 0.016)], "gold"
    )


def _bucket(s, x, y, h):
    r = 0.49 * h
    s.turn(
        (x, y, 0),
        [
            (0, 0.85 * r),
            (0.06 * h, 0.86 * r),
            (0.92 * h, r),
            (h, r),
            (h, r - 0.009),
            (0.1 * h, 0.84 * r - 0.009),
        ],
        "tin",
        20,
    )
    for k in (0.08, 0.88, 0.967):
        rr = r * (0.88 + k * 0.15)
        s.turn((x, y, 0), [(k * h, rr), ((k + 0.021) * h, rr)], "edge", 20)
    s.pipe(
        [
            (
                x + 1.03 * r * cos(a * pi / 16),
                y - 1.02 * r * sin(a * pi / 16),
                h * 0.856 - 0.192 * sin(a * pi / 16),
            )
            for a in range(17)
        ],
        0.005,
        "iron",
    )


def _back(s):
    _bucket(s, 2.623, 12.36, 0.385)
    _can(s, 2.361, 12.471, 0, 0.181, "brass")
    for k in range(2):
        x, y, z = 3.083 - 0.036 * k, 12.369 + 0.039 * k, 0.295 * k
        for side in (-1, 1):
            for j in range(3):
                h = z + 0.05 + j * 0.096
                c = "oak" if (j + k) % 2 else "wood"
                s.box((x, y + side * 0.204, h), (0.505, 0.021, 0.091), c)
                s.box((x + side * 0.24, y, h), (0.025, 0.389, 0.091), c)
                for a in (-1, 1):
                    s.pipe(
                        [(x + a * 0.225, y + side * d, h) for d in (0.214, 0.217)], 0.007, "iron", 8
                    )
            for a in (-1, 1):
                s.box((x + side * 0.215, y + a * 0.174, z + 0.1475), (0.04, 0.04, 0.295))
        s.box((x, y, z + 0.02), (0.456, 0.37, 0.036))
        if not k:
            s.box(
                (x, y - 0.223, z + 0.143),
                (0.48, 0.02, 0.053),
                "oak",
                0.003,
                Matrix.Rotation(-0.39, 3, "Y"),
            )
    # Stiff split-straw broom with two wire bindings.
    s.pipe([(3.352, 12.128, 0.211), (3.51, 12.645, 1.591)], 0.018, "oak", 10)
    for j in range(19):
        dx = (j - 9) / 9
        s.pipe(
            [
                (3.352 + dx * w, 12.067 + 0.009 * sin(7 * j) + z * 0.30, z)
                for w, z in [(0.113, 0.012), (0.084, 0.12), (0.062, 0.204), (0.02, 0.252)]
            ],
            0.011,
            "wick" if j % 4 else "brass",
        )
    for z in (0.178, 0.204):
        s.box((3.352, 12.067 + z * 0.3, z), (0.148, 0.049, 0.014), "iron")


def build():
    s = Stock()
    _cabinet(s)
    s.finish_part("Oficina | Armário de peças")
    _parts(s)
    s.finish_part("Oficina | Engrenagens, latas e lampiões")
    _hose(s)
    s.finish_part("Oficina | Mangueira enrolada")
    _back(s)
    s.finish_part("Oficina | Caixas e balde")
