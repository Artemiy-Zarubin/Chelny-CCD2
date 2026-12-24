"""Furniture along the paired, surveyed approaches to Mira and Moskovsky."""

from avenues import *
from architecture import polygon, roundhouse
from shapely import STRtree, orient_polygons, prepare, force_2d
from math import hypot, floor
from carpet import pave

ISLANDS = {
    'MY': '166221097 166221104 192313579 192313581 192313583 192313587 192313601 192313603 192313606'.split(),
    'OY': '163690585 163690588 163690589 163690599 163690602 163690606 163690610'.split(),
}


def shape(k):
    return LineString(series([k]))


def crossing_ends(a, model, index):
    from streetscape import sign

    table = {r['id']: r for r in roads}
    records = []
    for (code, k), key in SURVEY_CROSSINGS.items():
        road = table[k]
        entry = road['ports'].get('-1') == code
        path = LineString(road['p'])
        p = path.interpolate(-1.865 if entry else 1.865)
        deviation = p.distance(shape(key))
        assert deviation < 0.25, (code, k, deviation)
        s = path.length - 1.865 if entry else 1.865
        u, v = norm(add(path.interpolate(s + 1).coords[0], path.interpolate(s - 1).coords[0], -1)[:2])
        w = road['width'] * 0.5
        theta = atan2(v, u)

        def at(d, l):
            return p.x + u * d + v * l, p.y + v * d - u * l, H

        if not entry:
            sign(index, a, 'crossing', *at(2.567, w + 1.431), theta + pi, size=0.98)
        for side in (-1, 1):
            x, y, z = at(0, side * (w + 1.145))
            if not index.free(x, y, z, 0.77):
                continue
            if not all(index.free(*at(s, side * (w + 1.145)), 0.52) for s in (-1.41, 1.41)):
                continue
            a.flat('@path', x, y, H + 0.069, 3.239, 1.633, theta)
            for i in range(-2, 3):
                x, y, z = at(i * 0.514, side * (w + 0.898))
                a.flat('wheat', x, y, H + 0.079, 0.497, 0.518, theta)
                for j in range(-2, 3):
                    a.flat(
                        'butter',
                        *at(i * 0.514 + j * 0.092, side * (w + 0.898))[:2],
                        H + 0.088,
                        0.062,
                        0.481,
                        theta,
                    )
        records.append(
            dict(
                junction=code,
                road=k,
                way=str(key),
                entry=entry,
                point=[p.x, p.y],
                yaw=theta,
                width=2 * w,
                deviation=round(deviation, 4),
            )
        )
    model['surveyCrossings'] = records


def margins(model, index):
    import bends, traffic

    pair, meta = traffic.assemble(dict(model))
    near = unary_union([Point(STOP[code][0]).buffer(265) for code in ISLANDS])
    constraint = [
        LineString(trace).buffer(2.167, quad_segs=3)
        for *_, trace, n in bends.paths(pair, meta)
        if near.intersects(LineString(trace))
    ]
    constraint.extend(b.buffer(0.05) for b in index.bodies if b.intersects(near))
    constraint.extend(
        LineString(q['trace']).buffer(0.285, quad_segs=3) for q in model['guides'] if q['code'] in ISLANDS
    )
    constraint.extend(
        LineString(q['p']).buffer(1.9, quad_segs=3)
        for q in model['walks']
        if LineString(q['p']).intersects(near)
    )
    constraint.extend(
        LineString(l).buffer(2.137, quad_segs=3) for l in model['tram'] if LineString(l).intersects(near)
    )
    for k, n, t in ways:
        if t.get('footway') != 'crossing' and t.get('highway') not in (
            'footway',
            'steps',
            'service',
            'pedestrian',
        ):
            continue
        if len(n) < 2:
            continue
        if not near.contains(Point(local(n[0]))):
            continue
        w = 2.19 if t.get('footway') == 'crossing' else 2.98 if t.get('highway') == 'service' else 1.13
        constraint.append(shape(k).buffer(w, quad_segs=3))
    return force_2d(unary_union(constraint))


def medians(a, model, index):
    avoid = margins(model, index)
    records = []
    for code, ids in ISLANDS.items():
        for key in ids:
            line = shape(key)
            assert line.is_ring and byid[key][1].get('barrier') == 'kerb'
            base = Polygon(line).buffer(0)
            clean = (
                base.difference(avoid)
                .buffer(-0.424, quad_segs=3)
                .buffer(0.379, quad_segs=3)
                .simplify(0.034)
            )
            candidates = list(parts(orient_polygons(clean)))
            if key in ('192313601', '163690606'):
                pave(a, base, H + 0.018, '@repair')
                if candidates:
                    candidates = [max(candidates, key=lambda v: v.area)]
            for p in candidates:
                if p.geom_type != 'Polygon' or p.area < 6.2:
                    continue
                inside = p.buffer(-0.208, quad_segs=2)
                if inside.is_empty:
                    continue
                surface = (
                    '@turf'
                    if p.area > 93 and key not in ('163690606', '192313601', '166221104')
                    else '@path'
                )
                pave(a, p, H + 0.138, '@kerb')
                pave(a, inside, H + 0.149, surface)
                for edge in [p.exterior, *p.interiors]:
                    for u, v in segments(list(edge.coords)):
                        if dist(u, v) < 0.004:
                            continue
                        a.panel('@kerb', u, v, H - 0.22, H + 0.138)
                        if dist(u, v) > 1.12:
                            count = round(dist(u, v) / 0.94)
                            d = norm(add(v, u, -1))
                            ortho = (-d[1], d[0])
                            for j in range(count):
                                q = add(u, add(v, u, -1), j / count)
                                a.line('dust', (*q, H + 0.142), (*add(q, ortho, 0.176), H + 0.142), 0.013)
                        if dist(u, v) > 1.2:
                            i, j = add(u, ortho, 0.095), add(v, ortho, 0.095)
                            if p.buffer(0.02).contains(LineString([i, j])):
                                strip('rail', (*i, H), (*j, H), 0.126, 0.21, 0.019, 0.115)
                records.append(
                    dict(
                        junction=code,
                        way=key,
                        surface=surface,
                        area=round(p.area, 3),
                        outline=list(p.exterior.coords),
                    )
                )
    model['surveyIslands'] = records
    print('Medians', len(set(q['way'] for q in records)), round(sum(q['area'] for q in records)))


def stripe(a, tag, point, x, y, u, v, size, double=False):
    d = hypot(u - x, v - y)
    if d < 0.001:
        return
    q, s = (v - y) * size / (2 * d), (x - u) * size / (2 * d)
    b, c, h, j = point(x + q, y + s), point(u + q, v + s), point(x - q, y - s), point(u - q, v - s)
    a.quad(tag, b, c, h, j)
    if double:
        a.quad(tag, h, j, b, c)


def pointer(a, pt, center, turns):
    def bar(x, y, u, v, size=0.101):
        stripe(a, 'snow', lambda x, y: pt(x + center, y), x, y, u, v, size)

    go = 0 in turns
    l = 1 in turns
    r = -1 in turns
    bar(0, -0.496, 0, 0.409 if go else 0.04, 0.124)
    if go:
        bar(-0.211, 0.22, 0.031, 0.499)
        bar(0.211, 0.22, -0.031, 0.499)
    for way in [-1, 1]:
        if (way == 1 and not r) or (way == -1 and not l):
            continue
        y = -0.074 if go else 0.18
        bar(0, y - 0.103, 0.128 * way, y)
        bar(0.099 * way, y, 0.451 * way, y)
        for t in (-1, 1):
            bar(0.244 * way, y + 0.184 * t, 0.476 * way, y - 0.035 * t, 0.09)


def frames(a, model, index):
    table = {r['id']: r for r in roads}
    clear = STRtree(
        [LineString(q['p']) for q in model['walks']]
        + [LineString(series([k])) for k, n, t in ways if t.get('railway') == 'tram' and len(n) > 1]
    )
    records = []
    for lamp in model['lamps']:
        if lamp['code'] not in ('MY', 'OY', 'AV', 'AO', 'AY', 'YF'):
            continue
        w = lamp['width']
        n = lamp['count']
        key = lamp['roadId']
        r = table[key]
        dr = lamp['begins']
        total = LineString(r['p']).length
        space = -w if lamp['one'] else lamp['median'] * 0.5
        pitch = (w - space) / n
        center = (w + space) * 0.5
        if n < 2 or total < 34.0:
            continue
        for d in (31.0, 27.0, 24.0, 34.5, 38.0, 18.0, 43.0, 53.0):
            if d > total - 4:
                continue
            base, theta = index.sample(r, d, not dr)
            u, v = cos(theta), sin(theta)

            def point(l, along=0):
                return base[0] + u * along - l * v, base[1] + v * along + l * u

            if u * lamp['dir'][0] + v * lamp['dir'][1] < 0.964:
                continue
            mast = next(
                (
                    x
                    for x in (w + 1.677, w + 2.333, w + 3.46)
                    if index.free(*point(x), H, 1.48, True)
                    and index.vacancy(*point(x), H, 2.4)
                    and len(clear.query(Point(point(x)), predicate='dwithin', distance=1.94)) == 0
                ),
                None,
            )
            if mast is not None:
                break
        else:
            continue
        x, y = point(mast)
        index.placed.append((x, y, H))
        block('pole', x, y, H + 3.85, 0.221, 0.221, 8.05, theta)
        roundhouse(a, x, y, 0.438, 8, H - 0.204, H + 0.184, 'concrete', 'concrete')
        roundhouse(a, x, y, 0.259, 8, H + 0.166, H + 1.113, 'steel', 'steel', topwidth=0.186)
        roundhouse(a, x, y, 0.167, 8, H + 0.442, H + 7.928, 'silver', 'alum', topwidth=0.139)
        for h in (0.312, 0.652, 1.036, 6.53, 7.44, 7.766):
            roundhouse(a, x, y, 0.27 if h < 0.8 else 0.191, 8, H + h, H + h + 0.078, 'rail', 'steel')
        tip = space + pitch * 0.5 - 0.574
        for z in (6.454, 7.35):
            a.box('silver', *point((mast + tip) / 2), H + z, 0.178, mast - tip, 0.15, theta, True)
        count = round((mast - tip) / 1.086)
        for j in range(count):
            x0 = tip + (mast - tip) * j / count
            x1 = tip + (mast - tip) * (j + 1) / count
            for b in (-0.039, 0.039):
                stripe(
                    a,
                    'steel',
                    lambda x, z: (*point(x, b), H + z),
                    x0,
                    6.48 if j % 2 else 7.33,
                    x1,
                    7.33 if j % 2 else 6.48,
                    0.086,
                    True,
                )
        for i, turns in enumerate(lamp['turns']):
            c = space + pitch * (i + 0.5)
            bx, by = point(c, 0.226)
            a.box('parapet', bx, by, H + 6.896, 0.168, 1.39, 1.527, theta, True)
            a.panel('white', point(c - 0.677, 0.321), point(c + 0.677, 0.321), H + 6.148, H + 7.648)
            a.panel('blue', point(c - 0.63, 0.339), point(c + 0.63, 0.339), H + 6.2, H + 7.59)
            pointer(a, lambda x, y: (*point(x, 0.366), H + 6.896 + y), c, turns)
            for s in (-0.33, 0.33):
                a.box('steel', *point(c + s, 0.117), H + 6.887, 0.092, 0.057, 1.324, theta)
        records.append(
            dict(
                junction=lamp['code'],
                node=lamp['node'],
                road=key,
                point=[x, y],
                offset=d,
                bottom=6.132,
                directions=lamp['turns'],
            )
        )
    model['overhead'] = records
    print('Lane boards', len(records), sum(len(rec['directions']) for rec in records))


def pedestrian_fences(a, model, index):
    from carpet import flat_rect

    segments_ok = []
    old = [
        flat_rect(b).buffer(0.29)
        for b in boxes
        if b[0] in ('rail', 'bench', 'pole', 'streetlight', 'stop', 'trash', 'steps')
        and b[1] > 1200
        and b[2] > 2040
    ]
    old.extend(LineString(q['p']).buffer(1.86) for q in model['walks'])
    old.extend(LineString(q).buffer(1.92) for q in model['tram'])
    old.extend(
        LineString(r).buffer(3.21 if iscar else 1.073)
        for k, r, iscar in model['paths']
        if 1250 < r[0][0] < 3030 and 2220 < r[0][1] < 3350
    )
    old.extend(shape(k).buffer(1.828) for k, n, t in ways if t.get('footway') == 'crossing' and len(n) > 1)
    old.extend(Polygon(q) for q in model['junctionContours'])
    guard = STRtree(old)
    for k in ('1009203103', '1266680505', '216972109', '1205549940', '1205911365'):
        path = shape(k)
        assert byid[k][1]['barrier'] == 'fence'
        n = round(path.length / 2.084)
        last = None
        for j in range(n):
            pa = path.interpolate(path.length * j / n)
            pb = path.interpolate(path.length * (j + 1) / n)
            span = LineString([pa, pb])
            if not all(index.free(q.x, q.y, H, 0.717, True) for q in (pa, pb)):
                continue
            if len(guard.query(span, predicate='dwithin', distance=0.188)):
                continue
            L = span.length
            u = (pb.x - pa.x) / L
            v = (pb.y - pa.y) / L
            angle = atan2(v, u)

            def at(x, z):
                return pa.x + u * x, pa.y + v * x, H + z

            for x in [L] if j == last else [0, L]:
                a.box('steel', *at(x, 0.444), 0.067, 0.066, 1.361, angle)
                a.box('silver', *at(x, 1.107), 0.097, 0.094, 0.069, angle)
            for z in (0.224, 1.023):
                a.box('silver', *at(L / 2, z), L, 0.058, 0.061, angle, True)
            stripe(a, 'silver', at, 0.05, 0.255, L - 0.05, 0.991, 0.039, True)
            stripe(a, 'silver', at, 0.05, 0.991, L - 0.05, 0.255, 0.039, True)
            a.box('alum', *at(L / 2, 0.618), 0.12, 0.061, 0.118, angle)
            strip('rail', at(0, 0), at(L, 0), 0.059, 0.124, 0.012, 0.416)
            last = j + 1
            segments_ok.append(dict(osm=k, start=[pa.x, pa.y], end=[pb.x, pb.y]))
    model['pedestrianFences'] = segments_ok
    return [LineString([r['start'], r['end']]).buffer(0.337) for r in segments_ok]
