"""Run in Blender 5.3 to export the mansion fittings. Units in metres, Z up."""

from math import cos, pi, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets/models/scenery"
BRASS, GOLD, EBONY, OAK = "a5682d", "edbf66", "32191a", "733923"
STONE, CREAM, WINE, LIGHT = "c9b28b", "ffe6b6", "ad2942", "fff1bf"


def material(name, glow=False):
    m = bpy.data.materials.new(name)
    nodes = m.node_tree.nodes
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = 0.46
    if glow:
        shader.inputs["Emission Color"].default_value = (1, 0.55, 0.18, 1)
        shader.inputs["Emission Strength"].default_value = 4
    else:
        paint = nodes.new("ShaderNodeVertexColor")
        paint.layer_name = "patina"
        m.node_tree.links.new(paint.outputs[0], shader.inputs[0])
    return m


class Piece:
    def __init__(self):
        self.xyz, self.colors, self.faces, self.glow = [], [], [], []

    def point(self, p, c, shade=1):
        self.xyz.append(tuple(p))
        self.colors.append(
            tuple(min(1, (int(c[k : k + 2], 16) / 255) ** 1.35 * shade) for k in (0, 2, 4)) + (1,)
        )
        return len(self.xyz) - 1

    def face(self, indices, c):
        self.faces.append(indices)
        self.glow.append(c == LIGHT)

    def strip(self, a, b, c, closed=True):
        for j in range(0 if closed else 1, len(a)):
            self.face((a[j - 1], a[j], b[j], b[j - 1]), c)

    def turn(self, p, profile, c, n=24, flute=0, caps=True):
        """Turn a sequence of (height, radius) pairs around a vertical axis."""
        x, y, z = p
        prev = None
        for h, r in profile:
            ring = []
            for j in range(n):
                a = tau * j / n
                f = 1 + flute * cos(12 * a)
                ring.append(self.point((x + r * f * cos(a), y + r * f * sin(a), z + h), c, f))
            if prev:
                self.strip(prev, ring, c)
            elif caps:
                self.face(ring[::-1], c)
            prev = ring
        if caps:
            self.face(prev, c)

    def rail(self, path, r, c, n=8):
        pts = list(map(Vector, path))
        u = prev = None
        for i, p in enumerate(pts):
            axis = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            u = (
                axis.orthogonal().normalized()
                if u is None
                else (u - axis * axis.dot(u)).normalized()
            )
            v = axis.cross(u)
            ring = [
                self.point(p + r * (u * cos(tau * j / n) + v * sin(tau * j / n)), c)
                for j in range(n)
            ]
            if prev:
                self.strip(prev, ring, c)
            else:
                self.face(ring[::-1], c)
            prev = ring
        self.face(prev, c)

    def panel(self, p, w, d, h, c, bevel=0.012):
        x, y, z = p
        b = min(bevel, w / 5, h / 4, d / 5)
        prev = None
        for level, inset in [(-h / 2, b), (-h / 2 + b, 0), (h / 2 - b, 0), (h / 2, b)]:
            a = w / 2 - inset
            t = d / 2 - inset
            ring = [
                self.point((x + u, y + v, z + level), c)
                for u, v in [
                    (-a + b, -t),
                    (a - b, -t),
                    (a, -t + b),
                    (a, t - b),
                    (a - b, t),
                    (-a + b, t),
                    (-a, t - b),
                    (-a, -t + b),
                ]
            ]
            if prev:
                self.strip(prev, ring, c)
            else:
                self.face(ring[::-1], c)
            prev = ring
        self.face(prev, c)

    def mesh(self, scene, name, mats):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.xyz, [], self.faces)
        mesh.update()
        colors = mesh.color_attributes.new(name="patina", type="FLOAT_COLOR", domain="POINT")
        for pt, col in zip(colors.data, self.colors):
            pt.color = col
        mesh.materials.append(mats[0])
        if any(self.glow):
            mesh.materials.append(mats[1])
        for f, light in zip(mesh.polygons, self.glow):
            f.material_index = int(light)
            f.use_smooth = len(f.vertices) == 4
        mesh.set_sharp_from_angle(angle=0.88)
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        return obj


def fountain(m):
    m.turn((0, 0, 0), [(0, 1.58), (0.07, 1.64), (0.13, 1.64), (0.18, 1.53)], STONE, 48)
    for i, r in enumerate((1.65, 1.11, 0.57)):
        z = 0.56 + i * 0.73
        base = (0, 0, z)
        m.turn(
            base,
            [
                (-0.45, r * 0.53),
                (-0.39, r * 0.6),
                (-0.32, r * 0.61),
                (-0.24, r * 0.81),
                (-0.14, r * 0.95),
                (-0.12, r),
                (-0.04, r),
                (0.02, r * 0.98),
                (0.02, r - 0.085),
                (-0.17, r - 0.12),
            ],
            STONE,
            48,
            0.009,
        )
        for h, rad in ((-0.11, r), (0.017, r * 0.98)):
            m.turn(
                base, [(h - 0.022, rad), (h, rad + 0.024), (h + 0.023, rad)], BRASS, 48, caps=False
            )
        m.turn(
            base,
            [
                (-0.06, 0.3),
                (0.03, 0.3),
                (0.07, 0.23),
                (0.15, 0.18),
                (0.23, 0.15),
                (0.32, 0.18),
                (0.38, 0.28),
                (0.43, 0.25),
            ],
            CREAM,
            32,
            0.035,
        )
        m.turn(base, [(0.07, 0.24), (0.096, 0.25), (0.12, 0.23)], BRASS)
        if i:
            for j in range(12):
                a = tau * j / 12
                m.rail(
                    [
                        (
                            (r - 0.06 + 0.23 * sin(t * pi * 0.67)) * cos(a),
                            (r - 0.06 + 0.23 * sin(t * pi * 0.67)) * sin(a),
                            z + 0.045 + 0.12 * t - 0.87 * t * t,
                        )
                        for t in [k / 7 for k in range(8)]
                    ],
                    0.014,
                    "9be8e5",
                    5,
                )
    m.turn((0, 0, 2.43), [(0, 0.14), (0.075, 0.18), (0.16, 0.14), (0.27, 0.035)], GOLD, 32, 0.08)


def palm(m):
    m.turn(
        (0, 0, 0),
        [
            (0, 0.28),
            (0.07, 0.31),
            (0.12, 0.23),
            (0.2, 0.21),
            (0.29, 0.29),
            (0.55, 0.37),
            (0.67, 0.33),
            (0.715, 0.39),
            (0.78, 0.39),
            (0.79, 0.33),
            (0.7, 0.31),
        ],
        "905034",
        36,
        0.04,
    )
    for z, r in ((0.08, 0.3), (0.29, 0.3), (0.69, 0.37), (0.78, 0.39)):
        m.turn((0, 0, z), [(-0.022, r), (0, r + 0.014), (0.02, r)], BRASS, caps=False)
    m.turn((0, 0, 0.73), [(0, 0.32), (0.03, 0.32)], EBONY)
    for j in range(26):
        a = j * 2.4
        axis = Vector((cos(a), sin(a), 0))
        lateral = Vector((-sin(a), cos(a), 0))
        length = 0.94 - 0.024 * j
        height = 0.26 + 0.051 * j
        color = ["33835c", "41824a", "237257", "6a9746"][j % 4]
        prev = None
        for k in range(11):
            t = k / 10
            center = axis * (0.035 + length * t**1.22) + Vector(
                (0, 0, 0.74 + height * t + 0.46 * sin(pi * t))
            )
            w = (0.01 + 0.135 * sin(t * pi) ** 0.72) * (1 if k % 2 else 0.84)
            ring = [
                m.point(
                    center + lateral * w * side + Vector((0, 0, -abs(side) * w * 0.44)),
                    color,
                    (0.58 + 0.6 * t) * (1.28 if side == 0 else 0.84),
                )
                for side in (-1, 0, 1)
            ]
            if prev:
                m.strip(prev, ring, color, False)
            prev = ring


def chandelier(m):
    m.turn(
        (0, 0, 0),
        [
            (-0.69, 0.035),
            (-0.58, 0.136),
            (-0.48, 0.08),
            (-0.37, 0.19),
            (-0.26, 0.38),
            (-0.19, 0.39),
            (-0.04, 0.23),
            (0.08, 0.24),
            (0.21, 0.13),
            (0.75, 0.064),
            (0.84, 0.14),
            (0.93, 0.06),
            (1.9, 0.032),
            (1.94, 0.22),
            (2.02, 0.35),
        ],
        BRASS,
        32,
        0.035,
    )
    for i in range(10):
        a = tau * i / 10

        def radial(r, z, angle=a):
            return (r * cos(angle), r * sin(angle), z)

        m.rail(
            [
                radial(r, z)
                for r, z in [
                    (0.15, -0.1),
                    (0.37, -0.16),
                    (0.54, -0.24),
                    (0.76, -0.25),
                    (0.9, -0.19),
                    (0.98, -0.08),
                    (0.99, 0.04),
                ]
            ],
            0.032,
            GOLD,
        )
        m.rail(
            [
                radial(0.15 + 0.83 * t, 0.89 - 1.48 * t + 0.61 * t * t)
                for t in [j / 10 for j in range(11)]
            ],
            0.014,
            GOLD,
            6,
        )
        p = radial(0.99, 0)
        m.turn(
            p, [(-0.03, 0.06), (0.04, 0.14), (0.07, 0.14), (0.09, 0.065), (0.17, 0.055)], BRASS, 16
        )
        m.turn(p, [(0.15, 0.041), (0.36, 0.04)], CREAM, 10)
        m.turn(p, [(0.36, 0.018), (0.4, 0.042), (0.5, 0.004)], LIGHT, 8)
        m.turn(
            radial(0.75, -0.26),
            [(-0.25, 0.006), (-0.17, 0.056), (-0.03, 0.018), (0, 0.022)],
            CREAM,
            6,
        )
        m.rail(
            [radial(0.76, -0.24 - 0.13 * sin(pi * k / 10), a + tau * k / 100) for k in range(11)],
            0.013,
            GOLD,
            5,
        )
    m.turn((0, 0, 0), [(-0.45, 0.12), (-0.39, 0.25), (-0.29, 0.32)], LIGHT, 24)


def drapes(m):
    m.rail([(-1.03, -0.23, 5.47), (1.03, -0.23, 5.47)], 0.044, BRASS)
    for s in (-1, 1):
        prev = None
        border = []
        for i in range(29):
            t = i / 28
            pinch = sin(pi * t) ** 2
            w = 0.39 - 0.28 * pinch + 0.26 * t**4
            ring = []
            for j in range(25):
                u = j / 24
                fold = cos(u * tau * 4)
                p = (
                    s * (0.93 - u * w - 0.06 * pinch),
                    -0.235 - 0.08 * fold * (1 - 0.65 * pinch) - 0.07 * t,
                    1.54 + 3.9 * t + 0.05 * fold * (1 - t) ** 8,
                )
                ring.append(m.point(p, WINE, 0.66 + 0.34 * fold))
                if j == 24:
                    border.append(p)
            if prev:
                m.strip(prev, ring, WINE, False)
            prev = ring
        m.rail(border, 0.014, GOLD, 5)
        m.turn((s * 0.816, -0.27, 3.43), [(0, 0.115), (0.032, 0.12), (0.105, 0.117)], GOLD, 12)
        m.turn(
            (s * 0.78, -0.39, 3.5),
            [(-0.36, 0.05), (-0.2, 0.023), (-0.17, 0.046), (-0.13, 0.02), (0, 0.012)],
            BRASS,
            10,
        )
    prev = None
    for j in range(41):
        x = j / 20 - 1
        z = 5.02 + 0.4 * x * x
        ring = [
            m.point(
                (x * 0.92, -0.46 - 0.052 * cos(i * pi / 2), z + (5.51 - z) * i / 8),
                WINE,
                0.75 + 0.45 * cos(i * pi / 2),
            )
            for i in range(9)
        ]
        if prev:
            m.strip(prev, ring, WINE, False)
        prev = ring
    m.rail(
        [(x * 0.92, -0.52, 5.02 + 0.4 * x * x) for x in [j / 20 - 1 for j in range(41)]],
        0.026,
        GOLD,
    )


def leg(m, x, y, height):
    m.turn(
        (x, y, 0),
        [
            (t * height, r)
            for t, r in [
                (0, 0.063),
                (0.06, 0.071),
                (0.14, 0.042),
                (0.43, 0.035),
                (0.61, 0.07),
                (0.72, 0.049),
                (0.82, 0.081),
                (1, 0.075),
            ]
        ],
        OAK,
        12,
    )
    for t in (0.06, 0.73):
        m.turn((x, y, t * height), [(0, 0.068), (0.024, 0.07)], BRASS, 12)


def console(m):
    for x in (-1.28, 1.28):
        for y in (-0.25, 0.25):
            leg(m, x, y, 0.64)
    for z, w, d, h, c in [
        (0.584, 2.81, 0.67, 0.13, EBONY),
        (0.646, 2.94, 0.76, 0.032, BRASS),
        (0.692, 3, 0.81, 0.07, OAK),
        (0.736, 3.03, 0.84, 0.032, GOLD),
        (0.758, 2.96, 0.77, 0.02, "763652"),
    ]:
        m.panel((0, 0, z), w, d, h, c)
    for i in (-1, 0, 1):
        m.panel((0.9 * i, -0.345, 0.584), 0.84, 0.045, 0.102, OAK)
        m.rail([(0.9 * i, -0.35, 0.588), (0.9 * i, -0.4, 0.588)], 0.032, GOLD)


def chair(m, color):
    for x in (-0.33, 0.33):
        for y in (-0.29, 0.29):
            leg(m, x, y, 0.44)
        m.rail([(x, 0.32, 0.38), (x, 0.36, 0.86), (x * 0.88, 0.4, 1.28)], 0.046, OAK)
    m.panel((0, 0, 0.44), 0.84, 0.76, 0.12, OAK)
    m.panel((0, 0, 0.531), 0.8, 0.74, 0.111, color, 0.025)
    for r, c, y in [(0.062, OAK, 0.38), (0.017, GOLD, 0.327), (0.017, GOLD, 0.433)]:
        m.rail(
            [(0.368 * cos(j * pi / 20), y, 1.06 + 0.436 * sin(j * pi / 20)) for j in range(41)],
            r,
            c,
        )
    for s in (-1, 1):
        prev = None
        for i, f in enumerate((1, 0.79, 0.45, 0.01)):
            ring = [
                m.point(
                    (
                        0.35 * f * cos(j * pi / 16),
                        0.38 + s * (0.038 + 0.061 * (1 - f * f)),
                        1.06 + 0.421 * f * sin(j * pi / 16),
                    ),
                    color,
                    1.12 - 0.37 * f,
                )
                for j in range(32)
            ]
            if i:
                m.strip(prev, ring, color)
            prev = ring
        m.face(prev, color)


def clock(m):
    m.panel((0, 0, 1.22), 1.07, 0.62, 2.4, OAK, 0.04)
    m.panel((0, -0.315, 0.89), 0.78, 0.055, 1.18, BRASS)
    m.panel((0, -0.35, 0.89), 0.71, 0.042, 1.11, EBONY)
    for z, w, h, c in [
        (0.08, 1.32, 0.16, EBONY),
        (0.19, 1.21, 0.06, BRASS),
        (1.51, 1.19, 0.09, BRASS),
        (2.45, 1.22, 0.14, EBONY),
        (2.55, 1.32, 0.06, GOLD),
    ]:
        m.panel((0, 0, z), w, 0.77, h, c)
    for side in (-1, 1):
        leg(m, side * 0.48, -0.33, 1.52)
        m.turn((side * 0.51, 0, 2.57), [(0, 0.07), (0.09, 0.095), (0.23, 0.01)], BRASS, 12)
    m.rail([(0, -0.4, 1.44), (0, -0.4, 0.6)], 0.021, GOLD)
    for z, r, c in [(0.62, 0.184, GOLD), (1.98, 0.532, BRASS), (1.98, 0.473, CREAM)]:
        y = -0.45 if c == CREAM else -0.406
        m.rail([(0, y + 0.03, z), (0, y - 0.03, z)], r, c, 40)
    for j in range(12):
        a = tau * j / 12
        m.rail([(r * sin(a), -0.49, 1.98 + r * cos(a)) for r in (0.365, 0.435)], 0.016, EBONY, 5)
    for x, z in ((-0.245, 2.12), (0, 2.32)):
        m.rail([(0, -0.509, 1.98), (x, -0.509, z)], 0.021, EBONY)
    m.rail([(0, -0.51, 1.98), (0, -0.555, 1.98)], 0.044, GOLD)


def medallion(m):
    m.turn((0, 0, 0), [(0, 0.6), (0.055, 0.6), (0.08, 0.565), (0.1, 0.555)], BRASS, 32)
    m.turn((0, 0, 0.09), [(0, 0.52), (0.018, 0.51)], "162836", 32)
    for j in range(16):
        a = j * pi / 8
        points = [
            m.point((r * cos(t), r * sin(t), z), GOLD)
            for r, t, z in [
                (0.07, a, 0.117),
                (0.21, a - 0.18, 0.12),
                (0.488 if j % 2 == 0 else 0.32, a, 0.12),
                (0.21, a + 0.18, 0.12),
                (0.21, a, 0.185),
            ]
        ]
        for i in range(4):
            m.face((points[i], points[(i + 1) % 4], points[4]), GOLD)
    m.turn((0, 0, 0.14), [(0, 0.12), (0.045, 0.127), (0.084, 0.077), (0.09, 0.03)], GOLD, 16)


def generate():
    target = Path(__file__).with_name("Cenario.blend")
    if bpy.data.filepath and Path(bpy.data.filepath) == target:
        raise RuntimeError("Generate from a separate Blender session to protect the open scene.")
    window = bpy.context.window
    original = window.scene
    scene = bpy.data.scenes.new("Mansao")
    window.scene = scene
    try:
        OUT.mkdir(exist_ok=True, parents=True)
        mats = [material("Acabamento"), material("Velas", True)]
        pieces = [
            ("relogio", clock, (-5.5, 0, 0)),
            ("fonte", fountain, (-3, 0, 0)),
            ("palmeira", palm, (3, 0, 0)),
            ("lustre", chandelier, (-3, 0, 3.6)),
            ("cortina", drapes, (0, 1.2, 0)),
            ("aparador", console, (0, -1, 0)),
            ("cadeira_marfim", lambda m: chair(m, STONE), (2, -1, 0)),
            ("cadeira_vinho", lambda m: chair(m, WINE), (4, -1, 0)),
            ("rosa_dos_ventos", medallion, (0, -2.2, 0)),
        ]
        for name, build, position in pieces:
            m = Piece()
            build(m)
            obj = m.mesh(scene, name, mats)
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            assert not obj.data.validate()
            result = bpy.ops.export_scene.gltf(
                filepath=str(OUT / (name + ".glb")),
                use_selection=True,
                use_active_scene=True,
                export_animations=False,
                export_vertex_color="MATERIAL",
            )
            assert "FINISHED" in result
            print(name, len(obj.data.loop_triangles))
            obj.select_set(False)
            obj.location = position
        bpy.context.view_layer.update()
        bpy.data.libraries.write(str(target), {scene}, compress=True)
    finally:
        window.scene = original
        for obj in list(scene.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.scenes.remove(scene)


if __name__ == "__main__":
    generate()
