"""Export the ten performances in world space, with no video rendering.

blender -b tools/blender/Investigando_Intro.blend --python-exit-code 1 -P tools/blender/export_intro_actors.py
"""

import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import intro_suspeitos
sys.path.pop(0)

OUT = HERE.parents[1] / "assets/models/intro"
LEADS = ("Sr_Rico", "Assassino_Anonimo")
SUSPECTS = (
    "Madame_Violeta",
    "Delegado_Moura",
    "Dra_Verde",
    "Sr_Marinho",
    "Coronel_Brandao",
    "Dona_Branca",
    "Professor_Lima",
    "Srta_Rosa",
)


def wide_cast(scene):
    # Back row ~3.2 m from Rico. The front pair stays inside the lanes
    # between the body, sedan and workbench. The open doors swing inward.
    # Each mark specifies entry, final position, heading and number of steps.
    marks = {
        "madame_violeta": ((-0.50, 6.84), (-0.44, 9.44), -149, 9),
        "delegado_moura": ((-1.53, 13.08), (-1.14, 10.91), 204, 7),
        "dra_verde": ((-0.74, 13.26), (-0.46, 11.44), 190, 6),
        "sr_marinho": ((0.03, 14.03), (0.18, 11.65), 184, 7),
        "coronel_brandao": ((0.76, 14.16), (0.90, 11.62), 178, 8),
        "dona_branca": ((1.45, 12.67), (1.49, 10.29), 167, 9),
        "professor_lima": ((2.65, 11.74), (2.91, 10.67), 147, 5),
        "srta_rosa": ((2.17, 6.58), (2.05, 9.47), 139, 9),
    }
    for index, (name, _, _, _, cue, _, lean, glance) in enumerate(intro_suspeitos.CAST):
        start, end, heading, steps = marks[name]
        intro_suspeitos.CAST[index] = name, start, end, heading, cue, steps, lean, glance
        intro_suspeitos.animate(scene.objects[name.title()], index)


def export_actor(scene, name, start, end):
    rig = scene.objects[name]
    mesh, = rig.children
    if not rig.animation_data or not rig.animation_data.action:
        raise RuntimeError(f"Missing performance for {name}")
    # Godot controls the ensemble's visibility at the cuts. In particular,
    # the assassin has hide_viewport keys that should not become a second clip.
    mesh.animation_data_clear()
    mesh.hide_viewport = mesh.hide_render = False
    bpy.ops.object.select_all(action="DESELECT")
    for obj in (rig, mesh):
        obj.hide_set(False)
        obj.select_set(True)
    bpy.context.view_layer.objects.active = rig
    scene.frame_start, scene.frame_end = start, end
    scene.frame_set(start)

    # Bake the *scene* range to keep the rig's world trajectory and the final
    # hold on Rico after his last pose key. Each clip starts at local time 0.
    result = bpy.ops.export_scene.gltf(
        filepath=str(OUT / (name.lower() + ".glb")),
        use_selection=True,
        use_active_scene=True,
        export_yup=True,
        export_vertex_color="MATERIAL",
        export_animation_mode="SCENE",
        export_anim_scene_split_object=False,
        export_force_sampling=True,
        export_frame_range=True,
        export_current_frame=True,
        export_anim_slide_to_zero=True,
        export_optimize_animation_keep_anim_armature=False,
    )
    if "FINISHED" not in result:
        raise RuntimeError(f"Cannot export {name}")


if __name__ == "__main__":
    scene = bpy.context.scene
    if not bpy.app.background or scene.name != "Investigando_Intro":
        raise RuntimeError("Run on Investigando_Intro.blend in background mode")
    if scene.render.fps != 30 or scene.render.fps_base != 1:
        raise RuntimeError("The intro requires 30 fps")
    # In SCENE mode the scene name becomes the glTF animation name.
    wide_cast(scene)
    OUT.mkdir(parents=True, exist_ok=True)
    scene.name = "perseguicao_arrasto"
    for name in LEADS:
        export_actor(scene, name, 1, 630)
    scene.name = "cerco"
    for name in SUSPECTS:
        export_actor(scene, name, 631, 960)
