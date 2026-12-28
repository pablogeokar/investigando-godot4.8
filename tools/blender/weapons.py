"""Build the eight card props in a temporary scene, leaving the open file untouched."""

import sys
from math import cos, pi, sin, tau
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
try:
    from scenery import LIGHT, ROOT, Piece, material
finally:
    sys.path.pop(0)

GOLD = "e5af54"
BRASS = "98602a"
STEEL = "899098"
EDGE = "d5dbe0"
IRON = "454956"
DARK = "18141a"
WOOD = "73331b"
BROWN = "361a12"
IVORY = "ffdfa1"


class Prop(Piece):
    def __init__(self):
        super().__init__()
        self.finish = []

    def face(self, indices, c):
        super().face(indices, c)
        self.finish.append(1 if c == LIGHT else 2 if c in [GOLD, BRASS, STEEL, EDGE, IRON] else 0)

    def point(self, p, c, shade=1):
        x, y, z = p
        if c in [WOOD, BROWN]:
            shade *= (
                0.93
                + 0.21 * sin(0.53 * x + 0.28 * z + 3 * sin(0.1 * z + 0.05 * y))
                + 0.09 * cos(0.8 * z + 0.2 * y)
            )
        return super().point(p, c, shade)

    def lathe(self, profile, c, y=0, z=0, n=24):
        start = len(self.xyz)
        self.turn((0, 0, 0), profile, c, n)
        for i in range(start, len(self.xyz)):
            u, v, t = self.xyz[i]
            self.xyz[i] = (t, y + u, z + v)

    def front(self, x, z, y, r, c):
        start = len(self.xyz)
        self.turn((0, 0, 0), [(0, r), (3, r), (5, r * 0.74)], c, 16)
        for i in range(start, len(self.xyz)):
            u, v, t = self.xyz[i]
            self.xyz[i] = (x + u, y - t, z + v)

    def silhouette(self, path, depth, c, y=0):
        if sum(x * v - z * u for (x, z), (u, v) in zip(path, path[1:] + path[:1])) < 0:
            path = path[::-1]
        a = [self.point((x, y + depth, z), c, 0.72) for x, z in path]
        b = [self.point((x, y - depth, z), c) for x, z in path]
        self.face(a[::-1], c)
        self.strip(a, b, c)
        self.face(b, c)
        self.rail([(x, y - depth, z) for x, z in path + [path[0]]], min(3, depth * 0.6), c, 6)

    def display(self, angle, tilt, anchors):
        """Cradle the inclined props above a walnut base on the room console."""
        self.pose(angle, tilt)
        floor = min(z for x, y, z in self.xyz) - 32
        rot = Matrix.Rotation(-tilt, 3, "X") @ Matrix.Rotation(-angle, 3, "Y")
        points = [rot @ Vector((x, 0, z)) for x, z in anchors]
        cx = sum(p.x for p in points) / 2
        cy = sum(p.y for p in points) / 2
        width = points[1].x - points[0].x + 145
        for z, w, d, h, c in [
            (8, width, 242, 16, BROWN),
            (17, width - 10, 230, 5, GOLD),
            (23, width - 22, 219, 9, WOOD),
        ]:
            self.panel((cx, cy, floor + z), w, d, h, c, 8)
        for x, y, z in points:
            self.turn(
                (x, y, floor), [(26, 23), (33, 23), (42, 13), (48, 9), (z - floor, 8)], BRASS, 16
            )
            self.turn((x, y, floor + 35), [(0, 17), (6, 17)], GOLD, 16)

    def pose(self, a, tilt=0):
        rot = Matrix.Rotation(-tilt, 3, "X") @ Matrix.Rotation(-a, 3, "Y")
        self.xyz = [tuple(rot @ Vector(p)) for p in self.xyz]


def pipe(m):
    m.turn(
        (-131, 0, 0),
        [
            (0, 42),
            (9, 66),
            (33, 90),
            (70, 105),
            (113, 109),
            (164, 104),
            (212, 94),
            (222, 90),
            (225, 68),
            (214, 62),
            (142, 50),
        ],
        WOOD,
        48,
    )
    m.turn((-131, 0, 0), [(210, 67), (223, 67), (222, 61), (200, 54)], DARK, 40)

    def stem(x, z, r, c, x2, z2, r2):
        prev = None
        for j in range(13):
            t = j / 12
            ring = [
                m.point(
                    (
                        x * (1 - t) + x2 * t,
                        (r * (1 - t) + r2 * t) * cos(i * tau / 24),
                        z * (1 - t) + z2 * t + (r * (1 - t) + r2 * t) * sin(i * tau / 24),
                    ),
                    c,
                )
                for i in range(24)
            ]
            if prev:
                m.strip(prev, ring, c)
            prev = ring

    stem(-116, 77, 73, WOOD, -25, 86, 74)
    stem(-25, 86, 74, WOOD, 54, 189, 60)
    m.rail([(40, 0, 170), (70, 0, 215)], 52, GOLD, 32)
    for x, z in [(42, 174), (64, 208)]:
        m.rail([(x, 0, z), (x + 3, 0, z + 5)], 55, BRASS, 32)
    m.rail([(70, 0, 215), (90, 0, 252)], 46, DARK, 24)
    m.rail(
        [(86 + 199 * t, 0, 244 + 282 * t - 139 * t * t) for t in [i / 30 for i in range(31)]],
        28,
        DARK,
        24,
    )
    m.lathe([(256, 27), (279, 31), (294, 26)], DARK, z=387)
    m.turn((-131, 0, 0), [(217, 93), (222, 92), (226, 88), (226, 68)], "b76c34", 48, caps=False)
    m.pose(0, -0.14)


def candle(m):
    m.turn(
        (0, 0, 0),
        [
            (0, 108),
            (7, 114),
            (17, 112),
            (23, 105),
            (28, 105),
            (38, 93),
            (43, 89),
            (48, 88),
            (53, 75),
            (69, 57),
            (92, 40),
            (104, 39),
            (111, 44),
            (119, 41),
            (127, 26),
            (142, 22),
            (149, 32),
            (164, 38),
            (183, 38),
            (211, 29),
            (244, 22),
            (267, 23),
            (276, 32),
            (284, 29),
            (290, 26),
            (306, 46),
            (311, 46),
            (321, 30),
            (331, 21),
            (340, 26),
            (350, 22),
            (361, 33),
            (366, 42),
            (374, 41),
            (380, 33),
            (396, 33),
            (425, 48),
            (431, 59),
            (439, 59),
            (442, 42),
        ],
        GOLD,
        48,
    )
    for h, r in [
        (13, 112),
        (41, 92),
        (106, 43),
        (154, 36),
        (278, 32),
        (310, 47),
        (370, 42),
        (432, 59),
    ]:
        m.turn((0, 0, h), [(0, r), (4, r + 1)], BRASS, 40)
    for j in range(22):
        a = j * tau / 22
        m.rail(
            [
                (
                    (107 - t * 13) * cos(a + 0.19 * t),
                    (107 - t * 13) * sin(a + 0.19 * t),
                    24 + 15 * t + 4 * sin(pi * t),
                )
                for t in [0, 0.25, 0.5, 0.75, 1]
            ],
            2.7,
            BRASS,
            5,
        )
    for i in range(12):
        a = i * tau / 12
        m.rail(
            [(r * cos(a), r * sin(a), h) for r, h in [(37, 165), (39, 181), (31, 207)]], 3, BRASS, 6
        )
    m.turn((0, 0, 438), [(0, 36), (16, 31), (123, 30), (133, 33), (140, 29), (135, 17)], IVORY, 32)
    for a, h in [(0, 68), (2, 43), (3.8, 64), (4.9, 30), (5.6, 46)]:
        m.rail(
            [(r * cos(a), r * sin(a), v) for r, v in [(29, 570), (31, 559), (32, 575 - h)]],
            5,
            IVORY,
        )
    for a, drop in [(-2.4, 27), (-1.4, 18), (-0.46, 34)]:
        m.rail(
            [
                (r * cos(a), r * sin(a), h)
                for r, h in [(29, 448), (52, 444), (58, 439), (60, 439 - drop)]
            ],
            5,
            IVORY,
        )
    m.rail([(0, 0, 574), (3, 0, 598)], 3, DARK)
    m.turn((0, 0, 586), [(0, 3), (12, 12), (23, 13), (46, 7), (73, 0.7)], LIGHT, 16)
    for i, (x, y, z) in enumerate(m.xyz):
        if z > 603:
            m.xyz[i] = (x + 7 * sin((z - 603) * 0.09), y, z)


def blades(m, dagger):
    m.lathe(
        [(79, 28), (95, 34), (120, 28), (155, 30), (195, 34), (232, 27), (266, 31)],
        BROWN if dagger else WOOD,
        n=36,
    )
    m.lathe([(60, 34), (68, 39), (74, 37), (92, 34), (98, 36), (104, 30)], GOLD)
    m.lathe(
        [(243, 31), (250, 35), (257, 32), (271, 39), (282, 43), (290, 39), (299, 22), (308, 10)],
        GOLD,
    )
    for x, r in [(82, 36), (93, 36), (250, 36), (280, 43)]:
        m.lathe([(x, r), (x + 4, r)], BRASS)
    if dagger:
        m.rail(
            [
                (
                    105 + 144 * t,
                    (31 - 3 * cos(t * tau)) * cos(t * 7 * pi),
                    (31 - 3 * cos(t * tau)) * sin(t * 7 * pi),
                )
                for t in [i / 100 for i in range(101)]
            ],
            3,
            GOLD,
            6,
        )
        path = [(60 + 24 * t**3 - 7 * t, 0, 93 * t) for t in [i / 16 for i in range(-16, 17)]]
        sections = [
            (-342, 0, 0.7),
            (-271, 0, 17),
            (-178, 0, 29),
            (-4, 0, 33),
            (15, 0, 44),
            (34, 0, 33),
            (57, 0, 31),
        ]
    else:
        m.front(183, 0, -33, 9, GOLD)
        path = [(60 - 9 * t * t, 0, 62 * t) for t in [i / 10 for i in range(-10, 11)]]
        sections = [
            (-337, 45, 0.7),
            (-298, 28, 19),
            (-238, 11, 36),
            (-167, 2, 45),
            (-73, 0, 47),
            (20, 0, 47),
            (30, 7, 39),
            (57, 7, 39),
        ]
    m.rail(path, 13, GOLD, 16)
    for x, y, z in [path[0], path[-1]]:
        m.front(x, z, -9, 15, GOLD)
    m.front(60, 0, -10, 20, BRASS)
    m.front(60, 0, -15, 13, GOLD)
    prev = None
    for x, z, r in sections:
        ring = []
        for h, d, c in [
            (1, 0, EDGE),
            (0.62, -0.23, STEEL),
            (0, -0.39, EDGE),
            (-0.64, -0.24, STEEL),
            (-1, 0, EDGE),
            (0, 0.36, STEEL),
        ]:
            ring.append(m.point((x, d * r, z + h * r), c))
        if prev:
            m.strip(prev, ring, STEEL)
        prev = ring
    for i in range(14):
        x = -12 - i * 12
        z = 8 if dagger else 23
        m.rail([(x - 10, -11, z), (x - 5, -14, z + 4), (x, -12, z)], 1.4, IRON, 5)
    m.display(0.74 if dagger else 0.64, 0.53, [(-145, 0), (160, 0)])


def wrench(m):
    m.silhouette(
        [
            (-263, -36),
            (75, -36),
            (126, -91),
            (188, -86),
            (186, 32),
            (143, 71),
            (112, 61),
            (79, 37),
            (-263, 37),
        ],
        21,
        STEEL,
    )
    for i in range(32):
        a = i * tau / 32
        b = (i + 1) * tau / 32

        def rim(t, y, r):
            return (-280 + r * cos(t), y, r * sin(t))

        for u, v in [
            ((-21, 20), (-21, 41)),
            ((-21, 41), (21, 41)),
            ((21, 41), (21, 20)),
            ((21, 20), (-21, 20)),
        ]:
            m.face(
                [
                    m.point(rim(a, *u), STEEL),
                    m.point(rim(a, *v), STEEL),
                    m.point(rim(b, *v), STEEL),
                    m.point(rim(b, *u), STEEL),
                ],
                STEEL,
            )
    for x, u in [(-231, -42), (-19, 104)]:
        m.silhouette(
            [
                (x, -20),
                (u, -20),
                (u + 7, -12),
                (u + 7, 13),
                (u, 21),
                (x, 21),
                (x - 8, 13),
                (x - 8, -12),
            ],
            2,
            IRON,
            -22,
        )
    m.silhouette(
        [
            (29, -67),
            (34, -99),
            (250, -99),
            (280, -90),
            (303, -66),
            (309, -32),
            (299, 24),
            (268, 44),
            (268, -29),
            (258, -55),
            (221, -67),
        ],
        17,
        IRON,
    )
    m.silhouette([(161, -54), (188, -34), (201, 64), (177, 88), (151, 61)], 24, STEEL)
    for i in range(9):
        z = -31 + 9 * i
        m.silhouette([(268, z), (259, z + 4), (268, z + 9)], 16, STEEL)
    for x in range(38, 114, 9):
        m.panel((x, 0, -102), 5, 34, 11, STEEL)
    m.lathe([(74, 24), (119, 24)], IRON, z=-71)
    for x in range(76, 116, 8):
        m.lathe([(x, 26), (x + 4, 27)], STEEL, z=-71)
    m.front(147, 22, -23, 12, EDGE)
    m.display(1.02, 0.56, [(-142, 0), (142, 0)])


def revolver(m):
    m.silhouette(
        [
            (-294, -170),
            (-271, -67),
            (-248, 6),
            (-258, 67),
            (-202, 91),
            (-176, 139),
            (-165, 179),
            (48, 172),
            (56, 70),
            (24, 41),
            (-98, 30),
            (-167, -6),
            (-199, -79),
            (-203, -173),
        ],
        31,
        IRON,
    )
    m.silhouette(
        [
            (-303, -172),
            (-287, -80),
            (-250, 10),
            (-255, 52),
            (-214, 54),
            (-176, 29),
            (-164, -3),
            (-202, -80),
            (-196, -174),
            (-237, -183),
        ],
        39,
        WOOD,
    )
    m.front(-236, -93, -39, 9, STEEL)
    m.silhouette(
        [(-216, 95), (-248, 136), (-260, 137), (-242, 150), (-209, 144), (-188, 123)], 13, STEEL
    )
    m.lathe([(16, 45), (77, 45), (82, 36), (300, 36), (309, 32), (309, 21), (295, 21)], IRON, z=133)
    m.lathe([(72, 17), (213, 17), (229, 13)], IRON, z=83)
    m.silhouette([(223, 166), (266, 188), (291, 186), (296, 166)], 8, IRON)
    m.lathe([(-153, 50), (-147, 62), (-135, 65), (-2, 65), (7, 59), (9, 52)], STEEL, z=110, n=36)
    for a in range(6):
        t = a * tau / 6
        m.lathe([(-112, 3), (-97, 12), (-3, 12)], IRON, 57 * cos(t), 110 + 57 * sin(t), 12)
    m.lathe([(-144, 65), (-134, 66)], IRON, z=110)
    for x, z in [(-183, 71), (-112, 28), (8, 64)]:
        m.front(x, z, -31, 8, STEEL)
    m.rail(
        [(-69 + 75 * cos(t * pi), 0, 27 - 73 * sin(t * pi)) for t in [i / 24 for i in range(25)]],
        8,
        IRON,
    )
    m.rail([(-94, 0, 34), (-94, 0, 13), (-83, 0, -4), (-62, 0, -14)], 8, STEEL)
    m.display(0.23, 0.37, [(-228, -97), (131, 111)])


def rope(m):
    def braid(path):
        pts = list(map(Vector, path))
        normal = Vector((0, 0, 1))
        strands = [[], [], []]
        twist = 0
        for i, p in enumerate(pts):
            if i:
                twist += (p - pts[i - 1]).length * 0.049
            axis = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            normal = (normal - axis * axis.dot(normal)).normalized()
            other = axis.cross(normal)
            for k, line in enumerate(strands):
                a = twist + k * tau / 3
                line.append(p + 13 * (normal * cos(a) + other * sin(a)))
        for line, c in zip(strands, ["ba884b", "d3a364", "a5723d"]):
            m.rail(line, 15, c, 7)

    path = []
    for i in range(515):
        t = i / 514
        a = t * 3.04 * tau
        r = 234 - 57 * t
        path.append((r * cos(a), r * sin(a), 27 + 169 * t))
    braid(path)
    braid([(232 + 26 * sin(pi * t), -256 * t, 27) for t in [i / 30 for i in range(31)]])
    braid(
        [
            (132 + 87 * cos(a), 67 + 108 * sin(a), 222 + 59 * sin(a))
            for a in [i * tau / 94 for i in range(95)]
        ]
    )
    braid(
        [
            (150 + 66 * cos(a), -27 + 8 * a, 200 + 65 * sin(a))
            for a in [i * tau / 48 for i in range(97)]
        ]
    )
    for i in range(14):
        a = i * tau / 14
        m.rail(
            [
                (232 + 15 * cos(a), -248, 27 + 15 * sin(a)),
                (232 + 24 * cos(a), -277 - 7 * sin(3 * a), 27 + 23 * sin(a)),
            ],
            4,
            "d2ad76",
            5,
        )


def poison(m):
    amber = "a64c12"
    m.turn(
        (0, 0, 0),
        [
            (0, 89),
            (6, 103),
            (14, 108),
            (24, 110),
            (31, 105),
            (251, 105),
            (272, 102),
            (294, 88),
            (312, 60),
            (321, 48),
            (372, 48),
            (375, 58),
            (389, 58),
            (393, 48),
        ],
        amber,
        48,
    )
    for i, (x, y, z) in enumerate(m.xyz):
        scale = 0.51 + 0.55 * z / 390 + 0.33 * cos(0.05 * x) ** 12
        if z > 250:
            scale *= 1.43
        m.colors[i] = tuple(v * scale for v in m.colors[i][:3]) + (1,)
    for z, r in [(13, 109), (27, 108), (249, 106), (370, 53), (382, 59)]:
        m.turn((0, 0, z), [(0, r), (6, r)], BROWN, 40)
    m.turn((0, 0, 392), [(0, 37), (40, 43), (45, 40)], "b37a41", 32)
    for j in range(17):
        t = j * 2.4
        m.rail(
            [
                (41 * cos(t), 41 * sin(t), 405 + j % 4 * 6),
                (42 * cos(t + 0.06), 42 * sin(t + 0.06), 408 + j % 4 * 6),
            ],
            1.6,
            BROWN,
            5,
        )
    for i in range(3):
        m.rail(
            [
                (50 * cos(t), 50 * sin(t), 331 + 8 * i + 5 * sin(t))
                for t in [j * tau / 36 for j in range(37)]
            ],
            4,
            "d7b673",
        )
    for h in [303, 321]:
        m.rail([(-27, -42, 338), (-58, -48, 327), (-77, -48, h)], 4, "d7b673")
    for a in [-1.12, 1.08]:
        m.rail([(106 * sin(a), -106 * cos(a), z) for z in [64, 161, 244]], 2.2, "e2a257", 6)
    for width, base, height, r, c in [(1, 77, 137, 106, BRASS), (0.95, 82, 127, 107, IVORY)]:
        prev = None
        for z in [base, base + height]:
            ring = [
                m.point((r * sin(t * width), -r * cos(t * width), z + 2 * sin(t * 11)), c)
                for t in [i / 24 for i in range(-24, 25)]
            ]
            if prev:
                m.strip(prev, ring, c, False)
            prev = ring
    m.front(0, 166, -107, 27, BROWN)
    m.panel((0, -109, 143), 30, 6, 17, BROWN)
    for s in [-1, 1]:
        m.front(s * 10, 166, -112, 7, IVORY)
        m.rail([(-38, -106, 145 - 16 * s), (0, -111, 145), (38, -106, 145 + 16 * s)], 3, BROWN)
    m.front(0, 155, -113, 3, IVORY)


def generate():
    target = HERE / "Armas.blend"
    if Path(bpy.data.filepath) == target:
        raise RuntimeError("Run from a different Blender file.")
    out = ROOT / "assets/models/weapons"
    out.mkdir(exist_ok=True, parents=True)
    window = bpy.context.window
    original = window.scene
    scene = bpy.data.scenes.new("Armas")
    window.scene = scene
    mats = []
    try:
        mats = [material("Madeira e fibras"), material("Chama", True), material("Metal polido")]
        metal = next(n for n in mats[2].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        metal.inputs["Metallic"].default_value = 0.48
        metal.inputs["Roughness"].default_value = 0.32
        items = {
            "cachimbo": pipe,
            "castical": candle,
            "chave_inglesa": wrench,
            "corda": rope,
            "faca": lambda m: blades(m, False),
            "punhal": lambda m: blades(m, True),
            "revolver": revolver,
            "veneno": poison,
        }
        for index, (name, build) in enumerate(items.items()):
            m = Prop()
            build(m)
            low = min(z for x, y, z in m.xyz)
            cx = (min(x for x, y, z in m.xyz) + max(x for x, y, z in m.xyz)) / 2
            m.xyz = [((x - cx) * 0.001, y * 0.001, (z - low) * 0.001) for x, y, z in m.xyz]
            obj = m.mesh(scene, name, mats)
            if name in ("faca", "punhal"):
                obj.data.set_sharp_from_angle(angle=0.22)
            if len(obj.data.materials) == 1:
                obj.data.materials.append(mats[1])
            obj.data.materials.append(mats[2])
            for f, idx in zip(obj.data.polygons, m.finish):
                f.material_index = idx
            assert not obj.data.validate(), name
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            result = bpy.ops.export_scene.gltf(
                filepath=str(out / (name + ".glb")),
                use_selection=True,
                use_active_scene=True,
                export_animations=False,
                export_vertex_color="MATERIAL",
            )
            assert "FINISHED" in result
            print(name, len(obj.data.loop_triangles))
            obj.select_set(False)
            obj.location = ((index - 3.5) * 0.78, 0, 0)
        bpy.context.view_layer.update()
        bpy.data.libraries.write(str(target), {scene}, compress=True)
    finally:
        window.scene = original
        for obj in list(scene.objects):
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.meshes.remove(mesh)
        bpy.data.scenes.remove(scene)
        for mat in mats:
            bpy.data.materials.remove(mat)


if __name__ == "__main__":
    generate()
