"""Local road coordinates, measured in metres. Traffic keeps to the right."""

from scene import *
from shapely.ops import substring
from collections import defaultdict

STREET = {
    'T': 'проспект Хасана Туфана',
    'M': 'проспект Мира',
    'S': 'проспект Сююмбике',
    'B': 'проспект Раиса Беляева',
    'V': 'проспект Вахитова',
    'O': 'Московский проспект',
    'K': 'улица Команды КАМАЗ-Мастер',
}
from junctions import *


def spline(coords, width=53):
    path = [coords[0]]

    def mid(x, y, t):
        return tuple(a * (1 - t) + b * t for a, b in zip(x, y))

    for a, b, c in zip(coords, coords[1:], coords[2:]):
        if min(dist(a, b), dist(b, c)) < 0.1:
            continue
        d = min(width, dist(a, b) * 0.43, dist(b, c) * 0.43)
        p = mid(b, a, d / dist(a, b))
        q = mid(b, c, d / dist(b, c))
        path.extend(mid(mid(p, b, t), mid(b, q, t), t) for t in (i / 10 for i in range(11)))
    path.append(coords[-1])
    return list(LineString(path).simplify(0.12).coords)


def at_grade(p):
    return [(x, y, H) for x, y in p]


def path_ids(seq):
    return [local(k) for k in byid[str(seq[0])][0]] if len(seq) == 1 else series(seq)


def snap(line, requested):
    return min(line, key=lambda p: dist(p[:2], requested))


def drawroad(label, p, n, one=True, kind='avenue', osm=(), width=0, median=0, ports=None, limit=60):
    road(label, p, width or (3.45 * n if n > 1 else 4.65), n, kind, one, osm)
    r = roads[-1]
    r.update(median=median, ports=ports or {}, limit=limit)
    return r


def bezier(a, b, c, d, steps=10):
    return [
        tuple(
            (1 - t) ** 3 * q + 3 * (1 - t) ** 2 * t * r + 3 * (1 - t) * t * t * s + t**3 * u
            for q, r, s, u in zip(a, b, c, d)
        )
        for t in (k / steps for k in range(steps + 1))
    ]


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def lift(pts, origin, direction):
    result = []
    for a, b in segments(pts):
        d = lambda p: (p[0] - origin[0]) * direction[0] + (p[1] - origin[1]) * direction[1]
        da, db = d(a), d(b)
        knots = [s for s in range(-175, 176, 10) if min(da, db) + 0.1 < s < max(da, db) - 0.1]
        for p in [a] + [
            add(a, add(b, a, -1), (s - da) / (db - da)) for s in sorted(knots, reverse=da > db)
        ]:
            x, y, z = p
            result.append((x, y, z + 7.25 * smooth((173 - abs(d(p))) / 135)))
    return result + [pts[-1]]


def grow(p, endpoint, reach):
    f = 0 if endpoint == 0 else len(p) - 1
    d = tangent(p, f)
    p[endpoint] = add(p[endpoint], d, reach * (-1 if endpoint == 0 else 1))


SURVEY_CROSSINGS = {
    ('MY', 'M3+'): 374606019,
    ('MY', 'M3-'): 374605949,
    ('MY', 'Y+'): 374605911,
    ('MY', 'Y-'): 374605996,
    ('MY', 'Ala+'): 374605915,
    ('MY', 'Ala-'): 374606047,
    ('MY', 'SY'): 374605919,
    ('MY', 'YSouthwest'): 374606003,
    ('OY', 'O2+'): 374605991,
    ('OY', 'O2-'): 374605954,
    ('OY', 'VP+'): 374605962,
    ('OY', 'VP-'): 374605933,
    ('OY', 'Y+'): 374605960,
    ('OY', 'Y-'): 374605930,
    ('OY', 'Y2+'): 374605986,
    ('OY', 'Y2-'): 374606006,
}


def trim_near(coords, k1=None, k2=None, road=None):
    raw = LineString(coords)

    def station(code, end):
        if not code:
            return 0 if end == 0 else raw.length
        crossing = SURVEY_CROSSINGS.get((code, road))
        if crossing:
            line = LineString(series([crossing]))
            assert raw.distance(line) < 0.65, (code, road, raw.distance(line))
            point = raw.intersection(line)
            d = raw.project(line.centroid if point.is_empty else point.centroid)
            result = d - 1.865 if end == 0 else d + 1.865
            assert 0 < result < raw.length, (code, road, result, raw.length)
            return result
        center = Point(STOP[code][0])
        bounds = center.buffer(RAD[code], quad_segs=64)
        hit = [raw.project(p) for p in parts(raw.intersection(bounds.boundary)) if p.geom_type == 'Point']
        assert hit, (code, coords[0], coords[-1])
        return max(hit) if end == 0 else min(hit)

    q = list(substring(raw, station(k1, 0), station(k2, -1)).coords)
    return [
        p for j, p in enumerate(q) if j == 0 or j == len(q) - 1 or min(dist(q[0], p), dist(q[-1], p)) > 0.62
    ]


# Two-way belts follow the midline of their real carriageways. The value is the median, in metres,
# left between them by the surveyed spacing and the lane count of the longest section.
MEDIANS = {
    'SB': 26.4,
    'BM': 0.6,
    'BL': 2.1,
    'BO': 2.1,
    'VAH': 4.2,
    'VK': 13.8,
    'VS': 5.5,
    'US': 13.4,
    'SD': 3.7,
    'OBF': 14.8,
    'Pob0': 20.0,
    'Pob1': 21.0,
    'Pob2': 20.6,
    'Pob3': 20.7,
    'SA': 4.7,
    'SS': 4.2,
}
CARRIAGEWAYS = []


def midline(path):
    """Shift a drawn axis onto the midline of the paired OSM carriageways."""
    from shapely import STRtree

    if not CARRIAGEWAYS:
        rows = []
        for _, ns, t in ways:
            if (
                t.get('highway') in ('primary', 'secondary', 'tertiary')
                and t.get('name')
                and t.get('oneway') == 'yes'
            ):
                pts = [local(k) for k in ns]
                rows.extend(LineString([a, b]) for a, b in segments(pts) if dist(a, b) > 1)
        CARRIAGEWAYS.append(STRtree(rows))
    tree = CARRIAGEWAYS[0]
    line = LineString(path)
    count = max(2, round(line.length / 20))
    known = []
    for k in range(count + 1):
        s = line.length * k / count
        if min(s, line.length - s) < 45:
            continue
        p, q = line.interpolate(s), line.interpolate(s + 1)
        u, v = norm((q.x - p.x, q.y - p.y))
        right, left = [], []
        for i in tree.query(p, predicate='dwithin', distance=30):
            a, b = tree.geometries[i].coords
            w = norm((b[0] - a[0], b[1] - a[1]))
            turn = u * w[0] + v * w[1]
            n = tree.geometries[i].interpolate(tree.geometries[i].project(p))
            if abs((n.x - p.x) * u + (n.y - p.y) * v) > 1.5 or abs(turn) < 0.93:
                continue
            (right if turn > 0 else left).append((n.x - p.x) * v - (n.y - p.y) * u)
        pairs = [(a - b, (a + b) / 2) for a in right for b in left if 7 < a - b < 40]
        if pairs:
            known.append((s, min(pairs)[1]))
    if len(known) < 3:
        return path

    def shift(s):
        rows = [(d, x) for d, x in known if abs(d - s) < 70] or [min(known, key=lambda t: abs(t[0] - s))]
        weights = [1 / (12 + abs(d - s)) for d, _ in rows]
        value = sum(w * x for w, (_, x) in zip(weights, rows)) / sum(weights)
        return value * smooth(min(s, line.length - s) / 75)

    out = []
    for k in range(count + 1):
        s = line.length * k / count
        p = line.interpolate(s)
        a, b = line.interpolate(max(0, s - 1)), line.interpolate(min(line.length, s + 1))
        u, v = norm((b.x - a.x, b.y - a.y))
        d = shift(s)
        out.append((p.x + v * d, p.y - u * d))
    return list(LineString(out).simplify(0.18).coords)


def band(
    ident,
    pts,
    n,
    first,
    last,
    name,
    ids=(),
    median=2.1,
    width=None,
    limit=60,
    bend=60,
    one=False,
    kind='belt',
):
    path = spline(pts, bend) if bend else pts
    if ident in MEDIANS:
        path = midline(path)
        median = MEDIANS[ident]
    inter = {str(k): val for k, val in [(0, first), (-1, last)] if val}
    r = drawroad(
        ident,
        at_grade(trim_near(path, first, last, ident)),
        n,
        one,
        kind,
        ids,
        width or n * 3.48,
        0.0 if one else median,
        inter,
        limit,
    )
    r['name'] = name
    return r


def main_roads():
    seqs = [
        [412079300, 53765652, 53765670, 49926820, 1350620031, 49926810, 41503701, 41503702],
        [409438214, 41503699, 41424016, 1350620030, 49926821, 49926797, 83802946, 83802949],
        [161298997, 41424010, 41424009, 166628578, 41424627, 41424624],
        [69920352, 41424625, 41424626, 166628577, 41424008, 41424011],
    ]
    for i, seq in enumerate(seqs):
        clipped = LineString(series(seq)).intersection(box(-1400, -1200, 1030, 1140))
        pts = list(clipped.coords)
        pos = 0 if i % 2 == 0 else -1
        g = WEST if i < 2 else SOUTH
        direction = (1.0, 0.0) if i < 2 else (0.50, 0.8660254)
        line = LineString(pts)
        center = Point(g)
        travel = 24 if i < 2 else 27
        ref = abs((pts[pos][0] - g[0]) * direction[0] + (pts[pos][1] - g[1]) * direction[1])
        extra = max(0, travel - ref)
        if extra > 0:
            pts = list(
                substring(line, extra if pos == 0 else 0, line.length - (extra if pos else 0)).coords
            )
        pts = [
            p
            for j, p in enumerate(pts)
            if j in (0, len(pts) - 1) or min(dist(p, pts[0]), dist(p, pts[-1])) > 0.5
        ]
        path = route(pts, 'lower' if i < 2 else 'upper')
        label = ['T+', 'T-', 'M+', 'M-'][i]
        drawroad(label, path, 4, osm=seq, width=14.4, ports={str(pos): 'ST' if i < 2 else 'BM'})
    for i, added, control, tag in [
        (0, [934188117], 'TF', 'tufana'),
        (1, [934188119], 'TF', 'tufana'),
        (2, [], '', 'mira'),
        (3, [], '', 'mira'),
    ]:
        rev = i % 2 == 1
        r = roads[i]
        p = r['p']
        seq = r['osm']
        seq = added + seq if rev else seq + added
        q = series(seq)
        if rev:
            q = q[::-1]
        cut = p[0] if rev else p[-1]
        portion = LineString(q)
        d = portion.project(Point(cut[:2]))
        added_pts = list(substring(portion, d + 0.1, portion.length).coords)[1:]
        raw = [cut[:2], *added_pts]
        if control:
            raw = trim_near(raw, None, control)
            r['ports']['0' if rev else '-1'] = control
        extra = at_grade(raw[1:])
        assert extra
        if rev:
            p[0:0] = extra[::-1]
        else:
            p.extend(extra)
        r.update(osm=seq, name=tag)


def links():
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
        [41680436, 110983335, 109972162],
        [69221785],
        [45423455],
        [41680454, 970652041, 970652042],
        [41817651],
        [117064366],
        [41680434],
    ]
    for seq in groups:
        ns, t = byid[str(seq[0])]
        one = t.get('oneway') == 'yes'
        n = int(t.get('lanes', 1 if one else 2))
        path = at_grade(series(seq))
        if seq[0] == 45423455:
            path[0] = tuple(snap(roads[3]['p'], path[0][:2]))
        if seq[0] == 41680454:
            path[-1] = tuple(snap(roads[2]['p'], path[-1][:2]))
        if n % 2 == 1 and not one:
            raise ValueError((seq, n))
        drawroad(
            'R' + str(seq[0]),
            path,
            n,
            one,
            'link',
            seq,
            5.1 if n == 1 else 3.45 * n,
            limit=30 if len(path) < 8 or seq[0] in [80705114, 80705125, 101060827, 442388363] else 40,
        )


def perimeter():
    band(
        'SB',
        [WEST, (-812.6, -194), (-812.8, -434), SB],
        6,
        'ST',
        'SB',
        'syu',
        [161456010, 982295792, 161456016, 982295793, 49858349, 982295791, 982295790],
        median=24.0,
    )
    band(
        'BM',
        [SB, (-605, -612), (-538, -617), (-451, -652), (-330, -727), SOUTH],
        6,
        'SB',
        'BM',
        'bel',
        [78973495, 920746102, 920746103, 982295794, 161299015],
        median=1.5,
    )
    band(
        'BL',
        [SOUTH, (137, -991.6), OB],
        4,
        'BM',
        'OB',
        'bel',
        [411386705, 161299023, 161299029],
        median=1.6,
    )
    band(
        'BO',
        [
            OB,
            (435, -957),
            (487, -881),
            (632, -620),
            (795, -323),
            EAST,
            (852, -225),
            (1035, 96),
            (1215, 401),
            BRIDGE,
            (1281, 512),
            (1525, 940),
            (1633, 1109),
            AO,
        ],
        8,
        'OB',
        'AO',
        'mos',
        [
            160082436,
            1182340331,
            1181357670,
            1181357669,
            69920414,
            49926792,
            49926825,
            49926826,
            49926805,
            49926806,
            49926898,
            49926899,
            49926807,
            66113981,
            162741800,
            857883101,
            66114005,
        ],
        median=2.1,
    )
    band(
        'VAH',
        [OF, (1440, 350), BRIDGE, (970, 622), (667, 796), NORTH, (186, 1069), (100, 1125), PORT],
        8,
        'OF',
        None,
        'vah',
        [
            41503725,
            41503723,
            166628576,
            49926793,
            49926895,
            49926896,
            73622620,
            49926861,
            161444599,
            73622632,
        ],
        median=2.1,
    )
    band('VK', [PORT, SV], 6, None, 'SV', 'vah', [161444599, 73622632], median=11.0)
    band(
        'VS',
        [
            SV,
            (-330, 1147),
            (-436, 957),
            (-621, 636),
            (-736, 434),
            (-790, 342),
            (-810, 269),
            (-813, 198),
            WEST,
        ],
        6,
        'SV',
        'ST',
        'syu',
        [83802945, 162741880, 412079296, 161456014],
        median=22.8,
        bend=75,
    )

    def nearest(roadid, point):
        path = next(r for r in roads if r['id'] == roadid)['p']
        line = LineString(path)
        p = line.interpolate(line.project(Point(point))).coords[0]
        if dist(snap(path, p[:2]), p) < 5:
            return snap(path, p[:2])
        idx = min(range(len(path) - 1), key=lambda j: LineString(path[j : j + 2]).distance(Point(p)))
        path.insert(idx + 1, p)
        return p

    kam = [384862691, *range(1259443598, 1259443608)]
    path = at_grade(series(kam[::-1])[::-1])
    path[-1] = (-2.2, 1183, H)
    drawroad('K', path, 4, False, 'belt', kam, 13.4, 0.0, limit=40)

    def ramp(label, ids, first, last, n=1, one=True):
        points = at_grade(series(ids))
        for end, roadid in ((0, first), (-1, last)):
            if not roadid:
                continue
            u, v = points[end][:2]
            target = nearest(roadid, (u, v))
            if roadid in ('BO', 'VAH'):
                anchor = 0 if end == 0 else len(points) - 1
                dx = target[0] - u
                dy = target[1] - v
                for j, q in enumerate(points):
                    r = smooth(1 - dist(q[:2], (u, v)) / 55)
                    points[j] = (q[0] + dx * r, q[1] + dy * r, q[2])
            points[end] = target

        def interpolate(points):
            l = LineString(points)
            dist0 = 0.0
            last = points[0]
            for p in points:
                dist0 += dist(p[:2], last[:2])
                last = p
                yield (
                    *p[:2],
                    H
                    + (points[0][2] - H) * smooth(1 - dist0 / 135)
                    + (points[-1][2] - H) * smooth(1 - (l.length - dist0) / 135),
                )

        points = list(interpolate(points))
        drawroad(label, points, n, one, 'link', ids, 5.4 if n == 1 else 3.5 * n, limit=40)

    ramp('RE1', [41503711, 626743234], 'T+', 'BO')
    ramp('RE2', [44350502, 735355457], 'BO', 'T-')
    ramp('RN1', [41424629], 'VAH', None)
    ramp('RN2', [80705121], None, None, 2, False)
    ramp('RN3', [41424628], 'M-', None)
    ramp('RN4', [80705141], None, 'M-')
    ramp('RN5', [41424631], None, 'VAH')
    # The northern slip lane is continuous to the far side of the viaduct.
    start = next(r['p'][-1] for r in roads if r['id'] == 'RN1')
    end = next(r['p'][0] for r in roads if r['id'] == 'RN5')
    crossing = nearest('VAH', (178.3, 1077.9))
    drawroad(
        'RN6',
        at_grade([start[:2], (169, 1065), crossing[:2], (192, 1106), end[:2]]),
        1,
        True,
        'link',
        [],
        5.0,
        limit=30,
    )
    path = at_grade(series([41424636, 53789105]))
    path[0] = snap(roads[2]['p'], path[0][:2])
    path[-1] = nearest('VAH', (581, 837))
    path = at_grade(
        spline(
            [p[:2] for p in path if p[0] < 451]
            + [(490.0, 861.0), (526.0, 845.0), (552.0, 840.0), path[-1][:2]],
            19,
        )
    )
    drawroad('RN7', path, 1, True, 'link', [41424636, 53789105], 5.0, limit=40)
    nw = {r['id']: r for r in roads}
    v = nw['RN2']['p'][-1]
    central = (*v[:2], H)
    for k, j in [('RN2', -1), ('RN3', -1), ('RN4', 0)]:
        path = nw[k]['p']
        path[j] = central
        line = LineString(path)
        a, b = path[0][2], path[-1][2]
        path = split(path, 8)
        nw[k]['p'] = (
            [(*p[:2], a + (b - a) * smooth(line.project(Point(p)) / min(line.length, 117))) for p in path]
            if j == 0
            else [
                (
                    *p[:2],
                    b + (a - b) * smooth((line.length - line.project(Point(p))) / min(line.length, 117)),
                )
                for p in path
            ]
        )
    for ref, marks in [('BO', (EAST, BRIDGE)), ('VAH', (NORTH,))]:
        deck = nw[ref]
        level = LineString(deck['p'])
        stations = [level.project(Point(q)) for q in marks]
        distances = [level.project(Point(p)) for p in deck['p']]
        for mark in stations:
            for i in range(-185, 186, 5):
                if min(abs(mark + i - d) for d in distances) > 1.3:
                    distances.append(mark + i)

        def depressed(d):
            r = min(abs(d - mark) for mark in stations)
            return H - 7.18 * smooth((185 - r) / 148)

        deck['p'] = [(*level.interpolate(d).coords[0][:2], depressed(d)) for d in sorted(distances)]
    vertices = Counter(tuple(round(x, 3) for x in p) for r in roads for p in r['p'])
    for r in roads:
        if r['kind'] == 'link':
            pts = r['p']
            refined = [pts[0]]
            for a, b, c in zip(pts, pts[1:], pts[2:]):
                t = atan2(b[1] - a[1], b[0] - a[0]) - atan2(c[1] - b[1], c[0] - b[0])
                if abs(atan2(sin(t), cos(t))) < 0.226 or vertices[tuple(round(x, 3) for x in b)] > 1:
                    refined.append(b)
                    continue
                gap = min(28.0, 0.46 * dist(a, b), 0.46 * dist(c, b))
                before = add(b, add(a, b, -1), gap / dist(a, b))
                after = add(b, add(c, b, -1), gap / dist(c, b))
                refined.extend(
                    bezier(
                        before, add(b, add(before, b, -1), 0.29), add(b, add(after, b, -1), 0.29), after, 6
                    )
                )
            r['p'] = refined + [pts[-1]]
        r['p'] = [tuple(p) for p in r['p']]
        assert all(dist(a, b) > 0.035 for a, b in segments(r['p'])), r['id']


def construct():
    roads.clear()
    main_roads()
    links()
    perimeter()
    from extension import eastside

    eastside()
    return roads


if __name__ == '__main__':
    construct()
    c = Counter(tuple(round(x, 3) for x in p) for r in roads for p in r['p'])
    print(len(roads), sum(LineString(r['p']).length for r in roads))
    for r in roads:
        for i in [0, -1]:
            p = r['p'][i]
            if str(i) in r['ports']:
                continue
            if c[tuple(round(x, 3) for x in p)] < 2:
                print(
                    'unconnected',
                    r['id'],
                    i,
                    p,
                    sorted((dist(p, a), s['id']) for s in roads if r != s for a in s['p'])[0],
                )
