"""Compare final BMAP choices with sign arrows and the pedestrian/parking geometry."""

from pathlib import Path
from scene import *
from math import degrees
from network import NAME
from bmap import loads
from shapely import STRtree
from lots import rect
from avenues import SURVEY_CROSSINGS
from flow import VP_COURTS
import bends, pedestrian_test


def check(s, pair, meta):
    roads = {r['id']: r for r in s['roads']}
    marks = {g['node']: g for g in s['overhead']}
    sets = {}
    hits = 0
    protected = STRtree([Polygon(p['outline']) for p in s['surveyIslands']])
    for a, b, i, j, w, trace, n in bends.paths(pair, meta):
        if n in marks:
            sets.setdefault((n, i), set())
            dx = add(trace[1], trace[0], -1)
            dy = add(trace[-1], trace[-2], -1)
            angle = atan2(dx[0] * dy[1] - dx[1] * dy[0], dx[0] * dy[0] + dx[1] * dy[1])
            sets[n, i].add(round(angle / (pi / 2)))
        q = LineString(trace)
        trouble = protected.query(q, predicate='dwithin', distance=1.521)
        assert not len(trouble), (a, b, i, j, trouble)
        hits += 1
    for n, g in marks.items():
        assert g['bottom'] > 5.85
        for i, k in enumerate(g['directions']):
            assert sets[n, i] == set(k), (n, g['road'], i, k, sets[n, i])
    assert len({q['way'] for q in s['surveyIslands']}) == 16
    assert len(s['surveyCrossings']) == len(SURVEY_CROSSINGS)
    for x in s['surveyCrossings']:
        assert str(SURVEY_CROSSINGS[x['junction'], x['road']]) == x['way']
        assert x['deviation'] < 0.25
    assert len(marks) >= 8
    for code in ('MY', 'OY'):
        ids = {l['node'] for l in s['lamps'] if l['code'] == code}
        assert ids <= marks.keys() and len(ids) == 4
    rows = s['lots']
    cars = s['staticCars']
    shapes = [rect(b['x'], b['y'], b['yaw'], max(b['length'], 4.65), 2.11) for b in cars]
    assert all(r['bays'] > 0 and r['placed'] <= r['bays'] for r in rows)
    assert sum(r['placed'] for r in rows) == len(shapes)
    # Cars beside the yard drives obey the same clearances as the cars in marked bays.
    cars = cars + s['yardCars']
    shapes += [rect(b['x'], b['y'], b['yaw'], max(b['length'], 4.65), 2.11) for b in s['yardCars']]
    assert len(s['yardCars']) > 100
    assert all(cars[i]['length'] < 4.64 for i in range(len(cars)))
    main = STRtree(
        [
            LineString(r['p']).buffer((r['width'] + r.get('median', 0)) * 0.5 + 0.2, cap_style='flat')
            for r in s['roads']
        ]
        + [LineString(r['p']).buffer(1.81) for r in s['walks']]
        + [Polygon(r) for r in s['junctionContours']]
    )
    stalls = STRtree(shapes)
    for i, area in enumerate(shapes):
        assert len(stalls.query(area, predicate='dwithin', distance=0.24)) == 1, (i, cars[i])
        assert len(main.query(area, predicate='intersects')) == 0, (i, cars[i])
    gate = s['estateGate']
    gate_dist = min(LineString(r['p']).distance(Point(gate['location'])) for r in s['roads'])
    assert gate_dist > 12.5 and nodes[gate['node']][2]['barrier'] == 'lift_gate'
    assert all(roads[k].get('residential') and roads[k]['limit'] == 20 for k in VP_COURTS)
    geometry = []
    for k in VP_COURTS:
        r = roads[k]
        source = unary_union([LineString([local(i) for i in byid[str(o)][0]]) for o in r['osm']])
        geometry.extend(Point(q).distance(source) for q in r['p'])
    return dict(
        **pedestrian_test.check(s, pair, meta),
        boards=len(sets),
        portal_sites=len(marks),
        crossings=len(s['surveyCrossings']),
        crossing_max_error_m=max(x['deviation'] for x in s['surveyCrossings']),
        island_area_m2=round(sum(x['area'] for x in s['surveyIslands'])),
        turns=hits,
        fence_m=round(sum(dist(p['start'], p['end']) for p in s['pedestrianFences'])),
        yards=len(VP_COURTS),
        yard_streets_m=round(sum(LineString(roads[k]['p']).length for k in VP_COURTS)),
        courtyard_max_offset_m=round(max(geometry), 2),
        gate_distance_m=round(gate_dist, 2),
        parking_lots=len(rows),
        marked=sum(x['bays'] for x in rows),
        parallel=sum(x['bays'] for x in rows if x['parallel']),
        cars=len(cars),
    )


if __name__ == '__main__':
    import sys

    if '--quick' in sys.argv:
        import traffic

        s = json.loads(Path('work/built.json').read_text('utf8'))
        pair, nav = traffic.assemble(s)
    else:
        s = json.loads(Path('work/scene.json').read_text('utf8'))
        nav = json.loads(Path('work/nav.json').read_text('utf8'))
        pair = [loads((Path('work/stage') / (NAME + x)).read_bytes()) for x in ('.bmap', '.add.bmap')]
    report = check(s, pair, nav)
    print(report)
    if '--quick' not in sys.argv:
        Path('work/survey-report.json').write_text(json.dumps(report, indent=2), 'utf8')
