"""Rest-space maps for the garage. UV lengths are in metres; no external textures."""

import bpy
import numpy as np

_cache = {}


def cor(hexcode):
    return tuple((int(hexcode[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))


def mat(name, rgb, rough=0.63, metal=0.0, alpha=1.0):
    if name not in _cache:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        p = shader(m)
        color = (*cor(rgb), 1)
        p.inputs["Base Color"].default_value = color
        m.diffuse_color = color
        p.inputs["Roughness"].default_value = rough
        p.inputs["Metallic"].default_value = metal
        p.inputs["Alpha"].default_value = alpha
        _cache[name] = m
    return _cache[name]


def shader(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def grain(seed, width=512, height=512):
    rng = np.random.default_rng(seed)
    v, u = np.indices((height, width), dtype=np.float32)
    u /= width
    v /= height

    def noise(nx, ny=None, warp=0.0):
        ny = ny or nx
        table = rng.standard_normal((ny, nx), dtype=np.float32)
        x = (u + warp) * nx
        y = v * ny
        i, j = np.floor(x).astype("int32"), np.floor(y).astype("int32")
        a, b = x - i, y - j
        a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
        lo = table[j % ny, i % nx] * (1 - a) + table[j % ny, (i + 1) % nx] * a
        hi = table[(j + 1) % ny, i % nx] * (1 - a) + table[(j + 1) % ny, (i + 1) % nx] * a
        return (lo * (1 - b) + hi * b).astype("f")

    return u, v, noise


def image(name, pixels, raw=False):
    h, w = pixels.shape[:2]
    img = bpy.data.images.new(name, width=w, height=h, alpha=False)
    if raw:
        img.colorspace_settings.name = "Non-Color"
    rgba = np.ones((h, w, 4), np.float32)
    rgba[:, :, :3] = pixels if pixels.ndim == 3 else pixels[:, :, None]
    img.pixels.foreach_set(np.clip(rgba, 0, 1).ravel())
    img.pack()
    return img


def normal(name, relief, gain):
    n = np.ones((*relief.shape, 3), np.float32)
    for i in range(2):
        n[:, :, i] = gain * (np.roll(relief, 1, axis=1 - i) - np.roll(relief, -1, axis=1 - i))
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return image(name, n * 0.5 + 0.5, True)


def maps(m, base, bump=None, rough=None):
    nt = m.node_tree
    p = shader(m)
    for i, (dest, img) in enumerate([("Base Color", base), ("Normal", bump), ("Roughness", rough)]):
        if not img:
            continue
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = img
        n.location = (-780, 300 - i * 335)
        if dest == "Normal":
            node = nt.nodes.new("ShaderNodeNormalMap")
            node.location = (-405, -55)
            nt.links.new(n.outputs[0], node.inputs["Color"])
            n = node
        nt.links.new(n.outputs[0], p.inputs[dest])
    return m


def madeira(tipo):
    if tipo in _cache:
        return _cache[tipo]
    rgb = {
        "carvalho": (123, 82, 51),
        "nogueira": (79, 49, 34),
        "viga": (86, 60, 42),
        "portao": (110, 67, 42),
    }[tipo]
    if "veios" not in _cache:
        u, v, n = grain(316, 512, 1024)
        warp = 0.018 * n(3, 3) + 0.006 * n(7, 4) + 0.0013 * n(19, 7)
        for x, y in [(0.185, 0.33), (0.73, 0.81), (0.43, 0.61)]:
            warp += (
                0.026 * np.tanh((u - x) * 43) * np.exp(-(((u - x) * 11) ** 2) - ((v - y) * 11) ** 2)
            )
        band = n(60, 3, warp)
        strands = n(210, 16, warp)
        ring = np.sin(276 * (u + warp) + 1.4 * band)
        pores = n(336, 170, warp)
        crack = np.maximum(0, n(183, 9, warp) - 1.34) ** 2
        relief = 0.25 * ring + 0.29 * pores + 0.33 * strands - 0.51 * crack + 0.16 * band
        shade = (
            0.97
            + 0.106 * band
            + 0.06 * n(23, 5, warp)
            + 0.06 * ring
            + 0.09 * strands
            + 0.046 * pores
            - 0.16 * crack
        )
        _cache["veios"] = shade, normal("Veios", relief, 0.16)
    shade, bump = _cache["veios"]
    m = mat(tipo, "66422e", 0.57 if tipo != "viga" else 0.65)
    m["wood"] = True
    return maps(
        m, image("Madeira_" + tipo, shade[:, :, None] * np.array(rgb, dtype="f") / 255), bump
    )


def tijolos():
    # Distinct courses share one clay tile and one tangent-space relief.
    if "barro" not in _cache:
        _u, _v, n = grain(780)
        sand = n(415)
        chip = n(48) + 0.45 * n(129)
        coarse = n(13) + 0.66 * n(30)
        value = 0.88 + 0.10 * coarse + 0.075 * chip + 0.077 * sand + 0.085 * n(6)
        high = 0.36 * coarse + 0.40 * chip + 0.16 * sand - 0.7 * np.maximum(-chip - 1.1, 0)
        _cache["barro"] = value, normal("Terracota", high, 0.23)
    value, bump = _cache["barro"]
    walls = []
    for i, rgb in enumerate(
        [(143, 80, 60), (128, 69, 49), (152, 91, 67), (117, 74, 59), (133, 83, 66)]
    ):
        key = f"Tijolo {i}"
        if key not in _cache:
            m = mat(key, "813e28", 0.86)
            maps(m, image(key, value[:, :, None] * np.array(rgb, dtype="f") / 255), bump)
        walls.append(_cache[key])
    return walls


def laje():
    # One non-repeating 7.4 x 13.6 m concrete slab atlas, not a decal plane.
    u, v, n = grain(102, 1280, 2048)
    x = (u - 0.5) * 7.40
    y = v * 13.60 - 0.75
    large = n(8, 14)
    medium = n(27, 50)
    chalk = n(82, 133)
    grit = n(423, 710)
    pores = n(1211, 1820)
    stains = 0.55 * medium + 0.4 * large + 0.38 * chalk + 0.13 * grit
    tone = 0.98 + 0.093 * large + 0.073 * medium + 0.06 * chalk + 0.045 * grit + 0.066 * pores
    joints = np.minimum(abs((x + 0.617) % 1.234 - 0.617), abs((y + 0.70) % 1.4 - 0.70))
    split = np.clip(1 - joints / 0.012, 0, 1)
    tone -= 0.41 * split + 0.085 * np.exp(-joints / 0.045)
    # Wheel paths taper out at the doors.
    tracks = np.zeros_like(x)
    for lane in [-1, 1]:
        hub = lane * 0.807 - 0.014 * (y - 8) ** 2 + 0.125 * np.sin(y * 0.82)
        dist = x - hub
        rubber = np.clip((0.086 - abs(dist)) / 0.016, 0, 1) * np.clip(
            0.6 + 0.17 * stains + 0.14 * grit, 0, 1
        )
        tread = 0.65 + 0.25 * np.cos(154 * dist) + 0.16 * np.sin(y * 138 + 60 * abs(dist))
        tracks += rubber * tread * np.minimum(1, (12.85 - y) * 2)
    damp = np.clip((stains - 0.57) * 1.8, 0, 1)
    dark = np.clip((stains - 1.44) * 1.7, 0, 1)
    edge = np.minimum(3.7 - abs(x), 12.85 - y)
    tone -= 0.49 * tracks + 0.23 * damp + 0.27 * dark + 0.28 * np.exp(-edge * 3)
    rough = 0.54 - 0.25 * damp - 0.09 * dark + 0.058 * grit + 0.08 * split - 0.095 * tracks
    relief = 0.06 * pores + 0.11 * grit + 0.36 * chalk + 0.44 * medium - 1.8 * split
    rgb = tone[:, :, None] * np.array((124, 116, 106), np.float32) / 255
    return maps(
        mat("Lajes de concreto", "887865"),
        image("Concreto", rgb),
        normal("Relevo do concreto", relief, 0.16),
        image("Umidade", rough, True),
    )
