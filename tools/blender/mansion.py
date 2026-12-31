"""blender -b --factory-startup --python-exit-code 1 -P tools/blender/mansion.py

Build the editable tabletop and export the eleven independent room kits.
Coordinates are in board squares. Blender +Y maps to Godot -Z.

This rebuild replaces Tabuleiro.blend and assets/models/mansion/*.glb. Preserve
manual edits before running it. Each room is exported at its own origin, then
placed on the master board using board_layout.json. Godot supplies the animated
doors, water, plaques and game pieces. Run board.py for the separate frame,
plaque and tile assets when their geometry changes.
"""

import json
import sys
from math import atan2, radians
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Vector

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))

# The build modules live next to this Blender entry point.
import board
import conservatory
import grand_hall
import inlays
import mansion_walls
import miniature_atriums
import miniature_displays
import miniature_rooms
import miniatures
import scenery as sc

OUT = sc.ROOT / "assets/models/mansion"
FONT = Path("/System/Library/Fonts/Supplemental/Georgia Bold.ttf")
TILT = radians(44)
PAPER = "e5c086"


def painted(scene, piece, name, mats):
    rgb = np.asarray(piece.colors)[:, :3]
    # Muted varnish. Piece's palette was designed for brighter toy miniatures.
    luminance = rgb @ np.array([0.28, 0.6, 0.12])
    rgb = (0.87 * rgb + 0.13 * luminance[:, None]) ** 1.41
    piece.colors = np.column_stack((rgb, np.ones(len(rgb))))
    obj = piece.mesh(scene, name, mats)
    if obj.data.validate():
        raise ValueError(f"Invalid mesh: {name}")
    return obj


def surface(name, rgb):
    h, w = rgb.shape[:2]
    image = bpy.data.images.new(name, width=w, height=h, alpha=False)
    image.pixels.foreach_set(np.dstack((rgb, np.ones((h, w)))).astype("f").ravel())
    image.update()
    image.pack()
    return image


def textured(image, roughness=0.81):
    mat = bpy.data.materials.new(image.name)
    nodes = mat.node_tree.nodes
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = roughness
    tex = nodes.new("ShaderNodeTexImage")
    tex.location = (-515, 310)
    tex.image = image
    mat.node_tree.links.new(tex.outputs[0], shader.inputs[0])
    return mat


def plane(scene, name, w, h, z, mat):
    mesh = bpy.data.meshes.new(name)
    coords = [(0, 0), (1, 0), (1, 1), (0, 1)]
    mesh.from_pydata([((u - 0.5) * w, (v - 0.5) * h, z) for u, v in coords], [], [(0, 1, 2, 3)])
    mesh.materials.append(mat)
    uv = mesh.uv_layers.new()
    for i, coord in enumerate(coords):
        uv.data[i].uv = coord
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return obj


def lettering(scene, body, position, width, height, color, angle=0):
    curve = bpy.data.curves.new(body, "FONT")
    if FONT.exists():
        curve.font = bpy.data.fonts.load(str(FONT), check_existing=True)
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.body = body
    curve.resolution_u = 5
    curve.extrude = 0.004
    obj = bpy.data.objects.new(body, curve)
    scene.collection.objects.link(obj)
    curve.materials.append(color)
    bpy.context.view_layer.update()
    curve.size = min(width / obj.dimensions.x, height / obj.dimensions.y)
    obj.rotation_euler.x = angle
    obj.location = position
    return obj


def room_water(scene, name, mats):
    if name == "area_da_piscina":
        u, v = np.meshgrid(np.linspace(0, 1, 256), np.linspace(0, 1, 256))
        u, v = u * 8 + 0.2 * np.cos(v * 35), v * 8 + 0.18 * np.sin(u * 26)
        distance = np.full_like(u, 9)
        second = distance.copy()
        rng = np.random.default_rng(83)
        for i in range(-1, 10):
            for j in range(-1, 10):
                d = np.hypot(u - i - rng.uniform(-0.39, 0.39), v - j - rng.uniform(-0.39, 0.39))
                second = np.minimum(second, np.maximum(d, distance))
                distance = np.minimum(distance, d)
        rgb = inlays.color("4797a4") + 0.32 * np.exp(-14 * (second - distance))[:, :, None]
        water = plane(scene, "Piscina", 3.12, 2.92, 0.074, textured(surface("Reflexos", rgb), 0.23))
        water.location.y = miniature_atriums.POOL_Y
        return [water]
    if name not in ("jardim_de_inverno", "hall_central"):
        return []
    m = sc.Piece()
    hall = name == "hall_central"
    r, h = (0.62, 0.53) if hall else (0.546, 0.51)
    for j in range(3):
        m.turn(
            (0, -1.15 if hall else 0, 0.068 + (0.56 + j * 0.73) * h),
            [(-0.01, (1.58 - j * 0.54) * r), (0, (1.58 - j * 0.54) * r)],
            "508f9a",
            40,
        )
    return [painted(scene, m, "Água da fonte", mats)]


def export_model(path, objects):
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    result = bpy.ops.export_scene.gltf(
        filepath=str(path),
        use_selection=True,
        use_active_scene=True,
        export_animations=False,
        export_vertex_color="MATERIAL",
    )
    if "FINISHED" not in result:
        raise RuntimeError(path)
    for obj in objects:
        obj.select_set(False)


def miniature(scene, room, mats, ink, center, w, h):
    name = room["id"]
    walls = sc.Piece()
    if name == "hall_central":
        grand_hall.build(walls)
    elif name == "jardim_de_inverno":
        conservatory.build(walls)
    else:
        mansion_walls.build(walls, room)
    props = miniature_rooms.assemble(name)
    positions = miniature_displays.anchors(
        room, walls, props, miniature_rooms.SCALE, miniature_rooms.FLOOR
    )
    rgb = inlays.floor(name, w, h, [walls, props])
    walls.panel((0, 0, -0.03), w, h, 0.18, "46281b", 0.034)
    objects = [
        painted(scene, walls, "Walls_" + name, mats),
        painted(scene, props, "Furnishings_" + name, mats),
        plane(scene, "Floor_" + name, w, h, 0.067, textured(surface("Piso_" + name, rgb))),
    ]
    if name == "jardim_de_inverno":
        glass = sc.Piece()
        conservatory.glazing(glass)
        mat = bpy.data.materials.new("Vidro esverdeado")
        shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        shader.inputs[0].default_value = (0.089, 0.168, 0.135, 1)
        shader.inputs["Alpha"].default_value = 0.57
        shader.inputs["Roughness"].default_value = 0.24
        mat.surface_render_method = "BLENDED"
        objects.append(glass.mesh(scene, "Canopy", [mat]))
    # Empty markers let Godot place glow sprites on the same bulbs as the studio lights.
    markers = []
    for kind, points in (("Sconce", getattr(walls, "lamps", [])), ("TableLamp", props.lamps)):
        for position in points:
            marker = bpy.data.objects.new(kind, None)
            scene.collection.objects.link(marker)
            marker.location = position
            markers.append(marker)
    # Store each table's surface in the same coordinate system as the furniture.
    for index, position in enumerate(positions):
        slot = bpy.data.objects.new(f"Evidence_{name}_{index}", None)
        slot.empty_display_type = "CIRCLE"
        slot.empty_display_size = miniature_displays.RADIUS * miniature_rooms.SCALE
        slot.location = position
        scene.collection.objects.link(slot)
        objects.append(slot)
    export_model(OUT / (name + ".glb"), objects + markers)
    for marker in markers:
        bulb = bpy.data.lights.new("Âmbar", "POINT")
        bulb.energy = 4.5
        bulb.color = (1, 0.61, 0.25)
        bulb.shadow_soft_size = 0.185
        lamp = bpy.data.objects.new("Arandela", bulb)
        lamp.location = marker.location
        scene.collection.objects.link(lamp)
        objects.append(lamp)
        bpy.data.objects.remove(marker, do_unlink=True)
    # Water and identifiers are animated separately in the game.
    objects.extend(room_water(scene, name, mats))
    plate = sc.Piece()
    board.plaque(plate)
    label = room["name"].upper()
    width = min(w - 0.6, 1.03 + len(label) * 0.23)
    # The high rear wall of the adjoining room overlaps the sight line here.
    lift = {
        "sala_de_musica": 0.64,
        "sala_de_jantar": 0.18,
        "area_da_piscina": 0.23,
        "salao_de_festas": 0.16,
    }.get(name, 0)
    inset = 0.04 if name == "jardim_de_inverno" else 0.3
    pos = Vector((0, -h / 2 + inset + lift * 0.41, 0.65 + lift))
    sign = painted(scene, plate, "Placa", mats)
    sign.scale = (width / 4, 0.93, 1)
    sign.rotation_euler.x = TILT
    sign.location = pos
    objects.extend(
        [
            sign,
            lettering(
                scene,
                label,
                pos + sign.rotation_euler.to_matrix() @ Vector((0, 0, 0.043)),
                width * 0.83,
                0.323,
                ink,
                TILT,
            ),
        ]
    )
    collection = bpy.data.collections.new(room["name"])
    scene.collection.children.link(collection)
    for obj in objects:
        obj.location += center
        collection.objects.link(obj)
        scene.collection.objects.unlink(obj)


def board_surface(scene, occupied, mats):
    for filename, name in [("wood_table_001", "Nogueira"), ("marble_01", "Mármore")]:
        image = bpy.data.images.load(str(sc.ROOT / f"assets/textures/board/{filename}.jpg"))
        image.pack()
        mat = textured(image, 0.6)
        m = sc.Piece()
        if name == "Nogueira":
            m.panel((0, 0, -0.33), 31.6, 33.2, 0.54, sc.OAK, 0.08)
            m.panel((0, 0, -1.05), 140, 140, 0.47, sc.OAK)
        else:
            for x in range(28):
                for z in range(28):
                    if (x, z) not in occupied:
                        m.panel((x - 13.5, 13.5 - z, -0.04), 0.983, 0.983, 0.08, sc.CREAM, 0.018)
        obj = m.mesh(scene, name, [mat])
        uv = obj.data.uv_layers.new()
        for loop in obj.data.loops:
            x, y, z = obj.data.vertices[loop.vertex_index].co
            if name == "Nogueira":
                coord = ((y + z) / 13, x / 29) if z < -0.68 else ((y + z) / 4, x / 9)
            else:
                row = int((y // 1 + 3 * (x // 1)) % 4)
                u, v = [(0.18, 0.103), (0.26, 0.326), (0.47, 0.563), (0.88, 0.833)][row]
                coord = (u + (x % 1 - 0.5) * 0.18, 1 - v + (y % 1 - 0.5) * 0.18)
            uv.data[loop.index].uv = coord
    m = sc.Piece()
    points = {
        (x + i, y + j)
        for x in range(28)
        for y in range(28)
        if (x, y) not in occupied
        for i in [0, 1]
        for j in [0, 1]
    }
    for x, z in sorted(points):
        m.turn((x - 14, 14 - z, -0.01), [(0, 0.119), (0.014, 0.119)], "45382e", 4)
    painted(scene, m, "Tachas de bronze", mats)


def fittings(scene, layout, mats, gilt):
    m = sc.Piece()
    board.frame(m)
    for w, h, b, z, c in [
        (15.76, 16.56, 0.095, 0.03, sc.OAK),
        (15.62, 16.42, 0.049, 0.05, sc.GOLD),
        (15.49, 16.25, 0.04, 0.03, sc.BRASS),
        (14.29, 14.29, 0.51, 0.036, "211e1a"),
        (14.55, 14.55, 0.05, 0.076, sc.GOLD),
        (14.033, 14.033, 0.063, 0.078, sc.BRASS),
    ]:
        for s in [-1, 1]:
            m.panel((s * w, 0, z - 0.08), b, h * 2, 0.16, c)
            m.panel((0, s * h, z - 0.08), w * 2 + b, b, 0.16, c)
    for s in [-1, 1]:
        for t in [-1, 1]:
            miniatures.place(m, sc.medallion, (15.04 * s, 15.54 * t, 0.145))
        for i in range(78):
            v = (i - 38.5) * 0.36
            for x, y in [(s * 14.28, v), (v, s * 14.28)]:
                m.turn((x, y, 0.036), [(0, 0.04), (0.019, 0.034)], sc.GOLD, 7)
    board.outline(m, 0, -15.43, 0, 12.4, 1.75, 0.1, 0.17, sc.GOLD)
    board.outline(m, 0, -15.43, 0.17, 12.21, 1.59, 0.09, 0.06, "551521")
    for i in [-1, 0, 1]:
        miniatures.place(
            m,
            lambda p: p.panel((0, 0, 0), 0.84, 1.23, 0.038, "962c35"),
            (-4.22 + i * 0.54, -15.27, 0.295 + i * 0.021),
            yaw=-i * 0.16,
        )
    m.panel((-4.22, -15.6, 0.349), 2.5, 0.96, 0.05, PAPER)
    for s in [-1, 1]:
        m.rail([(-4.22 + s * 1.23, -15.13, 0.383), (-4.22, -15.7, 0.383)], 0.019, sc.EBONY)
    m.turn((-4.22, -15.69, 0.39), [(0, 0.217), (0.04, 0.23), (0.073, 0.17)], sc.WINE)
    lettering(scene, "ENVELOPE CONFIDENCIAL", (1.52, -15.41, 0.245), 8.36, 0.49, gilt)
    for side in (-1, 1):
        for i in range(4):
            board.gem(m, side * (3.35 + 0.34 * i), 15.44, 0.33, 0.069, sc.GOLD)
    painted(scene, m, "Marchetaria", mats)
    m = sc.Piece()
    for spawn in layout["spawns"]:
        x, z = spawn["cell"]
        m.turn((x - 13.5, 13.5 - z, 0.007), [(0, 0.48), (0.021, 0.456)], sc.GOLD, 36)
        m.turn((x - 13.5, 13.5 - z, 0.029), [(0, 0.414), (0.014, 0.407)], spawn["color"][1:], 36)

    def arrow(p):
        for j, c in enumerate(["5a3824", "f7c362"]):
            r = 0.112 - j * 0.045
            for a, b in [
                ((0, -0.31), (0, 0.23)),
                ((-0.238, 0.012), (0, 0.238)),
                ((0.238, 0.012), (0, 0.238)),
            ]:
                p.rail([(*a, j * 0.068), (*b, j * 0.068)], r, c, 8)

    for room in layout["rooms"]:
        for door in room["doors"]:
            x, z = door["outside"]
            dx, dz = door["normal"]
            miniatures.place(
                m, arrow, (x - 13.5, 13.5 - z, 0.012), scale=(1, 1, 0.24), yaw=atan2(dx, dz)
            )
            if dz == -1:
                # In-game leaves are separate animated nodes. Keep the backs closed in the studio.
                u, v = x - 13.5, 13.5 - z - 0.5
                m.panel((u, v, 0.95), 1, 0.14, 1.91, sc.EBONY)
                for z0 in (0.53, 1.39):
                    m.panel((u, v - 0.076, z0), 0.851, 0.034, 0.74, sc.OAK)
                    m.panel((u, v - 0.096, z0), 0.725, 0.027, 0.626, "502c1b")
                m.rail([(u + 0.33, v - 0.105, 0.91), (u + 0.33, v - 0.185, 0.91)], 0.048, sc.GOLD)
    painted(scene, m, "Entradas e posições iniciais", mats)


def studio(scene, layout):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 22
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.world.color = (0.20, 0.176, 0.153)
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    cam = bpy.data.objects.new("Vista geral", bpy.data.cameras.new("Objetiva"))
    scene.collection.objects.link(cam)
    cam.location = (0, -35.5, 32.5)
    cam.rotation_euler = (Vector((0, -3.1, 0.3)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 32.7
    cam.data.shift_y = 0.001
    scene.camera = cam

    def light(pos, power, size, color, kind="AREA"):
        data = bpy.data.lights.new("Luz", kind)
        data.energy = power
        data.color = color
        if kind == "AREA":
            data.shape = "DISK"
            data.size = size
        else:
            data.shadow_soft_size = size
        obj = bpy.data.objects.new("Luz", data)
        scene.collection.objects.link(obj)
        obj.location = pos
        obj.rotation_euler = (-Vector(pos)).to_track_quat("-Z", "Y").to_euler()

    light((-6, -7, 26), 8290, 19, (1, 0.855, 0.72))
    light((11, 9, 21), 4540, 13, (0.84, 0.91, 1))
    for room in layout["rooms"]:
        b = room["bounds"]
        if room["id"] != "area_da_piscina":
            light(
                ((b["x0"] + b["x1"]) / 2 - 13.5, 13.5 - b["z0"] - 0.91, 1.87),
                15,
                0.55,
                (1, 0.62, 0.3),
                "POINT",
            )
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.overlay.show_overlays = False
            view.region_3d.view_rotation = Euler((TILT, 0, 0)).to_quaternion()
            view.region_3d.view_distance = 42
            view.region_3d.view_perspective = "CAMERA"
            view.shading.type = "MATERIAL"
            view.shading.use_scene_lights = True
            view.shading.use_scene_world = True


def generate():
    if bpy.data.filepath or not bpy.app.background:
        raise RuntimeError("Use a new --factory-startup background process.")
    OUT.mkdir(exist_ok=True, parents=True)
    scene = bpy.context.scene
    scene.name = "Mansão"
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    mats = [sc.material("Verniz"), sc.material("Arandelas", True)]
    ink = bpy.data.materials.new("Tinta")
    gilt = bpy.data.materials.new("Dourado")
    for mat, col in [(ink, (0.039, 0.014, 0.006, 1)), (gilt, (0.89, 0.6, 0.26, 1))]:
        next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs[
            0
        ].default_value = col
    layout = json.loads((sc.ROOT / "data/board/board_layout.json").read_text())
    occupied = set()
    for room in layout["rooms"]:
        b = room["bounds"]
        x, z = b["x0"], b["z0"]
        w, h = b["x1"] - x + 1, b["z1"] - z + 1
        occupied.update((i, j) for i in range(x, x + w) for j in range(z, z + h))
        miniature(scene, room, mats, ink, Vector((x + w / 2 - 14, 14 - z - h / 2, 0)), w, h)
    # Keep one editable original. Godot only instantiates tables for present weapons.
    table = sc.Piece()
    miniature_displays.table(table)
    display = painted(scene, table, "SideTable", mats)
    export_model(board.OUT / "mesa_de_provas.glb", [display])
    display.hide_render = True
    display.hide_set(True)
    board_surface(scene, occupied, mats)
    fittings(scene, layout, mats, gilt)
    studio(scene, layout)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "Tabuleiro.blend"), compress=True)


if __name__ == "__main__":
    generate()
