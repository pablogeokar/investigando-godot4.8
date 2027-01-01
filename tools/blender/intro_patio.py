"""Carriage court seen from the tracking camera, in metres."""

from math import atan, cos, pi, sin, sqrt, tau
from random import Random

import bpy
from garagem_materiais import mat, shader
from garagem_pecas import Part, project, rotation


def luminous(name, power):
    m = mat(name, "ffdb9b")
    p = shader(m)
    p.inputs["Emission Color"].default_value = (1, 0.54, 0.18, 1)
    p.inputs["Emission Strength"].default_value = power
    return m


def paving():
    m = mat("Ardósia molhada", "676e79", 0.26)
    p = shader(m)
    nt = m.node_tree
    coord = nt.nodes.new("ShaderNodeTexCoord")
    coord.location = (-1100, 0)
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.location = (-900, 0)
    n.inputs["Scale"].default_value = 2.4
    n.inputs["Detail"].default_value = 5
    nt.links.new(coord.outputs["Object"], n.inputs["Vector"])
    for i, (key, a, b) in enumerate(
        [
            ("Base Color", (0.052, 0.055, 0.061, 1), (0.091, 0.097, 0.105, 1)),
            ("Roughness", (0.13, 0.13, 0.13, 1), (0.41, 0.41, 0.41, 1)),
        ]
    ):
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.location = (-605, 280 - 265 * i)
        lo, hi = ramp.color_ramp.elements
        lo.position, lo.color = 0.36, a
        hi.position, hi.color = 0.69, b
        nt.links.new(n.outputs[0], ramp.inputs[0])
        nt.links.new(ramp.outputs[0], p.inputs[key])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-464, -293)
    bump.inputs["Strength"].default_value = 0.32
    bump.inputs["Distance"].default_value = 0.018
    nt.links.new(n.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], p.inputs["Normal"])
    return m


def courtyard(stone):
    slate = paving()
    road = Part("Pátio • calçamento de ardósia")
    earth = mat("Terra úmida", "151c15")
    road.box((0, 32, -0.103), (48, 42.5, 0.158), earth, 0)
    for row in range(61):
        y = 12.85 + (row + 0.5) * 0.55
        for col in range(-5, 6):
            x = (col - 0.5 * (row % 2)) * 0.824
            a, b = max(-4.12, x - 0.412), min(4.12, x + 0.412)
            if b > a:
                road.box(((a + b) / 2, y, -0.054), (b - a - 0.012, 0.54, 0.108), slate, 0.015)
        for s in [-1, 1]:
            road.box((s * 4.20, y, 0.028), (0.17, 0.543, 0.18), stone, 0.014)
    return road


def lantern(p, x, y, z, metal, brass, glass, collection, wall=False):
    if wall:
        p.lathe(
            (x, y - 0.38, z - 0.12),
            [(0, 0.15), (0.054, 0.131), (0.077, 0.073)],
            metal,
            16,
            (0, 1, 0),
        )
        p.rod((x, y - 0.32, z - 0.12), (x, y, z - 0.12), 0.025, brass)
    else:
        p.lathe(
            (x, y, 0),
            [
                (0, 0.19),
                (0.35, 0.162),
                (0.38, 0.13),
                (0.50, 0.094),
                (0.54, 0.10),
                (0.59, 0.071),
                (z - 0.17, 0.046),
                (z - 0.12, 0.12),
                (z, 0.053),
            ],
            metal,
            10,
        )
        for h, r in [(0.41, 0.127), (0.55, 0.105), (z - 0.201, 0.066), (z - 0.143, 0.116)]:
            p.lathe((x, y, h), [(0, r), (0.024, r)], brass, 12)
    base = (x, y, z)
    p.lathe(
        base,
        [(-0.205, 0.013), (-0.137, 0.052), (-0.07, 0.064), (-0.025, 0.136), (0.003, 0.13)],
        metal,
        8,
    )
    p.lathe(base, [(0, 0.119), (0.326, 0.168)], glass, 6)
    for k in range(6):
        a = k * tau / 6
        p.rod(
            (x + cos(a) * 0.12, y + sin(a) * 0.12, z),
            (x + cos(a) * 0.17, y + sin(a) * 0.17, z + 0.336),
            0.012,
            metal,
            6,
        )
    p.lathe(
        base,
        [
            (0.32, 0.211),
            (0.348, 0.207),
            (0.39, 0.13),
            (0.444, 0.056),
            (0.474, 0.035),
            (0.503, 0.049),
            (0.599, 0.005),
        ],
        metal,
        6,
    )
    p.lathe(base, [(0.333, 0.217), (0.348, 0.217)], brass, 6)
    light = bpy.data.lights.new("Luz • lanterna do pátio", "POINT")
    light.energy = 67 if wall else 72
    light.color = (1, 0.503, 0.174)
    light.shadow_soft_size = 0.42
    light.use_shadow = False
    lamp = bpy.data.objects.new(light.name, light)
    collection.objects.link(lamp)
    lamp.location = (x, y, z + 0.16)


def arcade(p, x, y, h, width, lift, thick, blocks, rng):
    for k in range(31):
        t = pi * (k + 0.5) / 31
        span = pi / 31 * sqrt((width * sin(t)) ** 2 + (lift * cos(t)) ** 2)
        slope = atan(-lift * cos(t) / (width * sin(t)))
        p.box(
            (x + width * cos(t), y, h + lift * sin(t)),
            (span - 0.004, 0.235, thick),
            rng.choice(blocks),
            0.006,
            rotation("Y", -slope),
        )


def battens(side, metal, brass):
    """Outside rails and pull handles pivot with the existing door leaves."""
    p = Part("Portão • travessas do pátio")
    oak = bpy.data.materials["carvalho"]
    dark = bpy.data.materials["nogueira"]
    for d in (0.095, 1.89):
        p.box((-side * d, 0.166, 1.678), (0.128, 0.04, 3.326), oak, 0.008)
    for z in (0.128, 2.464, 3.268):
        p.box((-side * 0.997, 0.166, z), (1.918, 0.043, 0.12), oak, 0.006)
    for d in range(1, 12):
        p.box((-side * d * 0.166, 0.152, 1.284), (0.012, 0.011, 2.246), dark, 0.001)
    p.bar((-side * 0.17, 0.167, 0.196), (-side * 1.809, 0.167, 2.397), 0.044, 0.126, oak)
    for z in (0.319, 2.302):
        p.box((-side * 0.379, 0.187, z), (0.615, 0.024, 0.081), metal, 0.008)
        for d in (0.09, 0.251, 0.599):
            p.rod((-side * d, 0.199, z), (-side * d, 0.216, z), 0.017, brass, 8)
    for z in (1.14, 1.472):
        p.rod((-side * 1.892, 0.175, z), (-side * 1.892, 0.22, z), 0.045, brass, 12)
        p.rod((-side * 1.892, 0.215, z), (-side * 1.892, 0.28, z), 0.019, metal, 10)
    p.rod((-side * 1.892, 0.28, 1.14), (-side * 1.892, 0.28, 1.472), 0.024, brass, 12)
    return p


def facade(stone, metal, brass, glass, collection, rng):
    p = Part("Casa de carruagens • frontão e alas")
    brick = [bpy.data.materials[f"Tijolo {i}"] for i in range(5)]
    dark = mat("Friso de pedra", "594638")
    joint = mat("Cal de fachada", "887063")
    roof = mat("Chumbo", "262934", 0.41, 0.37)
    # Flush brick veneer over the original exterior wall.
    for row in range(34):
        z = 0.06 + row * 0.12
        left = -3.84 - 0.18 * (row % 2)
        while left < 3.84:
            a, b = max(-3.84, left), min(3.84, left + 0.36)
            left += 0.36
            if z < 3.44:
                if a < 0:
                    b = min(b, -2.03)
                else:
                    a = max(a, 2.03)
            if b - a > 0.02:
                p.box(
                    ((a + b) / 2, 13.103, z),
                    (b - a - 0.009, 0.063, 0.111),
                    rng.choice(brick),
                    0.004,
                )
    p.box((0, 13.066, 3.825), (7.68, 0.106, 0.786), joint, 0)
    arcade(p, 0, 13.178, 2.928, 2.086, 0.616, 0.301, brick, rng)
    arc = [(2.03 * cos(i * pi / 42), 13.296, 2.918 + 0.489 * sin(i * pi / 42)) for i in range(43)]
    p.chain(arc, 0.061, dark)
    p.box((0, 13.268, 3.56), (0.265, 0.154, 0.437), stone, 0.018)
    p.box((0, 13.358, 3.56), (0.162, 0.029, 0.313), dark, 0.009)
    p.lathe((0, 13.376, 3.56), [(0, 0.068), (0.034, 0.052), (0.044, 0.031)], brass, 8, (0, 1, 0))
    for i in range(-18, 19):
        p.box((i * 0.207, 13.215, 3.795), (0.121, 0.139, 0.135), dark)
    for r, m, d in [
        (0.424, stone, 0.034),
        (0.348, dark, 0.046),
        (0.294, roof, 0.067),
        (0.266, metal, 0.079),
    ]:
        p.lathe((0, 13.137, 4.697), [(0, r), (d, r)], m, 32, (0, 1, 0))
    for i in range(8):
        t = tau * i / 8
        p.rod((0, 13.225, 4.697), (0.268 * cos(t), 13.225, 4.697 + 0.268 * sin(t)), 0.016, brass, 7)
    p.lathe((0, 13.213, 4.697), [(0, 0.099), (0.042, 0.061)], brass, 16, (0, 1, 0))
    for z, span, depth, h, m in [
        (0.095, 1.835, 0.31, 0.19, dark),
        (0.229, 1.835, 0.35, 0.075, stone),
        (3.902, 7.8, 0.31, 0.095, dark),
        (4.05, 7.99, 0.43, 0.19, stone),
        (4.173, 8.12, 0.59, 0.083, roof),
    ]:
        if z < 1:
            for side in [-1, 1]:
                p.box((side * 2.96, 13.121, z), (span, depth, h), m, 0.01)
        else:
            p.box((0, 13.121, z), (span, depth, h), m, 0.01)
    glow = luminous("Janelas • âmbar", 0.46)
    facade = mat("Ala de hóspedes • reboco vermelho", "61392f")
    for side in [-1, 1]:
        for x in [2.117, 3.697]:
            for k in range(11):
                p.box((side * x, 13.154, 0.146 + k * 0.285), (0.263, 0.312, 0.274), stone, 0.006)
            p.box((side * x, 13.203, 3.048), (0.333, 0.367, 0.162), dark, 0.008)
        lantern(p, side * 2.686, 13.49, 2.137, metal, brass, glass, collection, True)
        p.bar((0, 13.117, 5.54), (side * 4.024, 13.117, 4.104), 0.396, 0.175, dark)
        p.bar((0, 13.27, 5.561), (side * 4.024, 13.27, 4.125), 0.179, 0.082, stone)
        for i in range(11):
            x = side * (0.162 + 0.323 * i)
            h = 1.31 - abs(x) * 0.359
            p.box((x, 13.072, 4.117 + h / 2), (0.325, 0.131, h), rng.choice(brick))
        for level in range(2):
            z = 3.48 * level
            p.box((side * 8.22, 8.45, z + 1.736), (9, 6.86, 3.48), facade, 0.012)
            for h, d, m in [
                (0.16, 0.20, dark),
                (0.33, 0.078, stone),
                (3.226, 0.08, dark),
                (3.377, 0.142, stone),
                (3.462, 0.057, roof),
            ]:
                p.box((side * 8.22, 11.85, z + h), (9.117, 0.53, d), m, 0.01)
            for i in range(4):
                x = side * (4.87 + 2.221 * i)
                p.box(
                    (x, 11.913, z + 1.754),
                    (1.09, 0.112, 1.976),
                    glow if (level + i + (side > 0)) % 3 != 2 else roof,
                )
                for k in range(-2, 3):
                    p.box((x + k * 0.26, 11.98, z + 1.767), (0.048, 0.072, 1.98), metal)
                for k in range(6):
                    p.box((x, 11.982, z + 0.792 + 0.39 * k), (1.09, 0.094, 0.04), metal)
                for s in (-1, 1):
                    p.box((x + s * 0.61, 11.99, z + 1.715), (0.136, 0.226, 2.11), dark)
                p.box((x, 12.011, z + 0.702), (1.553, 0.327, 0.136), stone)
                arcade(p, x, 12.02, z + 2.739, 0.602, 0.302, 0.151, brick, rng)
                p.box((x, 12.081, z + 3.039), (0.17, 0.164, 0.234), stone)
        p.box((side * 8.22, 10.16, 7.69), (9.42, 4.256, 0.174), roof, rot=rotation("X", -0.392))
        p.box((side * 8.22, 8.41, 7.54), (9.02, 2.75, 1.52), facade)
        p.box((side * 5.04, 9.435, 8.33), (0.95, 0.95, 2.128), facade)
        for z in (9.22, 9.42):
            p.box((side * 5.04, 9.435, z), (1.112, 1.112, 0.115), dark)
    return p


def tuft(p, pos, size, m, rng):
    """A lobed bunch of leaves, with distinct silhouettes at glancing angles."""
    x, y, z = pos
    r, h = size
    prev = None
    for j in range(4):
        ring = []
        a = (j - 1.5) * 0.897
        for i in range(8):
            b = tau * i / 8 + j * 0.38
            width = r * cos(a) * rng.uniform(0.793, 1.198)
            ring.append(
                p.point(
                    (
                        x + width * cos(b),
                        y + width * sin(b),
                        z + sin(a) * h * rng.uniform(0.77, 1.18),
                    )
                )
            )
        if prev:
            for i in range(8):
                p.face((prev[i - 1], prev[i], ring[i], ring[i - 1]), m, True)
        else:
            p.face(ring[::-1], m)
        prev = ring
    p.face(prev, m)
    # Clusters silhouetted against the sky on the exposed edges of each crown.
    for i in range(19):
        a = 2.4 * i
        v = rng.uniform(-1.1, 1.1)
        b = r * cos(v)
        q = x + b * cos(a)
        u = y + b * sin(a)
        w = z + h * sin(v)
        L = min(r, h) * 0.34
        blade = [
            (q - 0.19 * L * cos(a), u - 0.19 * L * sin(a), w),
            (
                q + 0.46 * L * cos(a) + 0.51 * L * sin(a),
                u + 0.46 * L * sin(a) - 0.51 * L * cos(a),
                w + 0.23 * L,
            ),
            (q + L * cos(a), u + L * sin(a), w - 0.24 * L),
            (
                q + 0.46 * L * cos(a) - 0.39 * L * sin(a),
                u + 0.46 * L * sin(a) + 0.39 * L * cos(a),
                w + 0.18 * L,
            ),
        ]
        p.face([p.point(q) for q in blade], m)


def foliage(m):
    nt = m.node_tree
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-761, -201)
    noise.inputs["Scale"].default_value = 9
    noise.inputs["Detail"].default_value = 3
    coords = nt.nodes.new("ShaderNodeTexCoord")
    coords.location = (-996, -217)
    nt.links.new(coords.outputs["Object"], noise.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-451, -217)
    bump.inputs["Distance"].default_value = 0.172
    bump.inputs["Strength"].default_value = 0.71
    nt.links.new(noise.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], shader(m).inputs["Normal"])


def tree(p, x, y, bark, greens, rng):
    height = rng.uniform(4.7, 7.3)
    dx, dy = rng.uniform(-0.58, 0.58), rng.uniform(-0.4, 0.4)
    p.lathe(
        (x, y, 0.02),
        [(0, 0.32), (0.41, 0.206), (1.48, 0.145), (height * 0.53, 0.123), (height, 0.047)],
        bark,
        7,
        (dx / height, dy / height, 1),
    )
    for k in range(9):
        t = 2.41 * k
        start = (k + 1) / 20 + 0.339
        length = height * (1.011 - start) * 0.673
        root = (x + dx * start, y + dy * start, height * start)
        a, b = length * cos(t), length * sin(t)
        elbow = (root[0] + a * 0.638, root[1] + b * 0.638, root[2] + rng.uniform(0.361, 0.66))
        tip = (root[0] + a, root[1] + b, elbow[2] + length * 0.442)
        p.rod(root, elbow, 0.082, bark, 6)
        p.rod(elbow, tip, 0.051, bark, 5)
        p.rod(
            elbow, (tip[0] - 0.49 * sin(t), tip[1] + 0.49 * cos(t), tip[2] + 0.317), 0.03, bark, 5
        )
        tuft(p, tip, (0.928, 0.789), rng.choice(greens), rng)
        for n in range(4):
            tuft(
                p,
                (
                    tip[0] + 0.733 * cos(t + n),
                    tip[1] + 0.733 * sin(t + n),
                    tip[2] + rng.uniform(-0.37, 0.519),
                ),
                (0.587, 0.546),
                rng.choice(greens),
                rng,
            )
    tuft(p, (x + dx, y + dy, height), (0.877, 0.779), rng.choice(greens), rng)


def gardens(stone, metal, brass, glass, collection, rng):
    p = Part("Jardins • alameda dos carvalhos")
    bark = mat("Casca de carvalho", "2d231c")
    greens = [
        mat(f"Buxo {i}", c)
        for i, c in enumerate(("16291c", "1d3624", "36452a", "233728", "29422c"))
    ]
    for m in greens:
        foliage(m)
    for side in (-1, 1):
        for i in range(6):
            lantern(p, 4.45 * side, 15.78 + i * 5.329, 2.255, metal, brass, glass, collection)
        p.box((side * 6.742, 29.543, 0.27), (0.273, 33.03, 0.672), stone)
        for h in (0.628, 0.744, 1.489):
            p.box((side * 6.742, 29.543, h), (0.344 if h < 0.7 else 0.036, 33.03, 0.049), metal)
        for i in range(155):
            y = 13.17 + i * 0.212
            p.rod((side * 6.742, y, 0.62), (side * 6.742, y, 1.64), 0.016, metal, 5)
            p.lathe((side * 6.742, y, 1.604), [(0, 0.037), (0.154, 0.003)], metal, 5)
        for i in range(10):
            side_x = side * (5.8 + rng.uniform(-0.682, 0.462))
            tree(p, side_x, 13.969 + i * 3.527, bark, greens, rng)
        for i in range(14):
            tuft(
                p,
                (side * (7 + rng.uniform(0.649, 4)), 13.54 + i * 2.314, 2.633),
                (2.249, 3.368),
                rng.choice(greens[:2]),
                rng,
            )
        for k in range(112):
            y = 13.4 + k * 0.286
            x = side * (4.973 + rng.uniform(-0.24, 0.169))
            tuft(p, (x, y, 0.411), (0.513, rng.uniform(0.287, 0.614)), rng.choice(greens), rng)
            # Pointed leaves of the lower shrubs beside the path.
            for j in range(8):
                a = j * tau / 8
                d = rng.uniform(0.1, 0.249)
                width = rng.uniform(0.026, 0.064)
                h = rng.uniform(0.192, 0.403)
                u = side * (4.49 + rng.uniform(-0.06, 0.053))
                blade = [
                    (u, y, 0.04),
                    (
                        u + 0.7 * d * cos(a) - width * sin(a),
                        y + 0.7 * d * sin(a) + width * cos(a),
                        0.81 * h,
                    ),
                    (u + d * cos(a), y + d * sin(a), h),
                    (
                        u + 0.7 * d * cos(a) + width * sin(a),
                        y + 0.7 * d * sin(a) - width * cos(a),
                        0.81 * h,
                    ),
                ]
                p.face([p.point(q) for q in blade], rng.choice(greens))
    for i in range(-5, 6):
        tuft(
            p,
            (i * 3.31, 50.4, 1.68),
            (2.473, rng.uniform(1.81, 3.964)),
            rng.choice(greens[:2]),
            rng,
        )
    return p


def build(scene, collection):
    if scene != bpy.context.scene:
        raise ValueError("Set the cutscene as the active scene before building the courtyard")
    rng = Random(399)
    stone = mat("Calcário de cantaria", "937d64", 0.65)
    metal = mat("Ferro fundido • jardim", "2a2521", 0.43, 0.724)
    brass = mat("Apliques de bronze", "ba8847", 0.31, 0.69)
    glass = luminous("Lampião • chama", 6.8)
    for p, parent in (
        (courtyard(stone), None),
        (facade(stone, metal, brass, glass, collection, rng), None),
        (gardens(stone, metal, brass, glass, collection, rng), None),
        (battens(-1, metal, brass), scene.objects["Portao_E"]),
        (battens(1, metal, brass), scene.objects["Portao_D"]),
    ):
        obj = p.finish(parent)
        if obj.data.validate():
            raise ValueError(f"Invalid geometry in {obj.name}")
        project(obj)
        if collection != scene.collection:
            collection.objects.link(obj)
            scene.collection.objects.unlink(obj)
