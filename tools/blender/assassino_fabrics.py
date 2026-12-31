"""Seamless 210 mm swatches for the hooded figure. Vertex paint supplies the dye."""

from math import tau

import bpy
import numpy as np


def _noise(rng, u, v, nx, ny):
    """Interpolate a periodic grid, with independent warp and weft lengths."""
    field = rng.standard_normal((ny, nx), dtype=np.float32)

    def axis(p, n):
        i = np.floor(p * n).astype(np.int32)
        t = p * n - i
        return i % n, (i + 1) % n, t * t * (3 - 2 * t)

    x, xx, a = axis(u, nx)
    y, yy, b = axis(v, ny)
    lo = field[y, x] * (1 - a) + field[y, xx] * a
    hi = field[yy, x] * (1 - a) + field[yy, xx] * a
    return (lo * (1 - b) + hi * b).astype(np.float32)


def _leather(rng, u, v):
    # Use the gap between the two closest grain centres to pick out the
    # fine creases in worn hide. Wrap the centres, not the distances.
    x, y = 74 * u + 0.38, 89 * v + 0.61
    fx, fy = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    jitter = rng.uniform(0.10, 0.90, (89, 74, 2)).astype(np.float32)
    first = second = np.full_like(u, np.inf)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            a, b = fx + i, fy + j
            offset = jitter[b % 89, a % 74]
            dist = (a - x + offset[..., 0]) ** 2 + (b - y + offset[..., 1]) ** 2
            second = np.minimum(second, np.maximum(first, dist))
            first = np.minimum(first, dist)
    gap = np.sqrt(second) - np.sqrt(first)
    abrasion = _noise(rng, u, v, 27, 23)
    pores = np.maximum(0, _noise(rng, u, v, 288, 324) - 0.62)
    return (
        -0.080 * np.exp(-((gap / 0.135) ** 2))
        + 0.025 * np.exp(-(((gap - 0.23) / 0.17) ** 2))
        + 0.026 * abrasion
        - 0.092 * pores
    )


def tile(kind):
    """Return a packed, neutral sRGB multiplier for one of the four surfaces."""
    size = 512
    seed = {"lã": 172, "couro": 284, "linho": 355, "forro": 456}[kind]
    rng = np.random.default_rng(seed)
    v, u = (np.indices((size, size), dtype=np.float32) + 0.5) / size
    # Broad mottling survives mipmapping. Slightly distort the thread and
    # grain paths so the fine pattern does not look machine-perfect.
    mottling = _noise(rng, u, v, 9, 7)
    u = u + 0.0016 * _noise(rng, u, v, 11, 18)
    v = v + 0.0018 * _noise(rng, u, v, 16, 13)
    fuzz = rng.standard_normal(u.shape, dtype=np.float32)
    if kind == "lã":
        # Melange wool, short stray fibres over a diagonal twill weave.
        nep = _noise(rng, u, v, 106, 89)
        warp = _noise(rng, u, v, 226, 42)
        yarn = np.sin(tau * 57 * (u + v) + 0.35 * nep)
        value = 0.044 * mottling + 0.043 * nep + 0.046 * warp + 0.033 * yarn + 0.033 * fuzz
    elif kind == "couro":
        value = 0.041 * mottling + _leather(rng, u, v) + 0.017 * fuzz
    elif kind == "linho":
        # Plain weave and occasional slubs along both sets of threads.
        interlace = np.cos(tau * 72 * u) * np.cos(tau * 70 * v)
        slub = _noise(rng, u, v, 172, 15) + _noise(rng, u, v, 16, 169)
        value = 0.031 * mottling + 0.077 * interlace + 0.032 * slub + 0.023 * fuzz
    else:
        # Satin lining, long continuous floats with very little contrast.
        thread = np.sin(tau * (149 * u + 3 * v))
        value = 0.012 * mottling + 0.018 * thread + 0.013 * _noise(rng, u, v, 202, 11)

    rgba = np.ones((size, size, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(0.86 + value - value.mean(), 0, 1)[..., None]
    image = bpy.data.images.new("Assassino_" + kind, width=size, height=size, alpha=False)
    image.pixels.foreach_set(rgba.ravel())
    image.pack()
    return image


def normal_map(tile, amplitude):
    """Tangent-space relief with periodic derivatives at all four borders."""
    w, h = tile.size
    rgba = np.empty((h, w, 4), np.float32)
    tile.pixels.foreach_get(rgba.ravel())
    height = rgba[:, :, 0].copy()
    for channel, axis in ((0, 1), (1, 0)):
        rgba[:, :, channel] = amplitude * (np.roll(height, 1, axis) - np.roll(height, -1, axis))
    rgba[:, :, 2] = 1
    normal = rgba[:, :, :3]
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    normal[:] = 0.5 + normal * 0.5
    image = bpy.data.images.new(tile.name + "_normal", width=w, height=h, alpha=False)
    image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(rgba.ravel())
    image.pack()
    return image
