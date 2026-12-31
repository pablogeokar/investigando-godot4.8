"""blender -b --factory-startup --python-exit-code 1 -P tools/blender/interiors.py

Build Interiores.blend (one editable scene per room) and the eleven Godot kits.
Coordinates are metres, Z up. Blender +Y maps to Godot -Z. Runtime markers
and the lights for the Blender preview come from the same fixture positions.
"""

import json
import sys
from math import pi, radians
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import interior_atriums
import interior_hall
import interior_props
import interior_surfaces as finish
import interior_walls
import mansion
import scenery as sc

OUT = sc.ROOT / "assets/models/interiors"


def material(name, color, rough=0.5, alpha=1):
    mat = bpy.data.materials.new(name)
    shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = rough
    if alpha < 1:
        shader.inputs["Alpha"].default_value = alpha
        mat.surface_render_method = "BLENDED"
    return mat


def water(scene, key, mat):
    if key == "area_da_piscina":
        pool = mansion.plane(scene, "Water_" + key, 6.4, 3.7, 0.055, mat)
        pool.location = (-0.5, 3.25, 0)
        return pool
    y, r, h = (2.55, 0.81, 0.68) if key == "hall_central" else (3.45, 1.15, 1.15)
    m = sc.Piece()
    for i in range(3):
        radius = (1.58 - 0.54 * i) * r
        m.turn((0, y, (0.56 + i * 0.73) * h), [(-0.018, radius), (0, radius)], "59949c", 64)
    return m.mesh(scene, "Water_" + key, [mat])


def build(scene, key, mats, water_mat, glass_mat):
    walls, props, glass, leaf = (sc.Piece() for _ in range(4))
    walls.lamps = []
    props.lamps = []
    if key == "hall_central":
        interior_hall.build(walls, props)
    elif key in ("area_da_piscina", "jardim_de_inverno"):
        interior_atriums.build(walls, props, glass, key)
    else:
        interior_walls.build(walls, key)
        interior_props.build(props, key)
    interior_props.portal(walls, leaf)
    rgb = finish.floor(key, walls, props)
    floor = mansion.plane(
        scene,
        "Floor_" + key,
        finish.WIDTH,
        finish.DEPTH,
        0,
        mansion.textured(mansion.surface("Inlay_" + key, rgb), 0.61),
    )
    floor.location.y = finish.CENTER
    finish.shadows(walls, props)
    mansion.painted(scene, walls, "Shell_" + key, mats)
    mansion.painted(scene, props, "Furniture_" + key, mats)
    door = mansion.painted(scene, leaf, "Leaf_" + key, mats)
    door.location = (-6.96, 1.04, 0)
    door.rotation_euler.z = pi / 2
    for sign, side in [(-1, "Left"), (1, "Right")]:
        bench = sc.Piece()
        interior_props.exhibit(bench)
        table = mansion.painted(scene, bench, side + "Display_" + key, mats)
        table.location = (sign * 2.76, -2.8, 0)
        table.hide_render = True
    if glass.faces:
        glass.mesh(scene, "Glass_" + key, [glass_mat])
    if key in ("hall_central", "jardim_de_inverno", "area_da_piscina"):
        water(scene, key, water_mat)
    fixtures = [("Sconce", pos) for pos in walls.lamps if pos[1] > -5]
    fixtures.extend(("TableLamp", pos) for pos in props.lamps)
    if key in ("biblioteca", "sala_de_musica"):
        fixtures.append(("Hearth", (-4.18 if key == "biblioteca" else 0, 6.76, 0.8)))
    for i, (kind, point) in enumerate(fixtures):
        marker = bpy.data.objects.new(f"{kind}_{key}_{i}", None)
        marker.empty_display_size = 0.12
        scene.collection.objects.link(marker)
        marker.location = point
    bpy.context.view_layer.update()
    result = bpy.ops.export_scene.gltf(
        filepath=str(OUT / (key + ".glb")),
        use_active_scene=True,
        export_animations=False,
        export_vertex_color="MATERIAL",
        export_image_format="JPEG",
        export_jpeg_quality=93,
    )
    if "FINISHED" not in result:
        raise RuntimeError(key)
    print(
        "Interior",
        key,
        len(scene.objects),
        "objects",
        len(fixtures),
        "lamps",
        flush=True,
    )
    return fixtures


def studio(scene, key, fixtures):
    def light(pos, power, size, color, kind="POINT"):
        data = bpy.data.lights.new("Luz", kind)
        data.energy = power
        data.color = color
        if kind == "AREA":
            data.shape = "DISK"
            data.size = size
        else:
            data.shadow_soft_size = size
        lamp = bpy.data.objects.new("Luz", data)
        lamp.location = pos
        scene.collection.objects.link(lamp)
        return lamp

    for kind, pos in fixtures:
        if kind == "Hearth":
            light(Vector(pos) + Vector((0, -0.34, 0)), 133, 0.42, (1, 0.27, 0.06))
        else:
            light(pos, 62, 0.32, (1, 0.56, 0.225))
    cool = key in ("area_da_piscina", "jardim_de_inverno")
    light((0, 1, 5.89), 1650, 6.8, (0.6, 0.81, 1) if cool else (1, 0.836, 0.654), "AREA")
    light((-1, -4.27, 3.78), 320, 2.75, (1, 0.855, 0.704))
    scene.world = bpy.data.worlds.new("Crepúsculo")
    scene.world.color = (0.05, 0.079, 0.14)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 28
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    cam = bpy.data.objects.new("Vista geral", bpy.data.cameras.new("Interior"))
    scene.collection.objects.link(cam)
    cam.location = (0, -9.1, 3.96)
    cam.rotation_euler = (
        (Vector((0, 1.65, 1.36)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    )
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle_y = radians(40)
    scene.camera = cam


def varnish(mat):
    """Use the board's packed walnut texture for the studio material after GLB export."""
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    paint = next(n for n in nodes if n.type == "VERTEX_COLOR")
    paint.location = (-470, 420)
    uv = nodes.new("ShaderNodeTexCoord")
    uv.location = (-1380, -60)
    mapping = nodes.new("ShaderNodeMapping")
    mapping.location = (-1180, -60)
    mapping.inputs["Scale"].default_value = (0.78, 0.31, 0.56)
    link(uv.outputs["Object"], mapping.inputs[0])
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(sc.ROOT / "assets/textures/board/wood_table_001.jpg"))
    tex.image.pack()
    tex.image.colorspace_settings.name = "Non-Color"
    tex.location = (-930, -60)
    tex.projection = "BOX"
    tex.projection_blend = 0.16
    link(mapping.outputs[0], tex.inputs[0])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-590, 105)
    ramp.color_ramp.elements[0].color = (0.72, 0.72, 0.72, 1)
    ramp.color_ramp.elements[1].position = 0.39
    ramp.color_ramp.elements[1].color = (1.28, 1.28, 1.28, 1)
    link(tex.outputs[0], ramp.inputs[0])
    mix = nodes.new("ShaderNodeMixRGB")
    mix.location = (-225, 300)
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.81
    link(paint.outputs[0], mix.inputs[1])
    link(ramp.outputs[0], mix.inputs[2])
    link(mix.outputs[0], shader.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.012
    bump.location = (-268, -179)
    link(tex.outputs[0], bump.inputs["Height"])
    link(bump.outputs[0], shader.inputs["Normal"])


def generate():
    if bpy.data.filepath or not bpy.app.background:
        raise RuntimeError("Use a fresh --factory-startup background process.")
    OUT.mkdir(parents=True, exist_ok=True)
    window = bpy.context.window
    original = window.scene
    mats = [sc.material("Pátina"), sc.material("Lâmpadas", True)]
    glass = material("Vidro", (0.125, 0.24, 0.223), 0.21, 0.24)
    pool = material("Água", (0.075, 0.31, 0.38), 0.16)
    rooms = json.loads((sc.ROOT / "data/board/board_layout.json").read_text())["rooms"]
    for room in rooms:
        scene = bpy.data.scenes.new(room["name"])
        window.scene = scene
        fixtures = build(scene, room["id"], mats, pool, glass)
        studio(scene, room["id"], fixtures)
    varnish(mats[0])
    bpy.data.scenes.remove(original)
    window.scene = bpy.data.scenes["Hall Central"]
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.overlay.show_overlays = False
            view.region_3d.view_perspective = "CAMERA"
            view.shading.type = "MATERIAL"
            view.shading.use_scene_lights = True
            view.shading.use_scene_world = True
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "Interiores.blend"), compress=True)


if __name__ == "__main__":
    generate()
