"""Junction mouths, landscaping and metric surface mapping for the custom district."""

from avenues import *
from math import floor, tan, acos
from shapely import STRtree, orient_polygons, constrained_delaunay_triangles, prepare, set_precision
from shapely.geometry import GeometryCollection
from shapely.ops import substring
from random import Random


def normal(p, d, w):
    return p[0] - d[1] * w, p[1] + d[0] * w


def approach(leg):
    code, ident, pt, d, w, ni, no = leg
    return (normal(pt, d, -w - 0.29), normal(pt, d, w + 0.29), d)


def fillet(p, q, u, v):
    delta = (q[0] - p[0], q[1] - p[1])
    det = u[0] * v[1] - u[1] * v[0]
    if abs(det) > 0.035:
        s = (delta[0] * v[1] - delta[1] * v[0]) / det
        t = (u[0] * delta[1] - u[1] * delta[0]) / det
        if det < 0 and 0.3 < s < 95 and 0.3 < t < 95:
            ang = acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1])))
            r = min(13.0, s / tan(ang * 0.5), t / tan(ang * 0.5))
            l = r * tan(ang * 0.5)
            ctrl = 4 / 3 * r * tan(ang * 0.25)
            x = add(p, u, s - l)
            y = add(q, v, l - t)
            return [p, *bezier(x, add(x, u, ctrl), add(y, v, -ctrl), y, 9), q]
    return [
        p,
        *bezier(p, add(p, u, min(4.5, dist(p, q) * 0.24)), add(q, v, -min(4.5, dist(p, q) * 0.24)), q, 6)[
            1:-1
        ],
        q,
    ]


def mouth(node):
    x, y, z = node['loc']
    order = sorted(node['arms'], key=lambda t: atan2(t[2][1] - y, t[2][0] - x))
    arms = [approach(a) for a in order]
    contour = []
    for (_, p, u), (q, _, v) in zip(arms, arms[1:] + arms[:1]):
        contour.extend(fillet(p, q, (-u[0], -u[1]), v))
    return Polygon(contour).buffer(0).simplify(0.035)


def flat_rect(b):
    tag, x, y, z, l, w, d, a, p = b
    u, v = cos(a) * l * 0.5, sin(a) * l * 0.5
    i, j = -sin(a) * w * 0.5, cos(a) * w * 0.5
    return Polygon(
        [(x - u - i, y - v - j), (x + u - i, y + v - j), (x + u + i, y + v + j), (x - u + i, y - v + j)]
    )


def flat_slabs(p, step, top):
    for g in parts(p):
        if g.geom_type != 'Polygon' or g.area < 0.42:
            continue
        x0, y0, x1, y1 = g.bounds
        reverse = x1 - x0 < y1 - y0
        if reverse:
            x0, y0, x1, y1 = y0, x0, y1, x1
        n = ceil((y1 - y0) / step)
        height = (y1 - y0) / n
        for j in range(n):
            y = y0 + (j + 0.5) * height
            ymin, ymax = y - height * 0.5 - 0.006, y + height * 0.5 + 0.006
            cut = (
                box(ymin, x0 - 0.05, ymax, x1 + 0.05) if reverse else box(x0 - 0.05, ymin, x1 + 0.05, ymax)
            )
            for q in parts(g.intersection(cut)):
                if q.geom_type != 'Polygon' or q.area < 0.0005:
                    continue
                l, m, r, t = q.bounds
                block('asphalt', (l + r) / 2, (m + t) / 2, top - 0.175, r - l + 0.04, t - m + 0.04, 0.35)


def pads(scene, pair, meta):
    import bends

    strokes = defaultdict(list)
    for a, b, i, j, w, path, n in bends.paths(pair, meta):
        if any(abs(q[2] - H) > 0.01 for q in path):
            continue
        line = LineString([q[:2] for q in path]).simplify(0.039)
        strokes[n].append(line.buffer(1.69, quad_segs=3, cap_style='flat'))
    base = [
        flat_rect(b)
        for b in boxes
        if b[0] == 'asphalt' and abs(b[8]) < 0.00001 and abs(b[3] + b[6] / 2 - H) < 0.015
    ]
    idx = STRtree(base)
    ctrl = {v['node']: v['code'] for v in scene['lamps']}
    major = []
    minor = []
    start = len(boxes)
    for node in scene['nodes']:
        x, y, h = node['loc']
        if abs(h - H) > 0.01 or any(abs(q[2][2] - H) > 0.01 for q in node['arms']):
            continue
        code = next((ctrl[q[1]] for q in node['arms'] if q[1] in ctrl), None)
        if not code and len(node['arms']) < 3 and len(set(q[0] for q in node['arms'])) == 1:
            continue
        mask = mouth(node)
        strokes_here = [s for arm in node['arms'] for s in strokes[arm[1]]]
        poly = (
            unary_union([mask, *strokes_here])
            .buffer(0.98, quad_segs=4)
            .buffer(-0.98, quad_segs=4)
            .simplify(0.047)
        )
        if poly.is_empty or not poly.is_valid:
            continue
        if code:
            if len(node['arms']) == 2:
                poly = unary_union(
                    [
                        poly,
                        *[
                            LineString([arm[2][:2], (x, y)]).buffer(arm[4] + 0.35, quad_segs=7)
                            for arm in node['arms']
                        ],
                    ]
                )
            assert poly.contains(Point(x, y)) and poly.area > 0.26 * (2 * RAD[code]) ** 2, (code, poly.area)
            major.append(poly)
            node['intersection'] = code
            node['area_m2'] = round(poly.area, 2)
            flat_slabs(poly, 0.93, H - 0.009)
        else:
            surface = unary_union([base[i] for i in idx.query(poly)])
            extra = poly.difference(surface.buffer(-0.084))
            if extra.area > 0.28:
                minor.append(poly)
                flat_slabs(extra.buffer(0.16), 0.92, H - 0.009)
    assert len(major) == len(STOP)
    scene['fillBlocks'] = [start, len(boxes)]
    scene['junctionsDetailed'] = len(major) + len(minor)
    scene['pavedIntersectionArea'] = round(sum(g.area for g in major))
    scene['junctionContours'] = [
        list(p.exterior.coords) for g in major + minor for p in parts(g) if p.geom_type == 'Polygon'
    ]
    print('Junction pads', len(major), len(minor), scene['pavedIntersectionArea'], 'm2')


def ribbon(a, tag, p, q, width, z=0.0, scale=1.8, start=0.0):
    x, y, h = p
    u, v, k = q
    length = hypot(u - x, v - y)
    if length < 0.001:
        return
    i, j = (v - y) * width * 0.5 / length, (x - u) * width * 0.5 / length
    l = (start / scale) % 1
    r = l + length / scale
    w = width / scale
    a.quad(
        (tag, ((l, w), (r, w), (l, 0), (r, 0))),
        (x + i, y + j, h + z),
        (u + i, v + j, k + z),
        (x - i, y - j, h + z),
        (u - i, v - j, k + z),
    )


def cover_box(a, b, tag, up, density):
    role, x, y, z, l, w, h, yaw, pitch = b
    c, s = cos(yaw), sin(yaw)
    dz = sin(pitch) * 0.5 * h
    x -= c * dz
    y -= s * dz
    o = z + 0.5 * h * cos(pitch) + up
    u = cos(pitch)
    v = sin(pitch)

    def f(r, d):
        return (x + r * c * u - d * s, y + r * s * u + d * c, o + r * v)

    nx = ceil(l / density)
    ny = ceil(w / density)
    for i in range(nx):
        l0 = l * (i / nx - 0.5)
        l1 = l * ((i + 1) / nx - 0.5)
        for j in range(ny):
            w0 = w * (j / ny - 0.5)
            w1 = w * ((j + 1) / ny - 0.5)
            if tag == '@path':
                ribbon(a, tag, f(l0, (w0 + w1) / 2), f(l1, (w0 + w1) / 2), w1 - w0, 0, 10.43, l0)
            else:
                a.quad(tag, f(l0, w0), f(l1, w0), f(l0, w1), f(l1, w1))


def pave(a, pl, z, tag):
    for g in parts(pl):
        if g.geom_type != 'Polygon' or g.area < 0.0003:
            continue
        for t in constrained_delaunay_triangles(g).geoms:
            if t.area < 0.00001:
                continue
            q, r, s = [(x, y, z) for x, y in list(orient_polygons(t).exterior.coords)[:3]]
            a.quad(tag, q, r, s, s)


def grout(a, p, q, z0, z1, t):
    length = dist(p, q)
    uv = (
        (t % 1, (z1 - z0) / 1.8),
        (t % 1 + length / 1.8, (z1 - z0) / 1.8),
        (t % 1, 0),
        (t % 1 + length / 1.8, 0),
    )
    a.quad(('@kerb', uv), (*p, z0), (*q, z0), (*p, z1), (*q, z1))


def grate(a, x, y, theta):
    def part(tag, l, w, depth, b, h):
        a.flat(
            tag,
            x + cos(theta) * l - sin(theta) * w,
            y + sin(theta) * l + cos(theta) * w,
            H + depth,
            b,
            h,
            theta,
        )

    part('storm', 0, 0, 0.019, 0.88, 0.4)
    part('rubber', 0, 0, 0.021, 0.78, 0.32)
    for k in range(-4, 5):
        part('basalt', 0.081 * k, 0, 0.024, 0.038, 0.325)
    part('granite', 0, 0.015, 0.025, 0.78, 0.022)


def banks(a, scene, land):
    gaps = []
    grades = []
    for _, path, car in scene['paths']:
        if not car:
            continue
        for pt in path[0], path[-1]:
            if abs(pt[2] - H) < 0.17:
                gaps.append(Point(pt).buffer(3.88, quad_segs=3))
    for k, ns, t in ways:
        if t.get('railway') == 'tram' and len(ns) > 1:
            gaps.append(LineString([local(i) for i in ns]).buffer(2.42, quad_segs=2))
    for path in scene['walks']:
        gaps.append(LineString(path['p']).buffer(1.87, quad_segs=2))
    for k in scene['crossings']:
        gaps.append(Point(k['x'], k['y']).buffer(k['width'] * 0.52 + 2.0))
    for k in scene['lamps']:
        x, y, h = k['point']
        u, v = k['dir']
        dx, dy = -v * k['width'], u * k['width']
        gaps.append(
            LineString([(x + 2 * u + dx, y + 2 * v + dy), (x + 2 * u - dx, y + 2 * v - dy)]).buffer(
                2.06, quad_segs=3
            )
        )
    for r in scene['roads']:
        for p, q in segments(r['p']):
            if min(p[2], q[2]) < H - 0.015 and max(p[2], q[2]) > H - 0.5:
                grades.append(
                    LineString([p, q]).buffer((r['width'] + r.get('median', 0)) * 0.5 + 1, quad_segs=2)
                )
    if scene.get('parkingEssen'):
        gaps.append(Polygon(scene['parkingEssen']['outline']).buffer(0.8))
    for p in scene.get('lotMouths', []):
        gaps.append(Polygon(p).buffer(1.62))
    gaps.extend(grades)
    gate = STRtree(gaps)
    meters = 0.0
    drains = 0
    depressed = 0
    for polygon in parts(orient_polygons(land)):
        if polygon.geom_type != 'Polygon' or polygon.area < 10:
            continue
        for outline in [polygon.exterior, *polygon.interiors]:
            if outline.length < 15:
                continue
            center = [(*p[:2], H) for p in split(list(outline.simplify(0.11).coords), 3.7)]
            if len(center) < 4:
                continue
            inner = offset(center, -0.032)
            outer = offset(center, 0.164)
            skirt = offset(center, 1.22)
            station = 0.0
            nextGrate = 31.0

            def mapped(tag, p, q, v, w, z0, z1, t, length, wd):
                face = tag
                if tag == '@kerb':
                    uv = ((t % 1, wd), (t % 1 + length / 1.8, wd), (t % 1, 0), (t % 1 + length / 1.8, 0))
                    face = (tag, uv)
                a.quad(face, (*p[:2], z0), (*q[:2], z0), (*v[:2], z1), (*w[:2], z1))

            for m, (p, q) in enumerate(segments(center)):
                length = dist(p, q)
                if length < 0.03:
                    continue
                station += length
                mid = Point((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                crossing = len(gate.query(mid, predicate='dwithin', distance=0.5)) > 0
                t = station / 1.8
                i, j = inner[m][:2], inner[m + 1][:2]
                u, v = outer[m][:2], outer[m + 1][:2]
                if crossing:
                    mapped('@asphalt', u, v, i, j, H - 0.059, H + 0.009, t, length, 0.25)
                    depressed += 1
                    continue
                top = H + 0.134
                grout(a, j, i, H - 0.082, top, t)
                mapped('@kerb', u, v, i, j, top - 0.009, top, t, length, 0.1088)
                mapped('@turf', skirt[m], skirt[m + 1], u, v, H - 0.08, top - 0.019, t, length, 0.66)
                for r in (0.0, 0.5) if length > 2.25 else (0.0,):
                    aa = add(u, add(v, u, -1), r)
                    bb = add(i, add(j, i, -1), r)
                    a.line('basalt', (*aa, top + 0.001), (*bb, top + 0.009), 0.014)
                meters += length
                if station > nextGrate and length > 1.3:
                    yaw = atan2(q[1] - p[1], q[0] - p[0])
                    grate(a, mid.x - 0.27 * sin(yaw), mid.y + 0.27 * cos(yaw), yaw)
                    nextGrate = station + 56
                    drains += 1
    scene['curbRuns'] = {'raisedMeters': round(meters), 'loweredSegments': depressed, 'drains': drains}


def carriageways(a, scene):
    start, stop = scene['fillBlocks']
    base = []
    total = 0
    for i, b in enumerate(boxes):
        role, x, y, z, l, w, d, t, p = b
        if role == 'grass':
            cover_box(a, b, '@turf', 0.014, 32.0)
        elif role == 'walk':
            cover_box(a, b, '@path', 0.008, 28.0)
        elif role == 'local':
            cover_box(a, b, '@asphalt', 0.008, 23.0)
        elif role in ('asphalt', 'return'):
            if start <= i < stop:
                continue
            if abs(p) < 0.00001 and abs(z + d * 0.5 - H) < 0.015:
                base.append(flat_rect(b))
            else:
                cover_box(a, b, '@asphalt', 0.009, 24)
        elif role == 'parking' and l > 1.0:
            cover_box(a, b, '@repair', 0.006, 28.0)
    base.extend(Polygon(q) for q in scene['junctionContours'])
    core = unary_union([set_precision(p.buffer(0), 0.005) for p in base])
    shape = set_precision(
        core.buffer(0.145, quad_segs=2).buffer(-0.103, quad_segs=2).simplify(0.056), 0.005
    )
    quiet = [
        LineString(r['p']).buffer(
            (r['width'] + r.get('median', 0)) * 0.5 + 0.356, quad_segs=5, cap_style='flat'
        )
        for r in scene['roads']
        if r['kind'] == 'access'
        or r['id'] in ('Yfront', 'Ybay', 'PolySide', 'MosFront', 'Kamal', 'MiraWest', 'MiraEast')
    ]
    keep = [
        LineString(r['p']).buffer((r['width'] + r.get('median', 0)) * 0.5 + 0.386, quad_segs=5)
        for r in scene['roads']
        if r['kind'] in ('avenue', 'belt', 'ring')
    ]
    mask = unary_union(quiet).buffer(0.31).buffer(-0.27).difference(unary_union(keep))
    if scene.get('parkingEssen'):
        mask = mask.union(Polygon(scene['parkingEssen']['outline']))
    mask = set_precision(mask.simplify(0.053), 0.005)
    prepare(mask)
    for piece in parts(shape):
        if piece.area < 0.2:
            continue
        x0, y0, x1, y1 = piece.bounds
        for x in range(floor(x0 / 64) * 64, ceil(x1 / 64) * 64, 64):
            column = piece.intersection(box(x, y0 - 1, x + 64, y1 + 1))
            if column.is_empty:
                continue
            prepare(column)
            for y in range(floor(y0 / 64) * 64, ceil(y1 / 64) * 64, 64):
                tile = box(x, y, x + 64, y + 64)
                if not column.intersects(tile):
                    continue
                panel = column.intersection(tile)
                if mask.intersects(tile):
                    pave(a, panel.difference(mask), H + 0.009, '@asphalt')
                    pave(a, panel.intersection(mask), H + 0.009, '@repair')
                else:
                    pave(a, panel, H + 0.009, '@asphalt')
                total += 1
    scene['roadCover'] = dict(flat_m2=round(shape.area), panels=total)
    banks(a, scene, shape)
    print('Finishes', scene['curbRuns'], scene['roadCover'])
