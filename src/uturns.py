"""Surveyed U-turn gaps. Left turns are forbidden at the avenues' signals, so these carry them."""

from avenues import *

PAIRED = [
    1336479391,
    41425536,
    1336479393,
    44734676,
    1216242934,
    41425534,
    43709043,
    1215948772,
    41528919,
    52438306,
    692932332,
    45423464,
    854315428,
    45576462,
    442582755,
    44692052,
    1013986849,
    1014000052,
    41576328,
    41542875,
    101269772,
    45031998,
    41576407,
    41576440,
    41576435,
    1014025515,
    1348667229,
    1280177407,
    41576400,
    1280183209,
    1280177406,
    41576397,
    52436276,
    41576409,
    993351650,
    49841117,
    446934674,
    41576396,
    41576395,
    505824860,
    45032022,
    813988076,
    41469499,
    41469503,
    41469507,
    42176370,
    44308211,
    42176371,
    44308214,
    44308206,
    633292659,
    44308208,
    44308209,
    49841109,
    49926902,
    907004368,
    41469588,
    165721667,
]
INLINE = {
    'BL': [41330235],
    'BO': [41469476, 554767654],
    'OBF': [41469492],
    'Pob0': [813988078, 813988079, 41533903, 56457157, 721714524],
    'Pob1': [721714523, 721714522, 41533815, 42530529],
    'Pob2': [119921527, 721714521, 721714520, 44647013],
    'Pob3': [721714519, 721714518, 42530530, 42530531, 42530532, 1013667524],
    'SA': [41542792],
    'SB': [41542653, 41542633],
    'SD': [41542566],
    'BU': [44692043],
    'BC': [44692045],
    'CH': [505824861, 505827462],
    'CHS': [41576377],
    'DR1': [41328849, 41469472],
    'DR2': [41469468],
    'MOS': [41469475],
    'PS': [41533982, 41533963, 813988055, 41533936],
    'TC': [44692055],
    'TN': [41570332, 1013986851, 1014025517],
    'US': [1211346762, 44692048],
    'VAH': [44647006, 42392241],
    'VK': [42392242],
    'VS': [41542746, 367946542, 41542732, 367459496],
}


def paired():
    from extension import closest, service

    table = [r for r in roads if r['one'] and r['kind'] == 'avenue']
    for way in PAIRED:
        pts = series([way])
        ends = []
        for p in (pts[0], pts[-1]):
            gap, code = min((LineString(r['p']).distance(Point(p)), r['id']) for r in table)
            assert gap < 1.2, (way, code, gap)
            ends.append(closest(code, p))
        assert dist(*ends) > 6, (way, ends)
        service('U' + str(way), [way], True, 5.14, 30, [ends[0], *pts[1:-1], ends[1]], 'turn')


def inline():
    table = {r['id']: r for r in roads}
    for code, items in INLINE.items():
        r = table[code]
        assert not r['one'] and r['kind'] == 'belt'
        r['uturns'] = []
        for way in items:
            line = LineString(r['p'])
            path = LineString(series([way]))
            s = line.project(path.interpolate(0.5, normalized=True))
            assert 24 < s < line.length - 24, (code, way, s)
            first = Point(path.coords[0])
            t = line.project(first)
            a, b = line.interpolate(max(0, t - 1)), line.interpolate(min(line.length, t + 1))
            side = (b.x - a.x) * (first.y - a.y) - (b.y - a.y) * (first.x - a.x)
            assert abs(line.interpolate(s).z - H) < 0.01, (code, way, 'grade')
            i = next(i for i, p in enumerate(r['p']) if line.project(Point(p)) > s)
            p = line.interpolate(s).coords[0]
            for j in (i - 1, i):
                if dist(r['p'][j], p) < 1.5 and 0 < j < len(r['p']) - 1:
                    p = r['p'][j]
                    break
            else:
                r['p'].insert(i, p)
            r['uturns'].append(dict(point=list(p), way=str(way), forward=side < 0))


def opening(r, item):
    """Paved gap in the median, including the swept path of a turning car."""
    line = LineString(r['p'])
    s = line.project(Point(item['point']))
    q = 1 if item['forward'] else -1
    lo, hi = sorted((s - 10.5 * q, s + 6.5 * q))
    lane = substring(line, max(0, lo), min(line.length, hi))
    return LineString([p[:2] for p in lane.coords]).buffer(r['median'] / 2 + 0.35, cap_style='flat')


def medians(a, model):
    """Replace the segmented median next to every opening by a clean kerbed outline."""
    from carpet import pave

    total = 0
    for r in roads:
        if not r.get('uturns') or not r['median']:
            continue
        line = LineString([p[:2] for p in r['p']])
        gaps = unary_union([opening(r, u) for u in r['uturns']])
        windows = []
        for u in r['uturns']:
            s = line.project(Point(u['point']))
            windows.append((max(6, s - 46), min(line.length - 6, s + 46)))
        for lo, hi in merge(windows):
            band = LineString(substring(line, lo, hi).coords).buffer(
                max(0.1, r['median'] / 2 - 0.06), cap_style='flat'
            )
            nose = min(0.45, r['median'] * 0.2)
            for part in parts(band.difference(gaps).buffer(-nose).buffer(nose, quad_segs=5)):
                if part.geom_type != 'Polygon' or part.area < 0.6:
                    continue
                pave(a, part, H + 0.032, '@turf')
                for u, v in segments(list(part.exterior.coords)):
                    a.line('@kerb', (*u, H), (*v, H), 0.17, 0.069)
        total += len(r['uturns'])
    model['medianOpenings'] = total


def merge(windows):
    out = []
    for lo, hi in sorted(windows):
        if out and lo <= out[-1][1]:
            out[-1][1] = max(out[-1][1], hi)
        else:
            out.append([lo, hi])
    return out


def covered(r, s):
    line = LineString(r['p'])
    return any(abs(line.project(Point(u['point'])) - s) < 46 for u in r.get('uturns', ()))


def gap_at(r, p):
    """True where the centre line must be interrupted for a surveyed U-turn."""
    if not r.get('uturns'):
        return False
    line = LineString(r['p'])
    s = line.project(Point(p))
    for u in r['uturns']:
        d = (s - line.project(Point(u['point']))) * (1 if u['forward'] else -1)
        if -11.5 < d < 7.5:
            return True
    return False


def boards(a, model, index):
    """Straight-or-right signs before the signals and U-turn signs at every median opening."""
    from streetscape import sign

    ahead = 0
    for lamp in model['lamps']:
        x, y, z = lamp['point']
        u, v = lamp['dir']
        w = lamp['width']
        if not any(0 in t for t in lamp['turns']):
            continue
        for d, side in (
            (25, 1.62),
            (22, 1.62),
            (28.5, 1.62),
            (12.5, 1.62),
            (33, 1.9),
            (39, 1.9),
            (44, 2.3),
        ):
            l = w + side
            if sign(index, a, 'aheadRight', x + d * u - l * v, y + d * v + l * u, z, atan2(v, u), 0.98):
                ahead += 1
                break
    base = next(r for r in roads if r['id'] == 'Pob0')
    for d in (52, 46, 58, 40, 64):
        # The training routes begin at the kart track, next to the starting points.
        spot, theta = index.sample(base, d, False, (base['width'] + base['median']) / 2 + 2.6)
        if sign(index, a, 'exam', *spot, theta + pi, height=3.0):
            break
    count = 0
    for r in roads:
        for item in r.get('uturns', ()):
            line = LineString(r['p'])
            s = line.project(Point(item['point']))
            q = 1 if item['forward'] else -1
            p = line.interpolate(s + 8.6 * q)
            before = line.interpolate(s + 7.6 * q)
            u, v = norm((p.x - before.x, p.y - before.y))
            shift = 0.0
            if r['median'] < 1.9:
                continue
            count += uturn_sign(a, index, p.x + v * shift, p.y - u * shift, p.z, atan2(v, u) + pi)
        if r['id'].startswith('U') and r['kind'] == 'turn':
            p, q = r['p'][0], r['p'][1]
            u, v = norm((q[0] - p[0], q[1] - p[1]))
            path = LineString(r['p'])
            spot = path.interpolate(path.length / 2)
            back = path.interpolate(path.length / 2 - 1)
            u, v = norm((spot.x - back.x, spot.y - back.y))
            for l in (3.6, 4.4, -3.9):
                x, y = spot.x + v * l, spot.y - u * l
                if index.free(x, y, H, 0.5):
                    count += uturn_sign(a, index, x, y, H, atan2(p[1] - q[1], p[0] - q[0]))
                    break
    model['turnBoards'] = dict(straightOrRight=ahead, uturn=count)
    print('Turn boards', model['turnBoards'])


def uturn_sign(a, index, x, y, z, angle):
    """Sign 6.3.1 facing the drivers who may turn."""
    if not index.vacancy(x, y, z, 2.2):
        return 0
    index.placed.append((x, y, z))
    c, s = cos(angle), sin(angle)
    block('pole', x - 0.09 * c, y - 0.09 * s, z + 1.36, 0.08, 0.08, 3.0, angle)
    a.box('steel', x - 0.03 * c, y - 0.03 * s, z + 2.45, 0.03, 0.76, 0.76, angle, True)
    a.panel(
        'uturn',
        (x + s * 0.36, y - c * 0.36),
        (x - s * 0.36, y + c * 0.36),
        z + 2.09,
        z + 2.81,
    )
    return 1
