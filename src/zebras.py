"""Paired pedestrian crossings on divided boulevards. All path references are OSM ways."""

from scene import *
from avenues import SURVEY_CROSSINGS
from shapely import STRtree
from shapely.ops import substring
from collections import defaultdict
from copy import deepcopy

SPACES = [
    ('374606019', '374605949', '374605848'),
    ('374605911', '374605996', '374605877'),
    ('374605915', '374606047', '374605849'),
    ('374605919', '374606003', '374605899'),
    ('374605991', '374605954', '1317419858 374606072 1317419857'),
    ('374605962', '374605933', '374605859'),
    ('374605960', '374605930', '374605858'),
    ('374605986', '374606006', '374605905'),
]
CORNERS = [
    ('374606019', '374605911', '124950840 374606060'),
    ('374605996', '374605915', '134229685 1009179706'),
    ('374606047', '374606003', '56690091 374605978'),
    ('374605919', '374605949', '1317419885 56690088 56690069'),
    ('374605991', '374605986', '1292387634 98713736 1317419860 98713717 1317419859'),
    ('374606006', '374605962', '165721663'),
    ('374605933', '374605930', '374605907 374605867'),
    ('374605960', '374605954', '1317419862 98713491 1317419861 1317419863 374605853'),
]


def walkway(first, last, keys):
    from heapq import heappop, heappush

    edge = defaultdict(list)
    for k in keys:
        ns, t = byid[k]
        assert t.get('highway') in ('footway', 'path', 'pedestrian') and t.get('access') not in (
            'no',
            'private',
        )
        for u, v in segments(ns):
            d = dist(local(u), local(v))
            edge[u].append((d, v))
            edge[v].append((d, u))
    start = min(edge, key=lambda n: dist(local(n), first))
    goal = min(edge, key=lambda n: dist(local(n), last))
    q = [(0, start, [])]
    seen = set()
    while q:
        d, node, walk = heappop(q)
        if node == goal:
            return [local(i) for i in walk + [node]]
        if node in seen:
            continue
        seen.add(node)
        for cost, n in edge[node]:
            if n not in seen:
                heappush(q, (d + cost, n, walk + [node]))
    raise ValueError((keys, first, last))


MIDBLOCK = [
    ('Y2+', '374605983', '374606065'),
    ('Y2-', '374606022', '98713599'),
    ('VP+', '383747344', '383747374'),
    ('VP-', '383747360', '1205608024 101396822'),
    ('VP+', '383747353', '383747359 1205608026'),
    ('VP-', '383747368', '1205608027 101396735'),
]
MEDIANS = [
    ('374605983', '374606022', '374605894'),
    ('383747344', '383747360', '383747322'),
    ('383747353', '383747368', '383747333'),
]


def edges():
    table = {r['id']: r for r in roads}
    for code, k, id in [
        *((code, k, str(i)) for (code, k), i in SURVEY_CROSSINGS.items()),
        *((None, k, i) for k, i, _ in MIDBLOCK),
    ]:
        road = table[k]
        w = road['width'] / 2
        path = LineString(road['p'])
        if code:
            s = path.length - 1.865 if road['ports'].get('-1') == code else 1.865
        else:
            ns, t = byid[id]
            assert t['footway'] == 'crossing' and any(
                nodes[n][2].get('crossing') == 'uncontrolled' for n in ns
            )
            point = path.intersection(LineString([local(i) for i in ns]))
            assert point.geom_type == 'Point' and not point.is_empty
            s = path.project(point)
        p = path.interpolate(s)
        u, v = norm(add(path.interpolate(s + 1).coords[0], path.interpolate(s - 1).coords[0], -1)[:2])
        yield (
            id,
            dict(
                road=k,
                code=code,
                w=w,
                dir=(u, v),
                point=[p.x, p.y],
                **{
                    side: (p.x + d * v * (w + 1.02), p.y - d * u * (w + 1.02))
                    for side, d in [('outside', 1), ('inside', -1)]
                },
            ),
        )


def paving(pts):
    for i, (p, q) in enumerate(segments(pts)):
        u, v = norm(add(q, p, -1)[:2])
        left = 0.694 if i else 0.144
        right = 0.694 if i + 2 < len(pts) else 0.144
        strip(
            'walk',
            (p[0] - left * u, p[1] - left * v, p[2]),
            (q[0] + right * u, q[1] + right * v, q[2]),
            2.284,
            0.209,
            0.029,
        )


def stub(ped, ref, side, record, join=None):
    p = record['point']
    d = norm(add(record[side], p, -1))
    w = record['w']
    length = 0.816 if join else 0.991
    pts = [(*add(p, d, w + 0.029 + t * length), H + 0.023) for t in (0.0, 0.26, 0.621, 1.0)]
    paving(pts)
    ped.append(dict(id='Lip' + ref + side, p=pts, osm=[ref], ends_at_crossing=[ref, None], join=join))


def mid_access(pos, code, ids, safe):
    x = pos[code]['outside']
    candidates = [local(i) for k in ids for i in byid[k][0]]
    goal = max(candidates, key=lambda pt: dist(pt, x))
    pts = [x]
    for pt in walkway(x, goal, ids):
        if dist(pt, pts[-1]) < 0.854:
            continue
        if len(safe.query(LineString([pts[-1], pt]), predicate='dwithin', distance=0.819)):
            break
        pts.append(pt)
    line = LineString(pts).simplify(0.22)
    if line.length > 42:
        line = substring(line, 0.0, 42)
    assert line.length > 4.5, (code, line)
    return line


def weave(ped):
    positions = dict(edges())
    safe = STRtree(
        [LineString(r['p']).buffer((r['width'] + r['median']) / 2, cap_style='flat') for r in roads]
    )
    meter = 0

    def add_run(name, line, ids):
        nonlocal meter
        assert not len(safe.query(line, predicate='dwithin', distance=0.804)), (name, list(line.coords))
        meter += line.length
        count = 2 if line.length > 8 else 1
        for half in range(count):
            section = substring(line, half / count, (half + 1) / count, normalized=True)
            pts = [(*pt, H + 0.023) for pt in section.coords]
            assert len(pts) > 1 and min(dist(p, q) for p, q in segments(pts)) > 0.02
            paving(pts)
            ped.append(dict(id='Zebra' + name + '_' + str(half), p=pts, osm=ids))

    joint = {}
    for side, group in [('inside', SPACES + MEDIANS), ('outside', CORNERS)]:
        for i, (a, b, way) in enumerate(group):
            ids = way.split()
            x, y = positions[a][side], positions[b][side]
            if dist(x, y) < 2.0:
                assert a == '383747353'
                xy = tuple((u + v) * 0.5 for u, v in zip(x, y))
                joint[a, side] = joint[b, side] = (*xy, H + 0.023)
                continue
            path = [x]
            for pt in walkway(x, y, ids):
                if min(dist(pt, path[-1]), dist(pt, y)) < 1.416:
                    continue
                if len(safe.query(Point(pt), predicate='dwithin', distance=1.016)):
                    continue
                path.append(pt)
            add_run(side + str(i), LineString([*path, y]).simplify(0.25), ids)
    for road, ref, ways in MIDBLOCK:
        ids = ways.split()
        add_run(ref, mid_access(positions, ref, ids, safe), ids)
    for ref, record in positions.items():
        for side in ('inside', 'outside'):
            stub(ped, ref, side, record, joint.get((ref, side)))
    print('Pedestrian crossings', len(positions), round(meter))
    return positions


def assemble_crossings(pair, parts, scene, ends, idx):
    from traffic import matrix

    pads = defaultdict(list)
    for spec, b in parts:
        if 'ends_at_crossing' not in spec:
            continue
        for end in (0, -1):
            ref = spec['ends_at_crossing'][end]
            if not ref:
                continue
            entries = ends[spec['ends'][end]]
            assert len(entries) == 1 and entries[0]['spec']['kind'] == 'pedestrian'
            pads[ref].append((b['points'][end]['id'], spec['p'][end]))
    scene['zebraLinks'] = []
    by_road = defaultdict(list)
    for group in ends.values():
        for arm in group:
            by_road[arm['spec']['id']].append(arm)
    for code, road, id in [
        *((code, k, str(i)) for (code, k), i in SURVEY_CROSSINGS.items()),
        *((None, k, i) for k, i, _ in MIDBLOCK),
    ]:
        pins = pads[str(id)]
        assert len(pins) == 2 and len({n for n, _ in pins}) == 2
        center = tuple((a + b) / 2 for a, b in zip(pins[0][1], pins[1][1]))
        if code:
            targets = [arm for arm in ends[code] if arm['spec']['id'] == road]
            assert len(targets) == 1, (code, road, len(targets))
            target = targets[0]
            assert dist(target['p'], center) < 2.1
        else:
            targets = [
                arm for arm in by_road[road] if LineString(arm['spec']['p']).distance(Point(center)) < 0.4
            ]
            assert len(targets) == 2, (road, id, len(targets))
            target = min(targets, key=lambda arm: dist(arm['p'], center))
            assert dist(center, target['p']) < 155.0
        junction = dict(
            name='Intersection ' + str(50000 + idx + len(scene['zebraLinks'])),
            flag=0,
            matrix=matrix(position(*center)),
            endpoints=[[n, 0, -1.0, 0, -1.0, 0] for n, _ in pins],
            routes=[],
            extra=[-1, 0, 0],
            links=[],
            ref=-1,
            polygons=[],
            markings=[],
        )
        supp = deepcopy(junction)
        supp['matrix'] = matrix([0.0, 0.0, 0.0])
        supp['extra'][0] = target['n']
        pair[0]['junctions'].append(junction)
        pair[1]['junctions'].append(supp)
        scene['zebraLinks'].append(
            dict(
                osm=str(id),
                crossroad=code,
                road=road,
                target=target['n'],
                pedestrians=[n for n, _ in pins],
                point=center,
            )
        )
    assert len(pads) == len(scene['zebraLinks'])


def streetsigns(a, scene, index):
    from streetscape import sign

    table = dict(edges())
    safe = STRtree([LineString(r['p']) for r in scene['walks']])
    scene['midblock'] = []
    for name, ref, _ in MIDBLOCK:
        record = table[ref]
        x, y = record['point']
        u, v = record['dir']
        w = record['w']
        yaw = atan2(v, u)

        def at(d, l):
            return x + u * d + v * l, y + v * d - u * l, H

        n = round(w / 0.843)
        for i in range(-n + 1, n):
            a.line('zebra', at(-1.672, i * 0.843), at(1.672, i * 0.843), 0.461, 0.028)
        supports = []
        for side in (-1, 1):
            for d in (2.43, 2.77, 3.126, 3.662, 4.228, 4.8):
                found = False
                for l in (1.161, 1.365, 1.707, 2.058):
                    base = at(-side * d, side * (w + l))
                    if len(safe.query(Point(base), predicate='dwithin', distance=1.332)):
                        continue
                    if sign(index, a, 'crossing', *base, yaw + pi, 0.983, 2.698):
                        supports.append(base)
                        found = True
                        break
                if found:
                    break
            else:
                raise ValueError(('missing sign', ref, side))
            a.flat('@path', *at(0, side * (w + 0.906))[:2], H + 0.047, 3.353, 1.608, yaw)
        scene['midblock'].append(dict(road=name, ref=ref, center=[x, y], poles=supports, stripes=n * 2 - 1))
