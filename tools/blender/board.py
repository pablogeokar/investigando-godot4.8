"""Run in Blender from another scene. Export the board fittings and editable master."""

import sys
from math import cos, pi, sin, tau
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
try:
    from scenery import BRASS, CREAM, EBONY, GOLD, OAK, ROOT, Piece, material
finally:
    sys.path.pop(0)

OUT = ROOT / "assets/models/board"
INK = "102832"
HONEY = "d39b51"


def outline(m, x, y, z, w, h, r, depth, color):
    # Rounded shoulders with a second, narrower lip on the top face.
    prev = None
    for level, inset, tone in [
        (0, 0, 0.56),
        (depth * 0.64, 0, 0.92),
        (depth, min(0.04, depth * 0.45), 1),
    ]:
        ring = []
        for i, (u, v) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)]):
            for j in range(6):
                a = (i + j / 5) * pi / 2
                ring.append(
                    m.point(
                        (
                            x + u * (w / 2 - r) + (r - inset) * cos(a),
                            y + v * (h / 2 - r) + (r - inset) * sin(a),
                            z + level,
                        ),
                        color,
                        tone,
                    )
                )
        if prev:
            m.strip(prev, ring, color)
        else:
            m.face(ring[::-1], color)
        prev = ring
    m.face(prev, color)


def gem(m, x, y, z, r, c):
    m.turn((x, y, z), [(0, r), (0.28 * r, r), (0.65 * r, 0.66 * r), (0.78 * r, 0.25 * r)], c, 12)


def plaque(m):
    for z, w, h, c in [
        (-0.11, 4, 0.72, EBONY),
        (-0.06, 3.97, 0.68, HONEY),
        (-0.021, 3.88, 0.6, EBONY),
        (0.004, 3.82, 0.54, "ffda92"),
    ]:
        outline(m, 0, 0, z, w, h, 0.26, 0.052 if z < -0.03 else 0.03, c)
    for s in [-1, 1]:
        gem(m, s * 1.81, 0, 0.036, 0.068, BRASS)
        gem(m, s * 1.81, 0, 0.062, 0.035, CREAM)


def leaf(m, x, y, z, a, length, w):
    def p(u, v, h, t):
        return m.point((x + u * cos(a) - v * sin(a), y + u * sin(a) + v * cos(a), z + h), GOLD, t)

    prev = None
    for i in range(9):
        t = i / 8
        r = w * (0.01 + sin(pi * t) ** 0.8)
        row = [
            p(length * t, v * r, 0.45 * r * (1 - abs(v)), b)
            for v, b in [(1, 0.58), (0, 1), (-1, 0.71)]
        ]
        if prev:
            m.strip(prev, row, GOLD, False)
        prev = row


def frame(m):
    outline(m, 0, 15.44, -0.05, 11.26, 1.78, 0.81, 0.26, EBONY)
    outline(m, 0, 15.44, 0.2, 11.16, 1.7, 0.8, 0.08, HONEY)
    outline(m, 0, 15.44, 0.274, 10.95, 1.51, 0.72, 0.05, INK)
    for s in [-1, 1]:
        gem(m, 5.02 * s, 15.44, 0.32, 0.26, BRASS)
        gem(m, 5.02 * s, 15.44, 0.44, 0.15, GOLD)
        for t in [-1, 1]:
            y = 15.43 * t
            outline(m, 15.04 * s, 15.54 * t, -0.05, 1.45, 1.93, 0.39, 0.14, BRASS)
            outline(m, 15.04 * s, 15.54 * t, 0.083, 1.32, 1.79, 0.34, 0.06, INK)
            for b in [-1, 1]:
                gem(m, 15.04 * s, 15.54 * t + b * 0.73, 0.14, 0.079, GOLD)
            # Chased scrolls flank the title and envelope.
            for b in [-1, 1]:
                m.rail(
                    [
                        (s * (6.42 + i * 0.12), y + b * (0.28 + 0.17 * cos(i * pi / 15)), 0.012)
                        for i in range(61)
                    ],
                    0.032,
                    HONEY,
                    6,
                )
                for j in range(3):
                    x = 7.55 + 2.4 * j
                    path = []
                    for i in range(28):
                        a = i * 0.27
                        r = 0.39 - i * 0.011
                        path.append((s * (x + r * sin(a)), y + b * (0.295 + r * cos(a)), 0.024))
                    m.rail(path, 0.034, GOLD, 6)
                    gem(m, *path[-1], 0.064, GOLD)
                    for k in range(3):
                        leaf(
                            m,
                            s * (x + 0.53),
                            y + b * 0.09,
                            0.026,
                            (pi if s < 0 else 0) + s * b * (0.08 + k * 0.33),
                            0.77 - k * 0.085,
                            0.085,
                        )
            for j in range(4):
                gem(m, s * (6.35 + j * 2.4), y, 0.012, 0.114, HONEY)
        for b in [-1, 1]:
            m.rail(
                [
                    (s * (15.02 + b * (0.16 + 0.09 * cos(i * pi / 8))), i * 0.25 - 14.5, -0.01)
                    for i in range(117)
                ],
                0.03,
                HONEY,
                6,
            )
        for j in range(-3, 4):
            y = j * 4
            gem(m, s * 15.02, y, 0.008, 0.132, GOLD)
            for b in [-1, 1]:
                leaf(m, s * 15.02, y + b * 0.15, 0.009, b * pi / 2, 0.68, 0.094)


def column(m):
    m.panel((0, 0, 0.105), 0.68, 0.68, 0.21, EBONY, 0.055)
    m.turn((0, 0, 0), [(0.2, 0.33), (0.26, 0.33), (0.31, 0.24), (0.39, 0.21)], HONEY)
    m.turn((0, 0, 0), [(0.37, 0.21), (0.5, 0.19), (2.15, 0.16), (2.24, 0.19)], CREAM, 48, 0.085)
    m.turn(
        (0, 0, 0),
        [(2.2, 0.21), (2.27, 0.22), (2.34, 0.18), (2.49, 0.31), (2.54, 0.31)],
        HONEY,
        36,
        0.06,
    )
    m.panel((0, 0, 2.58), 0.63, 0.63, 0.114, EBONY, 0.035)
    gem(m, 0, 0, 2.63, 0.24, GOLD)


def barrel(m):
    profile = [(0, 0.38), (0.22, 0.43), (0.55, 0.467), (0.9, 0.438), (1.14, 0.39)]
    m.turn((0, 0, 0), profile, OAK, 20)
    for i in range(20):
        a = i * tau / 20
        m.rail([(r * cos(a), r * sin(a), z) for z, r in profile], 0.011, EBONY, 4)
    for z, r in [(0.08, 0.412), (0.32, 0.461), (0.82, 0.462), (1.064, 0.422)]:
        m.turn((0, 0, z), [(0, r - 0.012), (0.01, r), (0.062, r), (0.073, r - 0.012)], INK, 20)
    m.turn(
        (0, 0, 1.14), [(0, 0.394), (0.03, 0.39), (0.03, 0.34), (0.011, 0.34)], BRASS, 24, caps=False
    )
    m.turn((0, 0, 1.14), [(0, 0.34), (0.012, 0.34)], "a76533", 24)
    for i in [-2, -1, 0, 1, 2]:
        x = i * 0.123
        y = (0.34**2 - x * x) ** 0.5
        m.rail([(x, -y, 1.153), (x, y, 1.153)], 0.008, EBONY, 4)
    gem(m, 0.175, 0.08, 1.154, 0.054, EBONY)


def lamp(m):
    m.turn(
        (0, 0, 0),
        [(0, 0.25), (0.05, 0.25), (0.12, 0.12), (0.15, 0.07), (0.42, 0.043), (0.5, 0.13)],
        HONEY,
    )
    m.turn(
        (0, 0, 0), [(0.41, 0.33), (0.48, 0.325), (0.71, 0.192), (0.74, 0.148)], "14604a", 48, 0.056
    )
    for z, r in [(0.41, 0.345), (0.727, 0.18)]:
        m.turn((0, 0, z), [(0, r), (0.033, r)], GOLD)
    gem(m, 0, 0, 0.759, 0.072, HONEY)


def stairs(m):
    for side in (-1, 1):
        rail = []
        for i in range(10):
            x = side * (2.55 - 0.018 * i * i)
            y = 0.52 + i * 0.28
            z = 0.15 * (i + 1)
            m.panel((x, y, z / 2), 1.41, 0.33, z, OAK)
            m.panel((x, y, z), 1.48, 0.36, 0.054, BRASS)
            m.panel((x, y, z + 0.031), 1.07, 0.37, 0.038, "8f152e")
            m.panel((x, y - 0.179, z - 0.04), 1.07, 0.027, 0.142, "6a0b28")
            for k in [-1, 1]:
                m.panel((x + 0.472 * k, y, z + 0.055), 0.032, 0.36, 0.012, GOLD)
            post = (x + side * 0.61, y, z)
            m.turn(
                post,
                [
                    (0, 0.073),
                    (0.11, 0.073),
                    (0.14, 0.044),
                    (0.3, 0.032),
                    (0.37, 0.065),
                    (0.44, 0.037),
                    (0.55, 0.051),
                    (0.59, 0.074),
                ],
                HONEY,
                10,
            )
            rail.append((post[0], y, z + 0.59))
        m.rail(rail, 0.077, OAK)
        for x, y, z in (rail[0], rail[-1]):
            gem(m, x, y, z, 0.118, GOLD)
    m.panel((0, 2.87, 0.75), 2.4, 0.81, 1.5, EBONY)
    m.panel((0, 2.87, 1.5), 2.4, 0.84, 0.05, HONEY)
    for i in [-1, 0, 1]:
        m.panel((i * 0.55, 2.45, 0.78), 0.515, 0.069, 1.21, BRASS)
        m.panel((i * 0.55, 2.41, 0.78), 0.452, 0.045, 1.14, OAK)
        m.panel((i * 0.55, 2.38, 0.78), 0.36, 0.041, 1.015, EBONY)
        gem(m, i * 0.55, 2.33, 1.2, 0.057, GOLD)


def range_hood(m):
    copper = "ae4f23"
    m.panel((0, 0, 0.7), 2.51, 1.13, 1.4, INK, 0.06)
    for i in [-1, 1]:
        m.panel((i * 0.6, -0.57, 0.63), 1.12, 0.07, 0.91, BRASS)
        m.panel((i * 0.6, -0.616, 0.63), 1, 0.08, 0.8, EBONY)
        m.rail([(i * 0.6 - 0.36, -0.7, 0.91), (i * 0.6 + 0.36, -0.7, 0.91)], 0.04, GOLD)
        for y in [-0.31, 0.21]:
            m.turn((i * 0.63, y, 1.4), [(0, 0.325), (0.06, 0.325), (0.07, 0.28)], EBONY)
    for i in range(-2, 3):
        x = i * 0.52
        m.rail([(x, -0.55, 2.39), (x, -0.55, 2.1)], 0.029, BRASS)
        m.turn((x, -0.56, 1.8), [(0, 0.14), (0.042, 0.2), (0.28, 0.215), (0.31, 0.22)], copper)
        m.turn((x, -0.56, 2.11), [(0, 0.227), (0.026, 0.225), (0.074, 0.074)], GOLD)
    m.panel((0, 0, 2.38), 2.85, 1.45, 0.17, BRASS, 0.04)
    for j in range(7):
        m.panel(
            (0, 0.046 * j, 2.48 + 0.08 * j), 2.8 - 0.214 * j, 1.4 - 0.114 * j, 0.091, copper, 0.024
        )
    m.panel((0, 0.28, 3.04), 1.62, 0.77, 0.093, GOLD)


def preview(scene, mats, images):
    """Match the game layout without baking gameplay objects into the GLBs."""
    import json

    layout = json.loads((ROOT / "data/board/board_layout.json").read_text())
    occupied = set()
    sockets = Piece()
    for room in layout["rooms"]:
        b = room["bounds"]
        x, z = b["x0"], b["z0"]
        w, d = b["x1"] - x + 1, b["z1"] - z + 1
        occupied.update((i, j) for i in range(x, x + w) for j in range(z, z + d))
        center = (x + w / 2 - 14, 14 - z - d / 2)
        sockets.panel((*center, -0.026), w, d, 0.072, BRASS)
        sockets.panel((*center, 0.012), w - 0.17, d - 0.17, 0.045, INK)
    sockets.mesh(scene, "Encaixes", mats)
    for name, filename in [("Base", "wood_table_001"), ("Piso", "marble_01")]:
        piece = Piece()
        if name == "Base":
            piece.panel((0, 0, -0.33), 31.6, 33.2, 0.54, OAK, 0.08)
        else:
            for x in range(layout["grid_width"]):
                for z in range(layout["grid_height"]):
                    if (x, z) not in occupied:
                        piece.panel((x - 13.5, 13.5 - z, -0.04), 0.982, 0.982, 0.08, CREAM, 0.016)
        mat = bpy.data.materials.new(name)
        mats.append(mat)
        nodes = mat.node_tree.nodes
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(
            str(ROOT / f"assets/textures/board/{filename}.jpg"), check_existing=False
        )
        images.append(tex.image)
        tex.image.pack()
        shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        mat.node_tree.links.new(tex.outputs[0], shader.inputs[0])
        obj = piece.mesh(scene, name, [mat])
        uv = obj.data.uv_layers.new()
        for loop in obj.data.loops:
            x, y, _ = obj.data.vertices[loop.vertex_index].co
            if name == "Base":
                coords = (y / 4, x / 8)
            else:
                coords = (0.18 + (x % 1 - 0.5) * 0.185, 0.104 + (y % 1 - 0.5) * 0.185)
            uv.data[loop.index].uv = coords


def generate():
    target = HERE / "Tabuleiro.blend"
    if Path(bpy.data.filepath) == target:
        raise RuntimeError("Open a separate file before generating.")
    window = bpy.context.window
    original = window.scene
    scene = bpy.data.scenes.new("Tabuleiro")
    window.scene = scene
    images = []
    mats = []
    try:
        OUT.mkdir(exist_ok=True, parents=True)
        mats = [material("Marchetaria")]
        for name, build, pos in [
            ("moldura", frame, (0, 0, 0)),
            ("placa", plaque, (0, -4, 0)),
            ("escada", stairs, (0, -0.5, 0.04)),
            ("fogao", range_hood, (10, -8.15, 0.04)),
            ("coluna", column, (-3.45, -3, 0.04)),
            ("barril", barrel, (10, -2, 0.04)),
            ("luminaria", lamp, (0, -11, 0.04)),
            ("ladrilho", lambda m: m.panel((0, 0, 0), 1, 1, 1, CREAM, 0.019), (0, -1, 0.5)),
        ]:
            m = Piece()
            build(m)
            obj = m.mesh(scene, name, mats)
            if name == "ladrilho":
                for face in obj.data.polygons:
                    face.use_smooth = False
                obj.data.color_attributes.remove(obj.data.color_attributes["patina"])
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
            obj.location = pos
            if name == "ladrilho":
                obj.hide_render = True
                obj.hide_set(True)
        preview(scene, mats, images)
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
        for image in images:
            bpy.data.images.remove(image)


if __name__ == "__main__":
    generate()
