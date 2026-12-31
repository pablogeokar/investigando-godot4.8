"""Introductory garage set, in metres. No lights, baked light or character actors.

blender -b --factory-startup --python-exit-code 1 -P tools/blender/garagem.py
"""

import sys
from math import pi
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
_previous = sys.dont_write_bytecode
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))

import garagem_armario
import garagem_auto
import garagem_estrutura
import garagem_materiais
import garagem_oficina
from garagem_pecas import project

sys.path.pop(0)
sys.dont_write_bytecode = _previous


def build():
    window = bpy.context.window
    startup = window.scene
    if (
        bpy.data.filepath
        or bpy.data.is_dirty
        or len(bpy.data.scenes) != 1
        or set(startup.objects.keys()) != {"Camera", "Cube", "Light"}
    ):
        raise RuntimeError("Use a clean Blender startup session")
    scene = bpy.data.scenes.new("Garagem")
    window.scene = scene
    garagem_materiais._cache.clear()
    for name, assemble in [
        ("01 • Estrutura", garagem_estrutura.shell),
        ("02 • Luminárias", garagem_estrutura.fixtures),
        ("03 • Armário e peças", garagem_armario.build),
        ("04 • Bancada e ferramentas", garagem_oficina.build),
        ("05 • Automóvel", garagem_auto.build),
    ]:
        group = bpy.data.collections.new(name)
        scene.collection.children.link(group)
        assemble()
        for obj in list(scene.collection.objects):
            group.objects.link(obj)
            scene.collection.objects.unlink(obj)
            if obj.type == "MESH":
                if obj.data.validate():
                    raise ValueError("Invalid mesh " + obj.name)
                project(obj)
    data = bpy.data.cameras.new("Plano geral")
    data.lens = 24.6
    data.shift_y = 0.043
    camera = bpy.data.objects.new("Plano geral", data)
    scene.collection.objects.link(camera)
    camera.location = (0, 0, 1.57)
    camera.rotation_euler.x = pi / 2
    scene.camera = camera
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    bpy.data.scenes.remove(startup)
    # Remove even orphaned factory objects, including the unused default lamp.
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.view_layer.update()
    print(
        len(scene.objects),
        "objects",
        sum(len(o.data.loop_triangles) for o in scene.objects if o.type == "MESH"),
        "tris",
    )
    return scene


def save(scene, destination=HERE):
    if not {"FINISHED"} & bpy.ops.export_scene.gltf(
        filepath=str(destination / "garagem.glb"),
        use_active_scene=True,
        export_animations=False,
        export_lights=False,
        export_cameras=False,
        export_image_format="AUTO",
        export_yup=True,
    ):
        raise RuntimeError("GLB export failed")
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.camera = scene.camera
            view.overlay.show_overlays = False
            view.shading.type = "MATERIAL"
            view.shading.use_scene_lights = False
            view.shading.use_scene_world = False
            view.region_3d.view_perspective = "CAMERA"
            view.region_3d.view_camera_zoom = 12
    bpy.context.view_layer.objects.active = scene.objects["Portao_D"]
    bpy.ops.wm.save_as_mainfile(filepath=str(destination / "Garagem.blend"), compress=True)


if __name__ == "__main__":
    save(build())
