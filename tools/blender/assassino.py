"""Standalone, anonymous introductory character.

blender -b --factory-startup --python-exit-code 1 -P tools/blender/assassino.py
Use generate(directory) through Blender MCP to author a library beside an open project.
"""

import sys
from math import cos, exp, pi, sin, tau
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import assassino_boots
import assassino_cloak
import assassino_coat
import assassino_fabrics
from sr_rico import CinematicFigure, studio
from suspects import IVORY, tint

LIBRARY = HERE.parents[1] / "build/assassino/Estudio.blend"
MATERIALS = ("couro", "lã", "jewellery", "linho", "forro", "sombra")
BRONZE = ("ab8050", "765635", "d3af75")


class Assassino(CinematicFigure):
    legs = assassino_boots.legs

    def __init__(self):
        super().__init__("assassino", (1810, "39312e", "2a211f"))
        self.fabric = None
        self.slots = []

    def point(self, v, color, uv=None, cloth=False):
        # The hood is cut to absolute height, independent of the portrait
        # landmarks used to fit the other characters' head textures.
        x, y, z = v
        self.vertices.append((-x * 0.001, y * 0.001, z * 0.001 * self.height_scale))
        if color == IVORY:
            color = "261c19"
        kind = self.fabric
        if not kind:
            if color in BRONZE:
                kind = "jewellery"
            elif cloth or color == self.spec[1]:
                kind = "linho"
            else:
                kind = "couro"
        self.slots.append(MATERIALS.index(kind))
        self.uv.append(uv if uv is not None else ((x + 0.48 * y) / 210, (z + 0.29 * y) / 210))
        self.colors.append(tint(color) if isinstance(color, str) else color)
        if self.bone == "spine" and z >= 1378 and self.fabric is None and y > 0 and abs(x) < 103:
            self.colors[-1] = tint("130f10")
        self.parts.append(self.bone)
        return len(self.vertices) - 1

    def face(self, indices, material=0):
        self.faces.append(indices)
        self.materials.append(material or self.slots[indices[0]])

    def tailoring(self, coat, waist, shoulder, hem):
        assassino_coat.tailoring(self, coat, waist, shoulder, 798)

    def sleeve(self, side, shoulder, elbow, wrist, coat, skin):
        start = len(self.vertices)
        super().sleeve(side, shoulder, elbow, wrist, coat, skin)
        # Gather the linen above the elbow where it falls into the bracer.
        for i in range(start, len(self.vertices)):
            x, y, z = self.vertices[i]
            h = z * 1000 / self.height_scale
            if 1070 < h < 1270:
                t = exp(-(((h - 1140) / 81) ** 2))
                wave = sin(h * 0.138 + 17 * y + abs(x) * 35)
                s = 1 + t * 0.105 * wave
                center = (1 - 2 * side) * 0.225
                self.vertices[i] = (center + (x - center) * s, y * s, z + 0.004 * t * wave)
                self.colors[i] = tint(coat, 1 + 0.28 * t * wave)
        self.bone = "forearm" + str(side)
        # Tapered leather vambrace and three bound edges, measured from the wrist.
        axis = (elbow - wrist).normalized()
        front = Vector((0, 1, 0))
        front = (front - axis * front.dot(axis)).normalized()
        lateral = front.cross(axis)

        def pt(a, h, r):
            return wrist + axis * h + (front * cos(a) + lateral * sin(a)) * r

        prev = None
        for h, r, c in [
            (-6, 42, "312320"),
            (1, 46, "60493b"),
            (8, 46, "44332c"),
            (20, 45, "382823"),
            (43, 45, "44332b"),
            (96, 52, "46362c"),
            (132, 57, "433128"),
            (155, 59, "45342e"),
            (169, 61, "573d31"),
            (174, 58, "332521"),
        ]:
            ring = []
            for j in range(32):
                a = tau * j / 32
                arch = cos(a) * abs(cos(a)) ** 3
                flare = arch * (h / 174) ** 3 * 17
                ring.append(
                    self.point(
                        pt(a, h + flare, r), tint(c, 1 + 0.085 * cos(7 * a)), (a * 0.23, h / 210)
                    )
                )
            if prev:
                self.link(prev, ring)
            else:
                self.face(ring[::-1])
            prev = ring
        self.face(prev)
        for h, r, span in [(4, 47, 5), (47, 48, 7), (158, 61, 6)]:
            for k, col in [(-span, "291c1a"), (span, "705546")]:
                path = []
                for j in range(33):
                    a = tau * j / 32
                    path.append(pt(a, h + k + cos(a) ** 5 * (h / 174) ** 3 * 17, r + k * 0.09))
                self.tube(path, 1.7, col, 6)
        for a in (-0.92, 0.92):
            self.tube(
                [pt(a, h, r + 1) for h, r in [(7, 46), (43, 45), (96, 52), (132, 57), (155, 59)]],
                1.6,
                "62493c",
            )
            for h, r in ((17, 46), (144, 59)):
                self.oval(*pt(a, h, r), 3.4, 3.4, 3.4, "765635", 8)

    def hand(self, wrist, s, raised, glove):
        # Continuous dark gloves, without exposed fingers or contrasting nails.
        self.fabric = "couro"
        super().hand(wrist, s, raised, glove)
        self.bone = "wrist" + str(int(s > 0))
        for j in (-1, 0, 1):
            self.tube(
                [
                    wrist + Vector((s * x, y + 15 * j, -h))
                    for x, y, h in [(16, 1, 6), (17, 3, 22), (15, 5, 37), (11, 7, 52)]
                ],
                [1, 1.65, 1.5, 0.7],
                "493932",
                6,
            )
        self.fabric = None

    def head(self):
        assassino_cloak.cloak(self)

    def surface_materials(self, face):
        return MATERIALS, {
            kind: assassino_fabrics.tile(kind) for kind in ("linho", "lã", "couro", "forro")
        }

    def build(self, scene):
        rig, obj = super().build(scene)
        for kind, mat in zip(MATERIALS, obj.data.materials):
            nodes = mat.node_tree.nodes
            shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
            shader.inputs["Roughness"].default_value = {
                "linho": 0.78,
                "couro": 0.58,
                "jewellery": 0.4,
                "lã": 0.87,
                "forro": 0.6,
                "sombra": 1,
            }[kind]
            if kind == "sombra":
                shader.inputs["Specular IOR Level"].default_value = 0.025
            elif kind == "jewellery":
                shader.inputs["Metallic"].default_value = 0.69
            else:
                # glTF needs a true tangent normal, not the grey albedo tile.
                tex = next(n for n in nodes if n.type == "TEX_IMAGE")
                normal_tex = nodes.new("ShaderNodeTexImage")
                normal_tex.location = (-830, -510)
                amplitude = {"lã": 1.1, "couro": 0.86, "linho": 0.74, "forro": 0.48}[kind]
                normal_tex.image = assassino_fabrics.normal_map(tex.image, amplitude)
                normal = nodes.new("ShaderNodeNormalMap")
                normal.location = (-330, -400)
                mat.node_tree.links.new(normal_tex.outputs[0], normal.inputs["Color"])
                mat.node_tree.links.new(normal.outputs[0], shader.inputs["Normal"])
        return rig, obj


def generate(directory):
    """Build in a private scene. The active project and its edits stay in memory."""
    directory = Path(directory)
    previous = bpy.context.window.scene
    before = set(bpy.data.user_map())
    scene = bpy.data.scenes.new("Assassino misterioso")
    window = bpy.context.window
    try:
        window.scene = scene
        rig, body = Assassino().build(scene)
        if body.data.validate():
            raise ValueError("Invalid character mesh")
        bpy.context.view_layer.update()
        print(
            "Assassino:",
            len(body.data.vertices),
            "vertices",
            len(body.data.loop_triangles),
            "triangles",
            len(rig.data.bones),
            "bones",
            tuple(body.dimensions),
        )
        result = bpy.ops.export_scene.gltf(
            filepath=str(directory / "assassino.glb"),
            use_selection=True,
            use_active_scene=True,
            export_animations=False,
            export_yup=True,
            export_image_format="AUTO",
            export_vertex_color="MATERIAL",
        )
        if "FINISHED" not in result:
            raise RuntimeError("GLB export failed")
        rig.rotation_euler.z = pi
        rig.select_set(False)
        bpy.context.view_layer.objects.active = body
        studio(scene)
        scene.view_settings.exposure = -0.74
        scene.camera.data.ortho_scale = 2.02
        scene.camera.location.z += 0.01
        bpy.context.view_layer.update()
        LIBRARY.parent.mkdir(parents=True, exist_ok=True)
        bpy.data.libraries.write(str(LIBRARY), {scene}, compress=True)
    finally:
        window.scene = previous
        # Limit cleanup to data created by this synchronous operation.
        bpy.data.batch_remove(ids=set(bpy.data.user_map()) - before)


def finish(directory):
    """Attach the studio viewport to a standalone file in a clean batch process."""
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Use a fresh background session to assemble the standalone file")
    path = str(Path(directory) / "Assassino.blend")
    window = bpy.context.window
    startup = window.scene
    with bpy.data.libraries.load(str(LIBRARY), link=False) as (src, dst):
        dst.scenes = src.scenes
    (scene,) = dst.scenes
    window.scene = scene
    bpy.data.scenes.remove(startup)
    for obj in scene.objects:
        # The studio may have been authored while the other character was open.
        if obj.type == "CAMERA":
            obj.name = "Corpo inteiro" if obj == scene.camera else "Retrato"
        obj.hide_set(
            obj.type not in ("MESH", "ARMATURE") or (obj.parent is None and obj.type == "MESH")
        )
    mesh = scene.objects["assassino"]
    mesh.select_set(True)
    bpy.context.view_layer.objects.active = mesh
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.overlay.show_overlays = False
            view.shading.type = "MATERIAL"
            view.region_3d.view_perspective = "ORTHO"
            view.region_3d.view_rotation = Quaternion((1, 0, 0), pi / 2)
            view.region_3d.view_location = (0, 0, 0.91)
            view.region_3d.view_distance = 2.8
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)


if __name__ == "__main__":
    generate(HERE)
    finish(HERE)
