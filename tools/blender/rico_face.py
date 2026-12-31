"""Sr. Rico's portrait, measured on the front elevation of assets/sr.rico.jpeg."""

import bpy
import numpy as np
import suspect_faces as face
from suspect_faces import ease, mix

# Cell 3 selects the mature eyelid and swept moustache in the shared sculpt.
# The landmarks below are pixels on the 864 x 1152 sheet, independent of the cards.
STUDY = face.Study(
    3,
    (174.6, 177.1, 191.6, 176.8),
    (178.3, 183.1, 187.9, 188.7),
    (173, 183, 193, 198),
    (183, 209.8),
    ((167, 198), (166, 199), (166, 199), (168, 197)),
    (79, 0.996, 0.98, 32.3, 114),
    (16.8, 21.6, 70, 17.4, 42, 31.4),
    (7.6, 6.8, 3.1, 7.2),
)


def _project(image, x, h):
    """Register both eyes, nose and mouth to the sculpt, masking the hair and collar."""
    left, ly, right, ry = STUDY.eyes
    _, _, _, eye, level = STUDY.skull
    _, _, apex, _, mouth, _ = STUDY.profile
    jaw, cheek, brow, temple = STUDY.edges
    cx, cy = STUDY.chin
    row, mid, lo, hi = face.stations(
        h,
        (
            (0, cy - 1, cx, cx - 6, cx + 6),
            (15, cy - 4.5, cx, cx - 12, cx + 12),
            (mouth, STUDY.mouth[3], STUDY.mouth[1], *jaw),
            (apex, STUDY.nose[3], STUDY.nose[1], *cheek),
            (level, (ly + ry) / 2, (left + right) / 2, *brow),
            (level + 50, 162.5, cx, *temple),
            (level + 67, 158.5, cx, *temple),
        ),
    )
    u = mid + x * ((right - left) / (2 * eye))
    v = row + (ry - ly) * 0.5 * np.clip(x / eye, -1, 1)
    mask = ease(-1, 3.4, np.minimum(u - lo, hi - u)) * ease(0, 16, h)
    mask *= 1 - ease(162, 183, h + 13 * ease(25, 60, abs(x)))

    iw, ih = image.size
    pixels = np.empty((ih, iw, 4), np.float32)
    image.pixels.foreach_get(pixels.ravel())
    rgb = pixels[::-1, :, :3]
    u, v = u * (iw / 864) - 0.5, v * (ih / 1152) - 0.5
    i, j = u.astype(int), v.astype(int)
    a = mix(rgb[j, i], rgb[j, i + 1], u - i)
    b = mix(rgb[j + 1, i], rgb[j + 1, i + 1], u - i)
    return mix(a, b, v - j), mask


def _skin(paint, x, h):
    """Soften the print's square pixels and retrace folds along the actual relief."""
    u = abs(x)
    _, _, _, eye, level = STUDY.skull
    _, _, apex, wing, mouth, half = STUDY.profile
    # Separable blur with a radius of roughly one source pixel in each direction.
    smooth = paint
    for axis in (0, 1):
        for step in (4, 2, 1):
            smooth = (
                2 * smooth + np.roll(smooth, step, axis) + np.roll(smooth, -step, axis)
            ) * 0.25
    orbital = np.exp(-(((h - level) / 15) ** 4) - ((u - eye) / 21) ** 4)
    paint = mix(smooth, paint, 0.65 * orbital)
    # Offset the directional shadow of the original illustration under moving lights.
    neutral = np.array([0.804, 0.613, 0.501])
    cheek = ease(17, 47, h) * (1 - ease(level - 19, level, h))
    paint = mix(paint, neutral, 0.13 + 0.34 * cheek)
    paint = face.complexion(STUDY, paint, x, h)

    # Both sides of each wrinkle have different light response. Preserve the
    # thin illuminated lip of the crease, most apparent in three-quarter view.
    def crease(distance, strength):
        dark = np.exp(-(distance**2))
        light = np.exp(-((distance - 1.7) ** 2))
        paint[:] *= 1 + (strength * (0.44 * light - dark))[..., None]

    crease(
        (u - wing - 4 - 0.44 * (apex - h)) / 1.25,
        0.14 * np.exp(-(((h - 55) / 18) ** 2)),
    )
    crease(
        (h - level + 13 - 0.02 * (u - eye) ** 2) / 0.96,
        0.13 * np.exp(-(((u - eye) / 16) ** 4)),
    )
    crease(
        (h - mouth + 0.5 - 0.46 * np.cos(u / 6)) / 0.94,
        0.39 * (1 - ease(half - 9, half, u)),
    )
    crease(
        (u - 4.4 - 0.13 * (h - level - 13)) / 1.15,
        0.13 * np.exp(-(((h - level - 16) / 8) ** 2)),
    )
    return paint


def _bake(figure, image):
    n = face.RESOLUTION
    axis = (np.arange(n) + 0.5) / n
    angle = (axis - 0.5) * 2 * face.ARC
    h = axis[:, None] * face.HEIGHT - 1
    x = face.outline(STUDY, h)[0] * np.sin(angle)
    paint, mask = _project(image, x, h)
    paint = _skin(paint, x, h)

    # The elevation is tiny. Restore the fine lines at the eyes and the silver
    # moustache's dark lower edge in the same coordinates as the sculpt.
    u = abs(x)
    level = STUDY.skull[-1]
    for slope in (-0.44, -0.14, 0.15):
        line = level - 1.6 + slope * (u - 45)
        crease = np.exp(-(((h - line) / 0.66) ** 2) - ((u - 53) / 7) ** 2)
        paint *= 1 - 0.17 * crease[..., None]
    q = u / 33
    center = STUDY.profile[4] + 10 - 5 * q**2 - q**4
    band = ease(-1, 1, 9 - 4 * q**2 - abs(h - center)) * (1 - ease(1.03, 1.16, q))
    fibre = np.sin(u * 3.1 + (h - center) * (0.69 + 0.42 * q) + np.cos(x))
    tone = 0.76 + 0.28 * ease(-6, 3, h - center) + 0.095 * fibre
    paint = mix(paint, np.array([0.61, 0.61, 0.64]) * tone[..., None], band * 0.97)

    # The head material multiplies this map by vertex paint in linear light.
    skin = np.array(figure.skin[:3])
    albedo = np.maximum((paint * 0.94 + 0.055) / 1.055, 0) ** 2.4
    albedo = mix(skin * np.array([0.955, 0.872, 0.803]), albedo, mask)
    shade = 0.32 * (1 - ease(0, 37, h)) + 0.14 * ease(0.65, 1.25, abs(angle))
    albedo *= 1 - shade[..., None]
    vertex = mix(skin, np.ones(3), face.pigment(angle, h))
    paint = 1.055 * (albedo / vertex) ** (1 / 2.4) - 0.055
    paint = mix(1.0, paint, 1 - ease(1.34, 1.57, abs(angle)))
    result = bpy.data.images.new("Rosto_" + figure.name, width=n, height=n, alpha=False)
    colors = np.ones((n, n, 4), np.float32)
    colors[:, :, :3] = np.clip(paint, 0, 1)
    result.pixels.foreach_set(colors.ravel())
    result.pack()
    return result


def _stroke(figure, x, h, lift, radius, ink):
    width, front, back = face.outline(STUDY, h)
    y, z = face.surface(STUDY, x, h, np.sqrt(1 - (x / width) ** 2), front, back)
    for side in (-1, 1):
        path = list(zip(side * x, y + lift, 1500 + z))
        figure.tube(path, radius.tolist(), ink, 5)


def _moustache(figure):
    """Fan silver locks over the curved upper lip, from philtrum to corners."""
    t = np.linspace(0, 1, 7)
    taper = np.sin(np.pi * t) ** 0.57
    colors = ("939299", "636167", "aaa8aa", "79777d", "b4b2b4", "84828b", "99979b")
    for i in range(36):
        f = (i + 0.5) / 36
        x = 0.28 + f * 24 + (1.1 + 12.2 * f) * t**1.4
        q = x / 33
        center = STUDY.profile[4] + 10 - 5 * q**2 - q**4
        h = center + (8.4 - 16.6 * t) * (1 - 0.41 * q**2) + 0.44 * np.cos(1.37 * i)
        _stroke(
            figure,
            x,
            h,
            (0.94 + 0.15 * np.sin(i)) * taper,
            0.14 + 0.52 * taper,
            colors[i % 7],
        )


def _brows(figure):
    t = np.linspace(0, 1, 15)
    lash = STUDY.skull[3] - 13 + 27 * t
    _, upper, _ = face.eyelids(STUDY, lash)
    taper = np.sin(np.pi * t) ** 0.61
    _stroke(figure, lash, upper + 0.54, 0.13 + 0.32 * taper, 0.1 + 0.45 * taper, "472a1b")
    x = 11 + 46 * t
    arch = STUDY.skull[-1] + 13 + 3.2 * np.sin((x - 17) / 11)
    taper = np.sin(np.pi * t) ** 0.53 * (1.23 - 0.58 * t)
    for offset, depth, radius, ink in (
        (-0.8, 0.1, 2.8, "4b3b34"),
        (1.9, 0.45, 2.1, "6a5c51"),
        (0.7, 2.4, 0.62, "958478"),
        (2.7, 2.2, 0.5, "b4a696"),
    ):
        h = arch + offset * taper
        _stroke(figure, x, h, depth * taper, 0.1 + radius * taper, ink)


def _monocle(figure):
    """Right eye. Keep the rim rigid while the silk cord yields at the collar."""
    gold = "ce9b52"
    eye, level = STUDY.skull[-2:]
    a = np.linspace(0, 2 * np.pi, 49)
    x = -eye - 1 - 21.4 * np.cos(a)
    h = level - 5.2 + 20.7 * np.sin(a)
    rim = list(zip(x, 104 + 0.25 * x, 1500 + h))
    figure.tube(rim, 1.12, gold, 8)
    for j, pad in ((12, (-33, 90, 1628)), (36, (-33, 89, 1588))):
        figure.tube([rim[j], pad], 0.9, "a47a43", 6)
    figure.oval(*rim[0], 2.4, 2.15, 2.5, gold, 9)
    figure.tube([rim[0], (-58, 90, 1607), (-58, 90, 1603)], 1.38, gold)
    cord = [
        (-58, 90, 1604),
        (-59, 90, 1588),
        (-60, 90, 1565),
        (-61, 89, 1542),
        (-62, 87, 1518),
        (-62, 83, 1493),
        (-61, 78, 1478),
        (-60, 71, 1465),
        (-58, 56, 1450),
    ]
    start = len(figure.vertices)
    figure.tube(cord, 1.02, "462e22", 6)
    for j, (_, _, z) in enumerate(cord):
        weight = float(ease(1565, 1465, z))
        for i in range(start + j * 6, start + (j + 1) * 6):
            figure.blends[i] = ("spine", weight)


def portrait(figure, image):
    figure.bone = "head"
    atlas = _bake(figure, image)
    face.cranium(figure, STUDY)
    _moustache(figure)
    _brows(figure)
    _monocle(figure)
    return atlas
