"""Head studies for Investigando. All dimensions are in the figure's local millimetres.

The sheet is a set of eight different three-quarter views, not a frontal atlas.
The portrait landmarks below use a 540-unit vertical ruler over the 200 x 212 px
window starting at (44, 34) inside each 288 x 432 px print.
"""

from dataclasses import dataclass
from math import cos, pi, sin

import bpy
import numpy as np


@dataclass(frozen=True)
class Study:
    cell: int
    # Each pair is left to right as seen in the reference, including the tilt.
    eyes: tuple
    nose: tuple  # left ala, tip, right ala, height on print
    mouth: tuple  # left corner, centre, right corner, parting on print
    chin: tuple
    # Safe skin extents at the jaw, cheeks, eyes and temples.
    edges: tuple
    # Zygomatic width/2, jaw and chin factors, eye separation/2, eye height
    skull: tuple
    # Bridge depth, projection, tip level, nostril span/2, mouth level and width/2
    profile: tuple
    # Relief of the brow, cheeks, lips and chin
    relief: tuple


STUDIES = {
    "madame_violeta": Study(
        0,
        (261, 318, 370, 328),
        (295, 331, 355, 394),
        (261, 321, 355, 442),
        (312, 518),
        ((181, 378), (173, 398), (190, 402), (239, 399)),
        (73, 0.81, 0.80, 30, 106),
        (10, 16, 70, 14, 41, 25),
        (3.6, 7.2, 5.3, 3.8),
    ),
    "delegado_moura": Study(
        1,
        (245, 295, 358, 304),
        (270, 313, 346, 377),
        (235, 302, 358, 434),
        (293, 521),
        ((154, 373), (152, 391), (172, 397), (206, 330)),
        (80, 1.01, 1.08, 31.7, 110),
        (15, 20, 70, 18, 42, 31),
        (7, 4.5, 3, 7.2),
    ),
    "dra_verde": Study(
        2,
        (260, 285, 373, 292),
        (299, 334, 357, 363),
        (267, 324, 360, 416),
        (311, 492),
        ((184, 368), (170, 390), (195, 404), (253, 382)),
        (72, 0.82, 0.84, 30.5, 109),
        (11, 15.8, 70, 13, 40, 24),
        (3.4, 5.7, 5.3, 3.1),
    ),
    "sr_marinho": Study(
        3,
        (167, 279, 287, 274),
        (184, 219, 259, 355),
        (164, 222, 293, 414),
        (222, 503),
        ((144, 346), (124, 363), (119, 354), (126, 331)),
        (78, 0.94, 1, 31.6, 112),
        (14, 19, 72, 16, 43, 30),
        (5.8, 5.8, 3.1, 5.7),
    ),
    "coronel_brandao": Study(
        4,
        (158, 266, 277, 263),
        (174, 199, 248, 345),
        (149, 210, 289, 407),
        (207, 497),
        ((137, 344), (120, 356), (116, 350), (121, 334)),
        (81, 1, 0.98, 32, 115),
        (16, 21.5, 72, 17, 44, 33),
        (7.5, 6.1, 3, 6.9),
    ),
    "dona_branca": Study(
        5,
        (155, 286, 275, 282),
        (169, 193, 237, 357),
        (161, 203, 265, 414),
        (201, 494),
        ((139, 337), (117, 356), (115, 341), (145, 302)),
        (75, 0.89, 0.82, 30, 107),
        (10.6, 16, 71, 15, 41, 26),
        (3.7, 6, 3.5, 3.6),
    ),
    "professor_lima": Study(
        6,
        (245, 275, 363, 283),
        (274, 323, 349, 360),
        (247, 310, 355, 418),
        (301, 503),
        ((162, 374), (152, 394), (170, 405), (206, 389)),
        (77, 0.90, 0.97, 32.2, 112),
        (15.3, 21, 69, 16, 42, 27),
        (5, 5, 3, 4.6),
    ),
    "srta_rosa": Study(
        7,
        (264, 277, 383, 290),
        (305, 343, 365, 360),
        (272, 327, 368, 410),
        (314, 489),
        ((190, 370), (174, 400), (195, 412), (264, 397)),
        (72, 0.79, 0.77, 30.3, 108),
        (9.2, 15.5, 70, 13.3, 42, 24.5),
        (3.4, 6.5, 6.4, 3.6),
    ),
}


def ease(a, b, t):
    u = np.clip((t - a) / (b - a), 0.0, 1.0)
    return u * u * (3 - 2 * u)


def mix(a, b, t):
    return a + (b - a) * t[..., None]


def stations(h, rows):
    heights, *cols = zip(*rows)
    return [np.interp(h, heights, c) for c in cols]


def outline(study, h):
    """Chin, gonion, zygoma, temple, frontal and occipital curves."""
    width, jaw, chin, _, _ = study.skull
    w, front, back = stations(
        h,
        (
            (0, 0.23 * chin, 77, 45),
            (3, 0.412 * chin, 84, 28),
            (9, 0.557 * chin + 0.018, 88, 8),
            (17, 0.58 * jaw + 0.11, 89, -10),
            (30, 0.64 * jaw + 0.142, 88, -31),
            (47, 0.648 * jaw + 0.223, 91, -54),
            (67, 0.392 * jaw + 0.532, 91, -72),
            (88, 0.98, 90, -88),
            (99, 1, 89, -94),
            (116, 0.98, 89, -101),
            (134, 0.988, 92, -106),
            (149, 1, 91, -108),
            (167, 0.98, 86, -107),
            (184, 0.933, 80, -101),
            (199, 0.848, 68, -93),
            (213, 0.72, 54, -82),
            (223, 0.585, 38, -69),
            (231, 0.446, 25, -53),
            (236, 0.293, 12, -40),
            (240, 0.06, -7, -18),
        ),
    )
    return width * w, front, back


def surface(study, x, h, b, front, back):
    """Continuous relief, down to the lids, alae, cupid's bow and mental fold."""
    _, _, _, eye, level = study.skull
    bridge, tip, apex, wing, mouth, half = study.profile
    ridge, cheek, fullness, chin = study.relief
    depth = (front - back) * 0.5
    y = front - depth * (1 - b) + 0.31 * depth * np.maximum(0, b) * (1 - b * b)
    u = abs(x)

    def g(cx, ch, rx, rh):
        return np.exp(-(((u - cx) / rx) ** 2 + ((h - ch) / rh) ** 2))

    # The lower jaw turns up behind the chin. Keep the under-chin plane continuous.
    z = h + 7.2 * (1 - b) ** 1.42 * np.maximum(0, 1 - h / 89) ** 2
    f = cheek * 0.73 * g(40, level - 21, 24, 22) - (1.2 if chin < 4 else 2.3) * g(51, 62, 14, 17)
    f += 2.4 * g(16, 48, 24, 19) + chin * g(0, 16, 23, 12) - 2.2 * g(0, mouth - 13, 19, 5.6)
    f -= 0.87 * g(wing + 6 + (apex - h) * 0.45, apex - 11, 4, 15)
    # Recessed orbit, raised eyeball, upper lid margin and infraorbital rim.
    arch = level + 13 + 3.2 * np.sin((u - 17) / 11)
    f += ridge * g(eye - 2, arch, 24, 8.6) + 2.3 * g(8, level + 11, 8, 9)
    f -= 7.6 * g(eye, level + 1.7, 20, 11)
    f += 5.7 * g(eye, level, 12, 6.1)
    lid = level + 5.1 - 0.023 * (u - eye) ** 2 + 0.05 * (u - eye)
    f += 1.3 * g(eye, lid, 14, 1.85) - 1.25 * g(eye, lid + 3, 14, 2.1)
    f += 1.45 * g(eye, level - 6 + 0.017 * (u - eye) ** 2, 13, 2.1)
    # Distinct nasal dorsum, lateral cartilages, nostrils and columella.
    f += bridge * g(0, apex + 19, 10.7, 23.5) + 4 * g(0, level, 12.5, 16)
    f += tip * 0.86 * g(0, apex, wing * 0.99, 11.6)
    f += 8.6 * g(wing * 0.81, apex - 2.7, 6.2, 6.4) - 2.7 * g(wing, apex + 3.5, 3.6, 7)
    f -= 3.6 * g(wing * 0.57, apex - 6.2, 3.9, 2.6) + 1.9 * g(0, apex - 10, 14, 3.9)
    f += 1.4 * g(4, apex - 14, 2.4, 6.4)
    # Distinguish the upper lip from the lower pad and dimple the corners.
    parting = mouth + 0.8 * np.sin(u / 4) + 1.3 * (u / half) ** 2
    f += fullness * (
        g(0, parting + 3.9, half * 0.84, 4.2) + 0.96 * g(0, parting - 4, half * 0.67, 4.5)
    )
    f -= 1.5 * g(0, parting, half * 0.87, 1.55) + 1.9 * g(half, mouth + 1, 3.6, 3.6)
    if study.cell in (1, 3, 4):
        # The swept moustache grows out from the philtrum, with curled ends on Brandão.
        reach = {1: 34, 3: 33, 4: 38}[study.cell]
        t = u / reach
        roll = (5 if study.cell == 4 else -4 if study.cell == 1 else -1) * t**4
        line = mouth + 10 - (5 if study.cell == 3 else 9) * t * t + roll
        f += (
            (6.4 if study.cell == 3 else 9.5)
            * g(0, line, reach * 1.22, 6.8)
            * (1 - ease(0.83, 1.04, t))
        )
    return y + f * ease(0, 0.43, b), z


# Frames seen through the camera in each print. Sample adjacent skin in their
# narrow footprints during UV baking, since the wire has its own geometry.
GLASSES = {
    2: ((270, 300, 44, 40), (390, 306, 43, 39), (312, 288, 348, 291), (166, 273, 225, 282)),
    6: ((254, 289, 46, 43), (378, 298, 45, 42), (298, 277, 334, 281), (145, 254, 210, 279)),
}


def sample(rgb, study, u, v):
    # Coordinates are measured in a single cell. Blender's image origin is lower left.
    def read(x, y):
        x = study.cell % 4 * 288 + 44 + x * (212 / 540) - 0.5
        y = study.cell // 4 * 432 + 34 + y * (212 / 540) - 0.5
        i, j = x.astype(int), y.astype(int)
        a = mix(rgb[j, i], rgb[j, i + 1], x - i)
        b = mix(rgb[j + 1, i], rgb[j + 1, i + 1], x - i)
        return mix(a, b, y - j)

    paint = read(u, v)
    if study.cell in GLASSES:
        left, right, bridge, arm = GLASSES[study.cell]
        for cx, cy, rx, ry in [left, right]:
            dx, dy = (u - cx) / rx, (v - cy) / ry
            r = np.sqrt(dx**2 + dy**2)
            weight = 1 - ease(0.08, 0.20, abs(r - 1))
            mask = weight > 0
            a, b = dx[mask] / r[mask] * rx, dy[mask] / r[mask] * ry
            # Fill the hidden band from the two adjoining sides of the wire.
            near = read(cx + a * 0.81, cy + b * 0.81)
            far = read(cx + a * 1.19, cy + b * 1.19)
            patch = mix(near, far, ease(0.85, 1.15, r[mask]))
            paint[mask] = mix(paint[mask], patch, weight[mask])
        for x0, y0, x1, y1 in (bridge, arm):
            t = np.clip((u - x0) / (x1 - x0), 0, 1)
            y = y0 + t * (y1 - y0)
            w = (
                (1 - ease(2.7, 7, abs(v - y)))
                * ease(x0 - 4, x0 + 1, u)
                * (1 - ease(x1 - 1, x1 + 4, u))
            )
            mask = w > 0
            x = u[mask]
            patch = mix(read(x, y[mask] - 7), read(x, y[mask] + 7), ease(-7, 7, (v - y)[mask]))
            paint[mask] = mix(paint[mask], patch, w[mask])
    return paint


ARC = 1.64
HEIGHT = 242
RESOLUTION = 512


def pigment(angle, h):
    return (1 - ease(0.87, 1.51, abs(angle))) * ease(-0.5, 17, h) * (1 - ease(157, 190, h))


def bake(figure, study, image):
    """Project each print onto the head's cylindrical UVs. Keep both painted eyes."""
    iw, ih = image.size
    # The supplied JPEG is byte-backed. Texture pixels in this buffer are sRGB.
    rgb = np.empty((ih, iw, 4), np.float32)
    image.pixels.foreach_get(rgb.ravel())
    rgb = rgb[::-1, :, :3]
    axis = (np.arange(RESOLUTION) + 0.5) / RESOLUTION
    angle = (axis - 0.5) * 2 * ARC
    h = axis[:, None] * HEIGHT - 1
    w = outline(study, h)[0]
    x = w * np.sin(angle)
    _, _, _, eye, level = study.skull
    _, _, apex, wing, mouth, half = study.profile
    le, ly, re, ry = study.eyes
    nl, nc, nr, ny = study.nose
    ml, mc, mr, my = study.mouth
    cx, cy = study.chin
    ey = (ly + ry) / 2
    near = -1 if study.cell in (0, 1, 2, 6, 7) else 1
    # Bending the landmark grid around the nasal tip recovers a frontal view
    # from the oblique print. The far eye is foreshortened independently.
    axis_eye = (le + re) / 2 - near * 3.8
    # A change in the direction of the nose should not drag the whole cheek
    # with it. Limit the extra foreshortening to the bridge and the lips.
    row, tilt, mid = stations(
        h,
        (
            (0, cy - 4, 0, cx),
            (16, cy - 29, (ry - ly) * 0.24, (cx + mc) * 0.5),
            (mouth, my, (ry - ly) * 0.52, (ml + mr) * 0.5 - near * 3),
            (apex, ny, (ry - ly) * 0.55, axis_eye),
            (level, ey, ry - ly, axis_eye),
            (level + 20, ey - 38, ry - ly, axis_eye + near * 1),
            (level + 58, ey - 114, ry - ly, axis_eye + near * 6),
            (220, ey - 200, 0, axis_eye + near * 17),
        ),
    )
    pitch = (re - le) / (2 * eye)
    nose_scale = (nr - nl) / (2 * wing)
    lip = np.exp(-(((h - mouth) / 15) ** 4))
    nose = np.exp(-(((h - apex) / 20) ** 2))
    # Side-specific limits keep background, jewellery and hair off the skin.
    jaw, cheek, brow, temple = study.edges
    l, r = stations(
        h,
        (
            (0, cx - 30, cx + 30),
            (16, cx - 69, cx + 63),
            (38, *jaw),
            (71, *cheek),
            (level, *brow),
            (level + 29, *brow),
            (level + 63, *temple),
        ),
    )
    side = np.where(x > 0, 1, -1)

    def lookup(side):
        dx = side * abs(x)
        u = mid + pitch * dx + near * 3.8 * (dx / eye) ** 2
        lip_u = mc + dx * np.where(dx < 0, mc - ml, mr - mc) / half
        u += lip * (1 - ease(half * 0.86, half * 1.79, abs(x))) * (lip_u - u)
        u += (
            nose
            * np.exp(-((dx / (wing * 1.54)) ** 2))
            * (nc - axis_eye + (nose_scale - pitch) * dx)
        )
        v = row + side * tilt * 0.5 * np.minimum(1.28, abs(x) / eye)
        # The visible cheek is broader and recedes gently towards the ear.
        v += ease(eye * 0.7, eye * 2.1, abs(x)) * np.clip((h - 73) * 0.23, -8, 6)
        margin = np.minimum(u - l, r - u)
        return sample(rgb, study, np.clip(u, l, r), v), margin

    paint, margin = lookup(side)
    other, pad = lookup(near)
    # A three-quarter portrait describes the far eye but hides the temple.
    outer = ease(eye * 1.04, eye * 1.91, abs(x))
    fill = (side == -near) * np.maximum(outer, 1 - ease(1, 13, margin))
    # The print ends at the far edge of the chin and under the fringe.
    # Complete those two regions using skin from the visible side only.
    missing = (1 - ease(mouth - 13, mouth + 1, h)) * ease(0, 17, abs(x))
    fill = np.maximum(fill, (side == -near) * missing)
    paint = mix(paint, other, fill)
    margin = margin * (1 - fill) + pad * fill
    skin = np.array(figure.skin[:3])
    limit = 129 if figure.detective else 173
    coverage = ease(-6, 23, margin) * ease(-2, 13, h) * (1 - ease(limit - 15, limit + 7, h))
    coverage *= 1 - ease(0.94, 1.45, abs(angle))
    forehead = level + 52 - 14 * ease(23, 57, abs(x))
    if figure.violet or figure.rosa:
        forehead -= 8 + 10 * ease(25, 41, abs(x))
    coverage *= 1 - ease(forehead - 5, forehead + 8, h)
    # Reduce the baked shadow of the far side, which now receives dynamic light.
    shade = (side == -near) * ease(4, 21, abs(x)) * (1 - ease(eye * 0.87, eye * 1.66, abs(x)))
    shade *= ease(mouth + 5, mouth + 18, h) * (1 - ease(level - 20, level - 9, h))
    paint = mix(paint, other, shade * 0.65)
    # The wire's cast shadow belongs to the scene lighting, not the bridge.
    if study.cell in GLASSES:
        saddle = (1 - ease(3, 10, abs(x))) * (1 - ease(2, 7, abs(h - level + 1)))
        bridge_tone = (np.roll(paint, 15, axis=0) + np.roll(paint, -15, axis=0)) * 0.5
        paint = mix(paint, bridge_tone, saddle)
    if study.cell in (1, 3, 4):
        # Fine, swept hair ridges follow the fanned ends above the lip.
        reach = {1: 34, 3: 32, 4: 38}[study.cell]
        u = abs(x) / reach
        lift = {1: -6, 3: -3, 4: 5}[study.cell]
        center = mouth + 10 - 6 * u * u + lift * u**4
        thickness = (10 if figure.colonel else 8.5) * (1 - 0.68 * u * u)
        edge = thickness - abs(h - center)
        region = ease(-2, 2, edge) * (1 - ease(0.89, 1.03, u))
        streak = (
            3.15 * abs(x) + 0.65 * (h - center) + 0.017 * (h - center) ** 2 + 0.5 * np.sin(2 * x)
        )
        hairlight = 0.116 * np.sin(streak) + 0.066 * np.sin(streak * 1.55 + 0.33 * x)
        paint *= (1 + region * hairlight)[..., None]
    # Transfer colour control to the mesh on the ears, temples and under the
    # jaw. Using the same vertex paint as the neck works in both GL and Cycles.
    fade = pigment(angle, h)
    paint = mix(skin**0.70, paint * 0.942 + 0.006, coverage)
    paint /= mix(skin, np.ones(3), fade) ** 0.59
    paint = mix(1.0, paint, ease(0, 0.9, fade))
    result = bpy.data.images.new(
        "Rosto_" + figure.name, width=RESOLUTION, height=RESOLUTION, alpha=False
    )
    colors = np.ones((RESOLUTION, RESOLUTION, 4), np.float32)
    colors[:, :, :3] = np.clip(paint, 0, 1)
    result.pixels.foreach_set(colors.ravel())
    result.pack()
    return result


def cranium(figure, study):
    # Spend triangles on the nose and lids, fewer on the back and beneath the hair.
    h = np.array(
        [
            0,
            2,
            4,
            7,
            10,
            14,
            18,
            23,
            27,
            30,
            *range(32, 83, 2),
            86,
            91,
            95,
            *range(97, 134, 2),
            137,
            141,
            146,
            152,
            158,
            164,
            171,
            178,
            186,
            194,
            201,
            207,
            213,
            218,
            223,
            227,
            231,
            234,
            237,
            240,
        ],
        dtype=float,
    )[:, None]
    arc = np.linspace(-pi / 2, pi / 2, 63)
    arc = arc - 0.168 * np.sin(2 * arc)
    a = np.concatenate((arc, np.linspace(pi / 2, pi * 1.5, 23)[1:-1]))
    w, front, back = outline(study, h)
    x = w * np.sin(a)
    y, z = surface(study, x, h, np.cos(a), front, back)
    uv = 0.5 + a / (ARC * 2)
    color = mix(np.array(figure.skin), np.ones(4), pigment(a, h))
    last = None
    for i, level in enumerate(h[:, 0]):
        ring = [
            figure.point(
                (x[i, j], y[i, j], 1500 + z[i, j]),
                tuple(color[i, j]),
                (float(np.clip(uv[j], 0, 1)), (level + 1) / HEIGHT),
            )
            for j in range(len(a))
        ]
        if i == 0:
            figure.face(ring[::-1])
        else:
            for j in range(len(ring)):
                figure.face((last[j - 1], last[j], ring[j], ring[j - 1]), int(0 < j < len(arc)))
        last = ring
    figure.face(last)


def spectacles(figure, study):
    """Round wire rims with a raised saddle and temples that wrap behind the ear."""
    width, _, _, eye, level = study.skull
    prof = figure.professor
    wire = "4d3021" if prof else "866849"
    radius = 1.40 if prof else 1.03
    # The front frame stands free of the cheeks, rather than following the eye socket.
    for s in (-1, 1):
        rim = []
        for j in range(41):
            a = j * pi / 20
            x = eye + (0.6 if prof else 0.9) + (23.9 if prof else 22.7) * cos(a)
            h = level - 5.8 + (21.2 if prof else 20.5) * sin(a) + 1.2 * cos(a)
            y = 101 - 0.0044 * x * x
            rim.append((s * x, y, 1500 + h))
        figure.tube(rim, radius, wire, 8)
        figure.oval(*rim[0], 2.6, 2.5, 2.25, "ce9b52", 8)
        figure.tube(
            [
                rim[0],
                (s * 62, 88, 1500 + level),
                (s * (width - 2), 58, 1504 + level),
                (s * (width + 5), 23, 1509 + level),
                (s * (width + 6), 1, 1509 + level),
                (s * (width + 5), -14, 1496 + level),
            ],
            radius * 1.12,
            wire,
        )
        figure.tube(
            [
                rim[19],
                (s * 6.5, 106, 1501 + level),
                (s * 3, 107, 1503 + level),
                (0, 107, 1503 + level),
            ],
            radius * 1.15,
            wire,
            8,
        )
        if prof:
            figure.tube([rim[18], (s * 5, 105, 1506 + level), (0, 106, 1507 + level)], 1.05, wire)


def portrait(figure, image):
    figure.bone = "head"
    study = STUDIES[figure.name]
    atlas = bake(figure, study, image)
    cranium(figure, study)
    if figure.professor or figure.doctor:
        spectacles(figure, study)
    return atlas
