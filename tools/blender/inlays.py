"""Planar inlays and contact shading for the mansion's cutaway miniatures."""

from math import pi

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def color(hexcode):
    return np.array(list(bytes.fromhex(hexcode)), dtype=float) / 255


def wash(pattern, mask, hexcode):
    pattern[mask] = color(hexcode)


def terrazzo(x, y, step, a, b, diamond=False):
    u, v = (x + y, y - x) if diamond else (x, y)
    u, v = u / step, v / step
    checks = (np.floor(u) + np.floor(v)) % 2
    rgb = np.where(checks[:, :, None] == 0, color(a), color(b))
    seam = np.minimum(abs((u + 0.5) % 1 - 0.5), abs((v + 0.5) % 1 - 0.5))
    rgb[seam < 0.012] *= 0.7
    return rgb


def parquet(x, y):
    u, v = (x + y) * 3, (x - y) * 3
    # Interleaved five-to-one blocks of quarter-sawn walnut.
    flip = (np.floor(u) + np.floor(v)) % 10 < 5
    cross = np.where(flip, v, u)
    along = np.where(flip, u, v)
    row = np.floor(cross)
    j = (along + row) % 5
    t = cross % 1
    knot = np.sin(35 * t + np.sin(along * 0.95) + np.sin(row * 8.2)) + 0.5 * np.sin(
        80 * t + along * 0.54
    )
    tone = 0.96 + 0.10 * np.sin(6.78 * row + np.floor((along + row) / 5) * 72.1) + 0.044 * knot
    tone[np.minimum(np.minimum(5 - j, j), np.minimum(t, 1 - t)) < 0.032] *= 0.71
    return color("915e43") * tone[:, :, None]


def carpet(rgb, x, y, rx, ry, blue=False):
    u, v = x / rx, y / ry
    edge = np.minimum(rx - abs(x), ry - abs(y))
    area = edge >= 0
    weave = np.sin(92 * x) * np.cos(84 * y)
    field = "3b4952" if blue else "853638"
    trim = "a44733" if blue else "402e2b"
    wash(rgb, area, field)
    wash(rgb, area & (edge < 0.32), trim)
    wash(
        rgb,
        area
        & ((abs(edge - 0.025) < 0.02) | (abs(edge - 0.283) < 0.015) | (abs(edge - 0.34) < 0.02)),
        "cca268",
    )
    border = abs((np.where(rx - abs(x) < ry - abs(y), y, x) + 0.14) % 0.28 - 0.14) + abs(
        edge - 0.154
    )
    wash(rgb, area & ((abs(border - 0.093) < 0.021) | (border < 0.031)), "c49763")
    petals = np.cos(8 * np.arctan2(v, u))
    rose = np.hypot(u, v) / (1 + 0.13 * petals)
    sprig = abs((x + 0.18) % 0.36 - 0.18) + abs((y + 0.18) % 0.36 - 0.18)
    wash(rgb, (edge > 0.36) & ((abs(sprig - 0.105) < 0.016) | (sprig < 0.025)), "a86a4c")
    wash(rgb, rose < 0.42, trim)
    wash(rgb, (abs(rose - 0.43) < 0.015) | (abs(rose - 0.34) < 0.016) | (rose < 0.13), "d1a873")
    rgb[area] *= 0.95 + 0.07 * weave[area, None]


def hall_medallion(rgb, x, y):
    y = y + 1.15
    d = np.maximum(abs(x), abs(y))
    angle = np.arctan2(y, x)
    r = np.hypot(x, y)
    star = r * (1 + 0.195 * np.abs(np.sin(4 * angle)))
    wash(rgb, (abs(d - 1.83) < 0.024) | (abs(d - 1.75) < 0.016), "916134")
    wash(rgb, star < 1.85, "986444")
    wash(rgb, star < 1.79, "dabf93")
    wash(rgb, star < 1.67, "8c5948")
    wash(rgb, star < 1.61, "f1debc")
    wash(rgb, (abs(r - 1.20) < 0.05) | (abs(r - 1.33) < 0.027), "986f47")


def contact(pieces, w, h, n=96, center_y=0, level=0.078):
    """Sample occlusion from the actual room meshes above each floor."""
    coords = []
    faces = []
    for m in pieces:
        start = len(coords)
        coords.extend(m.xyz)
        faces.extend(tuple(i + start for i in f) for f in m.faces)
    tree = BVHTree.FromPolygons(coords, faces)
    values = np.ones((n, n))
    rays = [
        Vector((0.59 * np.cos(i * 2 * pi / 6), 0.59 * np.sin(i * 2 * pi / 6), 0.81))
        for i in range(6)
    ]
    for j in range(n):
        for i in range(n):
            origin = Vector(
                (((i + 0.5) / n - 0.5) * w, ((j + 0.5) / n - 0.5) * h + center_y, level)
            )
            for ray in rays:
                distance = tree.ray_cast(origin, ray, 1.26)[3]
                if distance is not None:
                    values[j, i] -= 0.114 * (1 - distance / 1.26)
    values = values.repeat(4, 0).repeat(4, 1)
    for _ in range(6):
        values = (
            values * 2 + sum(np.roll(values, k, axis) for axis in [0, 1] for k in [-1, 1])
        ) / 6
    return values


def floor(name, w, h, pieces):
    u, v = np.meshgrid((np.arange(384) + 0.5) / 384 - 0.5, (np.arange(384) + 0.5) / 384 - 0.5)
    x, y = u * w, v * h
    if name == "hall_central":
        rgb = terrazzo(x, y, 0.55, "e8d6b6", "f0e0c8", True)
        wash(
            rgb,
            (abs((x + y + 0.275) % 0.55 - 0.275) + abs((x - y + 0.275) % 0.55 - 0.275)) < 0.065,
            "655241",
        )
        hall_medallion(rgb, x, y)
    elif name == "jardim_de_inverno":
        rgb = terrazzo(x, y, 0.31, "c1b998", "e2d6ad", True)
        wash(rgb, abs(np.hypot(x, y) - 1.19) < 0.044, "65694b")
    elif name == "salao_de_festas":
        rgb = terrazzo(x, y, 0.632, "32272a", "f1dfc0", True)
    elif name == "adega":
        rgb = terrazzo(x, y, 0.73, "927867", "a18972")
        rgb *= np.where(abs(np.sin(8 * x) + np.cos(y * 15)) > 0.1, 1, 0.96)[:, :, None]
    elif name in ("cozinha", "area_da_piscina"):
        rgb = terrazzo(x, y, 0.44, "d9bf9e", "e5d2b7")
        if name == "cozinha":
            wash(
                rgb,
                (abs((x + 0.22) % 0.44 - 0.22) + abs((y + 0.22) % 0.44 - 0.22)) < 0.062,
                "524135",
            )
        else:
            frame = np.maximum(abs(x) - 1.56, abs(y - 0.68) - 1.46)
            wash(rgb, (frame > 0.123) & (frame < 0.166), "44666b")
    else:
        rgb = parquet(x * 1.31, y * 1.31)
        rx, ry, center = {
            "sala_de_jantar": (2.17, 1.14, -0.075),
            "sala_de_musica": (2.98, 1.64, -0.32),
            "biblioteca": (2.73, 1.61, -0.26),
            "escritorio": (1.96, 1.44, -0.2),
            "quarto_principal": (1.94, 1.48, -0.056),
        }[name]
        carpet(
            rgb,
            x / 0.58,
            (y - center) / 0.58,
            rx / 0.58,
            ry / 0.58,
            name in ("biblioteca", "sala_de_jantar"),
        )
    distance = np.minimum(w / 2 - abs(x), h / 2 - abs(y))
    rgb *= np.clip(0.65 + 0.42 * distance, 0.62, 1)[:, :, None]
    rgb *= contact(pieces, w, h)[:, :, None]
    rgb += np.random.default_rng(921).normal(0, 0.026, (384, 384, 1))
    return np.clip(rgb, 0, 1)
