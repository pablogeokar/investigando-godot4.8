"""Standalone cinematic character. No card, gameplay clips or runtime registration.

Blender 5.3: blender -b --factory-startup --python-exit-code 1 -P tools/blender/sr_rico.py
"""

import sys
from math import cos, exp, pi, radians, sin, tau
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))

import rico_face
import rico_tailoring
import suspect_hair
from cinematic_figure import CinematicFigure, export_character
from suspects import GOLD, ROOT, tint


class SilverHair(suspect_hair._Comb):
    """A short, silver side part tucked behind the ears."""

    def __init__(self, figure, width):
        self.f, self.width = figure, width
        self.dark, self.mid, self.light = map(tint, ("5b5855", "a7a39f", "e3dfd8"))

    def _crown(self, sign):
        # Shallow comb-over. The short side stays close to the skull.
        for s in (-1, 1):
            for j in range(3):
                u = j / 2
                self.wave(
                    [
                        (31, 81 - 27 * u, 177 + 33 * u, 1),
                        (29 + s * 11, 76 - 36 * u, 197 + 22 * u, 9),
                        (20 + s * 17, 52 - 34 * u, 217 + 12 * u, 14),
                        (11 + s * (22 + 12 * u), 15 - 26 * u, 233 - 9 * u, 16),
                        (6 + s * (23 + 17 * u), -39, 230 - 13 * u, 17),
                        (s * (19 + 18 * u), -81, 207 - 9 * u, 13),
                        (s * (17 + 12 * u), -105, 164 - 8 * u, 2),
                    ],
                    0.35,
                    0.85,
                    15,
                )

    def style(self):
        self.scalp()
        self.tailored()
        w = self.width
        # More height on the broad side of the part, with a receding temple.
        for i in range(4):
            u = i / 3
            self.wave(
                [
                    (33, 80 - u * 20, 174 + u * 21, 1),
                    (14, 96 - u * 11, 188 + u * 16, 8),
                    (-15, 98 - u * 12, 191 + u * 18, 10),
                    (-43, 83 - u * 9, 185 + u * 20, 9),
                    (-w + 9, 56, 169 + u * 12, 6),
                    (-w - 1, 26, 150 + u * 23, 1),
                ],
                0.40,
                1.07,
                15,
            )
        # The two sides of the comb converge gradually at the nape.
        for s in (-1, 1):
            for j in range(5):
                t = j / 4
                self.wave(
                    [
                        (6, -23 - 42 * t, 239 - 24 * t, 2),
                        (10 + 46 * t, -70 - 4 * t, 224 - 37 * t, 13),
                        (8 + 54 * t, -103 + 22 * t, 186 - 39 * t, 16),
                        (11 + 47 * t, -114 + 36 * t, 146 - 33 * t, 15),
                        (5 + 39 * t, -109 + 26 * t, 106 - 21 * t, 14),
                        (1 + 26 * t, -91 + 18 * t, 62 + 13 * t, 2),
                    ],
                    0.31,
                    0.52,
                    14,
                    s,
                )


class SrRico(CinematicFigure):
    def __init__(self):
        super().__init__("sr_rico", (1780, "252632", "c28c70"))

    def tailoring(self, coat, waist, shoulder, hem):
        start = len(self.vertices)
        cap = len(self.faces)
        surface = self.coat_base(coat, waist, shoulder, hem)
        # Fold the underlying cloth back behind the two rounded front edges
        # of the open coat, exposing the trouser fly below the waistcoat.
        for i in range(start, len(self.vertices)):
            x, y, z = self.vertices[i]
            h = z / self.height_scale
            if y > 0 and h < 0.965:
                opening = max(0, min(1, (0.114 - abs(x)) / 0.045))
                opening *= min(1, (0.965 - h) / 0.065)
                new_h = h + max(0, 0.911 - h) * 0.96 * opening
                self.vertices[i] = (x, y - 0.032 * opening, new_h * self.height_scale)
        # Replace the flat bottom cap with a recessed lining.
        rim = self.faces.pop(cap)
        self.materials.pop(cap)
        rico_tailoring.tailoring(self, coat, waist, shoulder, hem, surface)
        center = self.point((0, 0, 905), "141321")
        for j in range(len(rim)):
            self.face((center, rim[j - 1], rim[j]))

    def head(self):
        sheet = bpy.data.images.load(str(ROOT / "assets/sr.rico.jpeg"))
        try:
            face = rico_face.portrait(self, sheet)
        finally:
            bpy.data.images.remove(sheet)
        self.bone = "head"
        width = rico_face.STUDY.skull[0]
        self.ears(width, 1599)
        SilverHair(self, width).style()
        return face

    def digit(self, name, points, radii, glove, normal, sides=9):
        super().digit(name, points, radii, glove, normal, sides)
        if name == "ring1":
            self.bone = "ring1_0"
            band = points[1].lerp(points[2], 0.40)
            direction = (points[2] - points[1]).normalized()
            self.tube(
                [band + direction * h for h in (-2.8, -2.1, 0, 2.1, 2.8)],
                [9.2, 9.9, 10.1, 9.9, 9.2],
                GOLD,
                24,
            )

    def oxford(self, side, s):
        # Rotate the whole shoe around the ankle. The vamp, welt, cap and
        # laces stay together when the foot is posed.
        self.bone = "ankle" + str(side)
        start = len(self.vertices)
        sole = len(self.faces)
        x = 104 * s
        self.loft([(0, 48, 40, x, -32), (3, 50, 41, x, -32), (16, 51, 43, x, -32)], "231918", 32)
        self.loft([(3, 51, 69, x, 98), (8, 54, 72, x, 98), (13, 55, 72, x, 98)], "261d1b", 32)
        self.loft(
            [(9, 54, 120, x, 48), (14, 57, 123, x, 48), (19, 57, 123, x, 48), (22, 55, 121, x, 48)],
            "372321",
            40,
        )
        self.loft([(17, 56, 121, x, 48), (19, 57, 123, x, 48), (21, 56, 122, x, 48)], "805237", 40)
        self.loft(
            [
                (20, 55, 120, x, 48),
                (28, 56, 119, x, 48),
                (38, 54, 114, x, 46),
                (44, 52, 107, x, 42),
                (52, 51, 87, x, 27),
                (65, 48, 71, x, 13),
                (81, 46, 61, x, 4),
                (105, 43, 53, x, 2),
                (131, 42, 51, x, 0),
            ],
            "562f20",
            40,
        )
        # Double row along the cap toe, following the curved instep.
        for off in (-1.5, 1.5):
            seam = []
            for j in range(-18, 19):
                a = j * pi / 36
                seam.append((x + 46 * sin(a), 112 + off - 5 * cos(a), 22 + 32 * cos(a)))
            self.tube(seam, 0.88, "341b14" if off < 0 else "885438")
        for j in range(4):
            for t in (-1, 1):
                y, z = 90 - 7 * j, 62 + 5 * j
                self.tube(
                    [(x + 15 * t, y, z - 3), (x, y - 3, z + 3), (x - 15 * t, y - 6, z + 1)],
                    1.55,
                    "291a18",
                )
        self.materials[sole:] = [5] * (len(self.materials) - sole)
        turn = Matrix.Rotation(radians(s * 10), 3, "Z")
        ankle = Vector((-0.001 * x, 0, 0))
        for i in range(start, len(self.vertices)):
            self.vertices[i] = ankle + turn @ (Vector(self.vertices[i]) - ankle)

    def legs(self, dress, suit):
        thighs = []
        for side, s in enumerate((-1, 1)):
            self.oxford(side, s)
            self.bone = "leg" + str(side)
            prev = None
            # Pressed front and back creases, a broken fold at the shoe and
            # a little extra ease at the knee.
            for z, w, d, y in [
                (81, 61, 75, 8),
                (85, 62, 76, 8),
                (91, 62, 76, 8),
                (124, 62, 70, 3),
                (138, 65, 75, 2),
                (150, 64, 76, 1),
                (165, 62, 69, 0),
                (186, 63, 70, -3),
                (290, 66, 74, -6),
                (373, 65, 73, -3),
                (428, 65, 72, 1),
                (458, 67, 76, 5),
                (480, 67, 77, 9),
                (502, 69, 78, 10),
                (533, 71, 79, 8),
                (665, 78, 87, 0),
                (748, 89, 96, -3),
            ]:
                x = s * (89 + 16 * max(0, 1 - z / 550))
                ring = []
                for j in range(40):
                    if z == 748 and side and j == 30:
                        ring.append(thighs[0][0])
                        continue
                    a = tau * j / 40
                    crest = abs(cos(a)) ** 54
                    ripple = exp(-(((z - 142) / 32) ** 2)) * sin(a * 2 + s * z / 19)
                    drop = min(1, max(0, (165 - z) / 48)) * cos(a) * 16
                    color = tint(suit, 0.84 + 0.14 * crest + 0.08 * ripple)
                    idx = self.point(
                        (
                            x + w * sin(a),
                            y + (d + crest * 5 + ripple * 4) * cos(a),
                            z + drop + 8 * ripple,
                        ),
                        color,
                        cloth=True,
                    )
                    if z == 748:
                        self.blends[idx] = ("hips", max(0, -s * sin(a)) ** 4)
                    ring.append(idx)
                if prev:
                    self.link(prev, ring)
                else:
                    self.face(ring[::-1])
                prev = ring
            # Both loops start at the inseam, one running from back to front
            # and the other from front to back. Join them into one waistband.
            split = 10 + 20 * side
            thighs.append(prev[split:] + prev[:split])
        self.bone = "hips"
        prev = thighs[0] + thighs[1]
        for z, width, depth in [(790, 178, 99), (843, 176, 107), (910, 170, 113), (954, 163, 110)]:
            ring = []
            for j in range(80):
                angle = pi + tau * j / 80
                x, y = sin(angle), cos(angle)
                fold = exp(-(((abs(x) - 0.51) / 0.079) ** 2))
                surface = (depth * (1 + 0.39 * x**2) + 4 * fold) * y
                color = tint(suit, 0.82 + 0.10 * fold - 0.19 * exp(-((x / 0.12) ** 2)))
                idx = self.point((x * width, surface, z), color, cloth=True)
                influence = max(0, (906 - z) / 158) * min(1, abs(x) * 3)
                self.blends[idx] = ("leg" + str(int(x > 0)), influence)
                ring.append(idx)
            self.link(prev, ring)
            prev = ring
        self.face(prev)
        self.tube([(0, 99, 790), (0, 107, 843), (0, 113, 910), (0, 110, 954)], 1.55, "171722", 6)

    def build(self, scene):
        rig, obj = super().build(scene)
        leather = obj.data.materials[0].copy()
        leather.name = self.name + "_leather"
        shader = next(n for n in leather.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        shader.inputs["Roughness"].default_value = 0.35
        obj.data.materials.append(leather)
        return rig, obj


def generate(destination=HERE):
    export_character(SrRico(), "Sr. Rico", destination / "SrRico.blend")


if __name__ == "__main__":
    generate()
