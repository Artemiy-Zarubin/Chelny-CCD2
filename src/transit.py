"""Visual tram infrastructure and pedestrian approaches to surveyed public transport platforms."""

from streetscape import *
from shapely import contains_xy
from architecture import polygon

STOP_LABEL = {
    'Кафе «Уют»': 'stopuyut',
    'Детская поликлиника': 'stopkid',
    'проспект Яшьлек': 'stopyash',
    'Полякова': 'stoppoly',
    '65-й комплекс': 'stop65',
    'Органный зал': 'stopconc',
    'Домостроителей': 'stopdom',
    'Ботаническая': 'stopbot',
    'Татарстан': 'stoptat',
    'проспект Сююмбике': 'stopsyu',
    'Тимирязевский проезд': 'stoptim',
    'Московский проспект': 'stopmos',
    'КДК КамАЗ': 'dk',
}


def walks(ped):
    pad = RoadIndex()

    def walking(k, near, meters, side, delta):
        r = next(i for i in roads if i['id'] == k)
        l = LineString(offset(r['p'], side * (envelope(r) * 0.5 + delta)))
        s = l.project(Point(near))
        start = max(13, s - meters / 2)
        stop = min(l.length - 13, s + meters / 2)
        if stop - start < 25:
            return
        path = list(substring(l, start, stop).simplify(0.22).coords)
        if pad.exclusion.intersects(LineString(path).buffer(1.7)):
            return
        for i in (0, 1):
            q = substring(l, start + (stop - start) * 0.5 * i, start + (stop - start) * 0.5 * (i + 1))
            p = [(x, y, H + 0.022) for x, y, z in q.coords]
            tracks('walk', p, 3.06, 0.231, 0.17)
            ped.append(dict(id='Stop' + k + '_' + str(i), p=p))

    for k, spot, m, side, d in [
        ('M3+', (1485, 2857), 109, 1, 7.36),
        ('M3-', (1465, 2902), 92, 1, 7.34),
        ('M1+', (766, 1611), 145, 1, 6.35),
        ('M2+', (934, 1895), 94, 1, 9.4),
        ('Y-', (1977, 2670), 104, 1, 6.98),
        ('O2+', (2200, 2080), 92, 1, 5.63),
        ('VP+', (2673, 2900), 130, 1, 5.75),
        ('Kutuy', (2400, 3074), 118, 1, 5.98),
        ('Ala2+', (1713, 3257), 79, 1, 5.9),
        ('Ala2-', (1723, 3281), 119, 1, 5.91),
        ('Y2-', (2598, 2320), 121, 1, 6.94),
        ('O2-', (1881, 1557), 154, 1, 8.05),
    ]:
        walking(k, spot, m, side, d)


def sites():
    limit = world_clip(24)
    for k, ns, t in ways:
        if t.get('public_transport') != 'platform' or len(ns) < 2:
            continue
        p = LineString([local(i) for i in ns])
        if not limit.contains(p.centroid):
            continue
        q = p.minimum_rotated_rectangle
        if q.geom_type != 'Polygon':
            continue
        m, n, o = list(q.exterior.coords)[:3]
        if dist(n, o) > dist(m, n):
            m, n = n, o
        if dist(n, m) < 8:
            continue
        yield (
            k,
            t.get('name', ''),
            q.centroid.coords[0],
            atan2(n[1] - m[1], n[0] - m[0]),
            dist(n, m),
            'railway' in t,
        )
    for k, (_, __, t) in nodes.items():
        if t.get('highway') != 'bus_stop' or t.get('name') not in (
            'Полякова',
            '65-й комплекс',
            'Залесный проспект',
            'Ботаническая',
        ):
            continue
        p = local(k)
        road = min(
            [r for r in roads if r['kind'] == 'avenue'], key=lambda x: LineString(x['p']).distance(Point(p))
        )
        line = LineString(road['p'])
        at = line.project(Point(p))
        if line.distance(Point(p)) > 41:
            continue
        u, v = line.interpolate(max(0, at - 2)), line.interpolate(min(line.length, at + 2))
        yield k, t.get('name'), p, atan2(v.y - u.y, v.x - u.x), 18.0, False


def railways(a, m, index):
    from landmarks import tram_bank, tram_level

    rail_lines = []
    for k, ns, t in ways:
        if t.get('railway') != 'tram':
            continue
        way = LineString([local(i) for i in ns]).intersection(world_clip(16))
        for section in parts(way):
            if section.length < 0.05:
                continue
            rail_lines.append((k, section))
    railindex = STRtree([p for k, p in rail_lines])

    def rail(p, d=2.24):
        return len(railindex.query(Point(p), predicate='dwithin', distance=d)) > 0

    anchors = []
    for k, line in rail_lines:
        p = split(list(line.coords), 8)
        route = [(x, y, H + tram_level(x, y)) for x, y in p]
        for j, (u, v) in enumerate(segments(route)):
            x, y = (u[0] + v[0]) / 2, (u[1] + v[1]) / 2
            onroad = index.exclusion.contains(Point(x, y))
            raised = max(u[2], v[2]) > H + 0.05
            onroad = onroad and not raised
            tram_bank(a, u, v)
            z = 0.015 if onroad or raised else -0.048
            a.line('@kerb' if onroad else '@repair', u, v, 3.39, z)
            if not onroad:
                n = max(1, round(dist(u, v) / 0.84))
                for b in range(n):
                    center = add(u, add(v, u, -1), (b + 0.5) / n)
                    a.flat(
                        'granite',
                        center[0],
                        center[1],
                        center[2] + z + 0.014,
                        0.217,
                        2.52,
                        atan2(v[1] - u[1], v[0] - u[0]),
                    )
            for side in (-1, 1):
                start, finish = offset([u, v], side * 0.762)
                a.line('coal', start, finish, 0.174, z + 0.024)
                a.line('alum', start, finish, 0.077, z + 0.031)
        for u, v in segments([(x, y, tram_level(x, y)) for x, y in split(list(line.coords), 18)]):
            for h0, h1, width in [(5.8, 5.8, 0.032), (6.56, 6.56, 0.028)]:
                if max(u[2], v[2]) < 0.05:
                    a.panel('coal', u[:2], v[:2], H + h0, H + h1 + width)
                    a.panel('coal', v[:2], u[:2], H + h1, H + h0 + width)
                a.line('coal', (*u[:2], H + h0 + u[2]), (*v[:2], H + h1 + v[2]), width)
                a.line('coal', (*v[:2], H + h1 + v[2]), (*u[:2], H + h0 + u[2]), -width)
        if line.length < 30:
            continue
        for d in range(18, int(line.length), 34):
            x, y = line.interpolate(d).coords[0]
            prev = line.interpolate(d - 2).coords[0]
            nextp = line.interpolate(min(line.length, d + 2)).coords[0]
            u, v = norm(add(nextp, prev, -1))
            for side in (1, -1):
                left = (x + side * 3.48 * v, y - side * 3.48 * u)
                if tram_level(x, y) > 0.3:
                    break
                if (
                    rail(left, 2.13)
                    or not index.free(*left, H, 1.66, True)
                    or index.exclusion.contains(Point(left))
                ):
                    continue
                if any(dist(pt, left) < 16.0 for pt in anchors):
                    continue
                if not index.vacancy(*left, H, 3):
                    continue
                anchors.append(left)
                index.placed.append((*left, H))
                a.box('concrete', *left, H + 3.86, 0.24, 0.253, 8.03)
                a.box('pylon', *left, H + 1.01, 0.285, 0.28, 2.22)
                end = add((x, y), (side * v, -side * u), -0.78)
                for col, h in [('pylon', 6.82), ('coal', 6.75)]:
                    a.line(col, (*left, H + h), (*end, H + h), 0.082)
                    a.panel(col, left, end, H + h - 0.049, H + h + 0.049)
                    a.panel(col, end, left, H + h - 0.049, H + h + 0.049)
                a.box('coal', x, y, H + 6.25, 0.04, 0.04, 0.912)
                break
    stops = []
    for k, name, q, yaw, length, tram in sites():
        if min(g.distance(Point(q)) for g in index.lines) > 83:
            continue
        length = min(length, 36)
        c, s = cos(yaw), sin(yaw)
        along = (c, s)
        toward = (s, -c)
        if index.highway.distance(Point(add(q, toward, 1))) > index.highway.distance(
            Point(add(q, toward, -1))
        ):
            yaw += pi
            along = (-c, -s)
            toward = (-s, c)
        if any(dist(q, u['point']) < 8 for u in stops):
            continue
        shelter = None
        platform = str(k) == '124950863'
        for v in (-1.749, -1.816, -1.663, -1.89) if platform else (0.0, -1.6, -2.36, -3.3, 1.05):
            for d in (0, 4, -4, 7, -7, 9, -9, 11, -11, 13, -13) if platform else (0, 4, -4, 7, -7):
                p = add(add(q, toward, v), along, d)
                if (
                    rail(p, 2.12)
                    or not index.free(*p, H, 3.16, True)
                    or not index.vacancy(*p, H, 2.78 if platform else 3.12)
                ):
                    continue
                if platform and any(rail(add(p, along, a), 2.29) for a in (-2.81, 0, 2.81)):
                    continue
                if any(index.exclusion.contains(Point(add(p, along, m))) for m in (-6, 0, 6)):
                    continue
                if min((LineString(r['p']).distance(Point(p)) for r in m['walks']), default=100) < (
                    2.84 if platform else 3.42
                ):
                    continue
                shelter = p
                break
            if shelter:
                break
        if not shelter:
            continue
        s = shelter
        index.placed.append((*s, H))
        if platform:
            polygon(a, '@path', Polygon([local(i) for i in byid[k][0]]), H - 0.021)
        else:
            a.flat('pavement', *s, H - 0.029, length, 3.52, yaw)
        a.flat('cream', *add(s, toward, 1.53), H - 0.024, length, 0.18, yaw)
        block('stop', *s, H + 1.225, 5.62, 1.54, 2.54, yaw)
        if name in STOP_LABEL:
            a.box('stopblue', *s, H + 2.84, 4.59, 0.204, 0.701, yaw)
            for i in [-1, 1]:
                r = add(s, toward, 0.118 * i)
                a.panel(
                    STOP_LABEL[name], add(r, along, -2.17 * i), add(r, along, 2.17 * i), H + 2.53, H + 3.153
                )
        ref = add(s, along, -3.89)
        if (
            not rail(ref, 1.45)
            and min((LineString(r['p']).distance(Point(ref)) for r in m['walks']), default=100) > 1.77
        ):
            sign(index, a, 'transit', *ref, H, yaw + pi, 0.91, 2.777)
        stops.append(dict(osm=k, name=name, point=s, tram=tram))
    m['tram'] = [list(line.simplify(0.43).coords) for k, line in rail_lines]
    m['transport'] = {
        'stops': stops,
        'wirePoles': len(anchors),
        'railMeters': round(sum(line.length for k, line in rail_lines)),
    }
    print('platforms', len(stops), 'poles', len(anchors), 'rails', m['transport']['railMeters'])
    return [p.buffer(2.07, quad_segs=2) for k, p in rail_lines] + [
        Point(w['point']).buffer(3.21) for w in stops
    ]
