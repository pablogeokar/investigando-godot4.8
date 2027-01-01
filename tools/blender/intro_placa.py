"""Camera-space, editable end title for Investigando. Layout units are 1080p pixels."""

import itertools
from math import cos, pi, sin
from pathlib import Path

import bpy
import numpy as np

LINES = (
    (970, 197, "E agora?"),
    (1005, 65, "Quem matou o Sr. Rico?"),
    (1045, -10, "Em qual cômodo da mansão o crime ocorreu?"),
    (1090, -85, "Qual foi a arma do crime?"),
    (1135, -203, "Comece agora investigando este assassinato."),
)


def _plate():
    """Draw a quarter of the plaque, including raised metalwork, and mirror."""
    y, x = np.indices((384, 740), dtype=np.float32) + 0.5
    edge = np.maximum(x - 683, y - 303)
    radius = np.hypot(x, y - 294)
    dist = np.minimum(edge, radius - 53)
    alpha = np.clip(0.5 - dist, 0, 1)
    gold = np.zeros_like(x)
    tone = 0.67 + 0.55 * np.exp(-((x / 510) ** 2 + (y / 340) ** 2))
    tone *= 1 - 0.35 * np.exp(-(((dist + 19) / 4) ** 2))
    # Raised rims with deep undercut and fine engraved inner rule.
    for inset, w, shine in [(3.4, 3.1, 1.2), (11.5, 1.4, 0.87), (25, 1.3, 0.8), (28.6, 0.72, 0.56)]:
        line = abs(dist + inset)
        gold += np.clip(w + 0.5 - line, 0, 1) * shine * (1 - 0.46 * line / w)
    ring = np.hypot(x - 629, y - 249)
    gold += np.clip(2 - abs(ring - 12), 0, 1) + np.clip(6 - ring, 0, 1)
    gold += np.clip(2 - abs(radius - 33), 0, 1)
    gold += np.clip(3 - abs(radius - 42), 0, 1)
    gold += np.clip(2 - abs(x + 0.72 * abs(y - 294) - 17), 0, 1)
    gold += np.clip(8 - x - 0.72 * abs(y - 294), 0, 1)
    gold += np.clip(1.5 - abs(y - 134), 0, 1) * np.clip((448 - x) / 210, 0, 1) * (x > 20)
    gold += np.clip(1.8 - abs(0.6 * x + abs(y - 134) - 7.5), 0, 1)
    gold += np.clip(3.7 - 0.6 * x - abs(y - 134), 0, 1)

    def stroke(knots, weight):
        x0 = max(0, int(min(i for i, j in knots) - weight - 2))
        x1 = int(max(i for i, j in knots) + weight + 2)
        y0 = max(0, int(min(j for i, j in knots) - weight - 2))
        y1 = int(max(j for i, j in knots) + weight + 2)
        xx = x[y0:y1, x0:x1]
        yy = y[y0:y1, x0:x1]
        mask = gold[y0:y1, x0:x1]
        for (a, b), (c, d) in itertools.pairwise(knots):
            dx, dy = c - a, d - b
            t = np.clip(((xx - a) * dx + (yy - b) * dy) / (dx**2 + dy**2), 0, 1)
            radius = np.hypot(xx - a - t * dx, yy - b - t * dy)
            line = np.clip(weight + 0.5 - radius, 0, 1)
            np.maximum(mask, line, out=mask)
            a = alpha[y0:y1, x0:x1]
            np.maximum(a, line, out=a)

    def scroll(cx, cy, r, flip=False):
        points = []
        for i in range(65):
            a = i * pi / 28
            dx = r * (1 - i / 76) * sin(a)
            dy = r * (1 - i / 76) * cos(a)
            points.append((cx + dy, cy + dx) if flip else (cx + dx, cy + dy))
        stroke(points, 2)
        stroke([points[-1], (points[-1][0] + 0.5, points[-1][1])], 3.9)

    scroll(587, 245, 29)
    scroll(626, 204, 29, True)
    scroll(535, 253, 19)
    scroll(634, 153, 19, True)
    stroke([(512, 273), (572, 268), (598, 254), (617, 233), (640, 205), (655, 172)], 1.5)

    def flourish(a, b, c, d, w):
        pts = []
        for t in np.linspace(0, 1, 48):
            pts.append(
                tuple(
                    (1 - t) ** 3 * a[i]
                    + 3 * (1 - t) ** 2 * t * b[i]
                    + 3 * (1 - t) * t**2 * c[i]
                    + t**3 * d[i]
                    for i in (0, 1)
                )
            )
        stroke(pts, w)

    flourish((43, 318), (99, 404), (115, 320), (235, 302), 2)
    flourish((58, 310), (115, 254), (149, 344), (195, 308), 1.1)
    flourish((39, 307), (69, 330), (109, 330), (154, 304), 1.5)
    scroll(91, 327, 23)
    scroll(143, 313, 12)
    flourish((53, 311), (71, 315), (87, 319), (126, 302), 1.6)
    for start in (48, 105, 174):
        stroke(
            [(start, 134), (start + 8, 138), (start + 31, 134), (start + 8, 130), (start, 134)], 1.2
        )

    def mirror(a):
        row = np.concatenate((a[:, ::-1], a), axis=1)
        return np.concatenate((row[::-1], row), axis=0)

    gold = mirror(np.clip(gold, 0, 1))
    alpha = mirror(alpha)
    tone = mirror(tone)
    y, x = np.indices(tone.shape, dtype=np.float32)
    sparkle = 0.9 + 0.21 * np.sin(x * 0.022 + y * 0.013) + 0.18 * np.sin(x * 0.009 - y * 0.04)
    bevel = (np.roll(gold, -2, 0) - np.roll(gold, 2, 0)) * 0.28
    light = np.clip(gold * sparkle + bevel, 0, 1)
    rng = np.random.default_rng(735)
    noise = rng.normal(1, 0.09, size=x.shape).astype("f")
    pixels = np.zeros((*tone.shape, 4), np.float32)
    for i, (base, metal) in enumerate(((0.048, 0.97), (0.023, 0.556), (0.012, 0.17))):
        pixels[:, :, i] = noise * (tone * base + light * metal)
    pixels[:, :, 3] = alpha
    return pixels


def _vignette():
    y, x = np.indices((216, 384), dtype=np.float32)
    r = ((x - 191.5) / 192) ** 2 + ((y - 107.5) / 108) ** 2
    a = np.ones((*r.shape, 4), np.float32)
    a[:, :, :3] = (0.004, 0.0012, 0.0007)
    outside = np.hypot(np.maximum(abs(x - 191.5) - 136, 0), np.maximum(abs(y - 104) - 60, 0))
    a[:, :, 3] = np.minimum(0.95, 0.46 + 0.31 * r + 0.35 * np.exp(-outside * 0.17))
    return a


def _ink(name, frame, colour=None, pixels=None, duration=14):
    """Additive emission + attenuated transparency gives deterministic alpha-over."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    def node(kind, x, y):
        n = nt.nodes.new("ShaderNode" + kind)
        n.location = (x, y)
        return n

    strength = node("Value", -620, 120).outputs[0]
    for f, v in [(frame, 0), (frame + duration // 2, 0.72), (frame + duration, 1)]:
        strength.default_value = v
        strength.keyframe_insert("default_value", frame=f)
    emission = node("Emission", 0, 190)
    if pixels is not None:
        h, w = pixels.shape[:2]
        img = bpy.data.images.new(name, width=w, height=h, alpha=True)
        img.colorspace_settings.name = "Non-Color"
        img.alpha_mode = "CHANNEL_PACKED"
        img.pixels.foreach_set(np.clip(pixels, 0, 1).ravel())
        img.pack()
        tex = node("TexImage", -680, 435)
        tex.image = img
        alpha = node("Math", -390, 90)
        alpha.operation = "MULTIPLY"
        nt.links.new(tex.outputs[1], alpha.inputs[0])
        nt.links.new(strength, alpha.inputs[1])
        nt.links.new(tex.outputs[0], emission.inputs[0])
        strength = alpha.outputs[0]
    else:
        emission.inputs[0].default_value = (*colour, 1)
    nt.links.new(strength, emission.inputs[1])
    inv = node("Math", -190, -106)
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1
    nt.links.new(strength, inv.inputs[1])
    through = node("BsdfTransparent", 0, -65)
    nt.links.new(inv.outputs[0], through.inputs[0])
    comp = node("AddShader", 200, 150)
    nt.links.new(through.outputs[0], comp.inputs[0])
    nt.links.new(emission.outputs[0], comp.inputs[1])
    nt.links.new(comp.outputs[0], node("OutputMaterial", 400, 150).inputs[0])
    return mat


def build(scene, camera, collection):
    fonts = Path(__file__).resolve().parents[2] / "assets/fonts"
    serif, bold = [
        bpy.data.fonts.load(str(fonts / (name + ".ttf")))
        for name in ("DejaVuSerif", "DejaVuSerif-Bold")
    ]
    for f in (serif, bold):
        f.pack()

    def attach(name, data, depth, start, y, x=0, lift=0):
        obj = bpy.data.objects.new(name, data)
        collection.objects.link(obj)
        obj.parent = camera
        k = depth * camera.data.sensor_width / (camera.data.lens * 1920)
        obj.scale = (k, k, k)
        obj.visible_shadow = obj.visible_diffuse = obj.visible_glossy = False
        obj.visible_transmission = obj.visible_volume_scatter = False
        for frame, state in [(start - 1, True), (start, False)]:
            obj.hide_viewport = obj.hide_render = state
            obj.keyframe_insert("hide_render", frame=frame)
            obj.keyframe_insert("hide_viewport", frame=frame)
        for delta, t in ((0, 1), (7, 0.23), (16, 0)):
            obj.location = (x * k, (y - lift * t) * k, -depth)
            if lift:
                obj.keyframe_insert("location", frame=start + delta)
        return obj

    for name, depth, w, h, pixels, start, fade in [
        ("Vinheta", 0.51, 1924, 1084, _vignette, 961, 125),
        ("Moldura de latão", 0.50, 1480, 768, _plate, 963, 21),
    ]:
        mesh = bpy.data.meshes.new(name)
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        mesh.from_pydata([((i - 0.5) * w, (j - 0.5) * h, 0) for i, j in uv], [], [(0, 1, 2, 3)])
        layer = mesh.uv_layers.new()
        for loop, coord in zip(layer.data, uv, strict=True):
            loop.uv = coord
        mesh.materials.append(_ink(name, start, pixels=pixels(), duration=fade))
        attach(name, mesh, depth, start, 0)

    for i, (frame, y, body) in enumerate(LINES):
        font = bpy.data.curves.new(body, "FONT")
        font.font = bold if i == 0 else serif
        font.body = body
        font.size = 116 if i == 0 else 72
        font.align_x = font.align_y = "CENTER"
        font.resolution_u = 12
        colour = (2.55, 1.48, 0.285) if i in (0, 4) else (2.1, 1.9, 1.49)
        font.materials.append(_ink("Marfim e ouro • " + str(i + 1), frame, colour))
        obj = attach(f"{i + 1} • {body}", font, 0.48, frame, y, lift=12)
        obj.scale.x *= 0.92
        shadow = attach("Sombra • " + str(i + 1), font, 0.49, frame, y - 3, x=2, lift=12)
        shadow.scale.x *= 0.92
        shadow.material_slots[0].link = "OBJECT"
        shadow.material_slots[0].material = _ink("Sombra • " + str(i + 1), frame, (0.001, 0, 0))
        shadow.hide_select = True
