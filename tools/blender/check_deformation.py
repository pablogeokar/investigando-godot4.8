"""Check the exported models with Blender 5.3, including their skinning and motion.

blender -b --factory-startup --python-exit-code 1 -P tools/blender/check_deformation.py
"""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from suspects import CARDS, OUT

CLIPS = ("Idle-loop", "Walk-loop", "OpenDoor", "Suggest", "React", "Eliminated", "Celebrate-loop")
# Avoid magnifying submillimetre details in buttons, hair and knuckles.
MIN_EDGE = 0.005
MAX_STRETCH = 1.8


def coordinates(mesh):
    points = np.empty((len(mesh.vertices), 3), dtype=np.float32)
    mesh.vertices.foreach_get("co", points.ravel())
    return points


def lengths(points, edges):
    return np.linalg.norm(points[edges[:, 0]] - points[edges[:, 1]], axis=1)


def check_sleeves(model, edges):
    """The torso and both forearms must share a surface, even at full extension."""
    vertices = model.data.vertices
    neighbors = [[] for _ in vertices]
    for a, b in edges.tolist():
        neighbors[a].append(b)
        neighbors[b].append(a)
    required = {model.vertex_groups[bone].index for bone in ("spine", "forearm0", "forearm1")}
    seen = set()
    for start in range(len(vertices)):
        if start in seen:
            continue
        groups = set()
        stack = [start]
        seen.add(start)
        while stack:
            index = stack.pop()
            groups.update(g.group for g in vertices[index].groups if g.weight > 0.9)
            for other in neighbors[index]:
                if other not in seen:
                    stack.append(other)
                    seen.add(other)
        if required <= groups:
            return
    raise AssertionError(f"{model.name}: disconnected sleeves")


def check_portrait(model, name):
    """The jaw uses vertex paint where the portrait texture fades to white."""
    mesh = model.data
    index = mesh.materials.find(name + "_portrait")
    assert index >= 0, (name, "missing portrait material")
    nodes = mesh.materials[index].node_tree.nodes
    (image,) = [n.image for n in nodes if n.type == "TEX_IMAGE"]
    assert image.name == "Rosto_" + name and image.packed_file, (name, image.name)
    assert mesh.uv_layers.active, (name, "missing face UVs")
    color = mesh.color_attributes.active_color
    assert color, (name, "missing vertex colour")
    samples = set()
    head = model.vertex_groups["head"].index
    for face in mesh.polygons:
        if face.material_index == index:
            # No garment or prop may reuse UVs from the portrait sheet.
            for i in face.vertices:
                assert any(g.group == head and g.weight > 0.99 for g in mesh.vertices[i].groups), (
                    name, "portrait material outside the head", i
                )
            samples.update(face.vertices if color.domain == "POINT" else face.loop_indices)
    assert samples, (name, "empty portrait")
    paint = np.array([color.data[i].color[:3] for i in samples])
    assert paint.min() < 0.8 and paint.max() > 0.98, (name, "lost jaw tint")

    for part, label in (("cloth", "Tecido_" + name), ("hair", "Fios_de_cabelo")):
        index = mesh.materials.find(name + "_" + part)
        assert index >= 0, (name, "missing material", part)
        nodes = mesh.materials[index].node_tree.nodes
        (tile,) = [n.image for n in nodes if n.type == "TEX_IMAGE"]
        assert tile.packed_file and tile.name.split(".")[0] == label, (name, part, tile.name)
        coords = {tuple(mesh.uv_layers.active.data[i].uv)
                  for face in mesh.polygons if face.material_index == index for i in face.loop_indices}
        assert len(coords) > 16, (name, "missing texture coordinates", part)


def load_character(name):
    scene = bpy.context.scene
    before = set(scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(OUT / (name + ".glb")))
    objects = set(scene.objects) - before
    (rig,) = [obj for obj in objects if obj.type == "ARMATURE"]
    (model,) = [obj for obj in rig.children if obj.type == "MESH"]
    assert model.find_armature() == rig, name
    data = rig.animation_data
    data.use_nla = False
    actions = {track.name: track.strips[0] for track in data.nla_tracks}
    assert set(actions) == set(CLIPS), (name, list(actions))

    mesh = model.data
    weighted = set()
    for vertex in mesh.vertices:
        assert abs(sum(g.weight for g in vertex.groups) - 1) < 1e-4, (name, vertex.index)
        weighted.update(g.group for g in vertex.groups if g.weight > 0)
    for side in range(2):
        for finger in ("thumb", "index", "middle", "ring", "little"):
            for joint in range(3):
                bone = f"{finger}{side}_{joint}"
                assert model.vertex_groups[bone].index in weighted, (name, bone)

    edges = np.empty((len(mesh.edges), 2), dtype=np.int32)
    mesh.edges.foreach_get("vertices", edges.ravel())
    check_portrait(model, name)
    check_sleeves(model, edges)
    rest = np.maximum(lengths(coordinates(mesh), edges), MIN_EDGE)
    return model, data, actions, edges, rest


def check():
    characters = {name: load_character(name) for name in CARDS}
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    for clip in CLIPS:
        ranges = set()
        for _, data, actions, _, _ in characters.values():
            strip = actions[clip]
            data.action = strip.action
            data.action_slot = strip.action_slot
            ranges.add(tuple(strip.action.frame_range))
        # All suspects must animate for the same duration within a given clip.
        ((start, end),) = ranges
        assert end > start, clip
        peak = 0
        first = {}
        moving = set()
        for sample, frame in enumerate(np.linspace(start, end, 13)):
            scene.frame_set(int(frame), subframe=float(frame - int(frame)))
            for name, (model, _, _, edges, rest) in characters.items():
                pose = coordinates(model.evaluated_get(graph).data)
                assert np.isfinite(pose).all(), (name, clip, frame)
                if sample == 0:
                    first[name] = pose
                elif np.max(np.abs(first[name] - pose)) > 0.0001:
                    moving.add(name)
                ratio = lengths(pose, edges) / rest
                peak = max(peak, float(ratio.max()))
                assert peak <= MAX_STRETCH, (name, clip, frame, edges[ratio.argmax()], peak)
        assert moving == set(characters), (clip, "static models", set(characters) - moving)
        print(f"{clip}: max edge stretch {peak:.3f}x")
    print(f"OK: {len(characters)} characters, {len(CLIPS)} animations each, 13 poses per animation")


if __name__ == "__main__":
    check()
