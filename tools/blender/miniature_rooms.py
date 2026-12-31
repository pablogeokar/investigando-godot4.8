"""Tabletop editions of the human-scale furnishings, Z up and +Y towards the back wall."""

from math import pi

import interior_salon as salon
import interior_service as service
import interior_study as study
import mansion_walls as walls
import miniature_atriums
import scenery as sc
from miniatures import place

# One metre in the room has the same board length as one metre of the pawn.
SCALE = walls.SCALE
FLOOR = walls.FLOOR


class Miniature(sc.Piece):
    """Reduce radial tessellation and omit bevels on the smallest fittings."""

    def __init__(self):
        super().__init__()
        self.lamps = []

    def rail(self, path, r, c, n=8):
        super().rail(path, r, c, min(n, 5 if r < 0.033 else 7))

    def turn(self, p, profile, c, n=24, flute=0, caps=True):
        radius = max(r for _, r in profile)
        limit = 8 if radius < 0.1 else 12 if radius < 0.28 else 24
        super().turn(p, profile, c, min(n, limit), flute, caps)

    def panel(self, p, w, d, h, c, bevel=0.012):
        if min(w, d, h) < 0.044 or max(w, d, h) < 0.24:
            walls.box(self, *p, w, d, h, c)
        else:
            super().panel(p, w, d, h, c, bevel)


def _tabletop(m, build, x, y):
    # A single similarity transform preserves seat heights, lamp positions and small props.
    place(m, build, (x, y, FLOOR), (SCALE,) * 3)
    m.lamps = [(x + u * SCALE, y + v * SCALE, FLOOR + h * SCALE) for u, v, h in m.lamps]


def _trolley(m):
    # Two gallery rails, brass castors, a copper pot and condiment jars.
    for side in (-1, 1):
        x = 0.516 * side
        for end in (-1, 1):
            y = end * 0.239
            m.rail([(x, y - 0.017, 0.065), (x, y + 0.017, 0.065)], 0.065, sc.EBONY, 10)
            m.rail([(x, y - 0.022, 0.065), (x, y + 0.022, 0.065)], 0.029, sc.GOLD)
            m.rail([(x, y, 0.107), (x, y, 0.882)], 0.024, sc.BRASS)
        m.rail(
            [
                (x, -0.235, 0.86),
                (1.15 * x, -0.229, 0.956),
                (1.15 * x, 0.229, 0.956),
                (x, 0.235, 0.86),
            ],
            0.019,
            sc.GOLD,
        )
        m.rail([(-0.516, side * 0.24, 0.313), (0.516, side * 0.24, 0.313)], 0.014, sc.GOLD)
    for z in (0.192, 0.814):
        m.panel((0, 0, z), 1.113, 0.557, 0.058, sc.OAK)
        m.panel((0, 0, z + 0.032), 1.016, 0.475, 0.012, "33564e")
    service._pot(m, -0.196, 0, 0.852, 0.228, "bb6635")
    for i, c in enumerate(("69412c", "435441", "854229")):
        x = 0.096 + i * 0.141
        m.turn((x, 0, 0.852), [(0, 0.06), (0.156, 0.06), (0.175, 0.042)], c, 10)
        m.turn((x, 0, 1.027), [(0, 0.051), (0.029, 0.051)], sc.GOLD, 10)
    for i in range(6):
        m.turn((0.18, 0, 0.23 + i * 0.025), [(0, 0.1), (0.029, 0.16)], sc.CREAM, 12)


def _kitchen(m):
    # Leave room to walk behind the island, with the washstand against the east wall.
    service.kitchen(m, island_y=1.64, sink=(5.78, 2.08), chimney=3.78)
    place(m, _trolley, (-4.7, 4.98, 0), yaw=-pi / 12)
    for x in (-0.93, 0.93):
        m.turn(
            (x, 0.553, 0),
            [(0, 0.204), (0.047, 0.18), (0.085, 0.046), (0.511, 0.039), (0.55, 0.168)],
            sc.BRASS,
            12,
        )
        m.turn((x, 0.553, 0.54), [(0, 0.195), (0.039, 0.196)], sc.OAK, 16)
        m.turn((x, 0.553, 0.579), [(0, 0.181), (0.049, 0.171)], service.SAGE, 16)


def _office(m):
    study.desk(m, False, console=(-3.17, 5.65), palm=(-3.82, 3.19))


def _dining(m):
    # Decanters and flowers are part of the fitted buffet in the cutaway.
    salon.banquet(m, False)
    for side in (-1, 1):
        m.lamps.append((side * 0.976, 0, 1.407))
        place(m, sc.palm, (side * 5.08, 2.322, 0), (0.60,) * 3)


def assemble(name):
    m = Miniature()
    if name in ("hall_central", "jardim_de_inverno", "area_da_piscina"):
        if name != "area_da_piscina":
            hall = name == "hall_central"
            # Keep the three bowls aligned with the animated water in RoomExterior3D.
            place(
                m,
                sc.fountain,
                (0, -1.15 if hall else 0, 0.068),
                (0.62, 0.62, 0.53) if hall else (0.546, 0.546, 0.51),
            )
        miniature_atriums.build(m, name)
    elif name == "sala_de_jantar":
        _tabletop(m, _dining, 0.04, -0.075)
    elif name == "salao_de_festas":
        _tabletop(m, lambda p: salon.dining(p, True), -0.12, -2.04)
    elif name == "sala_de_musica":
        _tabletop(m, salon.music, 0, -2.19)
    elif name == "cozinha":
        _tabletop(m, _kitchen, 0, 3.0 - 6.92 * SCALE)
    elif name == "escritorio":
        _tabletop(m, _office, 0, -2.08)
    elif name == "biblioteca":
        _tabletop(m, lambda p: study.desk(p, True), 0.13, -1.99)
    elif name == "quarto_principal":
        _tabletop(m, study.bedroom, 0, -2.07)
    elif name == "adega":
        _tabletop(m, lambda p: service.cellar(p, front_row=(-3.29, 1.10)), 0, -1.735)
    else:
        raise ValueError(name)
    return m
