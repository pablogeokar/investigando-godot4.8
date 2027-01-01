"""Suspects converge on the garage for the third shot, in metres and frames."""

from math import acos, atan2, cos, hypot, pi, radians, sin, sqrt
from pathlib import Path

import bpy
from mathutils import Euler, Vector

# Left to right. Each actor has a starting mark, a standing mark, a facing
# angle, a cue, a step count, an initial lean and a first glance across the arc.
CAST = [
    ("madame_violeta", (-0.62, 6.08), (-0.64, 7.89), -111, 643, 9, 4, 33),
    ("delegado_moura", (-0.61, 10.40), (-0.57, 8.88), 232, 631, 5, -9, -44),
    ("dra_verde", (-0.39, 11.58), (-0.32, 9.75), 209, 656, 6, -14, 40),
    ("sr_marinho", (0.20, 12.29), (0.36, 10.17), 191, 671, 7, -3, 51),
    ("coronel_brandao", (0.92, 12.63), (1.11, 10.17), 169, 682, 8, -5, -50),
    ("dona_branca", (1.21, 11.54), (1.72, 9.75), 150, 662, 9, 2, -37),
    ("professor_lima", (2.17, 10.39), (2.10, 8.87), 124, 646, 5, -10, 47),
    ("srta_rosa", (2.22, 6.02), (2.18, 7.86), 110, 637, 9, 6, -30),
]


def ramp(x):
    t = max(0.0, min(1.0, x))
    return t * t * (3 - 2 * t)


def rotation(pitch=0.0, roll=0.0, yaw=0.0):
    return Euler(tuple(map(radians, (pitch, roll, yaw)))).to_quaternion()


def pose(rig, frame, name, q):
    bone = rig.pose.bones[name]
    basis = bone.bone.matrix_local.to_quaternion()
    bone.rotation_quaternion = basis.inverted() @ q @ basis
    bone.keyframe_insert("rotation_quaternion", frame=frame, group=name)


def walk(rig, start, end, facing, step, count, parity, frame):
    """Place each heel on alternating marks. The planted ankle stays in world space."""
    origin = Vector(start)
    path = Vector(end) - origin
    heading = atan2(-path.x, path.y)
    turn = (radians(facing) - heading + pi) % (2 * pi) - pi

    def mark(t):
        t = max(0.0, min(count - 1, t))
        yaw = heading + turn * ramp((t - count + 4.8) / 3.8)
        return origin + path * (t / (count - 1)), yaw

    def foot(t, sign):
        pos, angle = mark(t)
        return pos + Vector((cos(angle), sin(angle))) * (0.104 * sign), angle

    # Accelerate into the first step and bring both feet together on the last mark.
    t = step - 0.5
    if step < 1:
        t = step**2 / 2
    elif step > count - 1:
        t = count - 1 - (count - step) ** 2 / 2
    root, yaw = mark(t)
    rig.rotation_euler.z = yaw
    bones = rig.data.bones
    # Two-link IK in a vertical plane, plus independent foot yaw for the turn.
    moving = min(ramp(step), ramp(count - step))
    root -= Vector((cos(yaw), sin(yaw))) * (0.015 * sin(pi * step + parity * pi) * moving)
    offset = 0.0
    legs = []
    for side, sign in enumerate((1, -1)):
        key = str(side)
        contact = max(0, min(count - 1, int(step)))
        swing = (contact + parity) % 2 == side
        phase = step - contact
        if swing:
            # First and final steps are half length.
            a, angle = foot(contact - 1, sign)
            b, target_angle = foot(contact + 1, sign)
        else:
            a, angle = foot(contact, sign)
            b, target_angle = a, angle
        delta = a.lerp(b, ramp(phase)) - root
        along = delta.dot(Vector((-sin(yaw), cos(yaw))))
        across = delta.dot(Vector((cos(yaw), sin(yaw)))) - 0.104 * sign
        a = bones["knee" + key].head_local - bones["leg" + key].head_local
        b = bones["ankle" + key].head_local - bones["knee" + key].head_local
        h = -(a.z + b.z)
        lateral = (across + b.x) ** 2 - b.x**2
        lift = 0.046 * sin(pi * phase) ** 2 if swing else 0.0
        offset = min(offset, sqrt(max(0.001, h * h - along**2 - lateral)) - h + lift)
        legs.append(
            (key, a, b, along, across, lift, angle + (target_angle - angle) * ramp(phase) - yaw)
        )
    rig.location = (*root, offset)
    rig.keyframe_insert("location", frame=frame, group="Passos")
    rig.keyframe_insert("rotation_euler", frame=frame, group="Passos")
    for key, a, b, along, across, lift, angle in legs:
        # The knee sits forward of the hip and the heel flares out slightly.
        dz = -a.z - b.z + offset - lift
        depth = sqrt(dz**2 + (across + b.x) ** 2 - b.x**2)
        roll = atan2(b.x, depth) - atan2(across + b.x, dz)
        pitch = atan2(along, depth)
        u, v, d = hypot(a.y, a.z), hypot(b.y, b.z), hypot(along, depth)
        first = pitch + acos(min(1, (d * d + u * u - v * v) / (2 * d * u))) - atan2(a.y, -a.z)
        second = pitch - acos(min(1, (d * d + v * v - u * u) / (2 * d * v))) - atan2(b.y, -b.z)
        upper = Euler((first, roll, 0)).to_quaternion()
        lower = Euler((second - first, 0, 0)).to_quaternion()
        pose(rig, frame, "leg" + key, upper)
        pose(rig, frame, "knee" + key, lower)
        pose(
            rig,
            frame,
            "ankle" + key,
            (upper @ lower).inverted() @ Euler((0, 0, angle)).to_quaternion(),
        )
    pose(rig, frame, "hips", rotation(0, 0, 3 * sin(step * pi) * moving))
    return cos(step * pi + parity * pi) * moving


def gesture(rig, frame, actor, stride, recoil, breath):
    # Folders, book, fan and card belong to the existing hands. Keep those
    # grips in place while allowing the free arm to lead each reaction.
    for side, sign in enumerate((1, -1)):
        key = str(side)
        free = rig.data.bones["wrist" + key].head_local.z < 0.9
        swing = sign * stride * (15 if free else 1.8)
        if free:
            upper = rotation(swing - 3 + 9 * recoil, -sign * (3 + 7 * recoil))
            lower = rotation(12 + 6 * max(0, swing / 15) + 22 * recoil)
            palm = rotation(2 * breath, 0, -sign * 11)
        else:
            degree = (10, 2, 3, 12, 0, 3, 2, 0)[actor] * recoil
            upper = rotation(swing + 0.6 * degree + 0.8 * breath)
            lower = rotation(degree + 1.6 * breath)
            palm = rotation(0.7 * degree, 2 * breath)
        if actor == 7 and side == 1:
            # Rosa brings the camera-side hand up to her lips.
            upper = upper.slerp(rotation(45, 0), recoil)
            elbow = rotation(132, 8, -30)
            lower = lower.slerp(elbow, recoil)
            palm = palm.slerp(rotation(-12, 4, 0), recoil)
        if actor == 5:
            upper = rotation(2 * recoil + 0.4 * breath)
            lower = rotation(8 * recoil + 1.4 * breath)
        if actor == 4:
            upper = rotation(swing + 4 * recoil, -sign * (4 + 3 * recoil))
            lower = rotation(7 + 12 * recoil)
        pose(rig, frame, "arm" + key, upper)
        pose(rig, frame, "forearm" + key, lower)
        pose(rig, frame, "wrist" + key, palm)


def animate(rig, actor):
    name, start, end, facing, cue, count, lean, glance = CAST[actor]
    rig.animation_data_clear()
    rig.rotation_mode = "XYZ"
    for bone in rig.pose.bones:
        bone.rotation_mode = "QUATERNION"
        bone.rotation_quaternion.identity()
    rig.location = (*start, -10)
    rig.keyframe_insert("location", frame=630, group="Passos")
    period = (15, 17, 16, 16, 15, 15, 18, 14)[actor]
    arrival = cue + period * count
    beat = arrival + 37 + actor % 3 * 9
    for frame in sorted({631, 960, arrival, *range(cue, arrival), *range(631, 960, 6)}):
        step = min(count, max(0, (frame - cue) / period))
        stride = walk(rig, start, end, facing, step, count, actor % 2, frame)
        breath = sin((frame - 631) * 2 * pi / (83 + actor * 3) + actor)
        alarm = ramp((frame - arrival + 29) / 25) * (1 - 0.69 * ramp((frame - arrival - 42) / 57))
        if actor == 7:
            alarm = ramp((frame - arrival + 18) / 19) * (1 - ramp((frame - arrival - 68) / 32))
        look = ramp((frame - beat) / 14) * (1 - ramp((frame - beat - 40) / 16))
        second = ramp((frame - beat - 82) / 16) * (1 - ramp((frame - beat - 112) / 20))
        settled = ramp((frame - arrival + 43) / 39)
        twist = glance * look - 0.55 * glance * second
        lean_in = -3 + settled * (lean + 3)
        head = (27, 19, 11, 3, -4, -10, -21, -27)[actor]
        pose(
            rig,
            frame,
            "spine",
            rotation(lean_in + 1.2 * breath + 2 * alarm, 1.8 * stride, 0.15 * twist + 2 * stride),
        )
        pose(
            rig,
            frame,
            "head",
            rotation(
                -7 - 13 * settled + 15 * look + 9 * second + breath,
                3 * sin(actor + frame / 36),
                head * settled + 0.85 * twist + 3 * breath,
            ),
        )
        gesture(rig, frame, actor, stride, alarm, breath)
        if actor == 5:
            for k in range(13):
                pose(rig, frame, f"rib_{k}", rotation(0, (k - 6) * 2.2 * alarm))
    action = rig.animation_data.action
    action.name = "Cerco • " + name.replace("_", " ").title()
    # The cut is instantaneous, including when sampling motion blur.
    bag = action.layers[0].strips[0].channelbag(rig.animation_data.action_slot)
    for curve in bag.fcurves:
        if curve.data_path == "location":
            curve.keyframe_points[0].interpolation = "CONSTANT"


def build(scene, collection):
    path = Path(__file__).with_name("Personagens.blend")
    with bpy.data.libraries.load(str(path), link=False) as (_source, target):
        target.objects = [entry[0] for entry in CAST]
    rigs = []
    for actor, obj in enumerate(target.objects):
        rig = obj.parent
        if obj.name == "delegado_moura":
            # The high-angle shot exposes the scalp through the dent in the felt.
            # Fit the copied head beneath the crown, preserving the original file.
            paint = obj.data.color_attributes["paint"].data
            for v in obj.data.vertices:
                if v.co.z > 1.69 and paint[v.index].color[0] > 0.35:
                    v.co.z -= (v.co.z - 1.69) * 0.40
        collection.objects.link(rig)
        collection.objects.link(obj)
        rig.name = CAST[actor][0].title()
        animate(rig, actor)
        rigs.append(rig)
    return rigs
