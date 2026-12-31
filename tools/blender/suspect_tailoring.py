"""Seams, insignia and jewellery for the eight portrait costumes (millimetres).

Draw directly on the fitted torso, before Figure.build assigns the hip weights.
The small inlays use the existing colour and metal materials, no extra draw calls.
"""

from math import cos, pi, sin

GOLD = "ce9b52"
SILVER = "aba89b"


def case_label(figure, corners):
    """Stamp CASO onto Moura's inclined case file in accessory-bone space."""
    def ink(x, z):
        u, v = x / 82, z / 40
        a, b, c, d = corners
        return tuple((p + u * (q - p)) * (1 - v) + (s + u * (r - s)) * v + (1.3 if i == 1 else 0)
                     for i, (p, q, r, s) in enumerate(zip(a, b, c, d)))

    figure.panel(corners, "ecd4a0", "6b4022")
    for start, path in [
        (10, [(12, 27), (10, 30), (3, 30), (0, 26), (0, 14), (3, 10), (10, 10), (12, 13)]),
        (26, [(0, 10), (6, 30), (12, 10)]),
        (26, [(2, 17), (10, 17)]),
        (44, [(12, 27), (9, 30), (3, 30), (0, 27), (0, 24), (12, 16),
              (12, 13), (9, 10), (3, 10), (0, 13)]),
        (61, [(0, 26), (3, 30), (9, 30), (12, 26), (12, 14), (9, 10),
              (3, 10), (0, 14), (0, 26)]),
    ]:
        figure.tube([ink(start + x, z) for x, z in path], 1.35, "59271d", 4)


def detail(figure, surface, coat):
    def cord(points, lift, colour, radius=1.2):
        figure.tube([surface(x, z, lift) for x, z in points], radius, colour, 5)

    def inlay(points, lift, colour):
        # CCW in the portrait plane. Figure.point mirrors X in Blender space.
        figure.panel([surface(x, z, lift) for x, z in points], colour)

    def setting(x, z, rx, rz, lift, colour, thickness, steps=16):
        # A rounded bezel following the curvature of the jacket or pendant.
        path = [(x + rx * cos(i * 2 * pi / steps), z + rz * sin(i * 2 * pi / steps))
                for i in range(steps)]
        cord(path + [path[0]], lift, colour, thickness)

    def diamond(x, z, w, h, lift, colour):
        inlay([(x, z - h), (x + w, z), (x, z + h), (x - w, z)], lift, colour)

    if figure.violet:
        # The central amethyst is larger than the six graduating side stones.
        for k in range(-9, 10, 3):
            x, z = 7.3 * k, 1355 + 0.74 * k * k
            size = 1.16 if not k else 0.94
            setting(x, z, 8 * size, 10 * size, 16, GOLD, 1.65, 12)
            diamond(x - 1, z + 1, 3.7, 5, 18.6, "a567a2")
        setting(0, 1346, 3, 6, 17, GOLD, 1.4, 8)
        diamond(-1, 1337, 3, 5, 22, "bf82af")
        # Piping catches the light along the rolled folds of the off-shoulder wrap.
        for side in (-1, 1):
            for row, tone in enumerate(("8e4f72", "652d53", "56203f")):
                cord([(side * x, z - 13 * row) for x, z in
                      [(18, 1243), (33, 1249), (65, 1258), (86, 1267), (108, 1276),
                       (127, 1286), (143, 1295)]], 23, tone, 1.6)
        return

    if figure.rosa:
        # Join the velvet shoulder bands to the scalloped lace at the armholes.
        for s in (-1, 1):
            for edge in (-1, 1):
                cord([(s * (x + edge * 6), z) for x, z in
                      [(108, 1265), (116, 1277), (118, 1310), (114, 1361), (112, 1395)]],
                     19, "a84337", 1.4)
            # Embroidered volutes and leaves echoed from the card.
            for x, z in [(34, 1191), (67, 1207), (99, 1222)]:
                cord([(s * (x + dx), z + dz) for dx, dz in
                      [(-17, -13), (-16, 1), (-11, 11), (0, 15), (10, 12),
                       (14, 5), (10, -3), (4, -4), (0, 0), (4, 5)]],
                     4, "bc5143", [0.6, 1.4, 2, 1.8, 1.5, 1.5, 1.3, 1.3, 1.1, 0.7])
                diamond(s * (x - 5), z - 12, 3, 6, 4, "a43631")
            cord([(s * x, z) for x, z in [(0, 1158), (8, 1175), (10, 1191), (3, 1206)]],
                 4, "b34138", [0.5, 2, 2, 1])
        setting(0, 1348, 3.3, 5.5, 16, GOLD, 1.6, 8)
        diamond(-2, 1336, 2.4, 4, 22, "f39c81")
        return

    # Double edge on the lapels, with a return at each notch. A contrast thread
    # on the raincoat, silk on the two suits and subtle ivory on the white jacket.
    thread = tuple(min(1.0, channel * 1.42) for channel in figure.lapel[:3]) + (1,)
    for s in (-1, 1):
        cord([(s * x, z) for x, z in [(28, 1112), (52, 1148), (73, 1190),
              (98, 1235), (121, 1283), (131, 1310), (95, 1339)]], 18, thread, 1.15)
        cord([(s * x, z) for x, z in [(84, 1343), (128, 1358), (109, 1384), (94, 1404),
              (77, 1428)]], 22, thread, 1.15)
        if not figure.woman:
            # Tie dimple and a narrow sheen along the fold below the knot.
            cord([(s * 3, 1382), (s * 6, 1363), (s * 8, 1338), (s * 7, 1313)],
                 11, "49455a" if figure.marine else "593f32", [0.5, 1.6, 1.25, 0.4])

    if figure.colonel:
        # Individual woven ribbons. Sample across the width to keep the far
        # right end seated on the rapidly curving breast pocket.
        ivory, red, green, ochre, blue = "f2d5a0", "ad3626", "328778", "e2a344", "344c77"
        rows = [
            (75, 1184, 1210, ["28211d"] * 18),
            (77, 1186, 1196, [blue, ivory, blue, red, ivory, red, green, ochre, red,
                              ivory, red, green, ochre, green, ivory, green, "25766c", green]),
            (77, 1198, 1208, [red, ochre, red, red, ivory, red, blue, ochre, red, green,
                              ivory, green, ochre, red, ochre, ivory, green, ochre]),
            (98, 1210, 1221, ["28211d"] * 8),
            (100, 1211, 1219, [ochre, ivory, blue, blue, blue, ivory, ochre]),
        ]
        for start, bottom, top, colours in rows:
            step = (231 - 2 * start) / len(colours)
            for j, colour in enumerate(colours):
                x = start + j * step
                inlay([(x, bottom), (x + step, bottom), (x + step, top), (x, top)],
                      23 if colour == "28211d" else 24, colour)
        for s in (-1, 1):
            cord([(s * 88, 1364), (s * 88, 1383)], 27, GOLD, 1.1)
            diamond(s * 88, 1380, 3.5, 8, 28, GOLD)
            cord([(s * x, z) for x, z in
                  [(65, 1152), (87, 1152), (106, 1144), (125, 1152), (146, 1152)]],
                 12, "302717", 1.7)

    elif figure.professor:
        # Argyle vest with inset checks, framed by two knitted button bands.
        for s in (-1, 1):
            cord([(s * x, z) for x, z in [(11, 1114), (11, 1160), (11, 1195),
                  (27, 1221), (46, 1244), (61, 1273)]], 16, "d1a472", 2.2)
            for j in range(7):
                z = 1132 + j * 17
                x = 19 + max(0, z - 1190) * 0.67
                for i in range(1 + int(1152 <= z <= 1218)):
                    col = s * (x + i * 15)
                    diamond(col, z, 7.2, 8, 16, "72412b" if (j + i) % 2 else "573d2e")
                    diamond(col, z, 3, 3.8, 16.6, "e4ba85" if (j + i) % 2 else "a2704d")
        for z in (1256, 1269, 1272):
            cord([(131, z), (137, z - 0.5), (143, z)], 16, GOLD, 1.05)

    elif figure.detective:
        # The storm flap is a separate topstitched panel on the portrait's left.
        cord([(-171, 1200), (-144, 1200), (-121, 1208), (-106, 1217),
              (-105, 1255), (-103, 1293)], 11, "f0ca8d", 1.65)
        for x, z in [(-137, 1218), (-102, 1152), (102, 1152), (-102, 1053), (102, 1053)]:
            if z == 1218:
                figure.oval(*surface(x, z, 13), 9, 4, 9, "64422e", 8)
            setting(x, z, 7.3, 7.3, 16, "ac8155", 1.2, 10)
            for dx in (-2, 2):
                diamond(x + dx, z, 1.4, 1.8, 17, "221918")
        cord([(66, 1246), (82, 1254), (98, 1246)], 32, GOLD, 1.4)
        cord([(69, 1214), (82, 1204), (95, 1214)], 32, GOLD, 1.3)

    elif figure.marine:
        # Woven navy tie and three linen peaks just above the pocket welt.
        for row in range(5):
            for i in range(1 + row % 2):
                x, z = (2 * i - row % 2) * 11, 1240 + row * 14
                diamond(x, z, 6.3, 9.2, 11.5, "45475d")
                diamond(x, z, 3.8, 5.8, 12, "282938")
        for j in range(3):
            cord([(104 + 13 * j, 1226), (118 + 13 * j, 1249 - j * 5),
                  (132 + 6 * j, 1227)], 13 + 3 * j, "f1e9da", 1.3)
        cord([(98, 1204), (123, 1204), (153, 1204)], 19, "0e151f", 1.4)

    elif figure.white:
        # Fine openwork around the cameo and a small pearl suspended beneath.
        setting(96, 1296, 13.5, 16.5, 31, GOLD, 1.5, 18)
        for i in range(12):
            t = (i + 0.5) * pi / 6
            cord([(96 + rx * cos(t + dt), 1296 + rz * sin(t + dt)) for rx, rz, dt in
                  [(15, 19, -0.2), (23, 27, -0.12), (25, 31, 0),
                   (23, 27, 0.12), (15, 19, 0.2)]], 26, GOLD, 1.25)
        cord([(-55, 1315), (-30, 1308), (0, 1304), (30, 1308), (55, 1315)],
             8, "fdf1cf", 3)
        cord([(-55, 1310), (-30, 1303), (0, 1299), (30, 1303), (55, 1310)],
             8, "bd9977", 1.2)

    elif figure.doctor:
        # Metal ferrules at the rubber-to-steel joints and chrome chest piece.
        for x, z in [(-144, 1223), (-83, 1220), (121, 1284)]:
            cord([(x, z - 9), (x, z - 6), (x, z + 5), (x, z + 8)],
                 31, SILVER, [4.4, 6, 6, 4])
        setting(120, 1264, 17, 17, 36, SILVER, 1.8, 20)
        setting(120, 1264, 11, 11, 39, "282827", 1.25, 16)
        cord([(-139, 1230), (-136, 1239), (-126, 1243), (-116, 1242),
              (-105, 1236), (-92, 1220)], 32, SILVER, 2.1)
        for side in (-1, 1):
            cord([(side * 45, 1371), (side * 58, 1391), (side * 59, 1418)],
                 16, "fff0d2", 1.6)
