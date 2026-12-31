"""Validate the standalone character, without touching the playable cast.

blender -b --factory-startup --python-exit-code 1 -P tools/blender/check_sr_rico.py
"""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_deformation import (
    MAX_STRETCH,
    MIN_EDGE,
    check_portrait,
    check_sleeves,
    coordinates,
    lengths,
)


def check():
    scene = bpy.context.scene
    before = set(scene.objects)
    actions = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(HERE / "sr_rico.glb"))
    objects = set(scene.objects) - before
    (rig,) = [o for o in objects if o.type == "ARMATURE"]
    (model,) = [o for o in rig.children if o.type == "MESH"]
    assert model.find_armature() == rig
    assert set(bpy.data.actions) == actions, "Unexpected animation clips"

    mesh = model.data
    rest = coordinates(mesh)
    assert np.isfinite(rest).all()
    height = np.ptp(rest @ np.array(model.matrix_world[2][:3]))
    assert 1.75 <= height <= 1.82, height
    assert mesh.uv_layers.active and mesh.color_attributes.active_color
    check_portrait(model, "sr_rico")
    edges = np.empty((len(mesh.edges), 2), dtype=np.int32)
    mesh.edges.foreach_get("vertices", edges.ravel())
    check_sleeves(model, edges)
    baseline = np.maximum(lengths(rest, edges), MIN_EDGE)

    parents = {"hips": "root", "spine": "hips", "head": "spine"}
    for s in ("0", "1"):
        parents.update({f"leg{s}": "hips", f"knee{s}": f"leg{s}", f"ankle{s}": f"knee{s}"})
        parents.update({f"arm{s}": "spine", f"forearm{s}": f"arm{s}", f"wrist{s}": f"forearm{s}"})
        for finger in ("thumb", "index", "middle", "ring", "little"):
            parent = f"wrist{s}"
            for j in range(3):
                bone = f"{finger}{s}_{j}"
                parents[bone] = parent
                parent = bone
    assert rig.data.bones["root"].parent is None
    for bone, parent in parents.items():
        assert rig.data.bones[bone].parent == rig.data.bones[parent], bone

    weighted = {g.index: [] for g in model.vertex_groups}
    for vertex in mesh.vertices:
        assert abs(sum(g.weight for g in vertex.groups) - 1) < 1e-4, vertex.index
        for g in vertex.groups:
            if g.weight > 0:
                weighted[g.group].append(vertex.index)
    for bone in parents:
        assert weighted[model.vertex_groups[bone].index], bone

    # Pose one joint at a time and check both an affected and an independent limb.
    peak = 1
    for joint, axis, angle, follows, fixed, distance in [
        ("forearm0", (1, 0, 0), 0.5, "wrist0", "ankle1", 0.05),
        ("head", (0, 0, 1), 0.42, "head", "hips", 0.03),
        ("knee1", (1, 0, 0), 0.55, "ankle1", "wrist0", 0.1),
        ("leg0", (1, 0, 0), 0.32, "ankle0", "ankle1", 0.1),
        ("ring1_0", (1, 0, 0), 0.35, "ring1_2", "middle1_2", 0.005),
    ]:
        bone = rig.pose.bones[joint]
        basis = bone.bone.matrix_local.to_quaternion()
        bone.rotation_mode = "QUATERNION"
        bone.rotation_quaternion = basis.inverted() @ Quaternion(axis, angle) @ basis
        graph = bpy.context.evaluated_depsgraph_get()
        pose = coordinates(model.evaluated_get(graph).data)
        assert np.isfinite(pose).all()
        movement = np.linalg.norm(pose - rest, axis=1)
        assert movement[weighted[model.vertex_groups[follows].index]].max() > distance, joint
        assert movement[weighted[model.vertex_groups[fixed].index]].max() < 1e-4, joint
        stretch = lengths(pose, edges) / baseline
        assert stretch.max() <= MAX_STRETCH, (joint, stretch.max(), edges[stretch.argmax()])
        peak = max(peak, stretch.max())
        bone.rotation_quaternion = Quaternion()
    print(f"OK: Sr. Rico, {height:.3f} m, {len(rig.data.bones)} bones, max stretch {peak:.3f}x")


if __name__ == "__main__":
    check()
