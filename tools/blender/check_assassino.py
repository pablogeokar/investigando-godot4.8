"""Check export, joint compatibility with Sr. Rico and cape deformation.
blender -b --factory-startup --python-exit-code 1 -P tools/blender/check_assassino.py
"""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

from check_deformation import MAX_STRETCH, MIN_EDGE, check_sleeves, coordinates, lengths


def load(path):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    (rig,) = [o for o in set(bpy.context.scene.objects) - before if o.type == "ARMATURE"]
    (mesh,) = [o for o in rig.children if o.type == "MESH"]
    assert mesh.find_armature() == rig
    return rig, mesh


def skeleton(rig):
    return {b.name: b.parent.name if b.parent else None for b in rig.data.bones}


def check(path=HERE / "assassino.glb"):
    rico, _ = load(HERE / "sr_rico.glb")
    actions = set(bpy.data.actions)
    rig, body = load(path)
    assert set(bpy.data.actions) == actions and not rig.animation_data
    expected = skeleton(rico)
    expected.update(capa_alta="spine", capa_meio="capa_alta", capa_barra="capa_meio")
    assert skeleton(rig) == expected
    mesh = body.data
    assert mesh.uv_layers.active and mesh.color_attributes.active_color
    for name in ("lã", "couro", "linho", "forro"):
        mat = mesh.materials["assassino_" + name]
        images = [node.image for node in mat.node_tree.nodes if node.type == "TEX_IMAGE"]
        assert {image.name for image in images} == {
            "Assassino_" + name,
            "Assassino_" + name + "_normal",
        }, name
        assert all(tile.packed_file and tuple(tile.size) == (512, 512) for tile in images), name
        assert any(p.material_index == mesh.materials.find(mat.name) for p in mesh.polygons)
    assert mesh.materials.find("assassino_sombra") >= 0
    weighted = {group.index: [] for group in body.vertex_groups}
    for v in mesh.vertices:
        assert abs(sum(g.weight for g in v.groups) - 1) < 0.0001, v.index
        for g in v.groups:
            if g.weight > 0:
                weighted[g.group].append(v.index)
    group = {g.name: weighted[g.index] for g in body.vertex_groups}
    assert all(group[name] for name in expected if name != "root")
    rest = coordinates(mesh)
    assert np.isfinite(rest).all()
    height = np.ptp(rest @ np.array(body.matrix_world[2][:3]))
    assert 1.79 < height < 1.84, height
    edges = np.empty((len(mesh.edges), 2), dtype=np.int32)
    mesh.edges.foreach_get("vertices", edges.ravel())
    check_sleeves(body, edges)
    base = np.maximum(lengths(rest, edges), MIN_EDGE)
    for name, axis, angle, child, fixed in [
        ("head", (0, 0, 1), 0.47, "head", "hips"),
        ("arm0", (0, 1, 0), 0.38, "wrist0", "wrist1"),
        ("forearm1", (1, 0, 0), 0.68, "index1_1", "spine"),
        ("index0_0", (1, 0, 0), 0.36, "index0_2", "middle0_2"),
        ("knee0", (1, 0, 0), 0.45, "ankle0", "ankle1"),
        ("leg1", (1, 0, 0), 0.31, "ankle1", "capa_alta"),
        ("capa_alta", (1, 0, 0), -0.3, "capa_barra", "hips"),
        ("capa_meio", (1, 0, 0), -0.4, "capa_barra", "head"),
        ("capa_barra", (1, 0, 0), -0.35, "capa_barra", "ankle0"),
    ]:
        bone = rig.pose.bones[name]
        basis = bone.bone.matrix_local.to_quaternion()
        bone.rotation_mode = "QUATERNION"
        bone.rotation_quaternion = basis.inverted() @ Quaternion(axis, angle) @ basis
        graph = bpy.context.evaluated_depsgraph_get()
        moved = coordinates(body.evaluated_get(graph).data)
        dist = np.linalg.norm(moved - rest, axis=1)
        assert dist[group[child]].max() > 0.005 and dist[group[fixed]].max() < 0.0001, name
        stretch = lengths(moved, edges) / base
        print(name, float(stretch.max()))
        assert stretch.max() <= MAX_STRETCH, (name, edges[stretch.argmax()])
        bone.rotation_quaternion = Quaternion()
    print(f"OK: Assassino, {height:.3f} m, {len(expected)} bones")


if __name__ == "__main__":
    check()
