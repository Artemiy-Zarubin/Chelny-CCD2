"""Build the Chelny interchange from a local OSM extract, all dimensions in metres."""

import math
import json
from pathlib import Path
from collections import Counter
from shapely.geometry import LineString, Polygon, box, Point
from shapely.ops import unary_union
from osm_local import nodes, ways, point
from terrain import FIT, deck, ROTATION
from foot import walkways
from relief import lift as relief_at
from math import hypot, atan2, cos, sin, pi, dist, ceil

origin = ['506642101', '506642102', '506642103', '506642106']
ox, oy = [sum(point(i)[k] for i in origin) / 4 for k in (0, 1)]
th = ROTATION
H = FIT['bridge_rise_m']
SHIFT = (-2374, 1490, -1290)
W = 2110
L = 3190
ROT = pi / 6
REDUCE = 1310.0
ASIDE = 15.0


def project(x, y):
    return cos(ROT) * x - sin(ROT) * y - ASIDE, sin(ROT) * x + cos(ROT) * y - REDUCE


def invert(u, v):
    u, v = u + ASIDE, v + REDUCE
    return cos(ROT) * u + sin(ROT) * v, -sin(ROT) * u + cos(ROT) * v


def world_clip(m=0):
    return Polygon([invert(x, y) for x, y in box(-W + m, -L + m, W - m, L - m).exterior.coords])


def fromworld(X, Y, Z):
    x, y = invert(X - SHIFT[0], SHIFT[2] - Z)
    return x, y, Y - SHIFT[1] - relief_at(x, y)


def local(k):
    x, y = point(k)
    x -= ox
    y -= oy
    return (x * cos(th) - y * sin(th), x * sin(th) + y * cos(th))


def top(x):
    return deck(x)


def segments(path):
    return zip(path, path[1:])


def norm(v):
    s = hypot(*v)
    return tuple(i / s for i in v)


def add(a, b, m=1):
    return tuple(x + m * y for x, y in zip(a, b))


def tangent(pts, i):
    a, b = pts[max(0, i - 1)], pts[min(i + 1, len(pts) - 1)]
    if len(pts) > 3 and i in (0, len(pts) - 1) and pts[0] == pts[-1]:
        a, b = pts[-2], pts[1]
    return norm((b[0] - a[0], b[1] - a[1]))


def offset(path, d):
    result = []
    for i, (x, y, z) in enumerate(path):
        dx, dy = tangent(path, i)
        result.append((x + dy * d, y - dx * d, z))
    return result


def simplify(points, tol=0.08):
    return list(LineString(points).simplify(tol, preserve_topology=False).coords)


def split(points, step=12):
    result = []
    for a, b in segments(points):
        n = max(1, ceil(dist(a, b) / step))
        result.extend(tuple(x + (y - x) * j / n for x, y in zip(a, b)) for j in range(n))
    return result + [points[-1]]


def position(x, y, h):
    """Scene metres to navigation metres, including the relief."""
    h += relief_at(x, y)
    x, y = project(x, y)
    return [SHIFT[0] + x, SHIFT[1] + h, SHIFT[2] - y]


def ue(x, y, h):
    X, Y, Z = position(x, y, h)
    return [-100 * Z, 100 * X, 100 * Y]


def placed(x, y, h):
    """Unreal centimetres of a point whose height already contains the relief."""
    x, y = project(x, y)
    return [-100 * (SHIFT[2] - y), 100 * (SHIFT[0] + x), 100 * (SHIFT[1] + h)]


def parts(shape):
    if shape.is_empty:
        return []
    if shape.geom_type.startswith('Multi') or shape.geom_type == 'GeometryCollection':
        return [s for c in shape.geoms for s in parts(c)]
    return [shape]


def series(ids):
    pts = []
    for id in ids:
        ns = byid[str(id)][0]
        if pts:
            assert dist(pts[-1], local(ns[0])) < 0.01
        pts.extend(local(k) for k in ns[bool(pts) :])
    return pts


def until(path, axis, limit):
    out = []
    for i, p in enumerate(path):
        if abs(p[axis]) < limit:
            out.append(p)
        elif out:
            a = out[-1]
            t = (math.copysign(limit, p[axis]) - a[axis]) / (p[axis] - a[axis])
            out.append(add(a, add(p, a, -1), t))
            break
    return out


byid = {i: (ns, t) for i, ns, t in ways}
boxes = []


def block(role, x, y, h, sx, sy, sz, yaw=0, pitch=0):
    if min(sx, sy, sz) <= 0:
        raise ValueError((role, sx, sy, sz))
    boxes.append([role, *[round(v, 5) for v in (x, y, h, sx, sy, sz, yaw, pitch)]])


def strip(role, a, b, width, depth=0.12, join=0.04, lift=0):
    x, y, h = a
    u, v, k = b
    dv = hypot(u - x, v - y)
    if dv < 0.03:
        return
    alpha = atan2(k - h, dv)
    block(
        role,
        (x + u) / 2,
        (y + v) / 2,
        (h + k) / 2 - depth / (2 * cos(alpha)) + lift,
        dist(a, b) + join,
        width,
        depth,
        atan2(v - y, u - x),
        alpha,
    )


def tracks(role, path, width, depth=0.12, join=0.04, lift=0):
    for a, b in segments(path):
        strip(role, a, b, width, depth, join, lift)


def dash(path):
    line = LineString(path)
    for i in range(0, int(line.length) - 2, 12):
        strip(
            'paint', line.interpolate(i).coords[0], line.interpolate(i + 3).coords[0], 0.14, 0.015, 0, 0.009
        )


def route(path, level):
    if level == 'lower':
        out = []
        for (x, y), (u, v) in segments(path):
            out.append((x, y))
            z = [k for k in (*range(-200, -59, 10), *range(60, 201, 10)) if min(x, u) < k < max(x, u)]
            for k in sorted(z, reverse=x > u):
                out.append((k, y + (v - y) * (k - x) / (u - x)))
        out.append(path[-1])
        return [(x, y, top(x)) for x, y in out]
    return [(x, y, H) for x, y in path]


roads = []


def road(label, path, width, n, kind, oneway=True, osm=None):
    if len(path) < 2:
        raise ValueError(label)
    roads.append(dict(id=label, p=path, width=width, n=n, kind=kind, one=oneway, osm=osm or []))


def avenues():
    ids = [
        [53765652, 53765670, 49926820, 1350620031, 49926810],
        [41424016, 1350620030, 49926821, 49926797, 83802946],
        [161298997, 41424010, 41424009],
        [166628577, 41424008, 41424011],
    ]
    for i, seq in enumerate(ids):
        # Clip both ends at the test boundary, keeping every actual interior node.
        whole = LineString(series(seq)).intersection(box(-368, -291, 368, 291))
        coords = list(whole.coords)
        if dist(coords[-1], coords[-2]) < 0.15:
            coords.pop(-2)
        path = route(coords, 'lower' if i < 2 else 'upper')
        road(['T+', 'T-', 'M+', 'M-'][i], path, 14.4, 4, 'avenue', True, seq)
        a, b = path[-2:]
        approach = min(21, dist(a, b) - 2.5)
        assert approach >= 15
        d = norm((b[0] - a[0], b[1] - a[1]))
        start = (b[0] - approach * d[0], b[1] - approach * d[1], H)
        path.insert(-1, start)
        roads[-1]['turnLimit'] = start
        roads[-1]['turnSign'] = [start[0] + d[1] * 9, start[1] - d[0] * 9, atan2(-d[1], -d[0])]
    for pair in [(0, 1), (1, 0), (2, 3), (3, 2)]:
        l, r = [roads[i] for i in pair]
        a = l['p'][-1]
        b = r['p'][0]
        ux, uy = tangent(l['p'], len(l['p']) - 1)
        vx, vy = tangent(r['p'], 0)
        # Border turning pockets are specific to the closed test course.
        pts = []
        for j in range(21):
            t = j / 20
            v = 1 - t
            u = t * t * (3 - 2 * t)
            x = a[0] + (b[0] - a[0]) * u + 3 * t * v * (v * ux - t * vx) * 19
            y = a[1] + (b[1] - a[1]) * u + 3 * t * v * (v * uy - t * vy) * 19
            pts.append((x, y, H))
        road('U' + l['id'], pts, 7.6, 2, 'return')
    groups = [
        [41424019],
        [80705114],
        [41424024],
        [80705119],
        [80705134],
        [41424022, 718106713, 718106714],
        [80705125],
        [41424023],
        [80705140],
        [80705110],
        [41424025],
        [101060827],
        [101060839],
        [109972171],
        [348214192],
        [442388363],
        [442388364],
        [692932326],
        [853698310],
    ]
    for seq in groups:
        ns, t = byid[str(seq[0])]
        one = t.get('oneway') == 'yes'
        n = int(t.get('lanes', 1 if one else 2))
        w = 5.1 if n == 1 else 3.45 * n
        road('R' + str(seq[0]), route(series(seq), 'upper'), w, n, 'link', one, seq)


def pavement():
    block('subbase', 0, 0, -1.7, W * 2, L * 2, 2.4)
    for a, b in [(-L, -21.4), (26.5, L)]:
        block('grass', 0, (a + b) / 2, H - 4.1, 2 * W, b - a, 7.8)
    block('grass', -314, 2.55, H - 4.1, 232, 48, 7.8)
    block('grass', 314, 2.55, H - 4.1, 232, 48, 7.8)
    xs = [-200, -199, *range(-190, -59, 10), 60, *range(70, 191, 10), 199, 200]
    # One continuous lower deck avoids intersecting collision faces in adjacent directions.
    sub = [(x, 2.55, top(x)) for x in xs]
    tracks('asphalt', sub, 47.91, 0.56, 0.05)
    for y in [-21.55, 26.65]:
        block('concrete', 0, y, 3.35, 396, 0.5, 7.2)
        for start, end in [(-198, -50.5), (-46, -17.5), (17.5, 40.5), (45.2, 198)]:
            block('rail', (start + end) / 2, y, H + 0.19, end - start, 0.38, 0.84)
        tracks('walk', [(x, y + (-1 if y > 0 else 1) * 1.95, top(x)) for x in xs], 3.2, 0.22, 0.07, 0.14)
    for k, item in enumerate(roads):
        path = item['p']
        w = item['width']
        if k < 2:
            for a, b in segments(path):
                if abs(a[0] + b[0]) >= 400:
                    strip('asphalt', a, b, w + 1, 0.32, 2.1)
        elif k < 4:
            for a, b in segments(path):
                middle = abs(a[1] + b[1]) * 0.5
                strip('asphalt', a, b, w + 1, 0.75 if middle < 55 else 0.32, 1.3)
        else:
            tracks('return' if item['kind'] == 'return' else 'asphalt', path, w + 0.22, 0.31, 1.9, -0.006)
        if k < 4:
            for side in (-1, 1):
                tracks('paint', offset(path, side * 7.07), 0.13, 0.016, 0.03, 0.008)
            for lane in (-1, 0, 1):
                dash(offset(path, lane * 3.6))
        if item['kind'] == 'link' and not item['one']:
            tracks('paint', path, 0.12, 0.02, 0.02, 0.002)
    block('concrete', 0, 2.55, H - 1.08, 33, 49, 0.78)
    block('curb', 0, 2.55, H - 0.21, 4, 50, 0.6)
    for x in (-16.45, 16.45, -1.18, 1.18):
        block('rail', x, 2.55, H + 0.38, 0.36, 44, 1.12)
    for x in (-15, 0, 15):
        for y in (-20.7, 25.9):
            block('concrete', x, y, 2.96, 2.4, 1.0, 6.1)
    for x in (-48.2, 42.85):
        block('walk', x, 2.55, H - 0.38, 3.6, 49, 0.8)
        for k in (-1, 1):
            block('rail', x + 1.76 * k, 2.55, H + 0.53, 0.13, 49, 1.12)
    for x in (-W + 0.5, W - 0.5):
        block('rail', x, 0, H + 1, 0.7, L * 2, 2.5)
    for y in (-L + 0.5, L - 0.5):
        block('rail', 0, y, H + 1, W * 2, 0.7, 2.5)


def by_x(path, x):
    for (a, b, _), (c, d, _) in segments(path):
        if min(a, c) <= x <= max(a, c) and abs(c - a) > 1e-4:
            return b + (x - a) * (d - b) / (c - a)
    raise ValueError(x)


def median():
    xs = [-203, *range(-200, -59, 10), 0, *range(60, 201, 10), 203]
    section = []
    for x in xs:
        lows = by_x(roads[0]['p'], x)
        highs = by_x(roads[1]['p'], x)
        section.append((x, (lows + highs) / 2, top(x)))
    tracks('curb', section, 0.62, 0.34, 0.15, 0.26)
    tracks('rail', section, 0.26, 0.26, 0.12, 0.87)
    for x in range(-200, 201, 8):
        y = (by_x(roads[0]['p'], x) + by_x(roads[1]['p'], x)) / 2
        block('pole', x, y, top(x) + 0.43, 0.14, 0.14, 0.54)


def crossings(walks, crossings_osm):
    for cross in crossings_osm:
        x, y = cross['x'], cross['y']
        n0 = int(cross['width'] * 0.5 / 0.81)
        for n in range(-n0, n0 + 1):
            block('paint', x, y + n * 0.81, H + 0.012, 3.1, 0.42, 0.018)
    for way in walks:
        if way['id'].startswith(('WIn', 'WOut', 'WFork')):
            tracks('walk', way['p'], 2.34, 0.21, 0.17, -0.017)
    for x in range(-342, 355, 38):
        if abs(x) < 32 or x in (228, 304):
            continue
        z = top(x)
        for side in [-1, 1]:
            y = 2.55 + side * 23.67
            if abs(x) >= 200:
                sign = 0 if side < 0 else 1
                path = roads[sign]['p']
                y = by_x(path, x) + side * 10.15
            foot = z + (0.1 if abs(x) < 200 else -0.25)
            block('streetlight', x, y, foot + 4.25, 2.1 if abs(x) < 200 else 3.8, 0.47, 8.5, pi / 2)
    for y in [-264, -219, -174, -129, -84, -38, 0, 39, 86, 131, 176, 213]:
        x = min(roads[2]['p'], key=lambda t: abs(t[1] - y))[0] - 8.9
        block('streetlight', x, y, H + 4.05, 2.36, 0.47, 8.5, 0)

    def sign(role, x, y, z, facing):
        block('pole', x - 0.09 * cos(facing), y - 0.09 * sin(facing), z + 1.23, 0.085, 0.085, 3.04, facing)
        block(role, x, y, z + 2.52, 0.012, 1.03, 1.03, facing)

    for q in (-1, 1):
        for v in (85, 255):
            x = -q * v
            road = roads[0 if q > 0 else 1]
            y = by_x(road['p'], x) - q * 8.9
            sign('speed60', x, y, top(x), pi if q > 0 else 0)
    for x, y in [(17.7, -110), (-17.7, 87)]:
        sign('speed60', x, y, H, -pi / 2 if x > 0 else pi / 2)
    for x, y in [(-143, -55.95), (136, -39.55), (-149, 39.05), (134, 36.57)]:
        sign('speed30', x, y, H, pi)
    for r in roads[:4]:
        x, y, f = r['turnSign']
        sign('speed20', x, y, H, f)
    for c in crossings_osm:
        x, y, w = c['x'], c['y'], c['width']
        edge = 1 if x > 0 else -1
        for side in (-1, 1):
            sign('crossing', x + edge * 2.35, y + side * (w / 2 + 1.1), H, pi if side < 0 else 0)
    for y in (-108, -122, -136):
        block('stop', -24.65, y, H + 1.04, 4.06, 1.158, 2.387, pi / 2)
        block('trash', -24.48, y - 2.61, H + 0.28, 0.43, 0.42, 0.838)
    x, y = local('3987510516')
    block('fountain', x, y, H + 0.22, 5.25, 5.25, 1.02)


def surround():
    shapes = box(-415, -342, 415, 342)
    avoid = unary_union([LineString(r['p']).buffer(r['width'] / 2 + 0.4) for r in roads])
    buildings = []
    paths = []
    for key, ns, t in ways:
        if len(ns) < 2:
            continue
        pts = [local(k) for k in ns]
        if t.get('highway') in ('service', 'residential', 'unclassified', 'footway', 'pedestrian', 'path'):
            if t.get('bridge') or t.get('layer') == '-1' or t.get('area') == 'yes':
                continue
            driveway = t.get('highway') in ('service', 'residential', 'unclassified')
            line = LineString(pts).intersection(shapes)
            if line.is_empty:
                continue
            line = line.difference(box(-199, -22, 199, 27)).difference(avoid)
            for a in parts(line):
                if a.geom_type != 'LineString' or a.length < (9 if driveway else 22):
                    continue
                if not driveway and a.distance(Point(0, 0)) > 265:
                    continue
                p = [(x, y, H - 0.046 if driveway else H - 0.066) for x, y in a.simplify(1.7).coords]
                tracks('local' if driveway else 'walk', p, 5.3 if driveway else 2.15, 0.22, 0.15)
                paths.append((key, p, driveway))
        if t.get('garden:type') == 'flowerbed' and shapes.contains(Point(pts[0])):
            flower = Polygon(pts).buffer(0).minimum_rotated_rectangle
            if flower.area > 5 and not flower.intersects(avoid):
                a, b, c = list(flower.exterior.coords)[:3]
                block(
                    'garden',
                    (a[0] + c[0]) / 2,
                    (a[1] + c[1]) / 2,
                    H - 0.075,
                    0.84 * dist(a, b),
                    0.84 * dist(b, c),
                    0.14,
                    atan2(b[1] - a[1], b[0] - a[0]),
                )
        if (
            t.get('amenity') == 'bench'
            and len(pts) > 1
            and shapes.contains(Point(pts[0]))
            and -395 < pts[0][0] < -70
            and -170 < pts[0][1] < -74
        ):
            bench = LineString(pts)
            if not bench.intersects(avoid) and bench.length >= 1.15:
                count = max(1, round(bench.length / 2.1))
                for i in range(count):
                    a, b = [bench.interpolate((i + j) * bench.length / count) for j in (0, 1)]
                    block(
                        'bench',
                        (a.x + b.x) * 0.5,
                        (a.y + b.y) * 0.5,
                        H + 0.108,
                        bench.length / count - 0.07,
                        0.42,
                        0.46,
                        atan2(b.y - a.y, b.x - a.x),
                    )
        if t.get('amenity') == 'parking' and len(pts) >= 4:
            area = Polygon(pts).buffer(0).intersection(shapes)
            if area.area > 120:
                pad = area.minimum_rotated_rectangle
                a, b, c = list(pad.exterior.coords)[:3]
                span, depth = dist(a, b), dist(b, c)
                angle = atan2(b[1] - a[1], b[0] - a[0])
                if depth > span:
                    span, depth = depth, span
                    angle += pi / 2
                cx, cy = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
                if area.area / pad.area > 0.62 and depth > 5 and not pad.intersects(avoid):
                    block('parking', cx, cy, H - 0.185, span, depth, 0.2, angle)
                    for k in range(1, int(span / 2.7)):
                        x = cx + cos(angle) * (2.7 * k - span * 0.5) - sin(angle) * (depth * 0.5 - 2.6)
                        y = cy + sin(angle) * (2.7 * k - span * 0.5) + cos(angle) * (depth * 0.5 - 2.6)
                        block('paint', x, y, H - 0.083, 0.11, 4.6, 0.01, angle)
        if not t.get('building') or len(pts) < 4:
            continue
        if key == '809272940':
            buildings.append(dict(osm=key, name=t['name'], floors=1, boxes=12))
            for j in range(12):
                span = (j + 1) * 2.12
                block(
                    'steps',
                    -174 + j * 0.93,
                    -138 - j * 0.91,
                    H - 0.08 + 0.16 * j,
                    span * 1.72,
                    1.52,
                    0.38 + 0.32 * j,
                    0.805,
                )
            continue
        if key == '809272927':
            block('roof', -30, -122, H + 4.4, 9, 77, 0.53)
            for x in (-33, -27):
                for y in range(-158, -81, 12):
                    block('pole', x, y, H + 2, 0.26, 0.26, 4.4)
            buildings.append(dict(osm=key, name='Остановка', floors=1, boxes=15))
            continue
        p = Polygon(pts).buffer(0).intersection(shapes)
        if p.area < 48:
            continue
        p = p.difference(avoid.buffer(1))
        if p.area < 48:
            continue
        levels = t.get('building:levels', '2' if t.get('building') in ('school', 'kindergarten') else '1')
        try:
            levels = max(1, min(30, int(levels)))
        except ValueError:
            levels = 2
        height = levels * 3.05 + 1.2
        name = t.get('name', '')
        role = (
            'facade'
            if levels >= 5
            else 'retail'
            if t['building'] == 'retail' or name == 'Палитра'
            else 'house'
        )
        made = 0

        def put(q, depth=0):
            nonlocal made
            if q.area < 24:
                return
            corners = list(q.minimum_rotated_rectangle.exterior.coords)
            if depth < 4 and q.area / q.minimum_rotated_rectangle.area < 0.81 and q.area > 200:
                ax, ay, bx, by = q.bounds
                if bx - ax > by - ay:
                    c = (ax + bx) / 2
                    slabs = [box(ax - 1, ay - 1, c, by + 1), box(c, ay - 1, bx + 1, by + 1)]
                else:
                    c = (ay + by) / 2
                    slabs = [box(ax - 1, ay - 1, bx + 1, c), box(ax - 1, c, bx + 1, by + 1)]
                for piece in slabs:
                    for part in parts(q.intersection(piece)):
                        if part.area > 25:
                            put(part, depth + 1)
                return
            a, b, c = corners[:3]
            angle = atan2(b[1] - a[1], b[0] - a[0])
            w, l = dist(a, b), dist(b, c)
            x, y = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
            if min(w, l) < 1 or avoid.intersects(q.minimum_rotated_rectangle):
                return
            made += 1
            block(role, x, y, H + height / 2 - 0.14, w, l, height + 0.34, angle)
            block('roof', x, y, H + height + 0.18, w + 0.25, l + 0.25, 0.38, angle)
            if levels >= 2 and max(l, w) > 12 or role == 'retail' and max(l, w) > 14:
                if l > w:
                    w, l = l, w
                    angle += pi / 2
                sign = -1 if -x * sin(angle) + y * cos(angle) > 0 else 1
                cx = x - sin(angle) * sign * (l / 2 + 0.03)
                cy = y + cos(angle) * sign * (l / 2 + 0.03)
                for k in range(levels):
                    block('window', cx, cy, H + 2.55 + 3.05 * k, w - 0.8, 0.12, 1.34, angle)
                for k in range(1, round(w / 6)):
                    t = -w / 2 + w * k / round(w / 6)
                    block(
                        role,
                        cx + t * cos(angle),
                        cy + t * sin(angle),
                        H + height / 2,
                        0.83,
                        0.3,
                        height,
                        angle,
                    )

        for q in parts(p):
            if q.area >= 48:
                put(q)
        if made:
            buildings.append(dict(osm=key, name=name, floors=levels, boxes=made))
    block('walk', -145, -121, H - 0.22, 180, 81, 0.24)
    block('walk', -308, -119, H - 0.218, 146, 83, 0.24)
    block('walk', -124, 123, H - 0.195, 98, 63, 0.18)
    tree_sources = []
    for node, (_, _, tags) in nodes.items():
        if tags.get('natural') == 'tree':
            tree_sources.append((node, *local(node)))
    for ident, ns, t in ways:
        if t.get('natural') != 'tree_row':
            continue
        row = LineString([local(i) for i in ns]).intersection(shapes)
        if row.length < 4:
            continue
        for k in range(0, int(row.length), 10):
            coord = row.interpolate(k)
            tree_sources.append((ident, coord.x, coord.y))
    exclusion = unary_union(
        [avoid, box(-201, -28, 201, 32)]
        + [
            Polygon(
                [
                    (
                        x + i * w * 0.5 * cos(a) - j * l * 0.5 * sin(a),
                        y + i * w * 0.5 * sin(a) + j * l * 0.5 * cos(a),
                    )
                    for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
                ]
            )
            for kind, x, y, _, w, l, _, a, _ in boxes
            if kind in ('retail', 'facade', 'house', 'steps')
        ]
        + [LineString(p).buffer(2.65 if car else 0.95) for _, p, car in paths]
    )
    trees = []
    for key, x, y in tree_sources:
        if abs(x) > 410 or abs(y) > 340:
            continue
        if 62 < x < 84 and 55 < y < 82:
            continue
        p = Point(x, y)
        if (
            avoid.distance(p) < 6.2
            or exclusion.distance(p) < 2.9
            or any(hypot(a - x, b - y) < 6 for a, b in trees)
        ):
            continue
        trees.append((x, y))
        size = 0.76 + 0.31 * (0.5 + 0.5 * math.sin(x + y))
        if len(trees) % 4 == 0 and avoid.distance(p) > 7.8:
            block('canopy', x, y, H - 0.28 + 5.33 * size, 12.35 * size, 12.20 * size, 10.66 * size, x % pi)
        else:
            block('tree', x, y, H - 0.28 + 3.335 * size, 7.64 * size, 8.24 * size, 6.67 * size, x % pi)
    greens = 0
    for kind, x, y, h, sx, sy, sz, a, _ in list(boxes):
        if kind != 'garden' or sx * sy < 14:
            continue
        n = min(6, ceil(max(sx, sy) / 3))
        for t in range(n):
            pos = (t + 0.5) / n - 0.5
            v = pos * sx if sx > sy else 0
            u = pos * sy if sy >= sx else 0
            px = x + v * cos(a) - u * sin(a)
            py = y + u * cos(a) + v * sin(a)
            if exclusion.distance(Point(px, py)) < 1.6:
                continue
            block('shrub', px, py, H + 0.36, 2.24, 2.4, 1.23, (px + py) % pi)
            greens += 1
    return buildings, paths


def build():
    boxes.clear()
    roads.clear()
    avenues()
    pavement()
    median()
    walks, crossings_osm = walkways(local, top, H)
    crossings(walks, crossings_osm)
    buildings, paths = surround()
    starts = []
    for label, ident, s, d in [
        ('Проспект Хасана Туфана', 'T+', 233, -1.8),
        ('Проспект Мира', 'M-', 166, 1.8),
        ('Площадь Азатлык', 'R80705114', 67, 1.725),
    ]:
        path = offset(next(r for r in roads if r['id'] == ident)['p'], d)
        line = LineString(path)
        p = line.interpolate(s)
        q = line.interpolate(s + 3)
        yaw = math.degrees(atan2(q.x - p.x, q.y - p.y))
        z = top(p.x) if ident == 'T+' else H
        slope = math.degrees(math.atan2(top(q.x) - z, 3)) if ident == 'T+' else 0
        starts.append(dict(title=label, road=ident, pose=[p.x, p.y, z, yaw], pitch=slope))
    spawn = starts[0]['pose']
    world = dict(
        origin=SHIFT,
        extents=[W, L],
        spawn=spawn,
        starts=starts,
        boxes=boxes,
        roads=roads,
        walks=walks,
        crossings=crossings_osm,
        terrain=FIT,
        buildings=buildings,
        paths=paths,
        source='© OpenStreetMap contributors, ODbL 1.0',
    )
    return world
