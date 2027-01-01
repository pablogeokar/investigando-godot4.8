"""Local facial poses for the cinematic Sr. Rico, in the portrait's millimetres."""

import numpy as np

from rico_face import STUDY
from suspect_faces import ARC, HEIGHT, ease, eyelids, mix, outline


def _portrait(obj):
    """Correct the painted iris and lip line for the wider openings in this scene."""
    texture = next(n for n in obj.data.materials[1].node_tree.nodes if n.type == "TEX_IMAGE")
    atlas = texture.image.copy()
    atlas.name = "Rosto_sr_rico_intro"
    width, height = atlas.size
    rgba = np.empty((height, width, 4), np.float32)
    atlas.pixels.foreach_get(rgba.ravel())
    angle = ((np.arange(width) + .5) / width - .5) * 2 * ARC
    h = (np.arange(height)[:, None] + .5) / height * HEIGHT - 1
    x = outline(STUDY, h)[0] * np.sin(angle)
    u = abs(x)
    eye, level = STUDY.skull[-2:]
    # The widened eyelids stretch the UVs vertically. Compensate so the iris
    # remains round and the whites show above it when he turns to look back.
    t, lid, lower = eyelids(STUDY, u)
    dx = x - np.sign(x) * eye - .25
    dz = (h - level + .96) * 1.58
    r = np.hypot(dx, dz)
    ink = np.array([.009, .005, .004])
    eye_color = np.array([.17, .155, .128]) * (.9 - .10 * dz)[..., None]
    disc = mix(ink, eye_color, ease(2.1, 2.7, r) * ease(5.1, 3.7, r))
    light = ease(1.28, .48, np.hypot(dx + 1.76, dz - 1.9))
    white = np.array([.81, .71, .58]) * (.62 + .35 * ease(0, 5, lid - h) - .28 * t**2)[..., None]
    eye_rgb = mix(mix(disc, white, ease(4.75, 5.38, r)), 1, light)
    mask = ease(-.06, .65, np.minimum(lid - h, h - lower)) * ease(1, .72, abs(t))
    rgb = mix(rgba[:, :, :3], eye_rgb, mask)
    # A soft upper shadow, a sliver of teeth, and the receding tongue.
    z = h - STUDY.profile[4] + 1
    gap = z + .67 * (u / 16) ** 2
    opening = ease(1.25, .52, (gap / 2.05) ** 2 + (u / 24) ** 2)
    shade = np.array([.087, .019, .015]) * (1 + 1.2 * ease(-.4, -1.4, gap))[..., None]
    teeth = ease(.40, 1.08, gap) * ease(2.04, 1.65, gap) * ease(20, 9, u)
    shade = mix(shade, np.array([.63, .52, .43]), teeth)
    rgba[:, :, :3] = mix(rgb, shade, opening)
    atlas.pixels.foreach_set(rgba.ravel())
    atlas.pack()
    texture.image = atlas


def _shape(obj, name, points, keys):
    block = obj.shape_key_add(name=name, from_mix=False)
    block.data.foreach_set("co", np.ascontiguousarray(points, dtype=np.float32).ravel())
    for frame, value in keys:
        block.value = value
        block.keyframe_insert("value", frame=frame, group="Rosto")


def animate(rico):
    obj = rico.mesh
    _portrait(obj)
    obj.shape_key_add(name="Basis", from_mix=False)
    vertices = obj.data.vertices
    base = np.empty((len(vertices), 3), np.float32)
    vertices.foreach_get("co", base.ravel())
    colors = np.empty((len(vertices), 4), np.float32)
    paint = obj.data.color_attributes["paint"].data
    paint.foreach_get("color", colors.ravel())
    skin = np.zeros(len(vertices), bool)
    for polygon in obj.data.polygons:
        if polygon.material_index == 1:  # sr_rico_portrait
            skin[list(polygon.vertices)] = True
    # Inverse of the portrait scale in Figure.point(). The gilt rim stays rigid.
    scale = 1.04 * 1780 / 1731
    x = base[:, 0] * 1000
    u = abs(x)
    y = base[:, 1] * 1000
    h = (base[:, 2] * (1000 * 1731 / 1780) - 1478) / 1.04
    face = (y > 56) & (u < 66)
    level = STUDY.skull[-1]
    t, lash, _ = eyelids(STUDY, u)
    hair = face & ~skin & (colors[:, 0] < .61)
    lashes = hair & (abs(h - lash - .54) < 1.1) & (abs(t) <= 1.04)
    brows = hair & (abs(h - level - 14) < 8) & (u > 9) & (u < 58)

    # The iris and the white are painted on the cranium itself. Fold their UV rows
    # into the seam, carrying the actual lash tubes to the curved lower lid.
    closed = base.copy()
    seam = level - 3.65 + 2.6 * t**2 + .63 * t
    rim = skin & (abs(h - 109) < .05) & (x > 0) & (x < 60)
    order = np.argsort(u[rim])
    curve = np.interp(u, u[rim][order], y[rim][order])
    mask = skin * ease(1.39, 1.02, abs(t))
    fold = mask * ease(101, 109, h) * ease(129, 119, h)
    closed[:, 2] += fold * (seam + .012 * (h - level) - h) * scale / 1000
    closed[:, 1] += fold * (curve - .32 - y) / 1000
    closed[lashes, 2] += (seam - lash - .54)[lashes] * scale / 1000
    closed[lashes, 1] = (curve[lashes] + .46 + .2 * np.sin(6 * h[lashes])) / 1000
    _shape(obj, "Olhos_fechados", closed, [(1, 0), (300, 0), (301, 1), (630, 1)])

    # Lift the inner third of both brows and widen the palpebral opening.
    fear = base.copy()
    arch = 8.4 * np.exp(-((u - 16) / 20) ** 2) - 1.9 * ease(34, 56, u)
    rise = (skin * ease(117, 127, h) * ease(164, 134, h) + brows) * arch
    wide = (skin | lashes) * ease(1.15, .42, abs(t))
    rise += wide * ease(105, 110, h) * ease(125, 119, h) * (3.4 * ease(110, 117, h) - 1.12)
    fear[:, 2] += rise * scale / 1000
    _shape(obj, "Pavor", fear, [
        (1, .68), (44, 1), (62, .78), (72, .35), (93, .68),
        (114, 1), (139, .98), (165, .66), (208, .78), (231, 1),
        (257, .81), (279, 1), (300, 1), (301, 0), (630, 0),
    ])

    # Drop the jaw, leaving the moustache attached to the upper lip.
    mouth = STUDY.profile[4]
    lips = skin * ease(31, 14, u)
    shadow = lips * ease(3.7, 1.99, abs(h - mouth + 1))
    gasp = base.copy()
    jaw = skin * ease(74, 30, u) * ease(53, 78, y)
    gape = jaw * ease(43, 39 - 22 * ease(17, 42, u), h)
    gape += jaw * .055 * ease(7, 22, u) * ease(32, 22, u) * ease(48, 40, h) * ease(27, 39, h)
    gasp[:, 2] -= gape * scale * .0115
    gasp[:, 1] -= .004 * gape + .002 * shadow
    _shape(obj, "Folego", gasp, [
        (1, .39), (31, .62), (45, .91), (58, .45), (71, .83),
        (93, .38), (117, .95), (128, .88), (146, .48), (168, .91),
        (186, .42), (207, .68), (236, .99), (257, .54), (277, .88),
        (300, 1), (301, 0), (630, 0),
    ])
