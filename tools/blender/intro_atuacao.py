"""Performances in metres, Z up. All the poses are baked onto the original armatures."""

from math import cos, pi, sin, sqrt, tau
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

HERE = Path(__file__).resolve().parent
X, Y, Z = (Vector(v) for v in [(1, 0, 0), (0, 1, 0), (0, 0, 1)])
V = Vector
Q = Quaternion


def ease(a, b, f):
    t = min(1, max(0, (f - a) / (b - a)))
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a * (1 - t) + b * t


def angles(x=0, y=0, z=0):
    return Q(Z, z) @ Q(Y, y) @ Q(X, x)


class Performer:
    """Absolute rotations in the local stage, converted to rest-relative joint keys."""

    def __init__(self, collection, source, key, name):
        with bpy.data.libraries.load(str(HERE / (source + ".blend"))) as (_, target):
            target.objects = ["rig_" + key, key]
        rig, self.mesh = target.objects
        self.rig = rig
        self.cape = "capa_alta" in rig.pose.bones
        for o in target.objects:
            collection.objects.link(o)
            o.animation_data_clear()
            o.hide_set(False)
            o.hide_render = False
        rig.name = name
        rig.rotation_mode = "QUATERNION"
        self.bones = rig.pose.bones
        self.rest = {b.name: b.head_local.copy() for b in rig.data.bones}
        self.base = {b.name: b.matrix_local.to_quaternion() for b in rig.data.bones}
        self.h = self.rest["hips"].z
        self.prev = {}
        for b in self.bones:
            b.rotation_mode = "QUATERNION"
            b.matrix_basis.identity()
        self.soles = []
        for i in range(2):
            ankle = "ankle" + str(i)
            idx = self.mesh.vertex_groups[ankle].index
            pts = [
                v.co - self.rest[ankle]
                for v in self.mesh.data.vertices
                if any(g.group == idx and g.weight > 0.85 for g in v.groups)
            ]
            self.soles.append(pts)

    def key(self, obj, rot):
        if obj.name in self.prev:
            rot.make_compatible(self.prev[obj.name])
        self.prev[obj.name] = rot.copy()
        obj.rotation_quaternion = rot
        obj.keyframe_insert("rotation_quaternion", frame=self.f, group=obj.name)

    def pose(self, name, rot):
        bone = self.bones[name]
        p = bone.parent.name
        self.start[name] = self.start[p] + self.rot[p] @ (self.rest[name] - self.rest[p])
        self.rot[name] = rot
        basis = self.base[name]
        self.key(bone, basis.inverted() @ self.rot[p].inverted() @ rot @ basis)

    def stage(self, f, xy, yaw, z, hips, spine, head):
        self.f = f
        self.origin = V((xy[0], xy[1], z - self.h))
        self.rig.location = self.origin
        self.rig.keyframe_insert("location", frame=f, group="Trajeto")
        self.key(self.rig, Q(Z, yaw))
        self.start = {"root": V((0, 0, z - self.h))}
        self.rot = {"root": Q()}
        self.pose("hips", hips)
        self.pose("spine", spine)
        self.pose("head", head)

    def aim(self, first, second, direction):
        self.pose(first, (self.rest[second] - self.rest[first]).rotation_difference(direction))

    def limb(self, a, b, c, end, pole):
        """Two-link inverse kinematics with a fixed bend plane and no bone stretching."""
        parent = self.bones[a].parent.name
        pivot = self.start[parent] + self.rot[parent] @ (self.rest[a] - self.rest[parent])
        l1 = (self.rest[b] - self.rest[a]).length
        l2 = (self.rest[c] - self.rest[b]).length
        axis = end - pivot
        d = min(axis.length, l1 + l2 - 0.0001)
        axis.normalize()
        along = (d * d + l1 * l1 - l2 * l2) / (2 * d)
        perp = (pole - axis * pole.dot(axis)).normalized()
        bend = axis * along + perp * sqrt(max(0, l1 * l1 - along * along))
        self.aim(a, b, bend)
        self.aim(b, c, axis * d - bend)

    def foot(self, i, x, y, r, lift):
        k = str(i)
        # Use the support point of the modelled sole even during heel strike.
        ground = max(-(r @ v).z for v in self.soles[i])
        self.limb(
            "leg" + k,
            "knee" + k,
            "ankle" + k,
            V((x, y, ground + lift)),
            V((0.07 * (1 - 2 * i), 1, 0)),
        )
        self.pose("ankle" + k, r)

    def hand(self, k, direction, curl):
        self.aim("wrist" + k, "middle" + k + "_0", direction)
        side = 1 - 2 * int(k)
        for finger in ("index", "middle", "ring", "little"):
            bone = self.bones[finger + k + "_0"]
            axis = self.base[bone.name].inverted() @ Y
            self.key(bone, Q(axis, side * curl))

    def mantle(self, t, tilt, force):
        wave = 0.085 * sin(t) + 0.062 * sin(t * 1.53)
        for j, n in enumerate(["capa_alta", "capa_meio", "capa_barra"]):
            drag = force * (0.58 + 0.17 * j)
            self.pose(
                n,
                angles(
                    tilt * 0.18 - 0.09 - drag + (0.55 + j * 0.43) * wave,
                    (0.038 + 0.021 * j) * sin(t - 0.6 * j),
                    0.07 * cos(t * 0.6 - j * 0.35),
                ),
            )

    def walk(self, f, xy, yaw, phase, run=1, stumble=0, look=0, effort=0, turn=0):
        # Phase is one full stride. Stance distance comes from actual root travel.
        phi = tau * phase
        s = sin(phi)
        motion = run + effort
        bob = -cos(2 * phi)
        z = (
            self.h
            - 0.032
            - effort * 0.029
            + run * 0.005
            + (0.034 * run + 0.012 * effort) * bob
            - 0.138 * stumble
        )
        lean = -0.07 - 0.21 * run - 0.38 * stumble - 0.315 * effort
        twist = -s * 0.195 * run + 0.24 * turn
        self.stage(
            f,
            xy,
            yaw,
            z,
            angles(-0.056, -0.037 * s * motion, 0.115 * s * motion),
            angles(lean, -0.057 * s * run, twist),
            angles(
                -0.04 - 0.11 * run - 0.38 * effort - 0.32 * stumble, -0.045 * s, twist * 0.43 + look
            ),
        )
        for i in (0, 1):
            side = 1 - 2 * i
            a = (phase + 0.5 * i + 0.18) % 1
            if a < 0.36:
                # Contact through toe-off. One stride covers 1.52 m.
                fore = (0.18 - a) * 1.52
                lift = 0
                pitch = 0.11 * ease(0.14, 0, a) - 0.22 * ease(0.24, 0.36, a)
            else:
                t = (a - 0.36) / 0.64
                fore = -0.274 * cos(pi * t) - 0.079 * sin(tau * t)
                lift = sin(pi * t) ** 2 * (0.24 + 0.104 * cos(pi * t))
                pitch = -0.22 - 1.10 * sin(pi * t) + 0.33 * ease(0.35, 0.9, t)
            # Shorter planted steps backwards as the victim resists the pull.
            b = (phase + 0.5 * i + 0.3) % 1
            back = (b - 0.3) * 0.79 if b < 0.6 else 0.237 * cos(pi * (b - 0.6) / 0.4)
            drag_lift = 0 if b < 0.6 else 0.094 * sin(pi * (b - 0.6) / 0.4) ** 2
            y = fore * run + back * effort + side * 0.085 * (1 - motion)
            pitch = pitch * run + effort * (0.12 * sin(tau * b))
            self.foot(
                i,
                side * (0.115 + 0.048 * effort + 0.048 * stumble),
                y,
                angles(pitch, 0, -side * (0.052 + 0.09 * effort)),
                lift * run + drag_lift * effort,
            )
        if self.cape:
            self.mantle(phi, lean, 0.57 * run + 0.19 * effort + 0.24 * abs(turn))

    def arms(self, phase, run=1, stumble=0, turn=0, grips=None, hold=0):
        for i in (0, 1):
            k = str(i)
            side = 1 - 2 * i
            swing = side * sin(tau * phase)
            elbow = V(
                (
                    side * (0.079 + 0.19 * stumble + 0.065 * abs(turn)),
                    run * (0.20 * swing - 0.094),
                    -0.266 + run * 0.058,
                )
            )
            lower = V(
                (
                    -side * 0.053,
                    0.076 + run * 0.183,
                    -0.258 + (0.321 + 0.173 * swing) * run + 0.063 * abs(turn),
                )
            )
            if hold > 0:
                upper = "arm" + k
                fore = "forearm" + k
                wrist = "wrist" + k
                reach = self.start["spine"] + self.rot["spine"] @ (
                    self.rest[upper] - self.rest["spine"]
                )
                end = reach + elbow.normalized() * 0.28 + lower.normalized() * 0.28
                self.limb(upper, fore, wrist, end.lerp(grips[i], hold), V((side * 0.72, -1, -0.02)))
            else:
                self.aim("arm" + k, "forearm" + k, elbow)
                self.aim("forearm" + k, "wrist" + k, lower)
            self.hand(
                k,
                lower.normalized().lerp(V((-side * 0.22, 0.67, -0.77)), hold),
                0.24 + 0.7 * run + 0.26 * hold,
            )


def pursuit(f, killer):
    # Lengthen the pursuer's stride after the stumble but retain a silhouette gap.
    t = (f - 1) / 30
    if killer:
        x = -0.49 + 0.11 * sin(t * 1.06) - 0.2 * ease(48, 92, f) + 0.16 * ease(135, 255, f)
        y = 6.42 + t * 2.55 + 1.45 * ease(85, 255, f)
    else:
        x = 0.51 + 0.18 * sin(t * 1.2) + 0.24 * ease(58, 85, f)
        y = 10.44 + t * 2.53 - 0.86 * ease(64, 92, f)
    return x, y


def chase(rico, shadow):
    for f in range(1, 301):
        for actor in (rico, shadow):
            xy = pursuit(f, actor.cape)
            phase = (xy[1] + 0.1) / 1.52
            stumble = 0 if actor.cape else ease(65, 76, f) * (1 - ease(76, 91, f))
            glance = 0.16 if actor.cape else 1.09 * ease(102, 117, f) * (1 - ease(124, 146, f))
            actor.walk(f, xy, 0, phase, stumble=stumble, look=glance)
            actor.arms(phase, stumble=stumble)


def pull(f):
    # Gentle acceleration, then slow the last two steps before letting go.
    t = min(1, max(0, (f - 301) / 174))
    return 4.03 * (0.8 * t + 0.2 * ease(0, 1, t)) - 0.018 * sin(10 * tau * t)


def victim(actor, f, phase):
    travel = pull(f)
    sway = sin(tau * phase - 0.66)
    load = 1 - ease(456, 479, f)
    fall = ease(475, 496, f)
    settle = ease(483, 506, f)
    rebound = sin(0.48 * (f - 495)) * (1 - ease(495, 517, f)) if f > 495 else 0
    yaw = pi - 0.163 - 0.124 * ease(420, 495, f)
    xy = (0.68 + 0.167 * (travel - 4.03) + 0.017 * sway * load, 4.42 + travel)
    h = 0.158 + (0.256 + 0.014 * cos(2 * tau * phase)) * load + 0.024 * (1 - fall) * (1 - load)
    # Sink the pelvis first. Shoulders and the head follow with two distinct delays.
    h += max(0, 0.014 * rebound)
    tilt = mix(0.54 + 0.036 * sway * load, 1.59, fall) - 0.031 * rebound
    neck = mix(0.25 + 0.035 * cos(3 * phase), 1.735, ease(483, 500, f)) - 0.051 * rebound
    actor.stage(
        f,
        xy,
        yaw,
        h,
        angles(mix(0.99, pi / 2, fall)),
        angles(tilt, 0.042 * sway * load),
        angles(neck, 0.15 - 0.25 * fall, 0.24 + 0.08 * sway * load + 0.29 * settle),
    )
    grips = []
    for i in (0, 1):
        side = 1 - 2 * i
        k = str(i)
        spread = 0.053 + 0.056 * settle + side * 0.024
        q = angles(mix(1.2, 1.48, settle), -0.11 * side, -side * (0.11 + 0.24 * settle))
        ankle_z = max(-(q @ p).z for p in actor.soles[i]) + 0.002
        rise = h - ankle_z
        reach = sqrt(max(0, 0.777**2 - rise**2 - spread**2))
        actor.limb(
            "leg" + k,
            "knee" + k,
            "ankle" + k,
            V((side * (0.098 + spread), reach, ankle_z)),
            V((0.25 * side, 0, 1)),
        )
        actor.pose("ankle" + k, q)
        delay = ease(458 + i, 492, f)
        hang = V((side * 0.063, 0.057 + side * 0.048 * sway, -0.28))
        outward = V((side * 0.122, 0.25, -0.036))
        lower = V((side * 0.026, 0.131 + side * 0.052 * sway, -0.248))
        rest = V((0.059, 0.256, -0.029)) if i == 0 else V((0.163, 0.081, 0.233))
        actor.aim("arm" + k, "forearm" + k, hang.lerp(outward, delay))
        actor.aim("forearm" + k, "wrist" + k, lower.lerp(rest, delay))
        actor.hand(
            k,
            lower.normalized().lerp(V((0.08, 1, -0.12)) if i == 0 else V((1, 0.21, -0.08)), delay),
            0.08,
        )
        grips.append(actor.start["arm" + k] + V((side * 0.084, -0.028, 0.06)))
    return V((*xy, 0)), yaw, grips


def drag(rico, shadow):
    for f in range(301, 631):
        phase = pull(f) / 0.79
        if f <= 529:
            pos, yaw, targets = victim(rico, f, phase)
        release = ease(468, 485, f)
        effort = 1 - ease(473, 504, f)
        turn = ease(523, 545, f)
        speed = ease(535, 552, f)
        glance = 0.87 * ease(492, 502, f) - 1.84 * ease(505, 519, f) + 0.97 * ease(521, 534, f)
        stride = max(0, f - 535) / 30
        run_dist = 3.69 * stride * ease(535, 555, f)
        # Back away to leave space for the head to settle, then turn on the planted boot.
        offset = 0.729 + 0.458 * ease(468, 506, f) + 0.23 * ease(505, 539, f)
        origin = pos + Q(Z, yaw) @ V((0, -offset, 0))
        origin.x -= 0.59 * ease(529, 586, f)
        origin.y += run_dist
        heading = mix(yaw, 0, turn) + 0.1 * speed
        phase += 0.55 * ease(478, 514, f) + run_dist / 1.52
        shadow.walk(
            f, origin, heading, phase, run=speed, effort=effort, look=glance, turn=sin(pi * turn)
        )
        grips = [t + Y * offset for t in targets]
        shadow.arms(phase, run=speed, turn=sin(pi * turn), grips=grips, hold=1 - release)
    for f, disposed in [(630, False), (631, True)]:
        shadow.mesh.hide_render = shadow.mesh.hide_viewport = disposed
        shadow.mesh.keyframe_insert("hide_render", frame=f)
        shadow.mesh.keyframe_insert("hide_viewport", frame=f)


def build(scene, collection):
    rico = Performer(collection, "SrRico", "sr_rico", "Sr_Rico")
    shadow = Performer(collection, "Assassino", "assassino", "Assassino_Anonimo")
    chase(rico, shadow)
    drag(rico, shadow)
    for actor in (rico, shadow):
        action = actor.rig.animation_data.action
        action.name = actor.rig.name + " • Perseguição e arrasto"
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for p in fc.keyframe_points:
                            if p.co.x == 300:
                                p.interpolation = "CONSTANT"
    return rico, shadow
