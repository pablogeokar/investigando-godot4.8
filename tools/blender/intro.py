"""Build the four-shot introduction in a fresh Blender 5.3 session.

blender -b --factory-startup --python-exit-code 1 -P tools/blender/intro.py
"""

import json
import sys
from math import cos, radians, sin, tan
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import intro_atuacao
import intro_patio
import intro_placa
import intro_suspeitos
from intro_atuacao import ease, mix

sys.path.pop(0)


def group(scene, name):
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col


def load_set(scene):
    col = group(scene, "Garagem_Mansao")
    with bpy.data.libraries.load(str(HERE / "Garagem.blend")) as (source, target):
        target.collections = source.collections
    for c in target.collections:
        col.children.link(c)
    bpy.context.view_layer.update()
    stone = scene.objects["Soleira de pedra"]
    bpy.data.objects.remove(stone, do_unlink=True)
    for k, sign in [("D", 1), ("E", -1)]:
        leaf = scene.objects["Portao_" + k]
        for frame, a in [
            (1, 66),
            (30, 69),
            (92, 76),
            (207, 71),
            (300, 71),
            (301, 49),
            (492, 56),
            (560, 82),
            (602, 90),
            (760, 90),
            (960, 78),
        ]:
            leaf.rotation_euler.z = radians(sign * a)
            leaf.keyframe_insert("rotation_euler", frame=frame)
    # Restrict the wind to the folded velvet below the curtain ties.
    for sign in (-1, 1):
        obj = scene.objects["Arco e vitral " + str(sign)]
        obj.shape_key_add(name="Repouso")
        key = obj.shape_key_add(name="Corrente de ar")
        key.slider_min = -1
        cloth = set()
        for face in obj.data.polygons:
            if obj.data.materials[face.material_index].name.startswith("Veludo"):
                cloth.update(face.vertices)
        for i in cloth:
            p = key.data[i].co
            factor = ease(2.72, 2.20, p.z)
            p.x -= sign * factor * (0.064 + 0.02 * sin(p.y * 31))
            p.y += factor * 0.018
        for f in range(1, 970, 13):
            key.value = 0.48 + 0.38 * sin(f * 0.059 + sign) + 0.13 * sin(f * 0.127)
            key.keyframe_insert("value", frame=f)
    intro_patio.build(scene, group(scene, "Pátio • alameda da mansão"))


def illuminate(scene):
    col = group(scene, "Luz • âmbar e luar")
    scene.world = bpy.data.worlds.new("Noite azul")
    scene.world.use_nodes = True
    bg = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.026, 0.058, 0.128, 1)
    warm = (1, 0.485, 0.198)
    moon = (0.344, 0.596, 1)

    def lamp(name, pos, power, tint, size, aim=None):
        data = bpy.data.lights.new(name, "AREA" if aim else "POINT")
        obj = bpy.data.objects.new(name, data)
        col.objects.link(obj)
        obj.location = pos
        data.energy = power
        data.color = tint
        if aim:
            obj.rotation_euler = (Vector(aim) - obj.location).to_track_quat("-Z", "Y").to_euler()
            data.size = size
        else:
            data.shadow_soft_size = size
        return obj

    glass = bpy.data.materials["Cristal fosco"]
    material = next(n for n in glass.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    material.inputs["Emission Color"].default_value = (1, 0.59, 0.22, 1)
    material.inputs["Emission Strength"].default_value = 5
    for x in (-1, 1):
        for y in (5.7, 9.09):
            lamp("Arandela", (3.17 * x, y, 2.37), 39, warm, 0.15)
        lamp("Arandela • fundo", (2.87 * x, 12.32, 2.46), 37, warm, 0.17)
        lamp("Luar • vidraça", (3.22 * x, 6.6, 2.98), 84, moon, 1.53, (0, 7.4, 0.5))
    for y in (4.83, 8.37):
        lamp("Pendente", (0, y, 2.84), 69, (1, 0.664, 0.375), 0.2)
    lamp("Recorte • portal", (0.17, 13.7, 2.85), 408, moon, 2.98, (0, 8.3, 1.5))
    lamp("Oficina", (1.39, 6.5, 3.33), 138, (1, 0.715, 0.44), 2.7, (0.4, 8.7, 0.76))
    lamp("Carro • prata", (-2.21, 9.5, 3.3), 106, moon, 2.2, (-1.86, 6, 1.41))
    lamp("Rebatimento", (0, 2.31, 2.34), 175, (1, 0.79, 0.59), 4.11, (0, 7, 1))
    lamp("Contra • grupo", (-0.65, 10.81, 3.42), 139, (1, 0.732, 0.495), 2.12, (0.78, 8.37, 1))
    for y in (15, 23, 31, 39):
        lamp("Luar • jardim", (-3.3, y, 6.4), 830, moon, 5.88, (0, y - 2, 0.8))
        lamp("Luar • prata", (3.5, y + 2.1, 4.8), 512, (0.53, 0.71, 1), 4.54, (0, y + 1.3, 0.93))
    lamp("Fuga • recorte", (-0.01, 10.85, 2.95), 123, (1, 0.651, 0.384), 2.1, (0, 15.2, 1))
    for o in col.objects:
        o.data.energy *= 0.71
    for o in scene.objects:
        if o.type == "LIGHT" and o.name not in col.objects:
            o.data.energy *= 0.5


def frame_leads(cam, shot):
    """Share the framing with the real-time version. Offsets follow the hips along the floor."""
    path = HERE.parents[1] / "data/cutscenes/intro_camera.json"
    previous = None
    for setup in json.loads(path.read_text()):
        if (setup["start"] > 300) != (shot == 1):
            continue
        for f in range(setup["start"], setup["end"] + 1):
            if shot == 0:
                x, y = intro_atuacao.pursuit(f, False)
            else:
                travel = intro_atuacao.pull(f)
                x, y = 0.68 + 0.167 * (travel - 4.03), 4.42 + travel
            anchor = Vector((x, y, 0))
            w = ease(setup["start"], setup["end"], f)
            a, b = setup["eye"]
            cam.location = anchor + Vector(a).lerp(Vector(b), w)
            a, b = setup["target"]
            target = anchor + Vector(a).lerp(Vector(b), w)
            q = (target - cam.location).to_track_quat("-Z", "Y")
            if previous is not None:
                q.make_compatible(previous)
            previous = q
            cam.rotation_quaternion = q
            cam.keyframe_insert("location", frame=f)
            cam.keyframe_insert("rotation_quaternion", frame=f)
            cam.data.lens = cam.data.sensor_width / (2 * tan(radians(mix(*setup["fov"], w)) / 2))
            cam.data.keyframe_insert("lens", frame=f)
    # No interpolation across a camera cut, even with a subframe shutter.
    for datablock in (cam, cam.data):
        for layer in datablock.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for key in fc.keyframe_points:
                            key.interpolation = "CONSTANT"



def cameras(scene):
    col = group(scene, "Câmeras • quatro tomadas")
    cams = []
    for i, (start, end, title) in enumerate(
        [
            (1, 300, "Perseguição"),
            (301, 630, "O arrasto"),
            (631, 960, "Os suspeitos"),
            (961, 1200, "O mistério começa"),
        ]
    ):
        name = f"Cam_Shot{i + 1:02d}"
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        col.objects.link(cam)
        cam.data.sensor_width = 36
        cam.data.clip_start = 0.04
        cam.rotation_mode = "QUATERNION"
        marker = scene.timeline_markers.new(title, frame=start)
        marker.camera = cam
        cams.append(cam)
        if i < 2:
            frame_leads(cam, i)
            continue
        prev = None
        for f in sorted({*range(start, end + 1, 3), end}):
            t = (f - start) / (end - start)
            if i == 2:
                a = ease(631, 960, f)
                theta = radians(mix(49, -12, a))
                radius = 3.13 + 1.54 * a
                pos = (0.68 + sin(theta) * radius, 8.54 - cos(theta) * radius, 3.24 - 0.48 * a)
                target = (0.68, 8.71, 0.76 - 0.04 * a)
                lens = mix(21, 33, a)
            else:
                a = ease(961, 1200, f)
                pos = (0.46, 3.24 + 0.45 * a, 2.61 - 0.16 * a)
                target = (0.68, 8.74, 0.79)
                lens = 38
            cam.location = pos
            q = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y")
            if prev is not None:
                q.make_compatible(prev)
            prev = q
            cam.rotation_quaternion = q
            cam.keyframe_insert("location", frame=f)
            cam.keyframe_insert("rotation_quaternion", frame=f)
            cam.data.lens = lens
            if i != 3:
                cam.data.keyframe_insert("lens", frame=f)
    scene.camera = cams[0]
    intro_placa.build(scene, cams[-1], group(scene, "Cartela • texto e vinheta"))


def atmosphere(scene):
    """Fog by lens depth, limited to the far plane so the faces stay clear."""
    tree = bpy.data.node_groups.new("Noite • distância e halos", "CompositorNodeTree")
    scene.compositor_effects.new("Atmosfera").node_group = tree
    scene.view_layers[0].use_pass_z = True
    tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    def node(kind, x, y):
        n = tree.nodes.new(kind)
        n.location = (x, y)
        return n

    source = node("CompositorNodeRLayers", -740, 180)
    source.scene = scene
    depth = node("ShaderNodeMapRange", -420, 20)
    depth.interpolation_type = "SMOOTHSTEP"
    for frame, near, far, strength in [
        (1, 4, 18, 0.52),
        (300, 4, 24, 0.63),
        (301, 8, 18, 0.57),
        (960, 8, 18, 0.57),
    ]:
        for i, v in [(1, near), (2, far), (4, strength)]:
            depth.inputs[i].default_value = v
            depth.inputs[i].keyframe_insert("default_value", frame=frame)
    tree.links.new(source.outputs["Depth"], depth.inputs[0])
    tint = node("ShaderNodeMix", -140, 220)
    tint.data_type = "RGBA"
    tint.inputs[7].default_value = (0.047, 0.096, 0.183, 1)
    tree.links.new(depth.outputs[0], tint.inputs[0])
    tree.links.new(source.outputs[0], tint.inputs[6])
    glow = node("CompositorNodeGlare", 95, 220)
    glow.inputs["Type"].default_value = "Fog Glow"
    glow.inputs["Threshold"].default_value = 2.8
    glow.inputs["Strength"].default_value = 0.38
    glow.inputs["Size"].default_value = 0.34
    tree.links.new(tint.outputs[2], glow.inputs[0])
    tree.links.new(glow.outputs[0], node("NodeGroupOutput", 400, 220).inputs[0])


def scuff():
    """Modulate the existing paving in the two heel tracks, with an animated leading edge."""
    nt = bpy.data.materials["Lajes de concreto"].node_tree
    shader = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = shader.inputs["Base Color"].links[0].from_socket

    def node(kind, x, y):
        n = nt.nodes.new("ShaderNode" + kind)
        n.location = (x, y)
        return n

    def op(fn, a, b, x, y):
        n = node("Math", x, y)
        n.operation = fn
        nt.links.new(a, n.inputs[0])
        if isinstance(b, float):
            n.inputs[1].default_value = b
        else:
            nt.links.new(b, n.inputs[1])
        return n.outputs[0]

    sep = node("SeparateXYZ", -2010, 1280)
    nt.links.new(node("TexCoord", -2240, 1290).outputs["Object"], sep.inputs[0])
    x, y = sep.outputs[0], sep.outputs[1]
    line = op("MULTIPLY", y, 0.146, -1790, 1120)
    line = op("SUBTRACT", line, 0.684, -1590, 1120)
    d = op("SUBTRACT", x, line, -1390, 1310)
    d = op("ABSOLUTE", d, 0.0, -1180, 1310)
    d = op("SUBTRACT", d, 0.17, -975, 1310)
    d = op("ABSOLUTE", d, 0.0, -775, 1310)
    ramp = node("MapRange", -565, 1310)
    nt.links.new(d, ramp.inputs[0])
    ramp.inputs[1].default_value = 0.057
    ramp.inputs[2].default_value = 0.009
    edge = node("Value", -1200, 850).outputs[0]
    for f in [300, *range(301, 475, 4), 475]:
        edge.default_value = 3.76 + intro_atuacao.pull(f) if f > 300 else 0
        edge.keyframe_insert("default_value", frame=f)
    end = op("LESS_THAN", y, edge, -949, 877)
    start = op("GREATER_THAN", y, 3.76, -952, 689)
    mask = op("MULTIPLY", end, start, -742, 721)
    mask = op("MULTIPLY", mask, ramp.outputs[0], -322, 950)
    amount = op("MULTIPLY", mask, 0.26, -143, 920)
    mix_node = node("MixRGB", 58, 610)
    mix_node.inputs[2].default_value = (0.024, 0.019, 0.014, 1)
    nt.links.new(amount, mix_node.inputs[0])
    nt.links.new(tex, mix_node.inputs[1])
    nt.links.new(mix_node.outputs[0], shader.inputs["Base Color"])


def movie(scene):
    settings = scene.render
    settings.image_settings.media_type = "VIDEO"
    settings.image_settings.file_format = "FFMPEG"
    settings.ffmpeg.format = "MPEG4"
    settings.ffmpeg.codec = "H264"
    settings.ffmpeg.constant_rate_factor = "HIGH"
    settings.filepath = "//../../build/intro/Investigando_"


def build(destination=HERE / "Investigando_Intro.blend"):
    window = bpy.context.window
    start = window.scene
    if (
        bpy.data.filepath
        or bpy.data.is_dirty
        or len(bpy.data.scenes) != 1
        or set(start.objects.keys()) != {"Camera", "Cube", "Light"}
    ):
        raise RuntimeError("Start from an empty factory session")
    scene = bpy.data.scenes.new("Investigando_Intro")
    window.scene = scene
    scene.frame_start, scene.frame_end = 1, 1200
    scene.render.fps = 30
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.resolution_percentage = 100
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.max_bounces = 3
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.use_denoising = True
    scene.render.use_persistent_data = True
    scene.render.compositor_device = "CPU"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    load_set(scene)
    illuminate(scene)
    intro_atuacao.build(scene, group(scene, "Protagonistas"))
    intro_suspeitos.build(scene, group(scene, "Os oito suspeitos"))
    cameras(scene)
    atmosphere(scene)
    scuff()
    movie(scene)
    bpy.data.scenes.remove(start)
    bpy.data.orphans_purge(do_recursive=True)
    scene.frame_set(402)
    for a in bpy.context.screen.areas:
        if a.type == "VIEW_3D":
            view = a.spaces.active
            view.camera = scene.camera
            view.overlay.show_overlays = False
            view.shading.type = "MATERIAL"
            view.region_3d.view_perspective = "CAMERA"
            view.region_3d.view_camera_zoom = 16
    print("Intro:", len(scene.objects), scene.camera, scene.render.fps)
    bpy.ops.wm.save_as_mainfile(filepath=str(destination), compress=True)


if __name__ == "__main__":
    build()
