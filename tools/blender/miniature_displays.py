"""Portable velvet-topped evidence tables and their anchor points in the cutaways."""

from math import cos, dist, pi, sin

from mathutils.bvhtree import BVHTree
from scenery import BRASS, EBONY, GOLD, OAK

HEIGHT = 0.77
RADIUS = 0.425

# Local Blender X,Y in board squares, in order of use. Keep the most visible places first.
SPOTS = {
    "jardim_de_inverno": [
        (-1.51, 0.0),
        (1.05, -1.33),
        (-0.78, 1.19),
        (0.78, 1.19),
        (-1.08, -1.26),
        (0.0, 1.41),
        (1.48, -1.97),
        (-1.43, -1.96),
    ],
    "salao_de_festas": [
        (2.03, -0.88),
        (-1.57, -1.12),
        (2.38, 1.56),
        (1.54, 1.46),
        (0.59, 1.36),
        (-0.39, 1.56),
        (-2.5, -1.46),
        (3.16, -1.72),
    ],
    "sala_de_musica": [
        (0.35, -0.58),
        (-1.69, 1.58),
        (-0.77, 1.48),
        (0.38, 1.48),
        (-1.89, -1.86),
        (2.49, -1.78),
        (-2.79, -1.73),
        (2.38, 1.71),
    ],
    "area_da_piscina": [
        (-2.35, -0.5),
        (2.04, 1.31),
        (-2.33, 0.34),
        (-2.25, 1.12),
        (2.22, -2.14),
        (1.32, -2.14),
        (-2.33, -2.28),
        (0.42, -2.14),
    ],
    "sala_de_jantar": [
        (2.38, -0.19),
        (-2.11, -0.57),
        (2.62, 0.69),
        (2.64, -1.11),
        (-2.7, -1.26),
        (1.73, -1.21),
        (-2.02, 0.64),
        (-1.73, -1.26),
    ],
    "adega": [
        (0.0, 0.35),
        (0.0, 1.21),
        (-2.05, -1.82),
        (-0.72, -1.42),
        (-1.6, 0.45),
        (2.48, -0.56),
        (0.01, -1.12),
        (0.65, -1.55),
    ],
    "quarto_principal": [
        (-1.32, -0.49),
        (1.52, -0.52),
        (-2.27, -1.4),
        (2.16, -1.4),
        (-0.45, -1.47),
        (0.45, -1.47),
        (-1.33, -1.47),
        (1.33, -1.47),
    ],
    "biblioteca": [
        (-0.74, -0.87),
        (1.62, -1.2),
        (2.53, -1.2),
        (-2.86, -0.66),
        (-2.05, -0.97),
        (0.56, -1.25),
        (3.32, -1.24),
        (-1.42, 0.67),
    ],
    "escritorio": [
        (1.21, -0.34),
        (-2.0, -0.91),
        (-1.97, -1.72),
        (-1.06, -1.41),
        (-0.17, -1.13),
        (-0.14, -2.02),
        (2.13, -0.55),
        (-1.06, -2.22),
    ],
    "cozinha": [
        (1.81, -0.39),
        (-1.98, -0.49),
        (2.54, -1.21),
        (2.49, 0.48),
        (1.61, 1.55),
        (-2.68, 1.32),
        (-1.46, -1.98),
        (1.46, -1.98),
    ],
    "hall_central": [
        (-1.68, -1.1),
        (1.68, -1.1),
        (-2.7, -1.08),
        (2.7, -1.08),
        (-2.6, -2.24),
        (2.6, -2.24),
        (-1.68, -2.24),
        (1.68, -2.24),
    ],
}


def anchors(room, walls, furniture, scale, floor):
    """Check the physical footprint before baking all eight places into the GLB."""
    key = room["id"]
    spots = SPOTS[key]
    if len(spots) != 8:
        raise ValueError(f"{key}: eight evidence tables required")
    b = room["bounds"]
    rx, ry = ((b[t + "1"] - b[t + "0"] + 1) / 2 for t in ("x", "z"))

    def local(cell):
        return cell[0] - b["x0"] + 0.5 - rx, ry - 0.5 - cell[1] + b["z0"]

    blocked = [(local(door["cell"]), 0.89) for door in room["doors"]]
    if room["secret_passage"]:
        blocked.append((local(room["secret_passage"]["hatch_cell"]), 0.94))
    meshes = [BVHTree.FromPolygons(piece.xyz, piece.faces) for piece in (walls, furniture)]
    positions = []
    top = floor + HEIGHT * scale
    for point in spots:
        x, y = point
        if (
            key == "area_da_piscina"
            and abs(x) < 1.56 + RADIUS * scale
            and abs(y - 0.68) < 1.46 + RADIUS * scale
        ):
            raise ValueError(f"{key}: {point} over water")
        if min(rx - abs(x), ry - abs(y)) < 0.36 or any(dist(point, q) < d for q, d in blocked):
            raise ValueError(f"{key}: {point} near doorway, hatch, wall or another table")
        # Sample the shaft, tray and headroom for the tallest weapon.
        for z in [floor + i * 0.09 for i in range(10)]:
            if any(
                tree.find_nearest((x, y, z), RADIUS * scale + 0.025)[0] is not None
                for tree in meshes
            ):
                raise ValueError(f"{key}: {point} intersects the room at {z}")
        blocked.append((point, 0.72))
        positions.append((x, y, top))
    return positions


def table(m):
    """Full-sized reference. The top of the velvet is the local origin."""
    foot = (0, 0, -HEIGHT)
    m.turn(
        foot,
        [
            (0, 0.266),
            (0.04, 0.28),
            (0.068, 0.258),
            (0.082, 0.148),
            (0.122, 0.094),
            (0.18, 0.071),
            (0.44, 0.045),
            (0.5, 0.092),
            (0.587, 0.064),
            (0.652, 0.238),
        ],
        OAK,
        16,
    )
    for z, r in ((0.035, 0.281), (0.117, 0.105), (0.499, 0.095), (0.599, 0.113)):
        m.turn(foot, [(z, r), (z + 0.017, r)], BRASS, 16)
    m.turn(foot, [(0.63, 0.362), (0.653, 0.398), (0.709, 0.401), (0.729, RADIUS)], EBONY)
    m.turn(foot, [(0.725, RADIUS), (0.749, RADIUS), (0.763, 0.404)], GOLD)
    m.turn(foot, [(0.76, 0.391), (0.766, 0.391)], "632037")
    m.turn(foot, [(0.765, 0.364), (HEIGHT, 0.36)], "cca679")
    for i in range(12):
        a = i * pi / 6
        m.rail([(r * cos(a), r * sin(a), -0.088) for r in (0.391, 0.41)], 0.015, GOLD, 6)
