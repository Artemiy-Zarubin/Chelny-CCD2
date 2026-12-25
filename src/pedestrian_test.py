"""Verify serialized pedestrian approaches, crossing targets, junction ownership and free paths."""

from collections import Counter, defaultdict
from scene import *
from shapely import STRtree
from flow import OPEN
from network import NAME
from bmap import loads
import bends


def check(s, pair, meta):
    base, ext = pair
    foot = set()
    owner = {}
    points = {}
    lanes = {}
    names = {}
    graph = defaultdict(set)
    crossings = {r['osm']: r for r in s['zebraLinks']}
    observed = {r['way']: r for r in s['surveyCrossings']}
    unsignaled = {r['ref']: r for r in s['midblock']}
    assert len(observed) == 16 and len(unsignaled) == 6
    assert len(crossings) == 22 and set(crossings) == observed.keys() | unsignaled.keys()
    start = meta['original_sections']
    at = meta['original_junctions']
    protected = []
    for i, (r, t, name) in enumerate(
        zip(base['sections'][start:], ext['sections'][start:], meta['paths'], strict=True)
    ):
        xyz = [fromworld(*z['matrix'][12:15]) for z in r['points']]
        first, last = r['points'][0]['id'], r['points'][-1]['id']
        for k, pos in ((first, xyz[0]), (last, xyz[-1])):
            assert k not in points
            points[k] = pos
            owner[k] = i
            names[k] = name
        if r['modes'] == [4]:
            assert sorted(z['id'] for z in t['lanes']) == [-1, 1]
            foot.add(i)
            if name.startswith('Lip'):
                assert abs(t['meta'][1] - OPEN) < 1e-6 and 0.8 < dist(xyz[0], xyz[-1]) < 1.008
            if name.startswith('Zebra'):
                protected.append(LineString(xyz))
        else:
            lanes[i] = [LineString([fromworld(*p[:3]) for p in l['samples']]) for l in t['lanes']]
    endpoints = {}
    signals = {v['header'][2]: v for v in ext['signals'][meta['original_signals'] :]}
    by_target = {}
    links = {}
    gaps = []
    for n, (b, t) in enumerate(zip(base['junctions'][at:], ext['junctions'][at:], strict=True)):
        tokens = [r[0] for r in b['endpoints']]
        assert tokens == [r[0] for r in t['endpoints']]
        assert all(k not in endpoints for k in tokens)
        endpoints.update({k: n for k in tokens})
        if owner[tokens[0]] not in foot:
            if tokens[0] in signals:
                phases = signals[tokens[0]]['phases']
                touched = set()
                for band in phases:
                    for m, d in band['moves']:
                        touched.update([tokens[m], tokens[d]])
                by_target.update({key: n for key in touched})
            continue
        assert len(tokens) == 2 and all(owner[k] in foot for k in tokens)
        u, v = tokens
        assert owner[u] != owner[v] and not t['routes']
        graph[owner[u]].add(owner[v])
        graph[owner[v]].add(owner[u])
        gap = dist(points[u], points[v])
        if t['extra'][0] < 0:
            gaps.append(gap)
            assert 0.395 < gap < 2.82, (names[u], names[v], gap)
        else:
            assert b['extra'][0] == -1 and not b['flag'] and not t['flag']
            assert frozenset(tokens) not in links
            links[frozenset(tokens)] = (t['extra'][0], fromworld(*b['matrix'][12:15]))
    assert len(links) == len(crossings)
    signs = STRtree([Point(x, y) for tag, x, y, *_ in s['boxes'] if tag == 'crossing'])
    shafts = STRtree(
        [
            Point(x, y)
            for tag, x, y, *_ in s['boxes']
            if tag in ('pole', 'streetlight', 'bench', 'stop', 'trash')
        ]
    )
    controls = {
        l['code']: {endpoints[lp['node']] for lp in s['lamps'] if lp['code'] == l['code']}
        for l in s['lamps']
    }
    target_counts = Counter()
    traffic_lanes = 0
    for ref, info in crossings.items():
        a, b = info['pedestrians']
        target, origin = links[frozenset([a, b])]
        assert target == info['target'] and names[target] == info['road'] and owner[target] not in foot
        assert all(names[k].startswith('Lip' + ref) for k in (a, b))
        line = LineString([points[a], points[b]])
        assert dist(line.interpolate(0.5, normalized=True).coords[0], origin) < 0.002
        assert dist(origin, info['point']) < 0.002
        assert all(line.crosses(l) for l in lanes[owner[target]]), ref
        traffic_lanes += len(lanes[owner[target]])
        assert LineString([local(i) for i in byid[ref][0]]).distance(Point(origin)) < 0.254
        assert not len(shafts.query(line, predicate='dwithin', distance=0.797)), (ref, 'obstacle')
        if info['crossroad']:
            assert by_target[target] in controls[info['crossroad']]
            assert info['crossroad'] == observed[ref]['junction']
            assert abs(observed[ref]['width'] + 0.058 - line.length) < 0.002
            target_counts[info['crossroad']] += 1
        else:
            assert target not in by_target and len(unsignaled[ref]['poles']) == 2
            assert all(
                len(signs.query(Point(p), predicate='dwithin', distance=0.05))
                for p in unsignaled[ref]['poles']
            )
    assert target_counts == {'MY': 8, 'OY': 8}
    seen = set()
    labels = {owner[z['pedestrians'][0]] for z in crossings.values()}
    components = []
    while labels - seen:
        todo = [next(iter(labels - seen))]
        component = set()
        while todo:
            k = todo.pop()
            if k in component:
                continue
            component.add(k)
            todo.extend(graph[k] - component)
        seen.update(component)
        count = len(component & labels)
        ends = sum(len(graph[k]) == 1 for k in component)
        assert all(len(graph[k]) in (1, 2) for k in component)
        assert (count, ends) in [(8, 0), (2, 2)], (count, ends)
        components.append(count)
    assert sorted(components) == [2, 2, 2, 8, 8]
    keep = STRtree(protected)
    near = sorted(
        LineString(trace).distance(keep.geometries[keep.nearest(LineString(trace))])
        for *_, trace, n in bends.paths(pair, meta)
    )
    assert near[0] > 2.411, near[:4]
    return dict(
        pedestrian_links=len(links),
        curb_approaches=2 * len(links),
        crossed_lanes=traffic_lanes,
        closed_walks=components.count(8),
        midblock_pairs=components.count(2),
        junction_targets=dict(target_counts),
        min_walk_connection=round(min(gaps), 3),
        turn_clearance=round(near[0], 3),
        new_foot_m=round(
            sum(LineString(w['p']).length for w in s['walks'] if w['id'].startswith(('Zebra', 'Lip')))
        ),
    )


if __name__ == '__main__':
    import sys

    if '--roads' in sys.argv:
        from traffic import assemble
        from bmap import dumps

        s = json.loads(Path('work/test-roads.json').read_text('utf8'))
        pair, nav = assemble(s)
        pair = [loads(dumps(p)) for p in pair]
    else:
        s = json.loads(Path('work/scene.json').read_text('utf8'))
        nav = json.loads(Path('work/nav.json').read_text('utf8'))
        pair = [loads((Path('work/stage') / (NAME + x)).read_bytes()) for x in ('.bmap', '.add.bmap')]
    print(check(s, pair, nav))
