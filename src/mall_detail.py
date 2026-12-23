"""Entrance, glazing bands, raised lettering and ground-level directory at Yashlek 14."""

from scene import *
from frontsigns import sign
from facades import Wall, pane
from shapely import constrained_delaunay_triangles, orient_polygons
from math import tau


def letters(w, x, z, height, reach, depth, paint='snow', edge='alum'):
    sx = height * 0.967

    def arc(mirror):
        def spot(r, j):
            t = math.radians(39 + 282 * j / 32)
            return (0.5 + r * cos(t) * mirror, 0.5 + r * sin(t))

        return Polygon([spot(0.5, j) for j in range(33)] + [spot(0.288, j) for j in range(32, -1, -1)])

    rect = lambda l, b, r, h: box(l, b, r, h)
    line = rect(0.268, 0.41, 0.8, 0.594)
    e = unary_union(
        [
            rect(0.064, 0, 0.276, 1),
            rect(0.064, 0.8, 0.89, 1),
            rect(0.064, 0.412, 0.81, 0.596),
            rect(0.064, 0, 0.89, 0.204),
        ]
    )
    n = unary_union(
        [rect(0.048, 0, 0.269, 1.0), rect(0.732, 0, 0.952, 1.0), rect(0.048, 0.412, 0.952, 0.602)]
    )
    for i, local in enumerate((arc(-1).union(line), arc(1), arc(1), e, n)):
        o = x + (i - 2) * sx * 1.061 - sx / 2

        def pos(q, d):
            return (*w.pt(o + q[0] * sx, d), z + (q[1] - 0.5) * height)

        shape = orient_polygons(local)
        for q in constrained_delaunay_triangles(shape).geoms:
            p1, p2, p3 = [pos(r, reach) for r in list(orient_polygons(q).exterior.coords)[:3]]
            w.a.quad(paint, p1, p2, p3, p3)
        for q, r in segments(list(shape.exterior.coords)):
            w.a.quad(edge, pos(q, reach - depth), pos(r, reach - depth), pos(q, reach), pos(r, reach))


def entrance(a):
    from essen import pt

    w = Wall(a, pt(0, 0), pt(194, 0))

    def mullion(x, y, z, length, depth, height, mat='alum'):
        w.tile(mat, x, -y, H + z, length, depth, height, True)

    def doors(x, width, h, tag):
        for i in [0, 1]:
            c = x + (i - 0.5) * 4.37
            for n in [-1, 1]:
                mullion(c + n * 0.059, 0.395, 1.35, 0.037, 0.106, 0.691)
                mullion(c + n * 1.279, 0.494, 1.399, 0.076, 0.106, 2.77, 'steel')
            mullion(c, 0.436, 2.79, 2.835, 0.197, 0.172, 'rail')
        mullion(x, 0.409, 3.588, width - 0.866, 0.78, 0.086, 'glaze')
        mullion(x, -1.052, 3.879, width + 1.068, 3.121, 0.158, 'shadowblue')
        mullion(x, -2.564, 3.964, width + 1.116, 0.197, 0.412, 'cobalt')
        mullion(x, -2.662, 4.114, width + 1.174, 0.066, 0.094, 'white')
        for side in (-1, 1):
            mullion(x + side * (width / 2 - 0.224), -2.161, 1.871, 0.243, 0.246, 3.938, 'steel')
            mullion(x + side * (width / 2 - 0.224), -2.161, 0.28, 0.46, 0.466, 0.857, 'concrete')
        for n in range(-4, 5):
            c = x + n * width / 9
            mullion(c, -0.91, 3.741, 0.074, 2.965, 0.116, 'silver')
            if n % 2 == 0:
                mullion(c, -0.988, 3.704, 0.54, 0.238, 0.091, 'daylight')
        w.panel(sign(tag), x, 2.737, H + 3.944, 3.06, 0.522, 'indigo', 0.103)

    for x, width in ((52.46, 13.43), (150.49, 15.78)):
        doors(x, width, 3.88, 'hall2' if x < 90 else 'hall')
    for l, r, kind in [
        (3.3, 17.92, 2),
        (18.26, 32.15, 3),
        (32.42, 44.82, 1),
        (60.1, 78.45, 3),
        (78.68, 97.33, 3),
        (97.55, 113.58, 1),
        (113.8, 137.1, 2),
        (161.16, 191.17, 2),
    ]:
        w.glass(l, r, H + 0.524, H + 4.755, -1.592, kind, 1.776)
        w.glass(l, r, H + 4.846, H + 6.258, -1.615, 0, 1.776)
        for z in (0.397, 4.792, 6.426):
            mullion((l + r) * 0.5, 1.495, z, r - l + 0.28, 0.487, 0.175, 'alum' if z < 6 else 'blue')
        n = round((r - l) / 5.38)
        for i in range(n + 1):
            c = l + i * (r - l) / n
            mullion(c, 1.494, 3.265, 0.136, 0.214, 5.984, 'alum')
            mullion(c, 1.474, 0.416, 0.26, 0.377, 0.775, 'steel')
        mullion((l + r) * 0.5, 1.378, 2.782, r - l, 0.27, 0.078, 'silver')
    for x in (136.8, 164.42, 29.24, 66.55, 88.294):
        for dx in (-0.81, 0.81):
            mullion(x + dx, 1.181, 1.356, 0.056, 0.054, 2.685, 'silver')
        mullion(x, 1.177, 1.629, 1.821, 0.139, 2.346, 'navy')
        w.patch(pane('@retail', 12 + int(x) % 4), x - 0.833, x + 0.833, H + 0.546, H + 2.724, -1.076)
    for x in (138.5, 162.2):
        mullion(x, 1.257, 7.23, 0.18, 0.19, 4.74, 'steel')
        mullion(x, 1.159, 9.457, 0.739, 0.443, 0.241, 'steel')
        mullion(x, 0.891, 9.512, 0.546, 0.102, 0.136, 'white')
    mullion(150.5, 1.058, 10.36, 20.233, 0.276, 4.972, 'cranberry')
    for z in (8.12, 12.58):
        mullion(150.5, 0.87, z, 19.617, 0.156, 0.124, 'snow')
    for x in (140.777, 160.223):
        mullion(x, 0.87, 10.348, 0.127, 0.153, 4.529, 'snow')
    letters(w, 150.5, H + 10.349, 3.649, -0.579, 0.39)
    w.panel(sign('esstc'), 150.5, -1.093, H + 6.252, 13.454, 1.481, 'cream3', 0.825)
    w.panel(sign('essgreen'), 178.61, -1.06, H + 7.771, 15.714, 1.628, 'green', 0.843)
    for j in range(1, 28):
        x = j * 6.888
        if not (43 < x < 61 or 136 < x < 164):
            mullion(x, 1.747, 6.686, 0.322, 0.607, 0.134, 'coal')
            mullion(x, 1.429, 6.717, 0.292, 0.036, 0.101, 'daylight')
    for c in (3.611, 194.765):
        wall = Wall(
            a, pt(c, 2.88) if c > 100 else pt(0.016, 108.79), pt(c, 108.77) if c > 100 else pt(0.017, 2.89)
        )
        for j in range(2, 106, 2):
            wall.patch(
                'rail' if c > 100 and j < 45 else 'parapet',
                j - 0.034,
                j + 0.034,
                H + 0.13,
                H + 9.482,
                0.032,
            )
        for j in range(1, 5):
            wall.patch('silver', 0, wall.len, H + 1.918 * j, H + 1.918 * j + 0.054, 0.062)
        wall.tile('azure', wall.len / 2, 0.087, H + 0.523, wall.len, 0.222, 1.156)
        if c < 100:
            for j in [16.0, 44.0, 81.0]:
                wall.tile('blue', j, 0.189, H + 1.485, 2.041, 0.349, 3.14)
                wall.tile('silver', j, 0.677, H + 3.102, 2.64, 1.668, 0.146, True)
        else:
            wall.panel('essen', 22.91, 0.54, H + 6.11, 14.22, 3.454, 'cranberry', 0.637)


def directory(a, index, model):
    from essen import pt, TURN

    center = pt(174.86, -187.04)
    x, y = center
    ang = TURN + pi * 0.37
    if not index.free(x, y, H, 4.62, True) or not index.vacancy(x, y, H, 4.57):
        return
    s = cos(ang), sin(ang)
    a.box('granite', x, y, H + 0.131, 5.783, 1.396, 0.586, ang)
    block('rail', x, y, H + 0.301, 5.627, 1.231, 0.788, ang)
    for d in (-1.94, 1.94):
        a.box('pylon', *add(center, s, d), H + 6.65, 0.422, 0.647, 13.35, ang)
    a.box('slate', x, y, H + 8.703, 5.73, 0.638, 9.463, ang, True)
    for signum in (-1, 1):
        w = Wall(a, add(center, s, -signum * 2.888), add(center, s, signum * 2.888))
        w.panel('essen', 2.888, 0.487, H + 12.983, 6.062, 1.551, 'cranberry', 0.166)
        w.panel('crossroads', 2.888, 0.432, H + 11.344, 5.514, 1.43, 'snow', 0.139)
        for j, (tag, code) in enumerate([('mv', 'dns'), ('dodo', 'coffee'), ('kids', 'kari')]):
            for side, item in enumerate((tag, code)):
                w.panel(
                    item, 1.523 + side * 2.731, 0.413, H + 9.929 - 1.159 * j, 2.576, 1.02, 'silver', 0.141
                )
        w.panel(
            sign('esspark') if signum == 1 else sign('esstc'),
            2.888,
            0.422,
            H + 5.798,
            5.394,
            1.172,
            'indigo',
            0.176,
        )
    model['mallPylon'] = [round(d, 3) for d in center]
    index.placed.append((*center, H))
