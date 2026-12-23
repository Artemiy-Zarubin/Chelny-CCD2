"""Check the drivable portion independently from the rendered doorway."""

from scene import *
from check_surface import Surface
from polyakova import PETERS, MOSCOW
from collections import Counter


def check(s):
    floors = {v['osm']: v for v in s['buildings']}
    fronts = {v['osm']: v for v in s['elevations']}
    entrances = 0
    inferred = 0
    for k, num in (PETERS | MOSCOW).items():
        r = fronts[k]
        assert r['address'] == num
        if k in PETERS:
            assert floors[k]['address'] == num and floors[k]['floors'] == 10
        assert r['balconies'] > 10 and r['rooms'] > 16
        mapped = {n for n in byid[k][0] if nodes[n][-1].get('entrance') == 'staircase'}
        assert mapped == {q['node'] for q in r['entry_nodes']}, (k, num, mapped)
        entrances += len(mapped)
        inferred += len(r.get('estimated_entries', []))
    assert entrances == 90
    expected = {'370137857', '370137859', '370137870', '383768901', '387577274'}
    sample = Surface(s['boxes'])
    result = []
    observed = set()
    points = 0
    kamal = LineString(next(v['p'] for v in s['roads'] if v['id'] == 'KamalCourt'))
    for k in MOSCOW:
        p = Polygon(floors[k]['outline'])
        for r in fronts[k]['passages']:
            code = r['osm']
            observed.add(code)
            v, u = map(local, byid[code][0])
            assert dist(r['start'], v) < 0.001 and dist(r['finish'], u) < 0.001
            axis = LineString([v, u])
            assert abs(axis.intersection(p).length - dist(v, u)) < 0.32
            assert not r['head'] > float(byid[code][1].get('maxheight', 9.0))
            dx, dy = norm(add(u, v, -1))
            driven = code in ('370137857', '383768901')
            if driven:
                assert axis.difference(kamal.buffer(0.319)).is_empty
            span = 2.649 if driven else 2.062
            steps = ceil((axis.length + 4) / 0.177)
            ceiling = 0
            clearance = 100
            for i in range(steps + 1):
                along = (axis.length + 4.0) * i / steps - 2.0
                for j in range(-5, 6):
                    x = v[0] + dx * along - dy * span * j / 5
                    y = v[1] + dy * along + dx * span * j / 5
                    hits = list(sample.cast(x, y))
                    decks = [
                        z
                        for t, idx, b, z in hits
                        if t in ('asphalt', 'local', 'return') and abs(z - H) < 0.123
                    ]
                    assert decks, (code, along, j, x, y, hits)
                    surface = max(decks)
                    for tag, idx, lo, hi in hits:
                        if hi < surface + 0.126 or tag in ('paint', 'window', 'lamp', 'board'):
                            continue
                        assert lo - surface > 4.44, (code, along, j, x, y, tag, idx, lo, hi)
                        clearance = min(clearance, lo - surface)
                        if tag == 'concrete' and lo < surface + 6.0:
                            ceiling += 1
                    points += 1
            assert ceiling > 300 and abs(clearance - r['head']) < 0.086, (code, ceiling, clearance)
            result.append(
                dict(
                    building=fronts[k]['address'],
                    way=code,
                    width_m=r['width'],
                    clearance_m=round(min(clearance, r['head'] - 0.089), 3),
                    traffic_road=driven,
                )
            )
    assert observed == expected and len(result) == 5
    return dict(
        covered_drives=result,
        covered_probes=points,
        new_mapped_entrances=entrances,
        estimated_entrances=inferred,
    )


if __name__ == '__main__':
    import sys

    p = Path('work/built.json') if '--quick' in sys.argv else Path('work/scene.json')
    print(check(json.loads(p.read_text('utf8'))))
