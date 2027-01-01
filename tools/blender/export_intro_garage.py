"""Export the carriage house and its courtyard without actors, cameras or lights.

blender -b tools/blender/Investigando_Intro.blend --python-exit-code 1 -P tools/blender/export_intro_garage.py
The source is only modified in memory. The two doors retain their hinge origins.
"""

import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from garagem_materiais import grain, image, maps, normal, shader
sys.path.pop(0)

DEST = HERE.parents[1] / "assets/models/intro/garagem_mansao.glb"


def surfaces():
    # The extra Cycles heel-drag overlay is time-dependent. Use the original
    # non-repeating floor atlas (including the two tyre tracks) in real time.
    slab = bpy.data.materials["Lajes de concreto"]
    tile = next(
        n for n in slab.node_tree.nodes if n.type == "TEX_IMAGE" and n.image.name == "Concreto"
    )
    slab.node_tree.links.new(tile.outputs[0], shader(slab).inputs["Base Color"])
    # Limit memory on mobile displays, especially for the packed roughness map.
    for name in ("Concreto", "Relevo do concreto", "Umidade"):
        bpy.data.images[name].scale(640, 1024)
    for img in bpy.data.images:
        if img.name.startswith(("Tijolo ", "Madeira_", "Terracota", "Veios")):
            img.scale(img.size[0] // 2, img.size[1] // 2)
    # Replace the procedural stone shader with a seamless material in metre UVs.
    stone = bpy.data.materials["Ardósia molhada"]
    _, _, noise = grain(881, 512, 512)
    ridges = 0.6 * noise(9) + 0.4 * noise(34) + 0.2 * noise(113)
    tone = (0.3 + 0.045 * ridges + 0.02 * noise(401))[:, :, None]
    maps(
        stone,
        image("Ladrilhos", tone * np.array([0.93, 0.97, 1.03])),
        normal("Relevo de ardósia", ridges, 0.12),
        image("Chuva", 0.33 + 0.095 * ridges, True),
    )


def simplify_tiles(obj):
    # The mortar and ground already form continuous opaque backing surfaces.
    # Retain only the exposed face of each brick and the top bevels of the path.
    faces = {
        "Alvenaria • -1": (1, 0, 0),
        "Alvenaria • 1": (-1, 0, 0),
        "Alvenaria • 0": (0, -1, 0),
        "Parede junto à câmera": (0, 1, 0),
        "Casa de carruagens • frontão e alas": (0, 1, 0),
        "Pátio • calçamento de ardósia": (0, 0, 1),
    }
    if obj.name not in faces:
        return
    axis = Vector(faces[obj.name])
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv = bm.loops.layers.uv.verify()
    hidden = []
    for face in bm.faces:
        name = mesh.materials[face.material_index].name
        if name.startswith("Tijolo "):
            if face.normal.dot(axis) < 0.99:
                hidden.append(face)
            else:
                center = face.calc_center_median()
                for v in face.verts:
                    for i in range(3):
                        if not axis[i]:
                            v.co[i] += 0.004 if v.co[i] > center[i] else -0.004
        elif name == "Ardósia molhada":
            if face.normal.z < 0.65:
                hidden.append(face)
            else:
                for loop in face.loops:
                    loop[uv].uv = loop.vert.co.xy * 0.37
    bmesh.ops.delete(bm, geom=hidden, context="FACES")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def reduce_detail(obj):
    ratios = {
        "Jardins": 0.27, "Sedã": 0.45, "Casa de carruagens": 0.54,
        "Pneus": 0.38, "Oficina": 0.46, "Lambris": 0.55, "Arandela": 0.70,
        "Portal": 0.54, "Pilastras": 0.54, "Pendente": 0.64, "Portao_": 0.75,
        "Tesoura": 0.58, "Quadro de ferramentas": 0.62,
    }
    for prefix, ratio in ratios.items():
        if obj.name.startswith(prefix):
            mod = obj.modifiers.new("Silhueta", "DECIMATE")
            mod.ratio = ratio
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.modifier_apply(modifier=mod.name)
            return


def main():
    scene = bpy.context.scene
    scene.frame_set(1)
    surfaces()
    groups = ["Garagem_Mansao", "Pátio • alameda da mansão"]
    meshes = [o for g in groups for o in bpy.data.collections[g].all_objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    # Batch the small details into a few static draws per material.
    batches = {}
    for obj in meshes:
        if obj.data.shape_keys:
            obj.shape_key_clear()
        simplify_tiles(obj)
        reduce_detail(obj)
        if obj.parent:
            key = obj.parent.name
        elif obj.name.startswith("Portao_"):
            key = obj.name
        elif obj.users_collection[0].name in ("01 • Estrutura", "02 • Luminárias"):
            key = "Estrutura"
        elif obj.users_collection[0].name.startswith(("03", "04")):
            key = "Bancada e ferramentas"
        else:
            key = obj.name
        batches.setdefault(key, []).append(obj)

    exported = []
    for name, batch in batches.items():
        active = next(o for o in batch if not o.parent)
        if len(batch) > 1:
            bpy.context.view_layer.objects.active = active
            for obj in batch:
                obj.select_set(True)
            bpy.ops.object.join()
            active.name = name
            bpy.ops.object.select_all(action="DESELECT")
        active.animation_data_clear()
        active.data.validate()
        active.data.name = name
        if active.data.uv_layers:
            active.data.uv_layers.active_index = 0
            active.data.uv_layers[0].active_render = True
        exported.append(active)
    for obj in exported:
        obj.select_set(True)

    DEST.parent.mkdir(exist_ok=True, parents=True)
    result = bpy.ops.export_scene.gltf(
        filepath=str(DEST),
        use_selection=True,
        export_animations=False,
        export_morph=False,
        export_lights=False,
        export_cameras=False,
        export_yup=True,
        export_image_format="JPEG",
        export_jpeg_quality=88,
    )
    if "FINISHED" not in result:
        raise RuntimeError("Failed to export garage and courtyard")
    triangles = sum(len(obj.data.loop_triangles) for obj in exported)
    print(f"Garage: {len(exported)} batches, {triangles} triangles")


if __name__ == "__main__":
    main()
