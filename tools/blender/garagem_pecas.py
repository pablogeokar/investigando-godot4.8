"""Small batches of independently editable garage joinery and turned hardware."""

import itertools
from functools import lru_cache
from math import cos, sin, tau

import bmesh
import bpy
from mathutils import Matrix, Vector


@lru_cache(maxsize=1024)
def block(span, r):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, verts=bm.verts[:], vec=Vector(span))
    if r:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(r, min(span) * 0.4), segments=1)
    bm.verts.index_update()
    mesh = [tuple(v.co) for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return mesh


class Part:
    def __init__(self, name):
        self.name = name
        self.v = []
        self.f = []
        self.surfaces = []
        self.smooth = []
        self.uv = []

    def face(self, indices, material, smooth=False):
        self.f.append(indices)
        self.surfaces.append(material)
        self.smooth.append(smooth)

    def point(self, loc, uv=None):
        self.v.append(loc)
        self.uv.append(uv)
        return len(self.v) - 1

    def box(self, p, size, m, b=0.003, rot=None):
        points, faces = block(tuple(size), b)
        start = len(self.v)
        center = Vector(p)
        longest = max(range(3), key=lambda i: size[i])
        for xyz in points:
            vec = Vector(xyz)
            uv = None
            if m.get("wood"):
                # Grain follows the long axis even on braces and pitched rafters.
                uv = (
                    (vec[(longest + 1) % 3] + 0.82 * vec[(longest + 2) % 3]) / 0.93
                    + start * 0.00567,
                    vec[longest] / 2.54 + start * 0.0104,
                )
            self.point(center + (rot @ vec if rot else vec), uv)
        for f in faces:
            self.face(tuple(i + start for i in f), m)

    def bar(self, a, b, width, depth, m, bevel=0.004):
        a, b = Vector(a), Vector(b)
        d = b - a
        self.box(
            (a + b) / 2, (width, depth, d.length), m, bevel, d.to_track_quat("Z", "Y").to_matrix()
        )

    def lathe(self, p, rings, m, n=16, axis=(0, 0, 1)):
        rot = Vector((0, 0, 1)).rotation_difference(Vector(axis).normalized()).to_matrix()
        origin = Vector(p)
        prev = None
        for h, r in rings:
            row = [
                self.point(origin + rot @ Vector((r * cos(i * tau / n), r * sin(i * tau / n), h)))
                for i in range(n)
            ]
            if prev:
                for i in range(n):
                    self.face((prev[i - 1], prev[i], row[i], row[i - 1]), m, True)
            else:
                self.face(row[::-1], m)
            prev = row
        self.face(prev, m)

    def rod(self, a, b, r, m, n=10):
        axis = Vector(b) - Vector(a)
        if axis.length > 0.0001:
            self.lathe(a, [(0, r), (axis.length, r)], m, n, axis)

    def chain(self, pts, r, mat, n=8):
        for a, b in itertools.pairwise(pts):
            self.rod(a, b, r, mat, n)

    def finish(self, parent=None):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.v, [], self.f)
        mesh.update()
        slots = {m: i for i, m in enumerate(dict.fromkeys(self.surfaces))}
        for m in slots:
            mesh.materials.append(m)
        for f, m, s in zip(mesh.polygons, self.surfaces, self.smooth):
            f.material_index = slots[m]
            f.use_smooth = s
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        if parent:
            obj.parent = parent
        if any(p is not None for p in self.uv):
            layer = mesh.uv_layers.new()
            for loop in mesh.loops:
                i = loop.vertex_index
                layer.data[loop.index].uv = self.uv[i] or (0, 0)
        return obj


def project(obj):
    """Planar mapping for ceramic, stonework and the timber parts of furniture."""
    mesh = obj.data
    needs_wood = not mesh.uv_layers

    def needs_uv(m):
        return m and ((needs_wood and m.get("wood")) or m.name.startswith("Tijolo"))

    if not any(needs_uv(m) for m in mesh.materials):
        return
    layer = mesh.uv_layers.active or mesh.uv_layers.new()
    for f in mesh.polygons:
        m = mesh.materials[f.material_index]
        if not needs_uv(m):
            continue
        axis = max(range(3), key=lambda a: abs(f.normal[a]))
        i, j = (axis + 1) % 3, (axis + 2) % 3
        if m.get("wood"):
            coords = [mesh.vertices[v].co for v in f.vertices]
            if max(v[i] for v in coords) - min(v[i] for v in coords) > max(
                v[j] for v in coords
            ) - min(v[j] for v in coords):
                i, j = j, i
        for loop in f.loop_indices:
            p = mesh.vertices[mesh.loops[loop].vertex_index].co
            layer.data[loop].uv = (
                (p[i], p[j] / 1.35) if m.get("wood") else (p[i] * 1.95, p[j] * 1.95)
            )


def rotation(axis, angle):
    return Matrix.Rotation(angle, 3, axis)
