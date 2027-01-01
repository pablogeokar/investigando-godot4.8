"""Check the baked performances of the introduction without changing the saved file.

blender -b tools/blender/Investigando_Intro.blend --python-exit-code 1 -P tools/blender/check_intro.py
"""

from math import isclose, pi

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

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


def positions(obj, graph):
    result = obj.evaluated_get(graph)
    pts = np.empty((len(result.data.vertices), 3), np.float32)
    result.data.vertices.foreach_get("co", pts.ravel())
    transform = np.array(result.matrix_world)
    return pts @ transform[:3, :3].T + transform[:3, 3]


def check_gate(scene, points):
    """Conservative envelope of both planks, including the thickness of their rails."""
    for key, sign in (("D", -1), ("E", 1)):
        leaf = scene.objects["Portao_" + key]
        transform = np.array(leaf.matrix_world.inverted())
        local = points @ transform[:3, :3].T + transform[:3, 3]
        u = local[:, 0] * sign
        inside = (u > 0) & (u < 2) & (local[:, 1] > -0.04) & (local[:, 1] < 0.155)
        assert not inside.any(), (scene.frame_current, key, "gate overlap")


def check_action(scene):
    rico = scene.objects["Sr_Rico"]
    killer = scene.objects["Assassino_Anonimo"]
    face = scene.objects["sr_rico"].data.shape_keys.key_blocks
    graph = bpy.context.evaluated_depsgraph_get()
    endpoints = {}
    deviation = 0
    low = 10
    for f in range(1, 631):
        scene.frame_set(f)
        assert scene.camera.name == ("Cam_Shot01" if f <= 300 else "Cam_Shot02")
        assert not scene.objects["assassino"].hide_render
        assert face["Olhos_fechados"].value == (1 if f >= 301 else 0), (f, "eyelids")
        if f >= 301:
            assert face["Pavor"].value == face["Folego"].value == 0, (f, "facial movement")
        if f == 120:
            head = rico.pose.bones["head"]
            # The face turns back towards the threat while the hips keep moving forward.
            rotation = rico.matrix_world @ head.matrix @ head.bone.matrix_local.inverted()
            gaze = rotation.to_3x3() @ Vector((0, 1, 0))
            assert gaze.y < 0 and face["Pavor"].value > 0.9
        if f in (120, 219, 300):
            endpoints[f] = (rico.location - killer.location).xy.length
        if 295 <= f <= 300:
            hand = killer.matrix_world @ killer.pose.bones["middle0_0"].head
            jacket = rico.matrix_world @ rico.pose.bones["arm1"].head
            assert (hand - jacket).length < 0.12, (f, "missed shoulder")
        for name in ("sr_rico", "assassino"):
            if f > 529 and name == "sr_rico":
                continue
            pts = positions(scene.objects[name], graph)
            assert np.isfinite(pts).all(), (f, name)
            h = pts[:, 2].min()
            assert h >= -0.001, (f, name, "floor", h)
            low = min(h, low)
            if 301 <= f <= 529 and name == "sr_rico":
                assert h < 0.009, (f, "ground contact", h)
            if pts[:, 1].max() > 10.6 and pts[:, 1].min() < 12.9:
                check_gate(scene, pts)
        if f in (301, 465, 520):
            endpoints[f] = rico.matrix_world @ rico.pose.bones["hips"].head
        if 301 <= f <= 460:
            for i, side in enumerate((1, -1)):
                wrist = killer.matrix_world @ killer.pose.bones["wrist" + str(i)].head
                shoulder = rico.pose.bones["arm" + str(i)].head
                target = rico.matrix_world @ (shoulder + Vector((0.084 * side, -0.028, 0.06)))
                deviation = max(deviation, (wrist - target).length)
    assert deviation < 0.006, deviation
    assert endpoints[120] > endpoints[219] > endpoints[300]
    assert endpoints[465].y - endpoints[301].y > 3.7
    assert endpoints[301].z - endpoints[520].z > 0.20
    assert killer.location.y > 18
    print(f"Chase and drag: 630 frames, lowest point {low:.4f} m, grip error {deviation:.5f} m")


def check_group(scene):
    rigs = [scene.objects[n] for n in SUSPECTS]
    assert all(o.location.z < -5 for o in rigs)
    for f in range(631, 961):
        scene.frame_set(f)
        assert scene.camera.name == "Cam_Shot03" and scene.objects["assassino"].hide_render
        if f <= 760:
            for key in ("Portao_D", "Portao_E"):
                assert isclose(abs(scene.objects[key].rotation_euler.z), pi / 2, abs_tol=0.0001)
        for rig in rigs:
            assert rig.location.z > -0.1
            if f >= 830:
                head = rig.matrix_world @ rig.pose.bones["head"].tail
                x, y, z = world_to_camera_view(scene, scene.camera, head)
                assert 0 < x < 1 and 0 < y < 1 and z > 0, (rig.name, f, x, y)
    print("All eight suspects in camera at the end of the orbit")


def check_titles(scene):
    lines = sorted(
        [o for o in scene.objects if o.type == "FONT" and not o.name.startswith("Sombra")],
        key=lambda o: o.name,
    )
    assert len(lines) == 5
    for f in range(961, 1201):
        scene.frame_set(f)
        assert scene.camera.name == "Cam_Shot04"
        for obj, cue in zip(lines, (970, 1005, 1045, 1090, 1135), strict=True):
            assert obj.hide_render == (f < cue)
            assert obj.parent == scene.camera and obj.data.font.packed_file
    print("Five editable titles with embedded typefaces at the scripted cues")


def check():
    scene = bpy.context.scene
    assert scene.name == "Investigando_Intro"
    assert (scene.frame_start, scene.frame_end, scene.render.fps) == (1, 1200, 30)
    assert (scene.render.resolution_x, scene.render.resolution_y) == (1920, 1080)
    assert scene.render.resolution_percentage == 100 and scene.render.fps_base == 1
    assert scene.render.ffmpeg.codec == "H264"
    assert not bpy.data.libraries
    assert all(img.packed_file for img in bpy.data.images if img.source == "FILE")
    assert sorted(m.frame for m in scene.timeline_markers if m.camera) == [1, 301, 631, 961]
    frame = scene.frame_current
    try:
        check_action(scene)
        check_group(scene)
        check_titles(scene)
        print("OK: Investigando, 40 s at 30 fps")
    finally:
        scene.frame_set(frame)


if __name__ == "__main__":
    check()
