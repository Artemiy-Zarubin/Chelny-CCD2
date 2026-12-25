"""Road finishes and local signal equipment for the expanded district."""

from avenues import *
from shapely import STRtree, prepare
from shapely.ops import substring
from math import floor
from random import Random


def base():
    from subgrade import cover

    cover()
    xs = [-200, -199, *range(-190, -59, 10), 60, *range(70, 191, 10), 199, 200]
    # One continuous lower deck avoids intersecting collision faces in adjacent directions.
    sub = [(x, 2.55, top(x)) for x in xs]
    tracks('asphalt', sub, 47.91, 0.56, 0.05)
    for y in [-21.55, 26.65]:
        block('concrete', 0, y, 3.35, 396, 0.5, 7.2)
        for start, end in [(-198, -50.5), (-46, -17.5), (17.5, 40.5), (45.2, 198)]:
            block('rail', (start + end) / 2, y, H + 0.19, end - start, 0.38, 0.84)
        tracks('walk', [(x, y + (-1 if y > 0 else 1) * 1.95, top(x)) for x in xs], 3.2, 0.22, 0.07, 0.14)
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


def envelope(r):
    return r['width'] + r.get('median', 0.0)


def road_surface():
    base()
    median()
    for k, item in enumerate(roads):
        path = item['p']
        w = envelope(item)
        for i, (a, b) in enumerate(segments(path)):
            if k < 2 and abs(a[0] + b[0]) < 400:
                continue

            def direction(j):
                first, last = path[j : j + 2]
                return atan2(last[1] - first[1], last[0] - first[0])

            bearing = direction(i)
            joins = [bearing - direction(j) for j in (i - 1, i + 1) if 0 <= j < len(path) - 1]
            extension = 0.19 + (w + 0.87) * max([abs(math.tan(t * 0.5)) for t in joins] + [0])
            depth = (
                0.78 if k in (2, 3) and abs(a[1] + b[1]) * 0.5 < 55 or max(a[2], b[2]) > H + 0.1 else 0.32
            )
            surf = 'return' if item['kind'] == 'return' else 'asphalt'
            strip(
                surf,
                a,
                b,
                w + (0.82 if k < 4 else 0.55),
                depth,
                extension,
                -0.007 if item['kind'] == 'link' else 0,
            )
    from arterials import embankment

    embankment()
    for pos in [(-2.2, 1183), (-550, 15)]:
        block('asphalt', *pos, H - 0.22, 19, 21, 0.41, pi / 3 if pos[1] > 100 else 0)


def new_walks():
    paths = []
    ped = []
    for x in (-48.2, 42.85):
        for y, z in [(-21.87, 2.55), (2.55, 26.99)]:
            ped.append(dict(id='P' + str(x), p=[(x, y, H + 0.02), (x, z, H + 0.02)]))
    for y in (-19.31, 24.38):
        for i, j in [(-180, 0), (0, 180)]:
            ped.append(dict(id='W' + str(y), p=[(x, y, top(x) + 0.14) for x in range(i, j + 1, 10)]))

    def path(name, points, width=2.92):
        line = LineString(points)
        for i in [0, 1]:
            pts = [
                (x, y, H + 0.025)
                for x, y in substring(line, i * 0.5, (i + 1) * 0.5, normalized=True).coords
            ]
            tracks('walk', pts, width, 0.245, 0.35)
            ped.append(dict(id='Foot' + name, p=pts))

    path('Azatlyk', [(-457, -89), (-336, -89), (-247, -89), (-163, -89), (-63, -89)], 4.2)
    path('MiraSouth', [(41.5, -50), (42.7, -78), (42.92, -125), (44, -163)])
    path('MiraNorth', [(-48, 57), (-114, 54.1), (-228, 54.1)])
    path('Syuyumbike', [(-779, 29.3), (-711, 29.5), (-596, 28.96)])
    path('Tufana', [(-772, -26.4), (-597, -26.45), (-483, -26.1), (-362, -25.9)])
    path('Front601', [(55, -44.3), (131, -44.3), (201, -44.4)])
    from transit import walks

    walks(ped)
    from essen import front_promenade

    front_promenade(ped)
    from realwalks import promenades

    promenades(ped)
    from zebras import weave

    weave(ped)
    allwalk, cross = walkways(local, top, H)
    for r in allwalk:
        if r['id'].startswith(('WIn', 'WOut', 'WFork')):
            tracks('walk', r['p'], 2.34, 0.19, 0.3, -0.041)
            paths.append((r['id'], r['p'], False))
    for c in cross:
        line = LineString(next(r['p'] for r in roads if r['id'] == c['road']))
        at = line.project(Point(c['x'], c['y']))
        if min(at, line.length - at) > 10.0:
            continue
        pt = line.interpolate(10.3 if at < 10.0 else line.length - 10.3)
        dx = pt.x - c['x']
        dy = pt.y - c['y']
        c['osm_point'] = [c['x'], c['y']]
        c['x'] = pt.x
        c['y'] = pt.y
        for key in ('entry', 'exit'):
            u, v, h = c[key]
            step = (u + dx, v + dy, h)
            tracks('walk', [(u, v, h), step], 2.08, 0.22, 0.33, -0.03)
            paths.append(('WAccess' + c['id'], [(u, v, h), step], False))
            c[key] = step
    return ped, cross, paths


def starting_points():
    result = []
    from starts import STARTS

    for entry in STARTS:
        label, ident, pos, side = (entry[key] for key in ('title', 'road', 'xy', 'offset'))
        r = next((r for r in roads if r['id'] == ident), None)
        if r is None or abs(side) >= envelope(r) / 2:
            raise ValueError(f"{label} • проверьте код дороги {ident} и отступ {side}")
        line = LineString(offset(r['p'], side))
        d = line.project(Point(pos))
        p = line.interpolate(d)
        q = line.interpolate(d + 3)
        yaw = math.degrees(atan2(q.x - p.x, q.y - p.y))
        grade = math.degrees(math.atan2(q.z - p.z, 3))
        rise = q.z - p.z + relief_at(q.x, q.y) - relief_at(p.x, p.y)
        slope = math.degrees(math.atan2(rise, 3))
        result.append(dict(title=label, road=ident, pose=[p.x, p.y, p.z, yaw], pitch=slope, grade=grade))
    return result


def layout():
    boxes.clear()
    construct()
    road_surface()
    walks, cross, paths = new_walks()
    starts = starting_points()
    scene = dict(
        origin=SHIFT,
        extents=[W, L],
        reduce=[ASIDE, REDUCE],
        junctionPads=[[*p, 2 * RAD[k] + 1, 2 * RAD[k] + 1, HEAD[k]] for k, (p, t, s) in STOP.items()],
        spawn=starts[0]['pose'],
        starts=starts,
        boxes=boxes,
        roads=roads,
        walks=walks,
        activeWalks=walks,
        crossings=cross,
        terrain=FIT,
        buildings=[],
        paths=paths,
        source='© OpenStreetMap contributors, ODbL 1.0',
    )
    from traffic import assemble
    from network import validate

    pair, meta = assemble(scene)
    from carpet import pads

    pads(scene, pair, meta)
    print(validate(pair, meta))
    return scene


if __name__ == '__main__':
    from check_surface import check

    scene = layout()
    print(len(boxes))
    Path('work/bare.json').write_text(json.dumps(scene, ensure_ascii=False, separators=(',', ':')), 'utf8')
    check(scene, 0.86)


class RoadIndex:
    def __init__(self):
        self.lines = [LineString(r['p']) for r in roads]
        self.bodies = [
            line.buffer(envelope(r) * 0.5 + 0.46, cap_style='flat') for r, line in zip(roads, self.lines)
        ]
        self.pads = [Point(c).buffer(RAD[k] + 3) for k, (c, _, _) in STOP.items()]
        self.exclusion = unary_union([*self.bodies, *self.pads, box(-201, -22.1, 201, 27.1)])
        self.highway = unary_union(self.lines)
        self.index = STRtree(self.lines)
        self.placed = []
        self.hard = unary_union([*self.bodies, *self.pads])
        prepare(self.exclusion)
        prepare(self.hard)

    def free(self, x, y, z, margin=0.5, tall=False):
        p = Point(x, y)
        for k in self.index.query(p, predicate='dwithin', distance=25 + margin):
            line = self.lines[k]
            if not tall and abs(line.interpolate(line.project(p)).z - z) > 4.47:
                continue
            if line.distance(p) < envelope(roads[k]) * 0.5 + margin:
                return False
        return True

    def vacancy(self, x, y, z, d=3.1):
        return all((x - u) ** 2 + (y - v) ** 2 > d * d or abs(z - h) > 4 for u, v, h in self.placed)

    def sample(self, r, t, rev=False, over=0):
        line = self.lines[roads.index(r)]
        total = line.length
        s = total - t if rev else t
        p = line.interpolate(max(0, min(s, total)))
        q0 = line.interpolate(max(0, s - 0.85))
        q1 = line.interpolate(min(total, s + 0.85))
        u, v = norm((q1.x - q0.x, q1.y - q0.y))
        if rev:
            u, v = -u, -v
        return (p.x + over * v, p.y - over * u, p.z), atan2(v, u)


def longmark(a, tag, p, t0, t1, width, raiseBy=0.024):
    if t1 - t0 < 0.04:
        return
    q = substring(p, t0, t1)
    if q.geom_type == 'Point':
        return
    for u, v in segments(list(q.coords)):
        a.line(tag, u, v, width, raiseBy)


def paint(a, model, index):
    from uturns import covered, gap_at, medians
    from streetside import cracks, edged

    cracks(a)

    by = defaultdict(list)
    crossings = defaultdict(list)
    for x in model['zebraLinks']:
        if not x['crossroad']:
            crossings[x['road']].append(Point(x['point']))
    for node in model['nodes']:
        if len(node['arms']) < 3:
            continue
        for code, i, p, u, w, enter, leave in node['arms']:
            by[code].append((node['loc'], p))
    for k, r in enumerate(roads):
        path = r['p']
        line = index.lines[k]
        w = envelope(r) * 0.5
        n = r['n']
        perimeter = r['kind'] == 'belt'
        major = r['kind'] in ('belt', 'avenue', 'return')
        if (not major and line.length < 18) or r['kind'] == 'access':
            continue
        if n > 1:
            for j in range(1, n):
                center = not r['one'] and 2 * j == n
                d = r['width'] * (j / n - 0.5)
                d += math.copysign(r.get('median', 0.0) / 2, d) if not center else 0
                if center:
                    if n == 2 and not major:
                        continue
                    for side in (-1, 1):
                        pts = offset(path, side * (r.get('median', 0.0) * 0.5 + 0.17))
                        for u, v in segments(split(pts, 5) if r.get('uturns') else pts):
                            if not gap_at(r, add(u, add(v, u, -1), 0.5)):
                                a.line('line', u, v, 0.124, 0.021)
                    if r.get('median'):
                        route = split(path, 5)
                        cuts = [e[0] for e in by[r['id']]]
                        for u, v in segments(route):
                            if covered(r, line.project(Point(u))):
                                continue
                            if min([dist(p, u) for p in cuts] + [200]) < 20 and r['median'] < 4:
                                continue
                            if (
                                dist(u[:2], path[0][:2]) < 5
                                and '0' in r['ports']
                                or dist(v[:2], path[-1][:2]) < 5
                                and '-1' in r['ports']
                            ):
                                continue
                            if any(
                                index.lines[i].distance(Point(u)) < envelope(roads[i]) * 0.5 + 2.55
                                and abs(
                                    index.lines[i].interpolate(index.lines[i].project(Point(u))).z - u[2]
                                )
                                < 4.4
                                for i in index.index.query(Point(u), predicate='dwithin', distance=14)
                                if i != k
                            ):
                                continue
                            a.line('@turf', u, v, max(0.21, r['median'] - 0.12), 0.032)
                            for sign in (-1, 1):
                                t, q = offset([u, v], sign * max(0.1, r['median'] * 0.5 - 0.087))
                                a.line('@kerb', t, q, 0.17, 0.069)
                    continue
                if r['kind'] == 'ring':
                    if all(byid[str(i)][1].get('lane_markings') == 'no' for i in r['osm']):
                        continue
                    seg = LineString(offset(path, d))
                    cycle = seg.length / max(2, round(seg.length / 6.13))
                    for m in range(round(seg.length / cycle)):
                        longmark(a, 'line', seg, m * cycle, m * cycle + cycle * 0.333, 0.123, 0.032)
                    continue
                seg = LineString(offset(path, d))
                period = 11.6 if major else 8.3
                gaps = [seg.project(p) for p in crossings[r['id']]]
                for m in range(ceil(seg.length / period)):
                    start = m * period
                    end = min(seg.length, start + (3.91 if major else 2.64))
                    ports = {int(i) for i in r.get('ports', {})}
                    if 0 in ports and start < 25.5 or -1 in ports and end > seg.length - 25.5:
                        continue
                    if r['kind'] == 'service' and min(start, seg.length - end) < 4.5:
                        continue
                    if any(start - 1.83 < t < end + 1.83 for t in gaps):
                        continue
                    longmark(a, 'line', seg, start, end, 0.144 if major else 0.122, 0.023)
                if r.get('ports'):
                    for end in r['ports']:
                        first = end == '0'
                        span = min(25.3, seg.length / (2 if len(r.get('ports', {})) > 1 else 1))
                        lo = 5.4 if first else seg.length - span
                        hi = span if first else seg.length - 5.4
                        longmark(a, 'line', seg, max(0, lo), hi, 0.133)
        for sign in [-1, 1] if edged(r) else []:
            pts = offset(path, sign * (w - 0.12))
            gaps = (
                [pt for pt, p in by[r['id']]] if sign > 0 or not r['one'] or r['kind'] == 'service' else []
            )
            s = LineString(pts)
            at = 0
            for cut in sorted(set(s.project(Point(c)) for c in gaps)):
                stop = 11.0 if r['kind'] == 'ring' else 15.0
                longmark(a, 'line', s, at, max(0, cut - stop), 0.14, 0.026)
                at = min(cut + stop, s.length)
            longmark(a, 'line', s, at, s.length, 0.14 if major else 0.106, 0.024)
    medians(a, model)
    from striping import junction_lanes

    junction_lanes(a, model)


def sign(index, a, tag, x, y, z, angle, size=1.0, height=2.61):
    if not index.free(x, y, z, 0.42) or not index.vacancy(x, y, z, 2.38):
        return False
    index.placed.append((x, y, z))
    c, s = cos(angle), sin(angle)
    px = x - 0.106 * c
    py = y - 0.106 * s
    block('pole', px, py, z + (height - 0.12) * 0.5, 0.087, 0.087, height + 0.69, angle)
    if tag == 'crossing':
        a.box(
            'reflect',
            x - c * 0.042,
            y - s * 0.042,
            z + height,
            0.057,
            size * 1.29,
            size * 1.29,
            angle,
            True,
        )
    if tag in (
        'mira',
        'syu',
        'bel',
        'tufana',
        'mos',
        'vah',
        'kamaz',
        'azat',
        'stopline',
        'letter',
        'tat',
        'yash',
        'avto',
        'usman',
        'alish',
        'kutuy',
        'poly',
        'absal',
        'pob',
        'push',
        'essenpointer',
        'complex65',
        'complex48',
        'chul',
        'mash',
        'druz',
        'exam',
    ):
        span, l = (
            (1.51, 0.64)
            if tag == 'stopline'
            else (4.75, 0.97)
            if tag in ('syu', 'tufana', 'bel', 'mos', 'kamaz')
            else (4.38, 1.08)
        )
        a.box('steel', x - c * 0.084, y - s * 0.084, z + height, 0.082, span + 0.07, l + 0.06, angle, True)
        a.panel(
            tag,
            (x + s * span * 0.5, y - c * span * 0.5),
            (x - s * span * 0.5, y + c * span * 0.5),
            z + height - l * 0.5,
            z + height + l * 0.5,
        )
    else:
        k = 0.881 if tag in ('signalWarn', 'turnWarn', 'yield') else 1.0
        block(tag, x, y, z + height, 0.02, size, size * k, angle)
    return True


def signal_markings(a, model, index):
    for lamp in model['lamps']:
        x, y, z = lamp['point']
        u, v = lamp['dir']
        w = lamp['width']

        def at(d, l):
            return (x + d * u - l * v, y + d * v + l * u, z)

        count = lamp['count']
        left = -w if lamp['one'] else lamp['median'] * 0.5
        a.line('line', at(5.1, left), at(5.1, w), 0.44, 0.027)
        pole = lamp['xyz']
        index.placed.append(pole)

        def at_edge(i):
            return abs(i * 0.86) < w and (lamp['one'] or abs(0.86 * i) >= max(0.71, lamp['median'] * 0.5))

        for i in range(-floor(w / 0.86), floor(w / 0.86) + 1):
            if not lamp['one'] and abs(0.86 * i) < max(0.71, lamp['median'] * 0.5):
                continue
            a.line('zebra', at(0.36, i * 0.86), at(3.37, i * 0.86), 0.48, 0.027)
            if at_edge(i + 1):
                a.line('gold', at(0.36, i * 0.86 + 0.43), at(3.37, i * 0.86 + 0.43), 0.36, 0.026)
        yaw = atan2(v, u)
        sign(index, a, 'stopline', *at(7.08, w + 1.6), yaw, height=2.36)
        sign(
            index,
            a,
            'crossing',
            *at(-0.703 if lamp['code'] in ('MY', 'OY') else 0.96, w + 1.43),
            yaw,
            size=0.98,
        )
        sign(index, a, 'priority' if not lamp['phase'] else 'yield', *at(16, w + 1.51), yaw, size=1.16)
        sign(index, a, 'signalWarn', *at(87, w + 1.82), yaw, size=1.21)
        roadtag = NAMES[lamp['code']][1 - lamp['phase']]
        if lamp['code'] == 'OY' and lamp['roadId'] == 'Y+':
            roadtag = 'poly'
        if lamp['code'] == 'MY' and lamp['roadId'] == 'Y-':
            roadtag = 'alish'
        sign(index, a, roadtag, *at(35, w + 6.15), yaw, height=3.19)
        for i in range(count):
            off = left + (i + 0.5) * (w - left) / count
            for base in [20.0, 45.0]:
                turns = lamp['turns'][i]
                bend = -1 if 1 in turns else 1 if -1 in turns else 0
                a.line('line', at(base, off), at(base + 3.3, off), 0.18, 0.029)
                if bend:
                    a.line('line', at(base, off), at(base, off + bend * 0.84), 0.21, 0.029)
                    for y0 in [-1, 1]:
                        a.line(
                            'line',
                            at(base + y0 * 0.4, off + bend * 0.42),
                            at(base, off + bend * 1.12),
                            0.217,
                            0.029,
                        )
                if 0 in turns or not bend:
                    for y0 in [-1, 1]:
                        a.line('line', at(base + 0.74, off + y0 * 0.38), at(base - 0.36, off), 0.206, 0.029)
    for ref in model['crossings']:
        x, y = ref['x'], ref['y']
        w = ref['width'] * 0.5
        for j in range(-int(w / 0.81), int(w / 0.81) + 1):
            a.flat('zebra', x, y + j * 0.81, H + 0.024, 3.51, 0.452)
        for t in (1, -1):
            for lateral in [1.71, 2.21, 3.13]:
                if sign(
                    index,
                    a,
                    'crossing',
                    x - 3.1 * t,
                    y - (w + lateral) * t,
                    H,
                    pi if t > 0 else 0,
                    size=0.99,
                ):
                    break


def equipment(a, model, index):
    import bends, traffic

    # Lanes swing wide at a corner, so lamps and trees keep off the curves as well.
    index.turning = STRtree([LineString(t) for *_, t, _ in bends.paths(*traffic.assemble(dict(model)))])
    index.placed.extend(
        [(*p[:2], H) for q in model['walks'] if q['id'].startswith('Stop') for p in split(q['p'], 2.0)]
    )
    signal_markings(a, model, index)
    import boulevard

    boulevard.crossing_ends(a, model, index)
    from zebras import streetsigns

    streetsigns(a, model, index)
    index.placed.extend(
        [
            (*p[:2], H)
            for q in model['walks']
            if q['id'].startswith(('Zebra', 'Lip'))
            for p in split(q['p'], 2.3)
        ]
    )
    boulevard.frames(a, model, index)
    from uturns import boards

    boards(a, model, index)
    from priority import junction_equipment

    junction_equipment(a, model, index)
    yielding = {v['code'] for v in model['give_way']}
    for k, r in enumerate(roads):
        line = index.lines[k]
        l = line.length
        w = envelope(r) * 0.5
        splits = [
            line.project(Point(n['loc'])) for n in model['nodes'] if any(q[0] == r['id'] for q in n['arms'])
        ]
        major = r['kind'] in ('belt', 'avenue', 'return')
        for rev in [False] if r['one'] else [False, True]:

            def roadside(tag, t, size=1.0, height=2.61):
                for movement in (0, -3.3, 3.3, -7.2, 7.2, -16.3, 16.3):
                    if not 3 < t + movement < l - 3:
                        continue
                    if (
                        tag.startswith('speed')
                        and min(abs(d - (l - t - movement if rev else t + movement)) for d in splits) < 14
                    ):
                        continue
                    for shift in (1.36, 2.1, 2.88):
                        p, angle = index.sample(r, t + movement, rev, w + shift)
                        if sign(index, a, tag, *p, angle + pi, size, height):
                            return True
                return False

            if not rev:
                if r['id'] == 'Y-':
                    roadside('essenpointer', max(34, l * 0.109), height=3.12)
                if r['id'] == 'VP+':
                    roadside('complex65', 147, height=3.29)
                if r['id'] == 'Yfront':
                    roadside('essenpointer', 96, height=3.17)
                if r['id'] == 'O2+':
                    roadside('complex65', l - 142, height=3.29)
                if r['id'] == 'KBack':
                    roadside('complex65', l * 0.51, height=3.31)
            if major:
                if r['kind'] == 'return':
                    roadside('speed30', 23)
                    roadside('turnWarn', 64, 1.26)
                else:
                    for m in range(75, int(l - 48), 385 if r['kind'] == 'avenue' else 471):
                        roadside(
                            'speed' + str(r.get('limit_back', r['limit']) if rev else r['limit']), m, 1.07
                        )
                    if r['id'] in ('T+', 'T-'):
                        for px in (-118, 118):
                            roadside('speed60', line.project(Point(px, 0)), 1.02)
                    if (
                        r['kind'] == 'belt'
                        or r['kind'] == 'avenue'
                        and r['id'] not in ('M-', 'M+', 'T+', 'T-')
                    ):
                        for j in range(163, int(l - 60), 520):
                            name = r.get('name', 'kamaz')
                            if r['id'] == 'SD' and j > 830:
                                name = 'druz'
                            roadside(name, l - j if rev else j, height=3.35)
                    if r['id'] in ('M-', 'M+', 'T+', 'T-'):
                        roadside(
                            'mira' if r['id'][0] == 'M' else 'tufana',
                            line.project(Point(0, 0)) - 118,
                            1.0,
                            3.55,
                        )
            else:
                if l > 57 and r['kind'] != 'ring':
                    roadside('speed' + str(r['limit']), min(43, l * 0.36))
                if (
                    l > 33
                    and r['kind'] not in ('ring', 'access', 'turn')
                    and r['id'] not in yielding
                    and r['id'] != 'Yaccess'
                ):
                    roadside('yield', l - 16.0, 1.16)
                if r.get('name'):
                    roadside(r['name'], l * 0.44, height=3.12)
                if r['id'] == 'R80705114':
                    roadside('azat', 88, 1.0, 3.47)
            if not major and l < 120:
                continue
            for j in range(21, int(l - 11), 39 if major else 57):
                p, t = index.sample(r, j, rev, w + (2.11 if major else 1.65))
                if not index.free(*p, 1.71, True) or not index.vacancy(*p, 6):
                    continue
                if len(index.turning.query(Point(p[:2]), predicate='dwithin', distance=2.6)):
                    continue
                if any(dist(p[:2], center) < 40 for center, _, _ in STOP.values()):
                    continue
                if abs(p[0]) < 202 and -23 < p[1] < 27 and p[2] < H:
                    continue
                index.placed.append(p)
                block('streetlight', *p[:2], p[2] + 4.24, 2.91, 0.51, 8.94, t + pi / 2)
    for r in roads:
        if not (r['one'] and r['kind'] == 'avenue' and '0' in r['ports']):
            continue
        point = r['p'][0]
        u, v = tangent(r['p'], 0)
        w = r['width'] / 2
        for k in range(-floor(w / 0.86), floor(w / 0.86) + 1):
            t = k * 0.86

            def site(shift):
                return (point[0] + u * shift - v * t, point[1] + v * shift + u * t, point[2])

            a.line('zebra', site(0.36), site(3.37), 0.48, 0.027)
    for x in range(-184, 196, 37):
        if abs(x) < 25:
            continue
        for signum in (-1, 1):
            y = 2.55 + signum * 23.98
            if min(abs(x - t) for t in (-48.2, 42.85)) < 4:
                continue
            block('streetlight', x, y, top(x) + 4.22, 1.87, 0.44, 8.5, pi * 0.5 * signum)
    for y in (-110.0, 110.0):
        x = 17.64 if y < 0 else -17.76
        sign(index, a, 'speed60', x, y, H, -pi / 2 if y < 0 else pi / 2)
    for x, y, z in [(0, 34, H), (0, -31, H)]:
        sign(index, a, 'keepRight', x, y, z, pi * 0.5 if y > 0 else -pi * 0.5, 0.92, 1.79)
    for x, y in [(-143, -55.95), (136, -39.55), (-149, 39.05), (134, 36.57)]:
        sign(index, a, 'speed30', x, y, H, pi)
    for g, t in [(WEST, 0), (SOUTH, pi / 3)]:
        for i in (-1, 1):
            p = add(g, (cos(t), sin(t)), 42.0)
            q = add(p, (-sin(t), cos(t)), i * 3.35)
            sign(index, a, 'keepRight', *q, H, t + pi if i < 0 else t, 0.94, 1.91)
    import marked

    marked.draw(a, model, index)
    model['signs'] = dict(
        Counter(
            b[0]
            for b in boxes
            if b[0]
            in (
                'speed60',
                'speed40',
                'speed30',
                'speed20',
                'signalWarn',
                'crossing',
                'priority',
                'yield',
                'keepRight',
                'parkingSign',
                'turnWarn',
                'aheadRight',
                'mustRight',
                'transit',
                'noentry',
                'circleSign',
            )
        )
    )
