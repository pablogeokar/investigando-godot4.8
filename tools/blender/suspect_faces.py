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
        (74, 0.85, 0.86, 30.6, 106),
        (10.5, 14.7, 69, 14.3, 40, 26.7),
        (3.2, 7.4, 4.4, 3.3),
    ),
    "delegado_moura": Study(
        1,
        (245, 295, 358, 304),
        (270, 313, 346, 377),
        (235, 302, 358, 434),
        (293, 521),
        ((154, 373), (152, 391), (172, 397), (206, 330)),
        (79, .98, .98, 31.7, 111),
        (15.6, 19.2, 71, 18, 43, 31),
        (6.4, 5.1, 3.5, 6.4),
    ),
    "dra_verde": Study(
        2,
        (260, 285, 373, 292),
        (299, 334, 357, 363),
        (267, 324, 360, 416),
        (311, 492),
        ((184, 368), (170, 390), (195, 404), (253, 382)),
        (73.5, .86, .86, 30.5, 109),
        (11.7, 15.1, 70, 13.9, 40, 24.8),
        (3.6, 6.3, 4.1, 3.6),
    ),
    "sr_marinho": Study(
        3,
        (167, 279, 287, 274),
        (184, 219, 259, 355),
        (164, 222, 293, 414),
        (222, 503),
        ((144, 346), (124, 363), (119, 354), (126, 331)),
        (78.5, .96, .93, 32, 112),
        (14.6, 19.8, 71.5, 16.6, 43, 31),
        (5.4, 6.5, 3.1, 6.3),
    ),
    "coronel_brandao": Study(
        4,
        (158, 266, 277, 263),
        (174, 199, 248, 345),
        (149, 210, 289, 407),
        (207, 497),
        ((137, 344), (120, 356), (116, 350), (121, 334)),
        (81, .97, .94, 32, 115),
        (16.5, 21, 70, 17.6, 43, 33),
        (7.8, 6.6, 3.2, 7.2),
    ),
    "dona_branca": Study(
        5,
        (155, 286, 275, 282),
        (169, 193, 237, 357),
        (161, 203, 265, 414),
        (201, 494),
        ((139, 337), (117, 356), (115, 341), (145, 302)),
        (76, .92, .84, 30.7, 107),
        (11.2, 15.7, 69.8, 14.6, 40, 26.7),
        (3.4, 7, 3.6, 4),
    ),
    "professor_lima": Study(
        6,
        (245, 275, 363, 283),
        (274, 323, 349, 360),
        (247, 310, 355, 418),
        (301, 503),
        ((162, 374), (152, 394), (170, 405), (206, 389)),
        (76, .925, .92, 32, 112),
        (16.8, 20.2, 68.5, 16.4, 42, 28.5),
        (5.6, 5.6, 2.8, 5.2),
    ),
    "srta_rosa": Study(
        7,
        (264, 277, 383, 290),
        (305, 343, 365, 360),
        (272, 327, 368, 410),
        (314, 489),
        ((190, 370), (174, 400), (195, 412), (264, 397)),
        (73, .79, .78, 31, 107),
        (9.7, 14.9, 69.5, 14.3, 41.5, 25.5),
        (3.1, 6.9, 5.4, 3.5),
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
            (0, 0.256 * chin, 77, 46),
            (3, 0.418 * chin, 83, 29),
            (9, 0.54 * chin + 0.018, 87, 8),
            (17, 0.56 * jaw + 0.118, 88, -10),
            (30, 0.64 * jaw + 0.143, 89, -31),
            (47, 0.648 * jaw + 0.235, 91, -54),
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


def eyelids(study, u):
    """Same almond opening for the sculpt and for the pigmented lash line."""
    _, _, _, eye, level = study.skull
    width, opening, slope = (
        (15.2, 5.2, 1.65), (14.2, 3.85, .25), (14.6, 5.3, .82), (14, 4.25, .55),
        (14, 3.85, .2), (14.3, 4.65, .28), (14.2, 4.35, .35), (15.6, 5.3, 1.92),
    )[study.cell]
    t = (u - eye) / width
    chord = np.maximum(0, 1 - t * t)
    line = level - .85 + slope * t
    return t, line + opening * chord * (1 - .14 * t), line - opening * .79 * chord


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
    z = h + 8.5 * (1 - b) ** 1.42 * np.maximum(0, 1 - h / 89) ** 2
    f = cheek * 0.73 * g(40, level - 21, 24, 22) - (1.2 if chin < 4 else 2.3) * g(51, 62, 14, 17)
    f += 2.4 * g(16, 48, 24, 19) + chin * g(0, 16, 23, 12) - 2.2 * g(0, mouth - 13, 19, 5.6)
    mature = study.cell in (1, 3, 4, 5, 6)
    f -= (1.65 if mature else .71) * g(wing + 4 + (apex - h) * .44, apex - 12, 3.8, 15)
    f += 1.65 * g(47, level - 14, 14, 10) - 1.05 * g(59, level + 4, 9, 14)
    f -= (2.8 if mature else .8) * g(44, 54, 12, 23)
    f -= 1.05 * g(0, 15, 3.6, 6.4) if study.cell in (1, 4, 6) else 0
    # Recessed orbit, raised eyeball, upper lid margin and infraorbital rim.
    arch = level + 13 + 3.2 * np.sin((u - 17) / 11)
    if study.cell in (1, 4):
        arch += .18 * (u - eye)
        f -= 1.5 * g(4 + .2 * (h - level - 10), level + 16, 2.1, 7)
    f += ridge * g(eye - 2, arch, 24, 8.6) + 2.3 * g(8, level + 11, 8, 9)
    _, lid, lower = eyelids(study, u)
    f -= 8.8 * g(eye, level + 1.7, 20, 12)
    f += 7.8 * g(eye, level, 12.5, 7.7)
    f += 1.54 * g(eye, lid + .65, 14, 1.75) - 1.52 * g(eye, lid + 3.5, 15, 2)
    f += 1.33 * g(eye, lower - .8, 13, 1.85)
    if mature:
        f += 1.3 * g(eye, lower - 5.5, 12, 3.6) - .9 * g(eye, lower - 9, 13, 2.1)
    # Distinct nasal dorsum, lateral cartilages, nostrils and columella.
    f += bridge * g(0, apex + 19, 10.7, 23.5) + 4 * g(0, level, 12.5, 16)
    f += tip * .81 * g(0, apex, wing * .84, 12.4)
    f += 2.75 * g(0, apex - 2.2, 7.4, 5.1) + 3.1 * g(0, apex - 6.5, 3.8, 5.4)
    f += 9.3 * g(wing * .83, apex - 3.5, 6.2, 6.4) - 2.4 * g(wing + 1, apex + 2, 3.5, 7)
    f -= 4.3 * g(wing * .56, apex - 6.9, 3.8, 2.9) + 1.9 * g(0, apex - 11, 14, 4.2)
    f += 1.25 * g(4, apex - 14, 2.4, 6.4)
    # Distinguish the upper lip from the lower pad and dimple the corners.
    smile = (1.8, -1.5, 1.4, .35, -.65, 2.9, .56, 1.4)[study.cell]
    parting = mouth + .66 * np.sin(u / 4) + smile * (u / half) ** 2
    f += fullness * (
        g(0, parting + 3.9, half * 0.84, 4.2) + 0.96 * g(0, parting - 4, half * 0.67, 4.5)
    )
    f += .96 * g(5, parting + 5.4, 4, 3)
    f -= 1.3 * g(0, parting, half * .87, 1.4) + 2 * g(half, mouth + smile, 3.6, 3.6)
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


def eyes(study, paint, x, h):
    """Resolve the tiny irises, moist rims and upper lashes in the illustration."""
    _, _, _, eye, level = study.skull
    # Iris colours and gaze in local millimetres. Keep the catchlights on the
    # same side on both eyes, even where the cheek was mirrored.
    iris, gaze = (
        ((.37, .23, .16), -.75), ((.35, .26, .19), -.5),
        ((.34, .23, .16), -.5), ((.29, .29, .26), .25),
        ((.30, .24, .15), .4), ((.37, .30, .20), .7),
        ((.31, .35, .24), -.7), ((.37, .22, .13), -1.1),
    )[study.cell]
    select = (abs(abs(x) - eye) < 22) & (abs(h - level) < 13)
    u = x[select]
    z = np.broadcast_to(h, x.shape)[select]
    base = paint[select]
    t, top, bottom = eyelids(study, abs(u))
    visible = ease(-.32, .92, np.minimum(top - z, z - bottom)) * (1 - ease(.86, 1, abs(t)))
    dx = u - np.sign(u) * eye - gaze
    dz = z - level
    r = np.hypot(dx, dz)
    angle = np.arctan2(dz, dx)
    radius = 5.75 if study.cell in (0, 2, 7) else 5.38
    fibres = .065 * np.sin(29 * angle + .36 * r) + .041 * np.cos(17 * angle - .6 * r)
    glow = .78 + .47 * ease(2, -3.8, dz) + fibres
    disc = np.array(iris) * glow[:, None]
    ink = np.array([.075, .048, .043])
    disc = mix(disc, ink, ease(radius - 1.4, radius - .12, r))
    disc = mix(ink, disc, ease(2.24, 3.05, r))
    sclera = np.array([.91, .834, .74]) * (.71 + .28 * ease(0, 5, top - z) - .21 * t**2)[:, None]
    glass = mix(disc, sclera, ease(radius - .22, radius + .55, r))
    base = mix(base, glass, visible * .75)
    light = np.hypot(dx + 1.8, dz - 1.9)
    base = mix(base, np.array([1, .992, .93]), visible * (1 - ease(.41, 1.36, light)))
    kohl = study.cell in (0, 7)
    edge = (.95 if kohl else .68) + .38 * t
    lashes = np.exp(-((z - top - .4) / edge) ** 2) * (1 - ease(.82, 1.08, abs(t)))
    base = mix(base, ink, lashes * (.91 if kohl else .73))
    water = np.exp(-((z - bottom + .65) / .58) ** 2) * (1 - ease(.72, 1, abs(t)))
    paint[select] = mix(base, np.array([.99, .77, .63]), water * .34)


def complexion(study, paint, x, h):
    """Paint within the head UVs, preserving the card's linework and asymmetry."""
    level = study.skull[-1]
    _, _, apex, wing, mouth, half = study.profile
    u = abs(x)
    # Recover ink edges lost to subpixel resampling, not the JPEG block boundaries.
    smooth = sum(np.roll(paint, i, axis=j) for i in (-3, 3) for j in (0, 1)) * .25
    paint += np.clip((paint - smooth) * .58, -.066, .047)
    eyes(study, paint, x, h)
    blush = np.exp(-((u - 42) / 20) ** 2 - ((h - level + 24) / 15) ** 2)
    paint *= 1 - blush[..., None] * np.array([.007, .059, .068])
    nostril = ((u - wing * .55) / 3.6) ** 2 + ((h - apex + 6.2 - .17 * (u - 7)) / 1.63) ** 2
    paint = mix(paint, np.array([.18, .065, .039]), .66 * np.exp(-nostril))
    if study.cell in (0, 2, 5, 7):
        lip = np.exp(-((h - mouth) / 7.4) ** 4 - (u / (half * .94)) ** 6)
        paint *= 1 - lip[..., None] * np.array([.004, .11, .064])
        gloss = np.exp(-((h - mouth + 4.1) / .93) ** 2 - ((x + 4) / 6.4) ** 2)
        paint = mix(paint, np.array([1, .80, .69]), .29 * gloss)
    if study.cell in (1, 3, 4, 5, 6):
        # Fine creases fade out before the hairline.
        for j in range(3):
            fold = level + 25 + 6.1 * j - 1.6 * np.cos(x * .093 + .54 * j)
            length = np.exp(-((u - 10) / (31 - 3 * j)) ** 4)
            paint *= 1 - (.088 * length * np.exp(-((h - fold) / .84) ** 2))[..., None]
    if study.cell == 1:
        # Stubble follows Moura's cheeks and turns warm near the ears.
        beard = (1 - ease(19, 37, h - .65 * u)) * ease(5, 23, u) * (1 - ease(48, 73, u))
        fleck = np.sin(4.65 * x + .67 * h + np.sin(2.22 * x)) * np.cos(h * 3.9 + x)
        paint *= 1 - (beard * (.08 + .16 * fleck))[..., None]
    return paint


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
    paint = complexion(study, paint, x, h)
    skin = np.array(figure.skin[:3])
    limit = 129 if figure.detective else 173
    coverage = ease(-6, 30, margin) * ease(-2, 13, h) * (1 - ease(limit - 15, limit + 7, h))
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
    # Work in linear light for the transition to the neck. Divide by the actual
    # vertex colour only once, otherwise the edge of the chin becomes chalk white.
    albedo = np.maximum((paint * .94 + .055) / 1.055, 0) ** 2.4
    border = skin * np.array([.955, .872, .803])
    albedo = mix(border, albedo, coverage)
    jaw = (1 - ease(0, 42, h)) * (.49 + .51 * ease(10, 48, abs(x)))
    temple = ease(.62, 1.20, abs(angle)) * (1 - ease(104, 157, h))
    albedo *= 1 - (.38 * jaw + .17 * temple)[..., None]
    paint = 1.055 * (albedo / mix(skin, np.ones(3), fade)) ** (1 / 2.4) - .055
    paint = mix(1., paint, 1 - ease(1.34, 1.57, abs(angle)))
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
            *range(97, 103, 2),
            *range(103, 119),
            *range(119, 134, 2),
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
    arc = np.linspace(-pi / 2, pi / 2, 65)
    arc = arc - 0.199 * np.sin(2 * arc)
    a = np.concatenate((arc, np.linspace(pi / 2, pi * 1.5, 18)[1:-1]))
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


def strokes(figure, study):
    """Tapered lashes and moustache locks sit on the shaped face, in head space."""
    eye = study.skull[3]
    mouth = study.profile[4]

    def sweep(u, h, lift, radius, ink):
        width, front, back = outline(study, h)
        y, z = surface(study, u, h, np.sqrt(1 - (u / width) ** 2), front, back)
        for sign in (-1, 1):
            figure.tube(list(zip(sign * u, y + lift, 1500 + z)), radius.tolist(), ink, 5)

    kohl = figure.rosa or figure.violet
    u = eye + np.linspace(-13, 18 if kohl else 14, 14)
    t, upper, _ = eyelids(study, u)
    upper += .54 + 2.5 * ease(.86, 1.19, t)
    taper = np.sin(np.linspace(0, pi, len(t))) ** .61
    sweep(u, upper, .13 + .32 * taper, .10 + (.81 if kohl else .45) * taper, "251216" if kohl else "472a1b")
    if study.cell not in (1, 3, 4):
        return
    reach, drop, curl, colors = {
        1: (33, 8, -4, ("30241e", "524032", "78624d")),
        3: (32, 5, -1, ("6b5b4f", "a59684", "d3c5ae")),
        4: (38, 9, 6, ("483d34", "746353", "b19b7d")),
    }[study.cell]
    along = np.linspace(0, 1, 6)
    shape = np.sin(pi * along) ** .62
    for i in range(14):
        f = (i + .5) / 14
        u = 1 + f * (reach - 9) + (4 + 6 * f) * along ** 1.55
        q = u / reach
        center = mouth + 10 - drop * q**2 + curl * q**4
        z = center + (5.9 - 12 * along) * (1 - .67 * q**2)
        sweep(u, z, .36 * shape, .09 + .60 * shape, colors[(i * i + i // 3) % 3])


def spectacles(figure, study):
    """Round wire rims with a raised saddle and temples that wrap behind the ear."""
    width, _, _, eye, level = study.skull
    prof = figure.professor
    wire = "362117" if prof else "624634"
    radius = 1.56 if prof else 1.13
    # The front frame stands free of the cheeks, rather than following the eye socket.
    for s in (-1, 1):
        rim = []
        for j in range(41):
            a = j * pi / 20
            x = eye + (0.6 if prof else 0.9) + (23.9 if prof else 22.7) * cos(a)
            h = level - (7.6 if prof else 6.9) + (20.7 if prof else 20.1) * sin(a) + cos(a)
            y = 102 - 0.0048 * x * x
            rim.append((s * x, y, 1500 + h))
        figure.tube(rim, radius, wire, 8)
        figure.oval(*rim[0], 2.6, 2.5, 2.25, "ce9b52", 8)
        figure.tube(
            [
                rim[0],
                (s * 61, 86, 1496 + level),
                (s * (width - 2), 58, 1502 + level),
                (s * (width + 4), 28, 1509 + level),
                (s * (width + 5), 6, 1514 + level),
                (s * (width + 5), -14, 1513 + level),
                (s * (width + 5), -21, 1498 + level),
            ],
            radius * 1.12,
            wire,
        )
        figure.tube(
            [
                rim[19],
                (s * 6.5, 106, 1499 + level),
                (s * 3, 107, 1501 + level),
                (0, 107, 1501 + level),
            ],
            radius * 1.15,
            wire,
            8,
        )
        if prof:
            figure.tube([rim[18], (s * 5, 105, 1504 + level), (0, 106, 1505 + level)], 1.05, wire)
        figure.tube([rim[20], (s * 9, 97, 1490 + level)], .93, wire, 6)
        figure.oval(s * 9, 97, 1489 + level, 1.55, 2.3, 3.4, "b19361", 7)


def portrait(figure, image):
    figure.bone = "head"
    study = STUDIES[figure.name]
    atlas = bake(figure, study, image)
    cranium(figure, study)
    strokes(figure, study)
    if figure.professor or figure.doctor:
        spectacles(figure, study)
    return atlas
