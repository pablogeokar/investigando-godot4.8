"""Common rest pose, skeleton, presentation studio and export for the introduction."""

from math import cos, pi, radians, sin

import bpy
from mathutils import Matrix, Quaternion, Vector
from suspects import Figure


class CinematicFigure(Figure):
    """Shared A-pose and FK hierarchy of the two introductory characters."""

    def arms(self, coat, skin, shoulder):
        super().arms(coat, skin, shoulder)

        # Author an A-pose in rest space. Apply the same transforms to joints
        # and to the weighted sleeve rings, without leaving a frame-1 pose.
        def bend(p, degrees):
            return (
                Matrix.Translation(p)
                @ Matrix.Rotation(radians(degrees), 4, "Y")
                @ Matrix.Translation(-p)
            )

        transforms = {}
        for side, s in enumerate((-1, 1)):
            arm, forearm, wrist = (part + str(side) for part in ("arm", "forearm", "wrist"))
            pivot = Vector((-s * 0.19, 0, 1.35 * self.height_scale))
            elbow = Vector(self.elbows[forearm])
            elbow.z *= self.height_scale
            upper = transforms[arm] = bend(pivot, s * 27)
            lower = transforms[forearm] = upper @ bend(elbow, s * 12)
            hand = lower @ bend(self.links[wrist][0], -s * 22)
            arm_joint = upper @ elbow
            self.elbows[forearm] = (arm_joint.x, arm_joint.y, arm_joint.z / self.height_scale)
            for key, (a, b, parent) in self.links.items():
                if key == wrist or transforms.get(parent) is hand:
                    transforms[key] = hand
                    self.links[key] = (hand @ a, hand @ b, parent)
        identity = Matrix.Identity(4)
        for i, bone in enumerate(self.parts):
            other, w = self.blends.get(i, (None, 0))
            if bone in transforms or other in transforms:
                p = Vector(self.vertices[i])
                self.vertices[i] = (transforms.get(bone, identity) @ p).lerp(
                    transforms.get(other, identity) @ p, w
                )

    def animate(self, rig):
        # One root for the cinematic rig. Keep the project's joint names so
        # the exported figure can be animated using the same conventions.
        bpy.ops.object.mode_set(mode="EDIT")
        bones = rig.data.edit_bones
        root = bones.new("root")
        root.head, root.tail, root.use_deform = (0, 0, 0), (0, 0.18, 0), False
        bones["hips"].parent = root
        bones["spine"].parent = bones["hips"]
        bones["hips"].tail = bones["spine"].head
        bones["spine"].tail = (0, 0, 1.35 * self.height_scale)
        bones["head"].head.z = 1.486 * self.height_scale
        for s in ("0", "1"):
            bones["leg" + s].parent = bones["hips"]
            for a, b in [("arm", "forearm"), ("forearm", "wrist"), ("leg", "knee")]:
                bones[a + s].tail = bones[b + s].head
        bpy.ops.object.mode_set(mode="OBJECT")
        rig.data.display_type = "STICK"

    def pose(self, clip, t):
        return {}


def studio(scene):
    """A separate, non-exported portrait studio. Hide equipment in modelling views."""
    collection = bpy.data.collections.new("Estúdio")
    scene.collection.children.link(collection)

    def place(data, position, target=None):
        obj = bpy.data.objects.new(data.name, data)
        collection.objects.link(obj)
        obj.location = position
        if target is not None:
            obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
        obj.hide_set(True)
        return obj

    scene.world = bpy.data.worlds.new("Luz ambiente")
    scene.world.use_nodes = True
    sky = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
    sky.inputs[0].default_value = (0.32, 0.34, 0.39, 1)
    sky.inputs[1].default_value = 0.52
    for name, loc, energy, size, color in [
        ("Janela", (-2.4, -3.6, 3.3), 420, 2.9, (1, 0.89, 0.79)),
        ("Rebatedor", (2.3, -2.8, 1.5), 135, 2.6, (0.77, 0.86, 1)),
        ("Recorte", (1.7, 1.3, 3.0), 360, 1.9, (1, 0.83, 0.62)),
    ]:
        light = bpy.data.lights.new(name, "AREA")
        light.energy, light.size, light.color = energy, size, color
        place(light, loc, (0, 0, 1.17))

    # Seamless cove catches both the cast shadow and the warm rim light.
    profile = (
        [(-10, -0.001)]
        + [(1.2 + 1.8 * sin(i * pi / 32), 1.799 - 1.8 * cos(i * pi / 32)) for i in range(17)]
        + [(3, 10)]
    )
    mesh = bpy.data.meshes.new("Fundo contínuo")
    mesh.from_pydata(
        [(x, y, z) for y, z in profile for x in (-14, 14)],
        [],
        [(i, i + 1, i + 3, i + 2) for i in range(0, 2 * len(profile) - 2, 2)],
    )
    for p in mesh.polygons:
        p.use_smooth = True
    material = bpy.data.materials.new("Linho")
    material.use_nodes = True
    backdrop = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    backdrop.inputs[0].default_value = (0.24, 0.208, 0.172, 1)
    backdrop.inputs["Roughness"].default_value = 0.92
    mesh.materials.append(material)
    place(mesh, (0, 0, 0))
    camera = bpy.data.cameras.new("Corpo inteiro")
    camera.type = "ORTHO"
    camera.ortho_scale = 1.98
    scene.camera = place(camera, (1.25, -4.7, 1.45), (0, 0, 0.9))
    portrait = bpy.data.cameras.new("Retrato")
    portrait.lens = 86
    place(portrait, (0.55, -1.38, 1.63), (0, 0, 1.52))
    try:
        scene.render.engine = "CYCLES"
    except TypeError as exc:
        raise RuntimeError(
            f"Cycles is needed for the studio (current: {scene.render.engine})"
        ) from exc
    scene.cycles.samples = 24
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1200, 1600
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Khronos PBR Neutral"


def export_character(figure, title, destination, *, exposure=-0.92, center=0.90):
    # Only replace a clean startup scene. Never clear an open Blender project.
    window = bpy.context.window
    previous = window.scene
    if (
        bpy.data.filepath
        or bpy.data.is_dirty
        or len(bpy.data.scenes) != 1
        or set(previous.objects.keys()) != {"Cube", "Camera", "Light"}
    ):
        raise RuntimeError("Start from a fresh Blender session")
    scene = bpy.data.scenes.new(title)
    window.scene = scene
    rig, obj = figure.build(scene)
    if obj.data.validate():
        raise ValueError("Invalid mesh")
    bpy.context.view_layer.update()
    print(
        title,
        len(obj.data.vertices),
        "verts,",
        len(obj.data.loop_triangles),
        "triangles,",
        len(rig.data.bones),
        "bones,",
        obj.dimensions[:],
    )
    result = bpy.ops.export_scene.gltf(
        filepath=str(destination.with_name(figure.name + ".glb")),
        use_selection=True,
        use_active_scene=True,
        export_animations=False,
        export_yup=True,
        export_image_format="AUTO",
        export_vertex_color="MATERIAL",
    )
    if "FINISHED" not in result:
        raise RuntimeError(f"Could not export {figure.name}.glb")
    rig.rotation_euler.z = pi  # Face the Blender front view after the Godot export.
    rig.select_set(False)
    bpy.context.view_layer.objects.active = obj
    studio(scene)
    scene.view_settings.exposure = exposure
    scene.camera.data.ortho_scale += 4 * (center - 0.90)
    scene.camera.location.z += center - 0.90
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.overlay.show_overlays = False
            view.shading.type = "MATERIAL"
            view.region_3d.view_perspective = "ORTHO"
            view.region_3d.view_rotation = Quaternion((1, 0, 0), pi / 2)
            view.region_3d.view_location = (0, 0, center)
            region = next(r for r in area.regions if r.type == "WINDOW")
            aspect = region.width / max(1, region.height)
            view.region_3d.view_distance = max(2.7, aspect * 1.45)
    bpy.data.scenes.remove(previous)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(destination), compress=True)
