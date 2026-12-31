"""Pre-war saloon for the coach house. Local +Y runs from bumper to boot."""

from itertools import pairwise
from math import cos, sin, tau

import bmesh
import bpy
from mathutils import Vector


def _paint(name, color, metal=0, rough=0.5, coat=0, alpha=1):
    mat = bpy.data.materials.new("Sedã • " + name)
    mat.use_nodes = True
    surface = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    settings = {
        "Base Color": (*color, 1),
        "Metallic": metal,
        "Roughness": rough,
        "Coat Weight": coat,
        "Coat Roughness": 0.19,
        "Alpha": alpha,
        "IOR": 1.47,
    }
    for slot, value in settings.items():
        surface.inputs[slot].default_value = value
    mat.diffuse_color = (*color, alpha)
    return mat


def _spline(knots, n=3):
    """Uniform Hermite samples for body and wing sections."""
    p = list(map(Vector, knots))
    out = []
    for i, (a, b) in enumerate(pairwise(p)):
        u = (b - p[max(0, i - 1)]) * 0.5
        v = (p[min(i + 2, len(p) - 1)] - a) * 0.5
        for k in range(n):
            t = k / n
            out.append(a.lerp(b, t * t * (3 - 2 * t)) + t * (1 - t) * ((1 - t) * u - t * v))
    return [*out, p[-1]]


class _Saloon:
    def __init__(self):
        self.verts, self.faces, self.slots = [], [], []
        self.paint = _paint("Azul da meia-noite", (0.014, 0.021, 0.038), 0.46, 0.245, 0.57)
        self.black = _paint("Laca preta", (0.009, 0.012, 0.017), 0.46, 0.225, 0.6)
        self.nickle = _paint("Níquel", (0.62, 0.593, 0.525), 0.87, 0.24, 0.12)
        self.pewter = _paint("Estanho", (0.19, 0.176, 0.149), 0.76, 0.315)
        self.gold = _paint("Latão", (0.41, 0.233, 0.092), 0.78, 0.31)
        self.iron = _paint("Ferro", (0.031, 0.033, 0.036), 0.65, 0.4)
        self.tire = _paint("Borracha", (0.016, 0.015, 0.014), 0, 0.72)
        self.trim = _paint("Estribos", (0.046, 0.043, 0.041), 0.19, 0.55)
        self.walnut = _paint("Nogueira", (0.081, 0.031, 0.015), 0.06, 0.38, 0.27)
        self.hide = _paint("Estofado", (0.055, 0.031, 0.023), 0, 0.56)
        self.glass = _paint("Vidro laminado", (0.25, 0.31, 0.345), 0.41, 0.13, 0.33, 0.145)
        self.crystal = _paint("Cristal", (0.47, 0.43, 0.354), 0.21, 0.235, 0.26, 0.23)
        self.enamel = _paint("Esmalte", (0.47, 0.38, 0.24), 0.36, 0.285, 0.3)

    def _row(self, points):
        first = len(self.verts)
        self.verts.extend(points)
        return list(range(first, len(self.verts)))

    def _face(self, indices, mat):
        self.faces.append(indices)
        self.slots.append(mat)

    def sweep(self, rows, mat, caps=True, close=False):
        start = prev = None
        for row in rows:
            cur = self._row(row)
            if prev is not None:
                self.bridge(prev, cur, mat)
            else:
                start = cur
            prev = cur
        if close:
            self.bridge(prev, start, mat)
        elif caps:
            self._face(start[::-1], mat)
            self._face(prev, mat)

    def bridge(self, one, two, mat):
        for j in range(len(one)):
            self._face((one[j - 1], one[j], two[j], two[j - 1]), mat)

    def box(self, pos, dim, mat, r=0.005, tilt=0):
        """Build a small fillet in local space before inclining around X."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co = [x * d for x, d in zip(v.co, dim)]
        if r:
            bmesh.ops.bevel(
                bm,
                geom=[*bm.edges, *bm.verts],
                offset=min(min(dim) * 0.46, r),
                segments=3 if r > 0.018 else 2,
                profile=0.5,
                affect="EDGES",
            )
        bm.verts.index_update()
        first = len(self.verts)
        for v in bm.verts:
            x, y, z = v.co
            self.verts.append(
                (
                    pos[0] + x,
                    pos[1] + y * cos(tilt) - z * sin(tilt),
                    pos[2] + z * cos(tilt) + y * sin(tilt),
                )
            )
        for f in bm.faces:
            self._face([first + v.index for v in f.verts], mat)
        bm.free()

    def line(self, points, r, mat, n=6, loop=False):
        knots = list(map(Vector, points))
        rows = []
        for i, p in enumerate(knots):
            axis = (
                knots[(i + 1) % len(knots) if loop else min(i + 1, len(knots) - 1)]
                - knots[i - 1 if i or loop else 0]
            ).normalized()
            if not i:
                normal = axis.orthogonal().normalized()
            normal = (normal - axis * axis.dot(normal)).normalized()
            side = axis.cross(normal)
            radius = r[i] if isinstance(r, list) else r
            rows.append(
                [
                    p + radius * (normal * cos(tau * j / n) + side * sin(tau * j / n))
                    for j in range(n)
                ]
            )
        self.sweep(rows, mat, close=loop)

    def lathe(self, center, axis, profile, mat, n=32, loop=False):
        axis = Vector(axis).normalized()
        center = Vector(center)
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        circle = [u * cos(tau * i / n) + v * sin(tau * i / n) for i in range(n)]
        self.sweep(
            [[center + axis * h + normal * r for normal in circle] for h, r in profile],
            mat,
            close=loop,
        )

    def wheel(self, side, x, y, z, r, spare=False):
        """Dished spoke hub, steel rim and raised circumferential tread."""
        p = (x * side, y, z)
        axle = (side, 0, 0)

        def turn(points, mat, n=44, loop=False):
            self.lathe(p, axle, [(d, r * f) for d, f in points], mat, n, loop)

        turn(
            [
                (-0.074, 0.72),
                (-0.088, 0.826),
                (-0.08, 0.926),
                (-0.061, 0.986),
                (-0.045, 1.0),
                (0.045, 1.0),
                (0.061, 0.986),
                (0.08, 0.926),
                (0.088, 0.826),
                (0.074, 0.72),
                (0.055, 0.675),
                (-0.055, 0.675),
            ],
            self.tire,
            56,
            True,
        )
        for d in (-0.042, 0, 0.042):
            turn(
                [(d - 0.015, 0.991), (d - 0.011, 1.004), (d + 0.011, 1.004), (d + 0.015, 0.991)],
                self.tire,
                56,
                True,
            )
        # Round the shoulders of the tyre, not the tread face. The shallow
        # transverse blocks break up the three raised circumferential ribs.
        for j in range(52):
            a = tau * j / 52
            for d in (-0.04, 0, 0.04):

                def tread(dx, t, d=d, a=a, j=j):
                    b = a + t + dx * (0.83 if j % 2 else -0.83)
                    return (side * (x + d + dx), y + r * 1.006 * sin(b), z + r * 1.006 * cos(b))

                strip = self._row(
                    [
                        tread(-0.015, -0.012),
                        tread(0.015, -0.012),
                        tread(0.015, 0.012),
                        tread(-0.015, 0.012),
                    ]
                )
                self._face(strip if side < 0 else strip[::-1], self.trim)
        for f in (0.752, 0.891):
            turn(
                [(0.079, f - 0.01), (0.087, f - 0.006), (0.088, f + 0.006), (0.079, f + 0.008)],
                self.trim,
                48,
                True,
            )
        turn(
            [
                (-0.064, 0.65),
                (-0.068, 0.711),
                (0.064, 0.711),
                (0.076, 0.696),
                (0.078, 0.67),
                (0.061, 0.64),
                (0.05, 0.61),
                (-0.05, 0.61),
            ],
            self.black,
            44,
            True,
        )
        turn([(0.068, 0.69), (0.081, 0.697), (0.082, 0.71), (0.069, 0.718)], self.nickle, 48, True)
        turn(
            [
                (-0.057, 0.016),
                (-0.048, 0.62),
                (-0.034, 0.624),
                (-0.031, 0.313),
                (0.024, 0.216),
                (0.078, 0.178),
            ],
            self.iron,
        )
        for i in range(36):
            a = tau * i / 36
            b = a + 0.255 * (-1 if i % 2 else 1)
            self.line(
                [
                    (side * (x + 0.057), y + r * 0.163 * sin(a), z + r * 0.163 * cos(a)),
                    (side * (x + 0.011), y + r * 0.635 * sin(b), z + r * 0.635 * cos(b)),
                ],
                0.0044,
                self.pewter if i % 2 else self.nickle,
                5,
            )
        turn(
            [
                (0.026, 0.169),
                (0.064, 0.205),
                (0.078, 0.198),
                (0.079, 0.169),
                (0.094, 0.142),
                (0.103, 0.065),
            ],
            self.nickle,
            28,
        )
        turn([(0.076, 0.105), (0.102, 0.112), (0.106, 0.095), (0.112, 0.033)], self.pewter, 20)
        turn([(0.11, 0.067), (0.114, 0.068), (0.116, 0.056)], self.nickle, 8)
        for i in range(6):
            a = tau * i / 6
            self.lathe(
                (side * (x + 0.07), y + r * 0.162 * sin(a), z + r * 0.162 * cos(a)),
                axle,
                [(0, 0.012), (0.018, 0.011)],
                self.pewter,
                6,
            )
        if spare:
            self.line([(side * 0.518, y, 0.62), (side * 0.682, y, z)], 0.029, self.iron, 8)

    def wing(self, s, back=False):
        # Shaped transverse arches mate into the running board at the trailing edge.
        if back:
            stations = [
                (3.08, 0.313, 0.66),
                (3.24, 0.455, 0.66),
                (3.38, 0.683, 0.661),
                (3.535, 0.857, 0.667),
                (3.78, 0.948, 0.672),
                (3.99, 0.912, 0.674),
                (4.16, 0.821, 0.681),
                (4.31, 0.589, 0.684),
                (4.377, 0.373, 0.687),
            ]
        else:
            stations = [
                (0.061, 0.766, 0.483),
                (0.098, 0.803, 0.481),
                (0.177, 0.86, 0.475),
                (0.377, 0.93, 0.472),
                (0.56, 0.946, 0.472),
                (0.779, 0.912, 0.479),
                (0.981, 0.796, 0.493),
                (1.14, 0.619, 0.514),
                (1.345, 0.427, 0.535),
                (1.504, 0.342, 0.56),
                (1.702, 0.31, 0.585),
            ]
        rows = []
        pin = []
        contour = [
            (0, -0.1),
            (0.17, -0.045),
            (0.44, -0.008),
            (0.61, 0),
            (0.76, -0.005),
            (0.9, -0.026),
            (0.986, -0.069),
            (1, -0.096),
            (0.988, -0.11),
            (0.95, -0.108),
            (0.91, -0.074),
            (0.75, -0.043),
            (0.6, -0.036),
            (0.4, -0.05),
            (0.18, -0.086),
            (0.02, -0.13),
        ]
        for y, z, left in _spline(stations, 4):
            width = 0.952 - left
            ring = [(s * (left + width * t), y, z + h * (0.64 if back else 1)) for t, h in contour]
            rows.append(ring)
            pin.append(ring[7])
        self.sweep(rows, self.black)
        self.line(pin, 0.004, self.pewter)
        if not back:
            # Inner splash shield between bonnet and swept fender.
            self.sweep(
                [
                    [
                        (s * 0.341, y, 0.365),
                        (s * 0.56, y, 0.365),
                        (s * 0.64, y, z - 0.06),
                        (s * 0.35, y, z),
                    ]
                    for y, z in _spline(
                        [(0.294, 0.49), (0.625, 0.588), (0.99, 0.55), (1.45, 0.394)], 3
                    )
                ],
                self.black,
            )
            self.box((s * 0.749, 2.375, 0.294), (0.378, 1.892, 0.061), self.black, 0.028)
            self.box((s * 0.942, 2.377, 0.299), (0.021, 1.874, 0.043), self.nickle, 0.009)
            for j in range(7):
                self.box(
                    (s * (0.704 + 0.034 * j), 2.372, 0.33), (0.022, 1.768, 0.013), self.trim, 0.005
                )
            self.box((s * 0.735, 2.716, 0.34), (0.29, 0.411, 0.015), self.pewter, 0.007)
            for j in range(8):
                self.line(
                    [(s * 0.601, 2.54 + j * 0.05, 0.349), (s * 0.871, 2.54 + j * 0.05, 0.349)],
                    0.003,
                    self.trim,
                    5,
                )

    def bonnet(self):
        self.box((0, 2.293, 0.358), (1.28, 3.929, 0.167), self.iron, 0.06)
        for y in (0.546, 3.79):
            self.line([(-0.786, y, 0.393), (0.786, y, 0.393)], 0.052, self.iron, 12)
        contour = [
            (0, 1),
            (0.266, 0.996),
            (0.54, 0.979),
            (0.803, 0.943),
            (0.94, 0.902),
            (0.986, 0.866),
            (1, 0.808),
            (1, 0.182),
            (0.945, 0.031),
            (0.776, 0),
        ]

        def row(y, w, h):
            arc = [(a * w, y, 0.39 + (h - 0.39) * b) for a, b in contour]
            return arc + [(-x, t, z) for x, t, z in arc[:0:-1]]

        self.sweep(
            [
                row(y, w, h)
                for y, w, h in _spline(
                    [
                        (0.219, 0.312, 1.215),
                        (0.332, 0.339, 1.228),
                        (0.931, 0.437, 1.251),
                        (1.45, 0.518, 1.28),
                        (1.707, 0.559, 1.301),
                        (1.876, 0.57, 1.312),
                    ],
                    3,
                )
            ],
            self.paint,
        )
        self.line(
            [(0, 0.239, 1.223), (0, 0.931, 1.257), (0, 1.45, 1.284), (0, 1.736, 1.31)],
            0.005,
            self.nickle,
        )
        for s in (-1, 1):
            self.line(
                [
                    (s * 0.312, 0.244, 1.091),
                    (s * 0.439, 0.931, 1.113),
                    (s * 0.532, 1.49, 1.134),
                    (s * 0.576, 1.787, 1.166),
                ],
                0.006,
                self.nickle,
            )
            for j in range(27):
                y = 0.393 + 0.041 * j
                x = s * (0.292 + 0.161 * y)
                self.line(
                    [
                        (x, y, 0.676),
                        (x + s * 0.005, y + 0.015, 0.754),
                        (x + s * 0.006, y + 0.031, 1.043),
                        (x, y + 0.034, 1.067),
                    ],
                    [0.005, 0.013, 0.015, 0.003],
                    self.iron,
                    6,
                )
                self.line(
                    [(x + s * 0.01, y + 0.006, 0.768), (x + s * 0.012, y + 0.017, 1.045)],
                    0.0043,
                    self.pewter,
                    5,
                )
        self.grille()

    def grille(self):
        # Nickel radiator shell surrounds a recessed black mesh filled with dark vertical flutes.
        curve = [
            (0, 1.214),
            (0.135, 1.206),
            (0.244, 1.176),
            (0.292, 1.128),
            (0.304, 1.047),
            (0.296, 0.744),
            (0.278, 0.512),
            (0.231, 0.444),
            (0.139, 0.41),
            (0, 0.402),
        ]
        half = _spline(curve, 3)
        outline = [tuple(pt) for pt in half] + [(-x, z) for x, z in half[-2:0:-1]]

        def ring(w, depth):
            return [(x * w, depth, 0.804 + (z - 0.804) * w) for x, z in outline]

        self.sweep(
            [ring(0.932, 0.154), ring(0.994, 0.161), ring(1, 0.199), ring(0.998, 0.239)], self.iron
        )
        self.sweep(
            [
                ring(0.884, 0.149),
                ring(0.889, 0.135),
                ring(0.907, 0.122),
                ring(0.976, 0.126),
                ring(1, 0.147),
                ring(1.009, 0.174),
                ring(1.007, 0.245),
                ring(0.97, 0.25),
            ],
            self.nickle,
            close=True,
        )
        self.line(ring(0.906, 0.121), 0.005, self.pewter, 7, True)
        for j in range(-20, 21):
            x = j * 0.013
            low = 0.45 + 0.106 * (abs(j) / 20) ** 3
            high = 1.155 - 0.083 * (abs(j) / 20) ** 4
            self.line([(x, 0.149, low), (x, 0.149, high)], 0.0042, self.black, 6)
        self.lathe(
            (0, 0.145, 0.518),
            (0, -1, 0),
            [(0, 0.047), (0.019, 0.049), (0.029, 0.04)],
            self.nickle,
            24,
        )
        self.lathe((0, 0.115, 0.518), (0, -1, 0), [(0, 0.036), (0.014, 0.029)], self.black, 20)
        self.lathe(
            (0, 0.236, 1.203),
            (0, 0, 1),
            [(0, 0.053), (0.026, 0.047), (0.032, 0.038), (0.041, 0.035)],
            self.nickle,
        )
        # Open oval ornament on the radiator cap, no marque.
        self.line(
            [
                (0.031 * sin(i * tau / 30), 0.22, 1.275 + 0.035 * cos(i * tau / 30))
                for i in range(30)
            ],
            0.004,
            self.nickle,
            8,
            True,
        )
        for s in (-1, 1):
            self.line(
                [(0, 0.132, 1.174), (s * 0.034, 0.132, 1.186), (s * 0.081, 0.132, 1.184)],
                [0.009, 0.007, 0.002],
                self.gold,
                8,
            )

    def lamps(self):
        self.line(
            [
                (-0.572, 0.298, 0.871),
                (-0.439, 0.278, 0.934),
                (0, 0.271, 0.946),
                (0.439, 0.278, 0.934),
                (0.572, 0.298, 0.871),
            ],
            0.016,
            self.nickle,
            10,
        )
        for s in (-1, 1):
            pos = (s * 0.438, 0.227, 1.035)
            self.lathe(
                pos,
                (0, -1, 0),
                [
                    (-0.178, 0.039),
                    (-0.153, 0.076),
                    (-0.112, 0.101),
                    (-0.032, 0.126),
                    (0.003, 0.13),
                    (0.013, 0.123),
                ],
                self.black,
                36,
            )
            self.lathe(
                pos,
                (0, -1, 0),
                [
                    (-0.093, 0.026),
                    (-0.082, 0.064),
                    (-0.062, 0.084),
                    (-0.019, 0.115),
                    (0.012, 0.119),
                    (0.021, 0.124),
                    (0.019, 0.131),
                    (0.006, 0.136),
                    (-0.03, 0.132),
                    (-0.026, 0.121),
                ],
                self.nickle,
                40,
                True,
            )
            self.lathe(
                pos,
                (0, -1, 0),
                [(-0.077, 0.025), (-0.031, 0.015), (-0.012, 0.019), (0.003, 0.011)],
                self.enamel,
            )
            self.lathe(
                pos,
                (0, -1, 0),
                [(0.005, 0.118), (0.017, 0.119), (0.021, 0.103), (0.027, 0.057), (0.029, 0.012)],
                self.crystal,
                40,
            )
            self.lathe(
                pos,
                (0, -1, 0),
                [(-0.026, 0.024), (-0.004, 0.031), (0.007, 0.025), (0.013, 0.008)],
                self.nickle,
                22,
            )
            self.lathe(
                pos,
                (0, -1, 0),
                [(0.013, 0.108), (0.016, 0.11), (0.018, 0.114), (0.016, 0.115)],
                self.pewter,
                36,
                True,
            )
            # Prismatic fluting of the glass.
            for j in range(-7, 8):
                z = 0.014 * j
                w = (0.115**2 - z * z) ** 0.5
                self.line(
                    [
                        (
                            s * 0.438 + w * t,
                            0.198 + 0.011 * (t * t * (w / 0.115) ** 2 + (z / 0.115) ** 2),
                            1.035 + z,
                        )
                        for t in (-1, -0.6, 0, 0.6, 1)
                    ],
                    0.0014,
                    self.crystal,
                    4,
                )
            self.lathe(
                (s * 0.752, 0.486, 0.942),
                (0, -1, 0),
                [(-0.068, 0.012), (-0.035, 0.037), (0.034, 0.04), (0.043, 0.039)],
                self.nickle,
                16,
            )
            self.lathe(
                (s * 0.752, 0.447, 0.942),
                (0, -1, 0),
                [(0, 0.035), (0.009, 0.034), (0.018, 0.008)],
                self.crystal,
                16,
            )
            self.lathe(
                (s * 0.736, 4.294, 0.652),
                (0, 1, 0),
                [(0, 0.042), (0.058, 0.05), (0.068, 0.044)],
                self.nickle,
                16,
            )
            self.lathe(
                (s * 0.736, 4.362, 0.652),
                (0, 1, 0),
                [(0, 0.043), (0.022, 0.04), (0.03, 0.014)],
                self.red,
                16,
            )
        self.line(
            [(0.394, 0.408, 0.679), (0.377, 0.327, 0.764), (0.37, 0.206, 0.785)],
            0.032,
            self.black,
            12,
        )
        self.lathe(
            (0.369, 0.231, 0.784),
            (0, -1, 0),
            [(0, 0.022), (0.038, 0.03), (0.104, 0.079), (0.109, 0.077), (0.044, 0.018)],
            self.iron,
            24,
            True,
        )
        self.lathe(
            (0.369, 0.231, 0.784),
            (0, -1, 0),
            [(0.106, 0.072), (0.115, 0.073), (0.116, 0.079), (0.106, 0.081)],
            self.nickle,
            24,
            True,
        )

    def bumpers(self):
        for y, sign in [(0.018, 1), (4.523, -1)]:
            for z in (0.334, 0.405):
                self.box((0, y, z), (1.875, 0.034, 0.055), self.nickle, 0.012)
                for s in (-1, 1):
                    self.box(
                        (s * 0.573, y + 0.165 * sign, z), (0.046, 0.327, 0.033), self.iron, 0.009
                    )
            for x in (-0.625, 0, 0.625):
                self.box((x, y, 0.369), (0.058, 0.052, 0.146), self.pewter, 0.017)
                self.lathe(
                    (x, y, 0.37),
                    (0, -sign, 0),
                    [(0.018, 0.018), (0.029, 0.021), (0.034, 0.016)],
                    self.nickle,
                    8,
                )

    def cabin(self):
        self.box((0, 2.97, 0.772), (1.315, 2.54, 0.872), self.paint, 0.105)
        self.box((0, 3.989, 0.82), (1.303, 0.625, 0.843), self.paint, 0.094)
        # Door skins and running pinstripes along the waist.
        self.box((0, 3.027, 1.202), (1.367, 2.598, 0.132), self.paint, 0.062)
        self.box((0, 2.987, 1.799), (1.373, 2.669, 0.109), self.black, 0.049)
        # A low arched crown above the rain gutters.
        rim = [(1, 0), (1, 0.65), (0.99, 0.873), (0.946, 0.958), (0.87, 0.989), (0.736, 1), (0, 1)]
        outline = rim + [(-x, y) for x, y in rim[-2::-1]]
        outline = outline + [(x, -y) for x, y in outline[-2:0:-1]]
        self.sweep(
            [
                [(0.694 * x * k, 2.999 + 1.339 * y * k, z) for x, y in outline]
                for k, z in [
                    (1, 1.821),
                    (0.998, 1.855),
                    (0.977, 1.88),
                    (0.919, 1.912),
                    (0.751, 1.923),
                    (0.301, 1.933),
                ]
            ],
            self.paint,
        )
        self.line(
            [(0.694 * x, 2.999 + 1.34 * y, 1.828) for x, y in outline], 0.01, self.pewter, 6, True
        )
        # Rear window, quarter posts and divider under the rain rail.
        self.box((0, 4.262, 1.495), (1.23, 0.102, 0.508), self.paint, 0.037)
        self.box((0, 4.312, 1.538), (0.953, 0.031, 0.332), self.pewter, 0.015)
        self.box((0, 4.334, 1.538), (0.922, 0.021, 0.301), self.black, 0.008)
        self.box((0, 4.337, 1.538), (0.885, 0.022, 0.265), self.glass, 0.009)
        for s in (-1, 1):
            for y, w in [(1.951, 0.092), (2.945, 0.086), (3.83, 0.081), (4.127, 0.351)]:
                self.box((s * 0.617, y, 1.49), (0.1, w, 0.612), self.paint, 0.041)
            for a, b in [(1.987, 2.912), (2.974, 3.795), (3.86, 4.009)]:
                width = b - a
                self.box((s * 0.619, (a + b) / 2, 1.49), (0.009, width, 0.515), self.glass, 0.004)
                for x, pad, ink, size in [
                    (0.64, 0.008, self.black, 0.023),
                    (0.655, 0.036, self.nickle, 0.005),
                ]:
                    # Recessed lateral glass, lined in twin polished frames.
                    l, h = 1.235 + pad, 1.759 - pad
                    path = [
                        (s * x, a + pad, l + 0.07),
                        (s * x, a + pad, h - 0.07),
                        (s * x, a + pad + 0.03, h),
                        (s * x, b - pad - 0.03, h),
                        (s * x, b - pad, h - 0.07),
                        (s * x, b - pad, l + 0.07),
                        (s * x, b - pad - 0.03, l),
                        (s * x, a + pad + 0.03, l),
                    ]
                    self.line(path, size, ink, 7, True)
            self.line(
                [(s * 0.68, 1.832, 1.168), (s * 0.692, 2.97, 1.164), (s * 0.67, 4.232, 1.181)],
                0.006,
                self.nickle,
                7,
            )
            self.line(
                [(s * 0.683, 1.81, 1.146), (s * 0.691, 2.974, 1.142), (s * 0.677, 4.19, 1.155)],
                0.003,
                self.gold,
                5,
            )
            for y, w in [(2.465, 0.94), (3.415, 0.921)]:
                self.box((s * 0.653, y, 0.807), (0.041, w, 0.686), self.paint, 0.02)
                self.line(
                    [(s * 0.674, y - w / 2, 0.448), (s * 0.674, y - w / 2, 1.162)],
                    0.007,
                    self.black,
                )
                self.box((s * 0.684, y + 0.247, 1.044), (0.025, 0.121, 0.042), self.pewter, 0.01)
                self.line(
                    [
                        (s * 0.687, y + 0.224, 1.043),
                        (s * 0.732, y + 0.227, 1.044),
                        (s * 0.739, y + 0.353, 1.056),
                        (s * 0.724, y + 0.373, 1.058),
                    ],
                    [0.022, 0.015, 0.013, 0.008],
                    self.nickle,
                    8,
                )
            for y in (2.006, 2.976):
                for z in (0.541, 0.993):
                    self.box((s * 0.679, y, z), (0.032, 0.043, 0.063), self.nickle, 0.008)
            self.line(
                [(s * 0.629, 1.93, 1.302), (s * 0.698, 1.84, 1.322), (s * 0.735, 1.81, 1.538)],
                [0.017, 0.011, 0.009],
                self.nickle,
                8,
            )
            self.lathe(
                (s * 0.736, 1.81, 1.545),
                (s * 0.28, -1, 0),
                [(-0.016, 0.067), (0.004, 0.071), (0.019, 0.043), (0.023, 0.008)],
                self.nickle,
                24,
            )
        # Panoramic windshield. Two bezels and an overhanging sun visor.
        self.box((0, 1.958, 1.509), (1.217, 0.009, 0.47), self.glass, 0.004)
        self.box((0, 1.867, 1.753), (1.325, 0.52, 0.032), self.black, 0.015, 0.043)
        self.box((0, 1.893, 1.278), (1.312, 0.347, 0.153), self.paint, 0.069)
        for y, t, r, ink in [(1.889, 0, 0.036, self.black), (1.855, 0.01, 0.008, self.nickle)]:
            w = 0.602 - t
            l, h = 1.323 + t, 1.729 - t
            path = [
                (-w, y, l + 0.034),
                (-w, y, h - 0.034),
                (-w + 0.039, y, h),
                (w - 0.039, y, h),
                (w, y, h - 0.034),
                (w, y, l + 0.034),
                (w - 0.039, y, l),
                (-w + 0.039, y, l),
            ]
            self.line(path, r, ink, 8, True)
        for x in (-0.297, 0.297):
            self.line([(x, 1.834, 1.335), (x + 0.066, 1.826, 1.379)], 0.006, self.pewter)
            self.line([(x - 0.132, 1.823, 1.369), (x + 0.221, 1.823, 1.392)], 0.009, self.iron)
        self.cockpit()

    def cockpit(self):
        self.box((0, 2.062, 1.27), (1.232, 0.123, 0.138), self.walnut, 0.034)
        self.line([(0.268, 2.081, 1.19), (0.268, 2.304, 1.348)], 0.022, self.iron, 10)

        def wheel(a, r):
            return (0.268 + sin(a) * r, 2.304 - cos(a) * r * 0.43, 1.348 + cos(a) * r * 0.903)

        self.line([wheel(i * tau / 32, 0.205) for i in range(32)], 0.015, self.walnut, 8, True)
        for j in range(3):
            self.line([wheel(j * tau / 3, 0), wheel(j * tau / 3, 0.203)], 0.008, self.pewter)
        for y in (2.767, 3.865):
            self.box((0, y, 1.278), (1.161, 0.133, 0.447), self.hide, 0.057, -0.102)
            for i in range(-6, 7):
                self.box(
                    (i * 0.084, y - 0.063, 1.284), (0.082, 0.065, 0.41), self.hide, 0.03, -0.102
                )
            self.line([(-0.552, y - 0.022, 1.48), (0.552, y - 0.022, 1.48)], 0.008, self.walnut)
        self.line([(0, 2, 1.75), (0, 2.149, 1.66)], 0.007, self.pewter)
        self.box((0, 2.149, 1.655), (0.205, 0.016, 0.062), self.iron, 0.008)

    def assemble(self):
        self.red = _paint("Lanternas", (0.301, 0.013, 0.009), 0.16, 0.257, 0.33)
        self.bonnet()
        self.cabin()
        self.bumpers()
        self.lamps()
        for s in (-1, 1):
            self.wing(s)
            self.wing(s, True)
            for y in (0.55, 3.79):
                self.wheel(s, 0.789, y, 0.408, 0.406)
            self.wheel(s, 0.727, 1.593, 0.745, 0.369, True)
        mesh = bpy.data.meshes.new("Automóvel antigo")
        # The coach body keeps its full wheel diameter and a shallow roof.
        vertices = [(x, y, z - 0.16 * max(0, z - 1.325)) for x, y, z in self.verts]
        mesh.from_pydata(vertices, [], self.faces)
        slots = list(dict.fromkeys(self.slots))
        for mat in slots:
            mesh.materials.append(mat)
        for poly, mat in zip(mesh.polygons, self.slots):
            poly.material_index = slots.index(mat)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        for f in bm.faces:
            f.smooth = True
        for edge in bm.edges:
            edge.smooth = edge.calc_face_angle(0) < 0.92
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        obj = bpy.data.objects.new("Sedã | garagem", mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.location = (-1.98, 5.90, 0)
        return obj


def build():
    return _Saloon().assemble()
