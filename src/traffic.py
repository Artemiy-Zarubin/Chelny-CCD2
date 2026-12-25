"""Junctions in the simulation have physical length. Lane centres never share an endpoint."""

from scene import *
from junctions import STOP, green_axis
from bmap import loads, dumps
from flow import preferred, clusters, profile, transfer_cost
from collections import defaultdict
from math import tan
from copy import deepcopy
from shapely.ops import substring
from network import coords, BASE, NAME, key, section


def part(p, a, b):
    line = LineString(p)
    return list(substring(line, a, line.length - b).coords)


def site(q):
    return [round(f, 3) for f in q]


def rounded(path):
    """Cut the corners of a polyline twice, so that the direction at any cut follows the curve."""
    for _ in range(2):
        cuts = [
            tuple(x + (y - x) * t for x, y in zip(a, b))
            for a, b in zip(path, path[1:])
            for t in (0.25, 0.75)
        ]
        path = [path[0], *cuts[1:-1], path[-1]]
    return path


def tidy(path, reach=2.4):
    """Drop points that sit right at the ends: an outer lane folds back over such a short step."""
    keep = [
        p
        for k, p in enumerate(path)
        if k in (0, len(path) - 1) or min(dist(p, path[0]), dist(p, path[-1])) > reach
    ]
    return [p for k, p in enumerate(keep) if k == len(keep) - 1 or dist(p, keep[k + 1]) > 0.08]


# Least radius of a right turn: a truck cannot leave a lane whose every way on is sharper.
TRUCK_TURN, CAR_TURN = 10.8, 6.2


def ease(found):
    """Pull lane ends back from a corner until the outer lanes meet on a drivable curve."""
    nodes = defaultdict(list)
    for item in found:
        r = item['r']
        if 'joins' in r:
            continue
        reach = (r['width'] + r.get('median', 0)) / 2 - r['width'] / r['n'] / 2
        path = item['p']
        for end, at in ((0, item['ends'][0]), (1, item['ends'][1])):
            q = path[0] if end == 0 else path[-1]
            far = LineString(path if end == 0 else path[::-1]).interpolate(12).coords[0]
            unit = norm((far[0] - q[0], far[1] - q[1]))
            nodes[at].append(
                dict(
                    item=item,
                    end=end,
                    p=q,
                    d=unit,
                    reach=reach,
                    enter=not r['one'] or end == 1,
                    leave=not r['one'] or end == 0,
                    heavy=1 in profile(r)[0],
                    single=r['n'] == (1 if r['one'] else 2),
                )
            )
    for arms in nodes.values():
        for a in arms:
            for b in arms:
                if a is b or not a['enter'] or not b['leave']:
                    continue
                u, v = (-a['d'][0], -a['d'][1]), b['d']
                sine = u[0] * v[1] - u[1] * v[0]
                turn = atan2(sine, u[0] * v[0] + u[1] * v[1])
                narrow = a['single'] and b['single']
                if not -2.3 < turn < -0.45 and not (narrow and 0.45 < turn < 2.3):
                    continue
                p = (a['p'][0] + u[1] * a['reach'], a['p'][1] - u[0] * a['reach'])
                q = (b['p'][0] + v[1] * b['reach'], b['p'][1] - v[0] * b['reach'])
                w = (q[0] - p[0], q[1] - p[1])
                before = -(w[0] * v[1] - w[1] * v[0]) / sine
                after = (w[0] * u[1] - w[1] * u[0]) / -sine
                size = TRUCK_TURN if turn < 0 and a['heavy'] and b['heavy'] else CAR_TURN
                run = size * tan(abs(turn) / 2)
                for arm, need in ((a, before + run), (b, run - after)):
                    length = LineString(arm['item']['p']).length
                    trim = arm['item']['trim']
                    other = trim[1 - arm['end']]
                    room = min(28.0, 0.45 * length, length - other - 4.3)
                    trim[arm['end']] = max(trim[arm['end']], min(need, room))


def divide(model):
    points = Counter(key(p) for r in model['roads'] for p in r['p'])
    groups = clusters(model['roads'])
    pieces = []
    found = []
    for r in model['roads']:
        if 'joins' in r:
            groups[key(r['p'][0])] = groups[key(r['p'][-1])] = key(r['joins'])
        for end, point in r.get('meets', {}).items():
            groups[key(r['p'][int(end)])] = key(point)
    for r in model['roads']:
        start = 0
        turns = {key(u['point']) for u in r.get('uturns', ())}
        for j in range(1, len(r['p'])):
            if points[key(r['p'][j])] == 1 and key(r['p'][j]) not in turns and j != len(r['p']) - 1:
                continue
            pts = r['p'][start : j + 1]
            ports = r.get('ports', {})
            left = ports.get('0') if start == 0 else None
            right = ports.get('-1') if j == len(r['p']) - 1 else None
            endpoints = [left or key(pts[0]), right or key(pts[-1])]
            ends0 = endpoints[:]
            endpoints = [groups.get(k, k) for k in endpoints]
            if endpoints[0] == endpoints[1] and ends0[0] != ends0[1] and 'joins' not in r:
                start = j
                continue
            line = LineString(pts)
            length = line.length
            limit = 9.6 if r['kind'] == 'avenue' else 13 if r['kind'] == 'belt' else 7
            if r['kind'] == 'ring':
                limit = 6.9
            if r['kind'] == 'service':
                limit = 9.7
            cut = min(limit, length * 0.23)
            a = 0 if left else min(10.3, length * 0.29) if ends0[0] in groups else cut
            b = 0 if right else min(10.3, length * 0.29) if ends0[1] in groups else cut
            if 'joins' in r:
                a = b = 0
            found.append(dict(r=r, p=pts, ends=endpoints, trim=[a, b], last=j == len(r['p']) - 1))
            start = j
    ease(found)
    later = []
    for item in found:
        r, pts, endpoints = item['r'], item['p'], item['ends']
        a, b = item['trim']
        middle = part(pts, a, b)
        pinch = r.get('pinch') if item['last'] else None
        if pinch:
            # Three or four lanes narrow to the two lanes of the ring before the yield line.
            drop = r.get('drop', 1)
            lane = r['width'] / r['n'] * drop
            line = LineString(middle)
            gap = 9 + 6 * drop
            assert r['one'] and line.length > pinch + 60, (r['id'], line.length)
            near = offset(list(substring(line, line.length - pinch, line.length).coords), -lane / 2)
            middle = list(substring(line, 0, line.length - pinch - gap).coords)
            joint = (*line.interpolate(line.length - pinch - gap / 2).coords[0][:2], H)
            spec = dict(r, n=r['n'] - drop, width=r['width'] - lane)
            pieces.append(
                {**spec, 'p': tidy(split(near, 9.0)), 'ends': [key(joint), endpoints[1]], 'trim': [0, b]}
            )
            endpoints = [endpoints[0], key(joint)]
        halves = [(middle, endpoints)]
        if endpoints[0] == endpoints[1]:
            # The driver AI cannot enter a road that starts and ends at one junction.
            line = LineString(rounded(middle))
            joint = key(line.interpolate(0.5, normalized=True).coords[0])
            assert line.length > 24, (r['id'], line.length)
            halves = [
                (list(substring(line, 0, line.length / 2 - 9).coords), [endpoints[0], joint]),
                (list(substring(line, line.length / 2 + 9, line.length).coords), [joint, endpoints[1]]),
            ]
        for half, (path, ends) in enumerate(halves):
            samples = tidy(split(path, 9.0), 0.4 if len(halves) > 1 else 2.4)
            assert len(samples) > 1
            spec = dict(r, half=half) if len(halves) > 1 else r
            # The game confuses the two halves when their point numbers are neighbours.
            (later if half else pieces).append({**spec, 'p': samples, 'ends': ends, 'trim': [a, b]})
    pieces += later
    walks = model['activeWalks']

    def termini(way):
        return [key(way['p'][0]), key(way.get('join') or way['p'][-1])]

    counts = Counter(p for way in walks for p in termini(way))
    ramps = {termini(way)[1] for way in walks if 'ends_at_crossing' in way}
    for way in walks:
        ends = termini(way)
        crossing = 'ends_at_crossing' in way
        if crossing:
            assert counts[ends[0]] == 1 and counts[ends[1]] == 2, (way['id'], ends, counts[ends[1]])
            p = way['p']
        else:
            trim = [1.29 if v in ramps else 0.671 if counts[v] > 1 else 0.0 for v in ends]
            assert LineString(way['p']).length > sum(trim) + 0.36, (way['id'], trim)
            f = split(part(way['p'], *trim), 10.0)
            p = [q for i, q in enumerate(f) if i == len(f) - 1 or dist(q, f[i + 1]) > 0.03]
        pieces.append(
            dict(
                **{k: v for k, v in way.items() if k == 'ends_at_crossing'},
                id=way['id'],
                p=p,
                n=2,
                one=False,
                width=1.8,
                kind='pedestrian',
                median=0,
                ends=ends,
            )
        )
    return pieces


def matrix(p):
    return [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, *p, 1.0]


def arm_data(spec, base, ext, end):
    at = -1 - end if spec['one'] else end
    n = base['points'][at]['id']
    p = spec['p'][end]
    u = tangent(spec['p'], 0 if end == 0 else len(spec['p']) - 1)
    if end == -1:
        u = (-u[0], -u[1])
    enter = [l['id'] for l in ext['lanes'] if (l['id'] > 0) == (at == -1)]
    leave = [l['id'] for l in ext['lanes'] if l['id'] not in enter]
    w = 0.5 * (spec['width'] + spec.get('median', 0))
    return dict(
        n=n,
        enter=enter,
        leave=leave,
        spec=spec,
        end=at,
        begins=end == 0,
        p=p,
        d=u,
        w=w,
        name=base['name'],
        angle=atan2(u[1], u[0]),
    )


def offsetedge(arm, factor):
    x, y, z = arm['p']
    a, b = arm['d']
    w = factor * arm['w']
    return [x - w * b, y + w * a, z]


def corners(arms, world):
    out = []
    for arm, other in zip(arms, arms[1:] + arms[:1]):
        p, q = offsetedge(arm, 1), offsetedge(other, -1)
        gap = min(13, dist(p, q) * 0.4)
        a = add(p, (*arm['d'], 0), -gap)
        b = add(q, (*other['d'], 0), -gap)
        out.append(
            dict(
                pair=[arm['n'], other['n']],
                vertices=[matrix(add(world, position(*t))) for t in (p, a, b, q)],
            )
        )
    return out


LEFT = 0.79
UTURN = 0.09


def angle(a, b):
    return atan2(sin(b - a), cos(b - a))


def assign(arm, others, regulated=False, uturn=0.0):
    spec = arm['spec']
    source = arm['angle'] + pi
    opts = [
        (angle(source, t['angle']), t)
        for t in others
        if t is not arm
        and t['leave']
        and not (spec['kind'] == 'return' and t['spec']['id'] == spec['id'] and spec.get('half') != 0)
    ]
    forward = [p for p in opts if abs(p[0]) < 2.77]
    if forward:
        opts = forward
    if regulated:
        # Straight or right only: every surveyed signal carries this restriction.
        if any(abs(turn) < LEFT for turn, _ in opts):
            opts = [p for p in opts if p[0] < LEFT]
    opts.sort(key=lambda t: -t[0])
    count = len(arm['enter'])
    assert count > 0 and opts, (spec['id'], arm['p'], 'exit')
    dest = [[] for _ in range(count)]
    same = next((target for _, target in opts if target['spec']['id'] == spec['id']), None)
    if same is None:
        same = next(
            (
                target
                for f, target in opts
                if abs(f) < 0.38 and target['spec']['kind'] in ('belt', 'avenue', 'return')
            ),
            None,
        )

    def give(i, t, w):
        dest[i].append([t['n'], transfer_cost(arm, t, angle(source, t['angle']), w)])

    if same is not None:
        for i in range(count):
            give(i, same, 1.0)
        for turn, t in opts:
            if t == same:
                continue
            w = 2.7 if spec['kind'] == 'ring' else 0.28 if spec['kind'] == 'link' else 0.17
            give(0 if turn > 0 else count - 1, t, w)
    else:
        for k, (_, t) in enumerate(opts):
            lo = k * count // len(opts)
            hi = (k + 1) * count // len(opts)
            for i in range(lo, max(lo + 1, hi)):
                give(i, t, 1.0)
    if spec['kind'] == 'ring' and len(opts) > 1 and count > 1:
        outer = dest[-1]
        if len(outer) > 1:
            outer[:] = [p for p in outer if p[0] != same['n']]
    if uturn:
        dest[0].append([arm['n'], uturn])
    for row in dest:
        if row and not any(w for n, w in row):
            # The only way on is closed: take the straightest open one instead.
            ways = [t for f, t in sorted(opts, key=lambda p: abs(p[0])) if transfer_cost(arm, t, 0.0, 1.0)]
            row[0] = [ways[0]['n'] if ways else row[0][0], 1.0]
    total = sum(w for row in dest for n, w in row)
    assert all(dest)
    choices = [
        dict(lane=i + 1, settings=[1, 255], destinations=[[n, w / total] for n, w in row])
        for i, row in enumerate(dest)
    ]
    return dict(node=arm['n'], choices=choices)


def controls(label, arms, junction, pattern, model):
    center, t0, t1 = STOP[label]
    idx = {a['n']: k for k, a in enumerate(arms)}
    phases = [[], []]
    for row in junction['routes']:
        a = arms[idx[row['node']]]
        band = green_axis(label, a)
        for n in sorted(set(n for row2 in row['choices'] for n, w in row2['destinations'])):
            phases[band].append([idx[a['n']], idx[n]])
        x, y, h = a['p']
        ux, uy = a['d']
        w = a['w']
        s = a['spec']
        shift = 4.2
        pole = [x + shift * ux - (w + 1.15) * uy, y + shift * uy + (w + 1.15) * ux, h]
        face = math.degrees(atan2(-ux, -uy)) + 90
        model['lamps'].append(
            dict(
                node=a['n'],
                road=a['name'],
                code=label,
                side=a['end'] == 0,
                begins=a['begins'],
                phase=band,
                xyz=pole,
                yaw=face,
                point=[x, y, h],
                dir=[ux, uy],
                width=w,
                median=s.get('median', 0),
                one=s['one'],
                roadId=s['id'],
                count=len(a['enter']),
                turns=[
                    sorted(
                        set(
                            round(angle(a['angle'] + pi, arms[idx[n]]['angle']) / (pi * 0.5))
                            for n, w in choice['destinations']
                        )
                    )
                    for choice in row['choices']
                ],
            )
        )
    signal = deepcopy(pattern)
    signal['header'][2] = arms[0]['n']
    signal['devices'] = []
    signal['phases'] = [dict(seconds=float(t), moves=p, other=[0, 0]) for t, p in zip([t0, t1], phases)]
    assert all(phases)
    return signal


def assemble(scene):
    import os

    if os.environ.get('CHELNY_OFFLINE') == '1':

        def empty_world():
            return dict(sections=[], junctions=[], groups=[], streets=[], reserved=0, signals=[])

        pair = [empty_world(), empty_world()]
        signal_template = dict(header=[0, 0, 0, 0], program='', options=[0] * 54, devices=[], phases=[])
    else:
        pair = [loads((BASE / (NAME + s)).read_bytes()) for s in ('.bmap', '.add.bmap')]
        signal_template = pair[1]['signals'][6]
    start = len(pair[0]['sections'])
    at = len(pair[0]['junctions'])
    before = len(pair[1]['signals'])
    rings = len(pair[1]['groups'])
    specs = divide(scene)
    ends = defaultdict(list)
    idx = sum(len(s['points']) for s in pair[0]['sections'])
    scene['lamps'] = []
    scene['nodes'] = []
    walking = []
    circles = defaultdict(list)
    for num, spec in enumerate(specs):
        base, ext = section(spec, idx, num)
        if 'ends_at_crossing' in spec:
            walking.append((spec, base))
        if spec['kind'] == 'ring':
            circles[spec['id']].append(base['points'][0]['id'])
        for obj, item in zip(pair, (base, ext)):
            obj['sections'].append(item)
        for end in (0, -1):
            arm = arm_data(spec, base, ext, end)
            ends[spec['ends'][end]].append(arm)
        idx += len(base['points'])
    # Without a group the game treats each ring as a chain of plain T-junctions.
    for nodes in circles.values():
        pair[1]['groups'].append(dict(nodes=nodes, data=[1, 1, 1, 1, 48, 48, 15.0]))
    turns = {key(u['point']): u['forward'] for r in scene['roads'] for u in r.get('uturns', ())}
    for i, (pt, arms) in enumerate(ends.items()):
        ped = arms[0]['spec']['kind'] == 'pedestrian'
        if len(arms) < 2:
            if not ped:
                raise AssertionError(('unmatched end', pt, arms[0]['spec']['id']))
            continue
        origin = (*STOP[pt][0], H) if isinstance(pt, str) else pt
        if any('half' in a['spec'] for a in arms) and len(arms) > 2:
            # The game finds which end of a road meets the junction by the distance to its centre.
            # In the centre of a turning loop every point is equally far, so step towards the street.
            origin = tuple(sum(a['p'][k] for a in arms) / len(arms) for k in range(3))
        arms.sort(key=lambda a: atan2(a['p'][1] - origin[1], a['p'][0] - origin[0]))
        if isinstance(pt, str):
            first = next(j for j, a in enumerate(arms) if a['enter'] and not green_axis(pt, a))
            arms = arms[first:] + arms[:first]
        loc = position(*origin)
        flag = int(len(arms) == 2 and not ped and pt not in turns)
        junction = dict(
            name='Intersection ' + str(50000 + i),
            flag=flag,
            matrix=matrix(loc),
            endpoints=[[a['n'], 0, -1.0, 0, -1.0, 0] for a in arms],
            routes=[],
            extra=[-1, 0, 0],
            links=[],
            ref=-1,
            polygons=[],
            markings=[],
        )
        supp = deepcopy(junction)
        supp['matrix'] = matrix([0.0, 0.0, 0.0])
        if not ped:
            supp['polygons'] = corners(arms, loc)
            priority = preferred(arms)
            for j, a in enumerate(arms):
                if a['n'] in priority:
                    supp['endpoints'][j][1] = 1
                if not a['enter']:
                    continue
                back = pt in turns and (a['end'] == -1) == turns[pt]
                supp['routes'].append(assign(a, arms, isinstance(pt, str), UTURN if back else 0.0))
                if isinstance(pt, str):
                    supp['endpoints'][j][1:3] = [int(green_axis(pt, a)), 5.0]

            if isinstance(pt, str):
                control = controls(pt, arms, supp, signal_template, scene)
                pair[1]['signals'].append(control)
            scene['nodes'].append(
                dict(
                    loc=origin,
                    name=junction['name'],
                    priority=sorted(priority),
                    **({'uturn': True} if pt in turns else {}),
                    arms=[
                        [a['spec']['id'], a['n'], a['p'], a['d'], a['w'], len(a['enter']), len(a['leave'])]
                        for a in arms
                    ],
                )
            )
        pair[0]['junctions'].append(junction)
        pair[1]['junctions'].append(supp)
    if walking:
        from zebras import assemble_crossings

        assemble_crossings(pair, walking, scene, ends, len(ends))
    return pair, dict(
        original_sections=start,
        original_junctions=at,
        original_streets=len(pair[1]['streets']),
        original_signals=before,
        original_groups=rings,
        rings=len(circles),
        new_sections=len(specs),
        new_junctions=len(pair[0]['junctions']) - at,
        paths=[s['id'] for s in specs],
        signals=len(pair[1]['signals']) - before,
        lights=len(scene['lamps']),
    )
