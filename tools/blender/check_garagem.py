"""Validate the standalone garage, including the path for the future actors.

blender -b --factory-startup --python-exit-code 1 -P tools/blender/check_garagem.py
"""

import json
from math import pi
from pathlib import Path

import bpy
import numpy as np


def vertices(obj):
    points = np.empty((len(obj.data.vertices), 3), dtype=np.float32)
    obj.data.vertices.foreach_get("co", points.ravel())
    assert np.isfinite(points).all(), obj.name
    return points


def world(obj):
    transform = np.array(obj.matrix_world)
    return vertices(obj) @ transform[:3, :3].T + transform[:3, 3]


def check(path):
    # Check the GLB itself before Blender can resolve any external resources.
    with path.open("rb") as stream:
        assert stream.read(4) == b"glTF"
        stream.seek(12)
        length = int.from_bytes(stream.read(4), "little")
        assert stream.read(4) == b"JSON"
        doc = json.loads(stream.read(length))
    assert not any(doc.get(k) for k in ("cameras", "animations", "skins"))
    assert "KHR_lights_punctual" not in doc.get("extensionsUsed", [])
    assert all("bufferView" in image for image in doc["images"])
    assert all("uri" not in buffer for buffer in doc["buffers"])
    for m in doc["materials"]:
        assert "emissiveTexture" not in m and not any(m.get("emissiveFactor", [])), m["name"]

    scene = bpy.context.scene
    before = set(scene.objects)
    assert "FINISHED" in bpy.ops.import_scene.gltf(filepath=str(path))
    meshes = {o.name: o for o in set(scene.objects) - before}
    assert all(o.type == "MESH" and not o.parent for o in meshes.values())
    assert len(meshes) == len(doc["meshes"])
    car = world(meshes["Sedã | garagem"])
    assert 4.4 < np.ptp(car[:, 1]) < 4.8
    assert car[:, 0].max() < -1.0
    assert "Bancada · marcenaria" in meshes and "Oficina | Armário de peças" in meshes

    # Bound the whole swept arc, then test the corridor with the doors fully open.
    for name, sign in [("Portao_E", -1), ("Portao_D", 1)]:
        door = meshes[name]
        assert 1.97 < sign * door.location.x < 2.06
        radius = np.linalg.norm(vertices(door)[:, :2], axis=1).max()
        assert door.location.y - radius > car[:, 1].max(), name
        door.rotation_mode = "XYZ"
        door.rotation_euler.z = sign * pi / 2
    bpy.context.view_layer.update()
    low, high = (-1, 0, 0.01), (1, 15, 2.1)
    for obj in meshes.values():
        coords = world(obj)
        triangles = np.empty((len(obj.data.loop_triangles), 3), dtype=np.int32)
        obj.data.loop_triangles.foreach_get("vertices", triangles.ravel())
        points = coords[triangles]
        overlap = (points.max(axis=1) > low) & (points.min(axis=1) < high)
        assert not overlap.all(axis=1).any(), obj.name
    print(f"OK: {len(meshes)} meshes, {len(doc['images'])} embedded maps, 2 m clear path")


if __name__ == "__main__":
    check(Path(__file__).with_name("garagem.glb"))
