"""Проспект Чулман, Машиностроительная улица and the carriageways that lead to them.

Every carriageway, ramp and ring follows its own OSM way. Belts stay only where the two
directions share one axis, see outskirts.STREETS.
"""

from avenues import *
from extension import directed, service
from outskirts import DP, turnaround

RISE = 6.9
DECK = 0.9
CHULMAN = 40

# code, OSM ways, lanes, sign, first signal, last signal, speed
CARRIAGEWAYS_WEST = [
    (
        'ChuN1',
        [
            411370674,
            161456022,
            161456021,
            803232205,
            66486577,
            983725326,
            951427601,
            983725325,
            951427602,
            951426621,
            1348667231,
            1292587254,
            951426622,
            951426625,
            411380996,
            951426627,
            1209992389,
            1182864942,
            1182864935,
            1182864934,
            411368181,
        ],
        3,
        'chul',
        'TK',
        'AC',
        CHULMAN,
    ),
    (
        'ChuN2',
        [
            411368182,
            1182864923,
            1182864921,
            162741884,
            1182864916,
            1182864917,
            202507609,
            997597254,
            162741885,
            444842748,
            997795289,
            444842747,
            202507598,
            1182864910,
            1091240935,
        ],
        3,
        'chul',
        'AC',
        None,
        CHULMAN,
    ),
    ('ChuYas', [444842743, 163775897, 202507583], 2, 'yash', None, None, CHULMAN),
    (
        'ChuS1',
        [
            1182864908,
            1182864911,
            444842746,
            996114215,
            997795288,
            444842749,
            41576443,
            1182864914,
            162741886,
            1182864915,
            995728514,
            202507602,
            1182864920,
            1182864922,
            1182864924,
        ],
        3,
        'chul',
        None,
        'AC',
        CHULMAN,
    ),
    (
        'ChuS2',
        [
            1182864924,
            1182864933,
            1182864941,
            1182864943,
            951426626,
            162741883,
            951426623,
            1348667230,
            1292587255,
            951427600,
            951427599,
            951427598,
            951427597,
            951427596,
            951427595,
            951427594,
            983725328,
            1182787154,
            66486586,
            1182864953,
            1182864954,
            1182864955,
            411370677,
            1182864956,
        ],
        3,
        'chul',
        'AC',
        'TK',
        CHULMAN,
    ),
    ('VahW-', [73622632, 161444604, 412079100, 412079102, 162741852, 1348475035], 3, 'vah', 'SV', None, 60),
    ('VahW+', [1348475036, 41576403, 162741860, 412079103, 412079101, 161444599], 3, 'vah', None, 'SV', 60),
    (
        'AvtW-',
        [69475230, 411375512, 1284508507, 411375513, 78973511, 1251741874, 1182864928],
        3,
        'avto',
        'AY',
        'AC',
        60,
    ),
    (
        'AvtW+',
        [
            1182864926,
            1251741873,
            29436430,
            982315809,
            982315810,
            78973539,
            411375510,
            1350740881,
            411375511,
            162741795,
        ],
        3,
        'avto',
        'AC',
        'AY',
        60,
    ),
    ('TatW-', [1014000045], 3, 'tat', 'UT', None, 60),
    ('TatW+', [41570323, 623816267], 2, 'tat', None, 'UT', 60),
    ('TufW-', [411370671, 1350683692, 42400133], 2, 'tufana', 'TK', None, 60),
    ('TufW+', [1350683693, 329362332, 42400147], 2, 'tufana', None, 'TK', 60),
    ('YasW-', [160906144, 982298174], 3, 'yash', None, None, 60),
    ('YasW+', [612248221, 1350719101, 41576473], 3, 'yash', None, None, 60),
]
CARRIAGEWAYS_EAST = [
    ('MashS1', [29434967, 161444456, 161444449, 161444445], 2, 'mash', None, None, 60),
    ('MashS2', [29430863, 42176375, 633292666], 2, 'mash', None, None, 60),
    ('MashS3', [42176376], 3, 'mash', None, None, 60),
    ('MashN1', [41469528], 3, 'mash', None, None, 60),
    ('MashN2', [633292670, 42176377, 42176378], 2, 'mash', None, None, 60),
    ('MashN3', [29068629, 161444452], 2, 'mash', None, None, 60),
    ('VahE+', [41503725, 895545267, 895545261, 166628575], 4, 'vah', 'OF', None, 60),
    ('VahE-', [29431414, 166628574, 895545258, 895545265], 4, 'vah', None, 'OF', 60),
    ('AvtE+', [162741792, 691974286, 1085576666, 1251741876], 3, 'avto', 'AF', None, 60),
    ('AvtE-', [1251741875, 41542809, 691974287], 3, 'avto', None, 'AF', 60),
    ('YasE+', [163413935, 346560369, 1039243705], 3, 'yash', 'YF', None, 60),
    ('YasE-', [29436497, 98713526, 1039243620, 346560370], 3, 'yash', None, 'YF', 60),
    (
        'BelE+',
        [
            895544340,
            895544339,
            895544332,
            982295800,
            982295799,
            895544333,
            982295798,
            982295796,
            982295795,
            982295797,
            41469493,
        ],
        2,
        'bel',
        'BF',
        None,
        60,
    ),
    ('BelE-', [41469494, 44734674, 895544336, 895544329, 895544335, 895544337], 2, 'bel', None, 'BF', 60),
    (
        'TufE+',
        [409438212, 934188118, 409438213, 49841107, 49841105, 42176365, 41424012, 42176364],
        4,
        'tufana',
        'TF',
        None,
        60,
    ),
    (
        'TufE-',
        [185500508, 42176363, 23306164, 42176366, 49841108, 49841084, 934188120, 409438211],
        4,
        'tufana',
        None,
        'TF',
        60,
    ),
    ('ZalS', [907004367], 2, 'absal', None, None, 60),
    ('ZalN', [907004366], 2, 'absal', None, None, 60),
    ('AbsFar+', [900635291], 2, 'absal', None, None, 60),
    ('AbsFar-', [900635292], 2, 'absal', None, None, 60),
]
RINGS = [
    ('RingVah', [161456008, 161456007, 161444440, 161444439, 161444444, 23307344]),
    ('RingMash', [23307324, 160906137, 1223871578, 160906116, 1223619631, 160906136]),
    ('Circle3', [1223871576, 1223619632, 1223871577, 907004365]),
]
# Slip roads between the avenues, one lane each.
SLIPS = [
    ('TatOut', [41576464]),
    ('TatIn', [41576458]),
    ('TufTurn', [1350683691, 41659094]),
    ('YasTurn', [464395351]),
    ('AvtMash', [41528923]),
    ('MashAvt', [41528932]),
]
CLOVER = [
    ('CloSE', [29431089], 'TufE+', 'MashS3'),
    ('CloSW', [29431036], 'MashS3', 'TufE+'),
    ('CloNW', [29431056], 'TufE-', 'MashS2'),
    ('CloNE', [29431115], 'MashS2', 'TufE-'),
    ('CloEN', [29430713], 'MashN2', 'TufE-'),
    ('CloES', [29431035], 'TufE+', 'MashN1'),
]
# Openings in the Tufana embankment: the tram line and Mashinostroitelnaya itself.
GAPS = [(1658.0, 1703.0), (1903.0, 1963.0)]
RAISED = ('TufE+', 'TufE-', 'TufEnd', *(r[0] for r in CLOVER))


def chain(ids):
    """Join two-way OSM ways into one line, whatever direction each of them is drawn in."""
    path = series(ids[:1])
    for k in ids[1:]:
        q = series([k])
        if dist(q[-1], path[-1]) < 0.01:
            q.reverse()
        if dist(q[0], path[-1]) > 0.01:
            path.reverse()
            if dist(q[-1], path[-1]) < 0.01:
                q.reverse()
        assert dist(q[0], path[-1]) < 0.01, k
        path.extend(q[1:])
    return path


def profile(u):
    """Height of Tufana avenue above the ground on its way over the interchange."""
    return RISE * smooth((u - 1350.0) / 290.0)


def table():
    return {r['id']: r for r in roads}


def between(r, first=None, last=None):
    """Keep the part of a carriageway between two of its own nodes."""
    pts = r['p']
    find = lambda q: min(range(len(pts)), key=lambda i: dist(pts[i][:2], q))
    i = find(first) if first else 0
    j = find(last) if last else len(pts) - 1
    assert i < j and all(dist(pts[k][:2], q) < 0.05 for k, q in ((i, first), (j, last)) if q), r['id']
    r['p'] = pts[i : j + 1]


def bulb(code, a, b, lead=9.0, radius=11.0):
    """Turning loop from the end of one carriageway back to the start of the opposite one."""
    p, q = a['p'][-1], b['p'][0]
    u, v = tangent(a['p'], len(a['p']) - 1)
    reach = (q[0] - p[0]) * u + (q[1] - p[1]) * v
    gap = abs((q[0] - p[0]) * v - (q[1] - p[1]) * u)
    d = gap / 2
    radius = max(radius, d)
    base = max(0.0, reach) + 2.0
    lead = lead if radius > d + 0.1 else 0.0

    def at(along, right):
        return p[0] + u * along + v * (right - d), p[1] + v * along - u * (right - d), p[2]

    pts = [p, at(base, d)]
    if lead:
        pts += bezier(
            at(base, d), at(base + lead * 0.5, d), at(base + lead * 0.5, radius), at(base + lead, radius), 5
        )[1:]
    for k in range(1, 13):
        t = pi * k / 12
        pts.append(at(base + lead + radius * sin(t), radius * cos(t)))
    if lead:
        pts += bezier(
            at(base + lead, -radius),
            at(base + lead * 0.5, -radius),
            at(base + lead * 0.5, -d),
            at(base, -d),
            5,
        )[1:]
    if dist(pts[-1], q) > 0.5:
        pts.append(q)
    else:
        pts[-1] = q
    return drawroad(code, pts, 2, True, 'return', [], 7.6, limit=30)


def west():
    for code, ids, n, tag, first, last, speed in CARRIAGEWAYS_WEST:
        directed(code, ids, n, tag, first, last, speed)
    t = table()
    # Yashlek reaches the southbound carriageway just past the edge of the survey, the bend is drawn here.
    way = at_grade(series([202507611]))[:-1]
    join = t['ChuS1']['p'][0]
    a, b = way[-1], at_grade([local(byid['1182864907'][0][0])])[0]
    u = tangent(way, len(way) - 1)
    v = norm((join[0] - b[0], join[1] - b[1]))
    bend = bezier(a, add(a, (*u, 0), 62), add(b, (*v, 0), -62), b, 14)
    drawroad(
        'YasChu', way + bend[1:] + [join], 2, True, 'avenue', [202507611, 1182864907], 6.96, limit=CHULMAN
    )['name'] = 'chul'
    for code, ids, first in [
        ('UA', [41659087], None),
        ('UC', [1239698340], 'UT'),
    ]:
        band(code, series(ids), 4, first, None, 'usman', ids, median=0.76, bend=0, limit=60)
    ids = [56007658, 1386649422, 1386649423, 1386649430, 1386649431, 1386649418, 1386649419, 163775908]
    path = chain(ids)
    if dist(path[0], UT) > dist(path[-1], UT):
        path.reverse()
    north = band('UD', path, 2, 'UT', None, 'usman', ids, median=0.6, bend=0, limit=40)
    turnaround(north)


def east():
    for code, ids, n, tag, first, last, speed in CARRIAGEWAYS_EAST:
        directed(code, ids, n, tag, first, last, speed)
    ramp = [41469545, 49841078, 49841077]
    directed('DruE+', [55483280, 1222940255, 48960417, 1222940260], 3, 'druz')
    directed('DruE-', [1222940259, 1222940258, 1222940256, 48960418], 3, 'druz')
    directed('DruUp', ramp, 2, 'mash', speed=40)
    directed('DruDown', [29489827], 2, 'druz', speed=40)
    for code, ids in RINGS:
        path = series(ids)
        assert path[0] == path[-1], code
        shared = {p for r in roads for p in (r['p'][0][:2], r['p'][-1][:2])}
        k = next(i for i, p in enumerate(path) if p in shared)
        path = path[k:-1] + path[: k + 1]
        r = service(
            code,
            ids,
            True,
            7.3 if code == 'Circle3' else 8.0,
            30 if code == 'Circle3' else 40,
            path,
            'ring',
        )
        r['n'] = 2
    t = table()
    between(t['MashS3'], last=t['DruDown']['p'][0][:2])
    between(t['MashN1'], first=t['DruUp']['p'][-1][:2])
    # The joint with 40 let Pobedy is one node, the carriageways start beside it.
    for code, end in [('DruE+', 0), ('DruE-', -1)]:
        r = t[code]
        line = LineString(r['p'])
        s = line.project(Point(DP))
        a, b = (s + 9.0, line.length) if end == 0 else (0, s - 9.0)
        r['p'] = [tuple(p) for p in substring(line, a, b).coords]
        r['meets'] = {str(end): [*DP, H]}
    for code, drop in [('VahE+', 2), ('YasE+', 1)]:
        t[code].update(pinch=44.0, drop=drop)


def slips():
    for code, ids in SLIPS:
        service(code, ids, True, 5.3, 40, kind='link')


def clover():
    for code, ids, *_ in CLOVER:
        service(code, ids, True, 5.4, 40, kind='link')
    t = table()
    between(t['TufE+'], last=t['CloES']['p'][0][:2])
    between(t['TufE-'], first=t['CloEN']['p'][-1][:2])

    def lifted(p):
        return p[0], p[1], H + profile(project(*p[:2])[0])

    for code in ('TufE+', 'TufE-'):
        t[code]['p'] = [lifted(p) for p in split(t[code]['p'], 10.0)]
    bulb('TufEnd', t['TufE+'], t['TufE-'])
    for code, _, first, last in CLOVER:
        r = t[code]
        flat = [q[:2] for q in r['p']]
        for _ in range(3):
            # The surveyed loops have a node every 25 metres, corner cutting makes them round.
            flat = (
                [flat[0]]
                + [add(p, add(q, p, -1), f) for p, q in segments(flat) for f in (0.25, 0.75)][1:-1]
                + [flat[-1]]
            )
        line = LineString(flat)
        count = max(2, round(line.length / 6))
        spots = [line.length * k / count for k in range(count + 1)]
        ends = [LineString([q[:2] for q in t[k]['p']]) for k in (first, last)]

        # Ramps leave the level of each avenue only after they are clear of its shoulder.
        def clear(d, line2):
            return line2.distance(line.interpolate(d)) > 9.5

        a = next(d for d in spots if clear(d, ends[0]))
        b = next(d for d in spots[::-1] if clear(d, ends[1]))
        assert b - a > 120, (code, a, b)
        top0 = first.startswith('Tuf')
        at = lifted(r['p'][0 if top0 else -1])[2] - H
        pts = []
        for d in spots:
            q = line.interpolate(d)
            f = smooth((d - a) / (b - a))
            pts.append((q.x, q.y, H + at * (1 - f if top0 else f)))
        pts[0] = (*r['p'][0][:2], pts[0][2])
        pts[-1] = (*r['p'][-1][:2], pts[-1][2])
        r['p'] = pts


def build():
    west()
    east()
    slips()
    clover()


def embankment():
    """Fill under the raised roads, sloped shoulders, abutments and guard rails."""
    t = table()
    bodies = {r['id']: LineString([q[:2] for q in r['p']]) for r in roads}
    half = {r['id']: (r['width'] + r.get('median', 0)) / 2 for r in roads}
    centre = invert(1931.0, -1134.0)
    near = [k for k, line in bodies.items() if line.distance(Point(centre)) < 700]

    def level(code, p):
        line = LineString(t[code]['p'])
        return line.interpolate(line.project(Point(p))).z

    for code in RAISED:
        r = t[code]
        w = half[code]
        for a, b in segments(split(r['p'], 8.0)):
            mid = add(a, add(b, a, -1), 0.5)
            u = project(*mid[:2])[0]
            h = mid[2] - H
            opening = code.startswith('Tuf') and any(lo < u < hi for lo, hi in GAPS)
            dx, dy = norm((b[0] - a[0], b[1] - a[1]))
            if h < 0.45:
                continue
            for side in (-1, 1):
                edge = (mid[0] + side * dy * (w + 0.75), mid[1] - side * dx * (w + 0.75))
                others = [
                    k
                    for k in near
                    if k != code
                    and bodies[k].distance(Point(edge)) < half[k] + 1.6
                    and level(k, edge) > H + 0.3
                ]
                if not others and h > 1.1:
                    shift = side * (w + 0.62)
                    p, q = [(x + dy * shift, y - dx * shift, z) for x, y, z in (a, b)]
                    strip('rail', p, q, 0.24, 0.62, 0.05, 0.78)
                if opening or others:
                    continue
                reach = 1.55 * h
                foot = (edge[0] + side * dy * reach, edge[1] - side * dx * reach)
                ray = LineString([edge, foot])
                if any(bodies[k].distance(ray) < half[k] + 0.9 for k in near if k != code):
                    continue
                step = dist(a[:2], b[:2])
                strip('grass', (*edge, mid[2] - 0.12), (*foot, H - 0.12), step + 0.9, 0.42, 0.5)
            if not opening:
                depth = h + 0.35
                strip('concrete', (*a[:2], a[2] - 0.33), (*b[:2], b[2] - 0.33), 2 * w + 1.5, depth, 0.05)
    for code in ('TufE+', 'TufE-'):
        r = t[code]
        w = half[code]
        line = LineString(r['p'])
        for lo, hi in GAPS:
            for u in (lo, hi):
                s = min(
                    np_range(line.length),
                    key=lambda d: abs(project(*line.interpolate(d).coords[0][:2])[0] - u),
                )
                p = line.interpolate(s)
                q = line.interpolate(s + 1)
                angle = atan2(q.y - p.y, q.x - p.x)
                block(
                    'concrete', p.x, p.y, H + (p.z - H) / 2 - 0.55, 1.2, 2 * w + 2.4, p.z - H + 0.1, angle
                )
        lo, hi = GAPS[1]
        spots = [
            d for d in np_range(line.length) if lo < project(*line.interpolate(d).coords[0][:2])[0] < hi
        ]
        middle = line.interpolate((spots[0] + spots[-1]) / 2)
        for k in (-1, 0, 1):
            q = line.interpolate((spots[0] + spots[-1]) / 2 + 1)
            dx, dy = q.x - middle.x, q.y - middle.y
            shift = k * w * 0.66
            block(
                'concrete',
                middle.x + dy * shift,
                middle.y - dx * shift,
                H + (middle.z - H - 1) / 2 - 0.1,
                1.0,
                1.0,
                middle.z - H - 0.8,
                atan2(dy, dx),
            )


def np_range(length):
    return [float(d) for d in range(int(length))]


def raised():
    """Raised roads with their slopes, for everything that must stay clear of them."""
    rows = []
    for r in roads:
        if r['id'] not in RAISED:
            continue
        for a, b in segments(split(r['p'], 24.0)):
            h = max(a[2], b[2]) - H
            if h > 0.5:
                reach = r['width'] / 2 + 0.75 + 1.55 * h
                rows.append(LineString([a[:2], b[:2]]).buffer(reach + 1.5, quad_segs=3))
    return unary_union(rows)
