"""Playgrounds and courts inside the surveyed 63rd and 65th complexes and neighbouring school grounds."""

from scene import *
from architecture import polygon, roundhouse
from shapely import STRtree
from shapely.ops import polylabel
from math import tau
from lots import bounds, rect
from random import Random


def fence(a, p, shade, tall, gap, blocker):
    for u, v in segments(list(p.exterior.coords)):
        size = dist(u, v)
        n = max(2, round(size / 2.63))
        yaw = atan2(v[1] - u[1], v[0] - u[0])

        def pole(m):
            return add(u, add(v, u, -1), m / n)

        for k in range(n):
            start = pole(k)
            end = pole(k + 1)
            if (gap and k == n // 2) or blocker.intersects(LineString([start, end]).buffer(0.432)):
                continue
            mid = pole(k + 0.5)
            a.box(shade, *start, H + tall / 2 - 0.081, 0.087, 0.089, tall + 0.161, yaw)
            a.box('silver', *start, H + tall + 0.025, 0.113, 0.113, 0.057, yaw)
            for z in (0.131, tall - 0.061):
                a.box(shade, *mid, H + z, size / n + 0.015, 0.061, 0.061, yaw)
            for j in range(1, 11):
                x, y = pole(k + j / 11)
                a.box(shade, x, y, H + tall * 0.5, 0.014, 0.017, tall - 0.239, yaw)
            if tall > 1.3:
                for j in range(1, 9):
                    z = H + 0.096 + (tall - 0.19) * j / 9
                    a.panel(shade, start, end, z, z + 0.016)
                    a.panel(shade, end, start, z, z + 0.016)
                strip('rail', (*start, H), (*end, H), 0.113, 0.223, 0.023, 0.174)


def court(a, p, k, t, blocker):
    x, y, length, width, yaw = bounds(p)
    u = cos(yaw)
    v = sin(yaw)
    tennis = t.get('sport') == 'tennis'

    def at(l, r):
        return x + u * l - v * r, y + v * l + u * r

    def mark(i, j, dx, dy, h=0.006):
        a.flat('line', *at(i, j), H + h, dx, dy, yaw)

    polygon(a, 'pacific' if tennis else 'moss' if length > 39 else 'turquoise', p, H - 0.029)
    n = length / 2 - 1.11
    m = width / 2 - 1.17
    mark(0, 0, 0.089, m * 2)
    if not tennis:
        for i in range(36):

            def ring(j):
                d = tau * j / 36
                r = m * 0.296
                return (*at(cos(d) * r, sin(d) * r), H + 0.003)

            a.line('line', ring(i), ring(i + 1), 0.093)
    for s in (-1, 1):
        mark(s * n, 0, 0.093, m * 2 + 0.051)
        mark(0, m * s, n * 2, 0.093)
        if tennis:
            mark(s * n * 0.518, 0, 0.062, m * 1.526)
            mark(0, m * s * 0.763, 2 * n, 0.07)
            a.box('storm', *at(0, s * m), H + 0.513, 0.104, 0.104, 1.103, yaw)
        else:
            w = min(2.84, m * 0.376)
            mark(s * n * 0.664, 0, 0.111, w * 2.85)
            for sign in (-1, 1):
                mark(s * n * 0.832, sign * w * 1.425, n * 0.336, 0.111)
                a.box('white', *at(s * n, sign * w * 0.62), H + 1.037, 0.091, 0.092, 2.185, yaw)
                a.box('white', *at(s * (n + 0.384), sign * w * 0.62), H + 0.048, 0.821, 0.078, 0.072, yaw)
            a.box('white', *at(s * n, 0), H + 2.106, 0.102, w * 1.24 + 0.09, 0.105, yaw)
            if 'basketball' in t.get('sport', ''):
                a.box('white', *at(s * (n + 0.143), 0), H + 3.263, 0.113, 2.07, 1.336, yaw)
                a.box('red', *at(s * (n - 0.053), 0), H + 3.018, 0.572, 0.531, 0.063, yaw)
    if tennis:
        for i in range(9):
            a.box('slate', *at(0, 0), H + 0.116 * i, 0.028, 2 * m, 0.019, yaw)
        a.box('snow', *at(0, 0), H + 1.024, 0.059, 2 * m, 0.072, yaw)
        mark(0, 0, n * 1.034, 0.082)
    if t.get('barrier') == 'fence':
        fence(a, p, 'fir', 3.31, True, blocker)


def play(a, p, k, blocker, variant=0):
    x, y, L, W, yaw = bounds(p)
    u, v = cos(yaw), sin(yaw)
    seed = int(k) + variant
    rand = Random(seed)
    q = polylabel(p, tolerance=0.12)

    def at(l, w):
        return q.x + u * l - v * w, q.y + v * l + u * w

    def bar(col, l, w, z, sx, sy, sz):
        a.box(col, *at(l, w), H + z, sx, sy, sz, yaw, True)

    sport = byid[k][1].get('leisure') == 'fitness_station'
    floor = 'shingle' if sport else ('cedar', 'sandstone', 'shingle', 'clay', 'moss')[seed % 5]
    polygon(a, floor, p, H - 0.032)
    if p.area > 98:
        inside = p.buffer(-0.5)
        for band in parts(p.difference(inside)):
            if band.area > 0.05:
                polygon(a, 'dust' if sport else 'buff', band, H - 0.025)
    if q.distance(p.boundary) < 1.9:
        return
    rise = 0.81 if sport else 1.335
    colors = ['redorange', 'azure', 'sun', 'mint', 'lemon']
    trim = colors[seed % len(colors)]
    if not sport:
        for l in (-0.717, 0.717):
            for w in (-0.75, 0.75):
                bar('cream2', l, w, 1.418, 0.113, 0.113, 3.043)
                bar(trim, l, w, 0.183, 0.156, 0.156, 0.532)
            bar('sun', l, 0, 2.61, 0.153, 1.681, 0.183)
        bar('wood', 0, 0, rise, 1.594, 1.644, 0.162)
        for s in (-1, 1):
            bar(trim, -0.082, 0.766 * s, 1.94, 1.368, 0.076, 0.298)
            bar('lemon', -0.042, 0.765 * s, 2.27, 1.42, 0.067, 0.261)
            bar('azure', -1.144, s * 0.54, 1.89, 0.829, 0.063, 0.071)
        roundhouse(a, *at(0, 0), 1.386, 6, H + 2.86, H + 3.556, trim, trim, topwidth=0.011)
        for j in range(7):
            bar('wood', -0.926 - 0.247 * j, 0, 1.236 - 0.184 * j, 0.264, 1.173, 0.103)
            for s in (-1, 1):
                bar(trim, -0.974 - 0.237 * j, s * 0.56, 1.6 - 0.177 * j, 0.062, 0.062, 0.954)
        for s in range(-1, 2):
            r1, r2 = (-0.515, 0.515) if not s else (0.516 * s, 0.615 * s)
            if r1 > r2:
                r1, r2 = r2, r1
            color = 'cobalt' if s else 'aqua'
            for i in range(7):

                def spot(n, r):
                    f = n / 7
                    return (
                        *at(0.7 + f * 2.926, r),
                        H + 1.386 - 1.151 * f * f * (3 - 2 * f) + (0.128 if s else 0),
                    )

                a.quad(color, spot(i, r1), spot(i + 1, r1), spot(i, r2), spot(i + 1, r2))
                a.quad(color, spot(i, r2), spot(i + 1, r2), spot(i, r1), spot(i + 1, r1))
        block('rail', *at(0, 0), H + rise - 0.122, 1.386, 1.452, 0.19, yaw)
    for j in range(-9, 10):
        b = j * 6.87
        if not sport and -5.8 < b < 5.8:
            continue
        pos = rect(*at(b, 0), yaw, 4.089, 3.016)
        if not p.contains(pos) or blocker.intersects(pos):
            continue
        color = rand.choice(colors)
        if sport or j % 3 == 0:
            for d in (-1, 1):
                for w in (-0.773, 0.773):
                    bar('coal', b + d * 0.937, w, 1.019, 0.098, 0.098, 2.216)
                bar(color, b + d * 0.937, 0, 2.064, 0.071, 1.61, 0.092)
            for m in range(8):
                bar(color, b - 0.88 + m * 0.251, 0, 2.082, 0.063, 1.536, 0.075)
        elif j % 2:
            for w in (-1.59, 1.59):
                bar(color, b, w, 1.16, 0.124, 0.104, 2.512)
                bar('coal', b, w, 0.194, 0.162, 0.185, 0.577)
            bar(color, b, 0, 2.411, 0.122, 3.27, 0.125)
            for w in (-0.784, 0.784):
                for d in (-0.322, 0.322):
                    bar('steel', b, w + d, 1.439, 0.024, 0.024, 1.933)
                bar('wood', b, w, 0.495, 0.388, 0.72, 0.084)
        else:
            roundhouse(a, *at(b, 0), 1.294, 12, H - 0.02, H + 0.309, 'lemon', 'sand')
            bar(color, b, 0, 0.447, 3.2, 0.228, 0.201)
    for s in (-1, 1):
        l, w = 0, s * (W * 0.5 - 0.978)
        bench = rect(*at(l, w), yaw, 2.489, 1.215)
        if p.contains(bench) and not blocker.intersects(bench):
            block('bench', *at(l, w), H + 0.376, 2.12, 0.664, 0.888, yaw + (pi if s < 0 else 0))


def build(a, model, index, houses, paved):
    import complex48

    home48 = complex48.zone()
    zone = box(1980, 2720, 2729, 3450).union(box(2430, 2326, 3103, 2900)).union(home48)
    zone = zone.intersection(world_clip(5))
    mask = unary_union(
        [
            index.exclusion.intersection(zone).buffer(0.712),
            *[rect(b['x'], b['y'], b['yaw'], 5.153, 2.66) for b in model['staticCars'] + model['yardCars']],
            *[b.buffer(0.56) for b in houses if zone.intersects(b)],
            *[
                LineString(q['p']).buffer(1.74)
                for q in model['walks']
                if zone.intersects(LineString(q['p']))
            ],
            *[
                LineString(v).buffer(2.85 if car else 0.874, quad_segs=2)
                for _, v, car in model['paths']
                if 1910 < v[0][0] < 3210 and 2180 < v[0][1] < 3500 or home48.contains(Point(v[0][:2]))
            ],
        ]
    )
    records = []
    for k, n, t in ways:
        kind = t.get('leisure')
        if t.get('natural') == 'sand':
            kind = 'playground'
        elif kind == 'ice_rink':
            kind = 'pitch'
        if kind not in ('playground', 'fitness_station', 'pitch', 'track') or len(n) < 4 or n[0] != n[-1]:
            continue
        p = Polygon([local(i) for i in n]).buffer(0)
        if p.geom_type != 'Polygon' or p.area < 22 or not zone.contains(p):
            continue
        if kind == 'track':
            track = p.difference(p.buffer(-2.01))
            polygon(a, 'brick3', track, H - 0.051)
            for w in (0.0, 0.964, 1.942):
                b = p.buffer(-w)
                for u, v in segments(list(b.exterior.coords)):
                    a.line('line', (*u, H - 0.042), (*v, H - 0.042), 0.044)
        elif kind == 'pitch':
            if mask.intersection(p).area > p.area * 0.159:
                continue
            court(a, p, k, t, mask)
        else:
            trimmed = p.difference(mask)
            parts0 = [v for v in parts(trimmed) if v.geom_type == 'Polygon']
            if not parts0:
                continue
            patch = max(parts0, key=lambda s: s.area)
            if patch.area < 24:
                continue
            play(a, patch, k, mask)
        paved.append(p)
        records.append(dict(osm=k, feature=kind, area=round(p.area)))
    model['courtyardFeatures'] = records
    print('Recreation', Counter(r['feature'] for r in records))
