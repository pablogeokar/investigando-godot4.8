"""Performances in metres, Z up. All the poses are baked onto the original armatures."""

from math import atan2, cos, pi, sin, sqrt, tau
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

import intro_rosto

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
    """Different routes through the *same* gate. The hood cuts inside Rico's swerve."""
    t = (f - 1) / 30
    if killer:
        # A measured approach in the doorway, then a committed, longer stride.
        u = min(1, max(0, (t - 2.12) / 1.4))
        acceleration = 1.4 * u**3 * (1 - 0.5 * u) + max(0, t - 3.52)
        y = 6.42 + 2.10 * t + 1.69 * acceleration + 0.43 * ease(4, 6.6, t)
        x = -0.46 + 0.69 * ease(1.7, 4.4, t) - 0.82 * ease(4.6, 6.9, t)
        x += 0.96 * ease(7.0, 8.9, t) - 0.47 * ease(9.0, 9.96, t)
    else:
        # Lost ground at the stumble, a desperate burst, then a final hesitation.
        y = 10.44 + 3.18 * t - 1.16 * ease(1.78, 2.89, t)
        y += 0.24 * ease(3.0, 3.9, t) - 0.72 * ease(8.58, 9.98, t)
        x = 0.17 + 0.88 * ease(1.34, 2.57, t) - 1.62 * ease(2.6, 5.84, t)
        x += 1.52 * ease(6.17, 7.94, t) - 0.24 * ease(8.32, 9.85, t)
    return x, y


def running_arms(actor, phase, glance, stumble, reach, target):
    for i, side in enumerate((1, -1)):
        k = str(i)
        swing = side * sin(tau * phase)
        # Clenched fists and economical elbows for the hunter. Rico's hands stay open.
        if actor.cape:
            elbow = V((side * 0.085, 0.24 * swing - 0.13, -0.19))
            lower = V((-side * 0.065, 0.265, 0.05 + swing * 0.205))
            fingers = 1.03
            if i == 0:
                elbow = elbow.lerp(V((0.02, 0.26, -0.056)), reach)
                lower = lower.lerp(V((0.05, 0.274, 0.057)), reach)
                fingers = mix(fingers, 0.16, reach)
        else:
            elbow = V((side * (0.085 + 0.028 * swing), 0.26 * swing - 0.105, -0.185))
            lower = V((-side * 0.079, 0.24, 0.052 + swing * 0.24))
            # First glance, flinch and desperate last turn have different silhouettes.
            flinch = glance * (0.36 + 0.64 * ease(83, 101, actor.f))
            caught = ease(273, 297, actor.f)
            if i == 1:
                elbow = elbow.lerp(V((-0.17, -0.17, -0.16)), flinch)
                lower = lower.lerp(V((-0.158, -0.145, 0.026)), flinch)
                elbow = elbow.lerp(V((-0.082, 0.124, -0.245)), caught)
                lower = lower.lerp(V((-0.09, 0.18, 0.162)), caught)
                elbow = elbow.lerp(V((-0.26, -0.098, 0.033)), stumble)
                lower = lower.lerp(V((-0.23, 0.078, -0.12)), stumble)
            else:
                elbow = elbow.lerp(V((-0.11, 0.142, -0.214)), flinch)
                lower = lower.lerp(V((-0.20, 0.082, 0.182)), flinch)
                elbow = elbow.lerp(V((0.018, 0.22, -0.142)), caught)
                lower = lower.lerp(V((-0.16, 0.21, 0.056)), caught)
                elbow = elbow.lerp(V((0.125, 0.22, -0.10)), stumble)
                lower = lower.lerp(V((0.068, 0.175, -0.195)), stumble)
            fingers = 0.38 - 0.24 * max(stumble, glance)
        if i == 0 and reach > 0:
            # Reach across the diminishing gap. The palm meets the back of the jacket.
            pivot = actor.start["spine"] + actor.rot["spine"] @ (
                actor.rest["arm0"] - actor.rest["spine"]
            )
            path = (target - pivot).normalized()
            natural = pivot + 0.28 * (elbow.normalized() + lower.normalized())
            wrist = natural.lerp(target - 0.09 * path, reach)
            actor.limb("arm0", "forearm0", "wrist0", wrist, V((0.54, -0.26, -1)))
            lower = lower.normalized().lerp(path, reach)
            fingers += 0.32 * ease(295, 300, actor.f)
        else:
            actor.aim("arm" + k, "forearm" + k, elbow)
            actor.aim("forearm" + k, "wrist" + k, lower)
        actor.hand(k, lower.normalized() + V((0, 0.10, -0.13 * reach)), fingers)


def chase(rico, shadow):
    shoulders = {}
    for actor in (rico, shadow):
        killer = actor.cape
        phase = 0.10 if killer else 0.25
        previous = V(pursuit(0, killer))
        for f in range(1, 301):
            xy = V(pursuit(f, killer))
            heading = V(pursuit(f + 1, killer)) - previous
            yaw = -atan2(heading.x, heading.y)
            distance = (xy - previous).length
            previous = xy
            if killer:
                stride = 1.48 + 0.53 * ease(65, 107, f)
                reach = ease(278, 295, f)
                stumble = glance = 0
            else:
                glance = (
                    0.72 * ease(29, 42, f) * (1 - ease(48, 61, f))
                    + ease(104, 116, f) * (1 - ease(131, 145, f))
                    + 0.91 * ease(211, 227, f) * (1 - ease(240, 254, f))
                    + 0.67 * ease(275, 296, f)
                )
                stumble = ease(60, 71, f) * (1 - ease(71, 88, f))
                stride = 1.71 - 0.36 * stumble - 0.14 * glance + 0.06 * sin(f * 0.11)
                reach = 0
            phase += distance / stride
            s = sin(tau * phase)
            bob = -cos(2 * tau * phase)
            height = actor.h - 0.048 + (0.034 if killer else 0.047) * bob - 0.21 * stumble
            # Lead the head turn with the eyes, twist the shoulders, keep the hips running.
            if killer:
                lean = -0.26 - 0.13 * ease(72, 111, f) - 0.23 * reach
                spine = angles(lean, -0.033 * s + 0.10 * reach, -0.16 * s + 0.29 * reach)
                head = angles(-0.17, -0.017 * s, -0.10 - yaw * 0.65)
            else:
                lean = -0.36 + 0.13 * glance - 0.55 * stumble
                spine = angles(lean, -0.072 * s + 0.35 * stumble + 0.12 * glance,
                               -0.235 * s * (1 - glance) + 0.70 * glance)
                head = angles(-0.17 - 0.55 * stumble + 0.18 * glance,
                              -0.047 * s + 0.21 * stumble - 0.18 * glance,
                              2.02 * glance + 0.12 * sin(f * 0.18) * (1 - glance))
            actor.stage(f, xy, yaw, height, angles(-0.063, -0.043 * s, 0.11 * s), spine, head)
            if killer:
                actor.mantle(tau * phase, lean, 0.38 + 0.33 * ease(72, 108, f))
            # Support travels backwards at ground speed. A stagger widens the base.
            for i, side in enumerate((1, -1)):
                a = (phase + i * 0.5 + 0.16) % 1
                if a < 0.32:
                    fore = (0.16 - a) * stride
                    lift = 0
                    pitch = 0.13 * ease(0.14, 0, a) - 0.26 * ease(0.21, 0.32, a)
                else:
                    u = (a - 0.32) / 0.68
                    fore = -0.16 * stride * cos(pi * u) - 0.106 * sin(tau * u)
                    lift = sin(pi * u)**2 * (0.285 + 0.115 * cos(pi * u)) * (1 - 0.63 * stumble)
                    pitch = -0.26 - 1.06 * sin(pi * u) + 0.39 * ease(0.35, 0.91, u)
                actor.foot(i, side * (0.105 + 0.14 * stumble), fore, angles(pitch, 0, -side * 0.06), lift)
            root = V((*xy, 0))
            target = Q(Z, -yaw) @ (shoulders[f] - root) if killer else None
            running_arms(actor, phase, glance, stumble, reach, target)
            if not killer:
                shoulders[f] = root + Q(Z, yaw) @ (actor.start["arm1"] + V((0, -0.053, 0.071)))


def pull(f):
    # Gentle acceleration, then slow the last two steps before letting go.
    t = min(1, max(0, (f - 301) / 174))
    return 4.03 * (0.8 * t + 0.2 * ease(0, 1, t)) - 0.018 * sin(10 * tau * t)


def _drape_arm(actor, i, sway):
    """Let gravity extend the arm until the fingers, wrist, then elbow meet the floor."""
    k = str(i)
    side = 1 - 2 * i
    upper, lower, hand = "arm" + k, "forearm" + k, "wrist" + k
    shoulder = actor.start["spine"] + actor.rot["spine"] @ (actor.rest[upper] - actor.rest["spine"])
    flatten = 1 - ease(0.17, 0.66, shoulder.z)
    drift = sway * (1 - flatten)
    wrist_z = mix(0.130, 0.069, flatten) + 0.009 * sin(pi * flatten)
    bend = 0.54 * (shoulder.z - wrist_z) + 0.018 + 0.05 * flatten
    elbow_z = max(0.056, shoulder.z - min(0.272, bend))

    def drape(a, b, azimuth, drop):
        length = (actor.rest[b] - actor.rest[a]).length
        reach = sqrt(max(0, length**2 - drop**2))
        actor.aim(a, b, V((side * sin(azimuth) * reach, cos(azimuth) * reach, -drop)))

    drape(upper, lower, mix(1.05 + 0.22 * drift, 0.54 + i * 0.56, flatten), shoulder.z - elbow_z)
    drape(
        lower, hand, mix(0.37 - 0.21 * drift, 0.03 + i * 0.53, flatten), min(0.276, elbow_z - wrist_z)
    )
    curl = 0.21 - 0.09 * flatten
    actor.hand(k, V((side * (0.21 + i * 0.19), 0.73, mix(-1.0, -0.044, flatten))), curl)


def victim(actor, f, phase):
    travel = pull(f)
    # Each tug reaches the hips first. The unbraced head trails the shoulder by several frames.
    beat = tau * phase
    sway = sin(beat - 0.66)
    tug = cos(2 * beat - 0.44)
    load = 1 - ease(465, 479, f)
    fall = ease(478, 495, f)
    settle = ease(482, 508, f)
    rebound = max(0, sin(0.41 * (f - 495))) if 495 < f < 503 else 0
    yaw = pi - 0.163 - 0.124 * ease(420, 495, f)
    xy = (0.68 + 0.167 * (travel - 4.03) + 0.013 * sway * load, 4.42 + travel)
    h = 0.156 + (0.214 + 0.012 * tug) * load + 0.019 * (1 - load) * (1 - fall)
    tilt = mix(0.744 + 0.021 * sin(2 * beat - 0.86), 1.602, fall) - 0.024 * rebound
    lag = sin(beat - 1.5)
    neck = angles(-0.13 - 0.059 * cos(2 * beat - 1.81), -0.43 + 0.075 * lag, 0.96 - 0.080 * lag)
    # On release the head lags, contacts the ground, then rolls to one side and stays there.
    rest = Q(X, 1.834 - 0.048 * rebound) @ Q(Z, 0.71 + 0.48 * settle)
    actor.stage(
        f,
        xy,
        yaw,
        h,
        angles(mix(1.09, pi / 2, fall)),
        angles(tilt, (-0.079 + 0.037 * sway) * load),
        neck.slerp(rest, ease(484, 497, f)),
    )
    grips = []
    for i in (0, 1):
        side = 1 - 2 * i
        k = str(i)
        # One knee folds outward, while the other leg drags almost straight.
        spread = 0.105 + side * 0.043 + 0.048 * settle
        q = Q(X, mix(1.26, 1.50, settle)) @ Q(Z, -side * (0.49 + side * 0.21 + 0.23 * settle))
        ankle_z = max(-(q @ p).z for p in actor.soles[i]) + 0.002
        rise = h - ankle_z
        reach = sqrt(max(0, (0.771 - side * 0.010)**2 - rise**2 - spread**2))
        actor.limb(
            "leg" + k,
            "knee" + k,
            "ankle" + k,
            V((side * (0.098 + spread), reach, ankle_z)),
            V((side * (1.02 + side * 0.47), 0, 1)),
        )
        actor.pose("ankle" + k, q)
        _drape_arm(actor, i, sin(beat - 1.45 + i * 0.54))
        grips.append(actor.start["arm" + k] + V((side * 0.084, -0.028, 0.06)))
    return V((*xy, 0)), yaw, grips


def drag(rico, shadow):
    for f in range(301, 631):
        phase = pull(f) / 0.79
        if f <= 529:
            pos, yaw, targets = victim(rico, f, phase)
        release = ease(466, 479, f)
        effort = 1 - ease(473, 504, f)
        turn = ease(523, 545, f)
        speed = ease(535, 552, f)
        glance = 0.87 * ease(492, 502, f) - 1.84 * ease(505, 519, f) + 0.97 * ease(521, 534, f)
        stride = max(0, f - 535) / 30
        run_dist = 3.69 * stride * ease(535, 555, f)
        # Back away to leave space for the head to settle, then turn on the planted boot.
        offset = 0.938 + 0.249 * ease(468, 506, f) + 0.23 * ease(505, 539, f)
        origin = pos + Q(Z, yaw) @ V((0, -offset, 0))
        origin.x -= 0.59 * ease(529, 586, f)
        origin.y += run_dist
        heading = mix(yaw, 0, turn) + 0.1 * speed
        phase += 0.55 * ease(478, 514, f) + run_dist / 1.52
        # Use the knee bend of the stumble pose to carry the load through the planted boot.
        weight = (0.692 + 0.026 * sin(2 * tau * phase)) * (1 - ease(479, 504, f))
        shadow.walk(
            f, origin, heading, phase, run=speed, stumble=weight, effort=effort,
            look=glance, turn=sin(pi * turn),
        )
        grips = [t + Y * offset for t in targets]
        shadow.arms(phase, run=speed, turn=sin(pi * turn), grips=grips, hold=1 - release)
    for f, disposed in [(630, False), (631, True)]:
        shadow.mesh.hide_render = shadow.mesh.hide_viewport = disposed
        shadow.mesh.keyframe_insert("hide_render", frame=f)
        shadow.mesh.keyframe_insert("hide_viewport", frame=f)


def fit_mantle(shadow):
    """Give the layered shoulder cloth clearance over the raised sleeves during the pull."""
    mesh = shadow.mesh
    spine = mesh.vertex_groups["spine"].index
    sleeves = {mesh.vertex_groups[k].index for k in ("arm0", "arm1")}
    for vertex in mesh.data.vertices:
        weights = {g.group: g.weight for g in vertex.groups}
        if weights.get(spine, 0) < 0.51 or sleeves.isdisjoint(weights):
            continue
        p = vertex.co
        spread = ease(0.15, 0.265, abs(p.x)) * ease(1.49, 1.38, p.z)
        p.y *= 1 + 0.34 * spread
        p.x *= 1 + 0.049 * spread
        p.z += 0.009 * spread
    mesh.data.update()


def build(scene, collection):
    rico = Performer(collection, "SrRico", "sr_rico", "Sr_Rico")
    shadow = Performer(collection, "Assassino", "assassino", "Assassino_Anonimo")
    fit_mantle(shadow)
    chase(rico, shadow)
    drag(rico, shadow)
    intro_rosto.animate(rico)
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
