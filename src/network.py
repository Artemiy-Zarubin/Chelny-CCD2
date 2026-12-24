"""Paired navigation for build 262. IDs are local to the zone."""

from pathlib import Path
from collections import defaultdict, Counter
import math, json, copy
from bmap import loads, dumps
from scene import position, split, offset, norm, add, dist, H, top

BASE = Path('work/reference/Navigation')
NAME = 'CityDriveUnion_Part_1'
TYPES = [0, 1, 2, 3]


def key(p):
    return tuple(round(x, 3) for x in p)


def coords(pts):
    path = [position(*point) for point in pts]
    s = 0.0
    for i, p in enumerate(path):
        a, b = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        if i:
            s += dist(p, path[i - 1])
        direct = norm(add(b, a, -1))
        yield p, direct, s


def section(spec, first, num):
    from flow import profile

    ped = spec['kind'] == 'pedestrian'
    types, density = profile(spec)
    path = spec['p']
    count = spec['n']
    one = spec['one']
    w = spec['width'] / count
    # The game stores one-way roads against their direction, with negative lanes only.
    center = offset(path, -w * count / 2)[::-1] if one else path
    lanes = (
        [-i - 1 for i in range(count)]
        if one
        else [-i - 1 for i in range(count // 2)] + list(range(1, count // 2 + 1))
    )
    base = dict(
        name=('Footpath ' if ped else 'Road ') + str(50000 + num),
        area='',
        meta=[0, -1.0, 1.0, 0, 0],
        modes=types,
        options=[1] + [0] * 9,
        points=[],
        lanes=[],
        reserved=0,
        rules_a=[],
        rules_b=[],
        marks=[],
        zones=[],
        end=0,
    )
    ext = copy.deepcopy(base)
    ext['meta'] = [1, density, 1.0, 1, 0]
    ext['modes'] = []
    ext['options'] = [
        2,
        3 if count == 1 else 0,
        0,
        0,
        int(not ped and not one),
        int(not ped and not one),
        0,
        0,
        0,
        0,
    ]
    widths = [[ident, w] for ident in lanes]
    for i, (p, d, s) in enumerate(coords(center)):
        rx, rz = norm([-d[2], d[0]])
        mat = [rx, 0.0, rz, 0.0, 0.0, 1.0, 0.0, 0.0, *d, 0.0, *p, 1.0]
        base['points'].append(
            dict(
                id=first + i,
                matrix=mat,
                tangent=d,
                curve=[0.0] * 3,
                s=s,
                widths=widths,
                median=spec.get('median', 0.0),
            )
        )
        if not ped or not i:
            ext['points'].append(
                dict(
                    id=first + i,
                    matrix=[0.0] * 16,
                    tangent=[0.0] * 3,
                    curve=[0.0] * 3,
                    s=0.0,
                    widths=[] if ped else sorted(widths),
                    median=0.0,
                )
            )
    for ident in lanes:
        lane = dict(id=ident, flags=0, modes=types, samples=[])
        base['lanes'].append(lane)
        p = offset(
            path,
            w * (abs(ident) - 0.5 - count / 2)
            if one
            else math.copysign(w * (abs(ident) - 0.5) + spec.get('median', 0.0) / 2, ident),
        )
        if ident < 0 and not one:
            p.reverse()
        samples = [[*point, *d, 0.0, 0.0, 0.0, s] for point, d, s in coords(p)]
        ext['lanes'].append({**lane, 'samples': samples})
    if not ped:
        speed = spec['limit'] if one else spec.get('limit_back', spec['limit'])
        ext['rules_a'] = [dict(type='MaxSpeed', values=[0.0, 0.0, speed])]
        if not one:
            ext['rules_b'] = [dict(type='MaxSpeed', values=[0.0, 0.0, spec['limit']])]
        for ident in sorted(lanes):
            for side in [0, 1] if ident > 0 else [1, 0]:
                edge = side == 1 and abs(ident) == (count if one else count // 2)
                divider = side == 0 and abs(ident) == 1
                style = (
                    'SolidSingle'
                    if edge or (divider and one)
                    else 'SolidDouble'
                    if divider and (count > 2 or spec.get('median'))
                    else 'Dashed'
                )
                ext['marks'].append(dict(side=side, lane=ident, flag=0, style=style, interval=[0.0, -1.0]))
        if one:
            ext['marks'].append(dict(side=0, lane=1, flag=0, style='SolidSingle', interval=[0.0, -1.0]))
    return base, ext


def assemble(scene):
    from traffic import assemble as compile_traffic

    return compile_traffic(scene)


def validate(pair, meta):
    base, ext = pair
    start = meta['original_sections']
    at = meta['original_junctions']
    ids = [p['id'] for sec in base['sections'] for p in sec['points']]
    assert ids == list(range(len(ids)))
    incoming = {}
    outgoing = defaultdict(list)
    road_edges = set()
    pedestrians = 0
    links = defaultdict(set)
    lane_count = 0
    samples = 0
    for s, t in zip(base['sections'][start:], ext['sections'][start:], strict=True):
        assert s['name'] == t['name'] and len(s['lanes']) == len(t['lanes'])
        first, last = s['points'][0]['id'], s['points'][-1]['id']
        ped = s['modes'] == [4]
        pedestrians += int(ped)
        for lane in t['lanes']:
            a, b = (first, last) if lane['id'] > 0 else (last, first)
            path = lane['samples']
            assert len(path) > 1 and all(y[9] > x[9] for x, y in zip(path, path[1:]))
            assert all(math.isfinite(x) for sample in path for x in sample)
            lane_count += 1
            samples += len(path)
            if not ped:
                road_edges.add((a, b))
                incoming[b] = a
                outgoing[a].append(b)
    for b, t in zip(base['junctions'][at:], ext['junctions'][at:], strict=True):
        assert b['name'] == t['name']
        valid = {e[0] for e in b['endpoints']}
        for row in t['routes']:
            source = row['node']
            assert source in valid and source in incoming
            for c in row['choices']:
                for dest, weight in c['destinations']:
                    assert dest in valid and dest in outgoing and weight >= 0
                    for end in outgoing[dest]:
                        links[(incoming[source], source)].add((dest, end))
    assert set(links) == road_edges and all(links.values())

    def reach(e):
        todo = [e]
        seen = set()
        while todo:
            p = todo.pop()
            if p not in seen:
                seen.add(p)
                todo.extend(links[p] - seen)
        return len(seen)

    reachable = min(map(reach, road_edges))
    if reachable != len(road_edges):
        raise ValueError(('disconnected route graph', reachable, len(road_edges)))
    return dict(
        directed_sections=len(road_edges),
        min_reachable=reachable,
        walk_sections=pedestrians,
        lanes=lane_count,
        samples=samples,
    )


if __name__ == '__main__':
    import os

    if os.environ.get("CHELNY_OFFLINE") == "1":
        raise RuntimeError("Cannot deploy an offline graph")
    world = json.loads(Path('work/scene.json').read_text('utf8'))
    pair, meta = assemble(world)
    data = list(map(dumps, pair))
    stats = validate(list(map(loads, data)), meta)
    print(stats)
    Path('work/stage').mkdir(exist_ok=True)
    Path('work/scene.json').write_text(json.dumps(world, ensure_ascii=False, separators=(',', ':')), 'utf8')
    for f, blob in zip(('.bmap', '.add.bmap'), data):
        (Path('work/stage') / (NAME + f)).write_bytes(blob)
    Path('work/nav.json').write_text(json.dumps({**meta, **stats}, indent=2))
