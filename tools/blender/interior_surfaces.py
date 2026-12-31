"""The same stone, marquetry and textiles as the board, at room scale."""

import numpy as np
from inlays import carpet, color, contact, hall_medallion, parquet, terrazzo, wash
from mathutils import Vector
from mathutils.bvhtree import BVHTree

WIDTH, DEPTH, CENTER = 14.0, 19.5, -2.25
SIZE = 1024


def floor(name, walls, props):
    axis = (np.arange(SIZE, dtype=np.float32) + 0.5) / SIZE - 0.5
    x, y = np.meshgrid(axis * WIDTH, axis * DEPTH + CENTER)
    if name == "hall_central":
        rgb = terrazzo(x, y, 0.92, "e8d6b6", "f0e0c8", True)
        wash(
            rgb,
            abs((x + y + 0.46) % 0.92 - 0.46) + abs((x - y + 0.46) % 0.92 - 0.46) < 0.115,
            "655241",
        )
        hall_medallion(rgb, x / 1.38, (y - 2.55) / 1.38 - 1.15)
    elif name == "salao_de_festas":
        rgb = terrazzo(x, y, 1.09, "302729", "f2e3c6", True)
    elif name == "jardim_de_inverno":
        rgb = terrazzo(x, y, 0.545, "b7ae90", "d6cfab", True)
        r = np.hypot(x, y - 3.45)
        for delta in [0, 0.127]:
            wash(rgb, abs(r - 2.2 - delta) < 0.033, "5f654e")
    elif name == "adega":
        row = np.floor(y / 0.86)
        u = (x + row * 0.64) / 1.28
        v = y / 0.86
        t = 0.88 + 0.107 * np.sin(np.floor(u) * 34 + row * 68)
        t[np.minimum(abs((u + 0.5) % 1 - 0.5), abs((v + 0.5) % 1 - 0.5)) < 0.014] *= 0.51
        rgb = t[:, :, None] * color("a78d76")
    elif name in ("cozinha", "area_da_piscina"):
        rgb = terrazzo(x, y, 0.76, "cfb798", "e8d6b9")
        edge = abs((x + 0.38) % 0.76 - 0.38) + abs((y + 0.38) % 0.76 - 0.38)
        if name == "cozinha":
            wash(rgb, edge < 0.106, "524135")
        else:
            frame = np.maximum(abs(x + 0.5) - 3.2, abs(y - 3.25) - 1.85)
            wash(rgb, (frame > 0.18) & (frame < 0.245), "44666b")
    else:
        rgb = parquet(x * 0.76, y * 0.76)
        # Match each carpet to the seating group and leave clear parquet at the doors.
        if name == "sala_de_jantar":
            carpet(rgb, x, y - 3.37, 3.72, 1.97, True)
        else:
            width, depth, center = {
                "biblioteca": (4.52, 2.73, 2.98),
                "escritorio": (3.42, 2.51, 3.25),
                "quarto_principal": (3.27, 2.54, 3.473),
                "sala_de_musica": (5.03, 2.72, 3.22),
            }[name]
            carpet(rgb, x, y - center, width, depth, name == "biblioteca")
    border = np.minimum(WIDTH / 2 - abs(x), DEPTH / 2 - abs(y - CENTER))
    if name not in ("adega", "area_da_piscina"):
        wash(rgb, (abs(border - 0.62) < 0.048) | (abs(border - 0.795) < 0.022), "644431")
        wash(rgb, abs(border - 0.69) < 0.018, "c69557")
    shade = contact([walls, props], WIDTH, DEPTH, n=SIZE // 4, center_y=CENTER, level=0.018)
    # A narrow contact shadow under the skirting helps ground the corners.
    shade *= np.clip(0.57 + 0.52 * border, 0.53, 1)
    rng = np.random.default_rng(330)
    for scale, strength in [(1, 0.019), (8, 0.016), (32, 0.019)]:
        noise = rng.normal(0, strength, (SIZE // scale, SIZE // scale))
        if scale > 1:
            noise = noise.repeat(scale, 0).repeat(scale, 1)
            for i in range(5):
                shift = 1 + (scale // (2 ** (i + 1)))
                for axis in [0, 1]:
                    noise = (noise + np.roll(noise, shift, axis)) / 2
        shade += noise
    return np.clip(rgb * shade[:, :, None], 0, 1)


def shadows(walls, props):
    """Bake short range occlusion into vertex colours, keeping the light fixtures emissive."""
    pts = walls.xyz + props.xyz
    tree = BVHTree.FromPolygons(
        pts, walls.faces + [tuple(i + len(walls.xyz) for i in f) for f in props.faces]
    )
    directions = [
        Vector(p).normalized()
        for p in [
            (1, 0.35, 0.87),
            (-0.71, 0.9, 0.7),
            (-0.61, -0.68, 0.7),
            (0.85, -0.63, 0.18),
            (-0.78, 0.27, -0.43),
            (0, -0.75, -0.5),
        ]
    ]
    for obj in (walls, props):
        rgb = np.asarray(obj.colors)
        for i, (x, y, z) in enumerate(obj.xyz):
            if y < -3.6 or abs(x) > 7.25 or y > 7.68:
                continue
            p = Vector((x, y, z))
            shade = 1
            for ray in directions:
                d = tree.ray_cast(p + ray * 0.012, ray, 0.51)[3]
                if d is not None:
                    shade -= 0.063 * (1 - d / 0.51)
            rgb[i, :3] *= max(0.52, shade - 0.21 * max(0, 1 - 4 * z))
        obj.colors = rgb
