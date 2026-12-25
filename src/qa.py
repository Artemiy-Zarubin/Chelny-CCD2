"""Spatial tests against the decoded level and actual binary traffic traces."""

from math import ceil, cos, sin, dist, radians
from collections import Counter
from shapely.geometry import LineString, Point
from scene import offset, SHIFT, fromworld
from check_surface import Surface
from distance import sample_line
from pathlib import Path
import json


def sweep(scene, pair, nav):
    grid = Surface(scene['boxes'])
    outcomes = Counter()
    for spec in scene['roads']:
        for side in (-1, 1):
            line = LineString(
                offset(spec['p'], side * ((spec['width'] + spec.get('median', 0.0)) * 0.5 - 0.25))
            )
            for x, y, h in sample_line(line, 0.2):
                for kind, i, lo, hi in grid.cast(x, y):
                    if kind in ('paint', 'walk', 'window', 'lamp', 'board'):
                        continue
                    assert hi <= h + 0.12 or lo >= h + 4.4, ('road edge', spec['id'], i, kind, x, y, h)
                outcomes['outer_edge_probes'] += 1
    for spec in scene['walks']:
        for at in (-0.64, 0, 0.64):
            line = LineString(offset(spec['p'], at))
            for x, y, h in sample_line(line, 0.2):
                hits = list(grid.cast(x, y))
                assert any(k == 'walk' and abs(hi - h) < 0.12 for k, i, lo, hi in hits), (
                    'walk gap',
                    spec['id'],
                    x,
                    y,
                    h,
                )
                for k, i, lo, hi in hits:
                    if k in ('paint', 'walk', 'window', 'lamp', 'board'):
                        continue
                    assert hi <= h + 0.12 or lo >= h + 2.25, (
                        'walk interference',
                        spec['id'],
                        x,
                        y,
                        h,
                        k,
                        i,
                    )
                outcomes['footway_probes'] += 1
    for test in scene['starts']:
        x, y, h, yaw = test['pose']
        a = radians(90 - yaw)
        s = radians(test['grade'])
        for u in (-2.4, -1.3, 0, 1.3, 2.4):
            for v in (-1.01, 0, 1.01):
                xx = x + u * cos(a) - v * sin(a)
                yy = y + u * sin(a) + v * cos(a)
                z = h + u * sin(s)
                hits = list(grid.cast(xx, yy))
                assert any(k == 'asphalt' and abs(hi - z) < 0.1 for k, i, lo, hi in hits), (
                    'start gap',
                    test,
                    xx,
                    yy,
                )
                assert all(hi < z + 0.1 or lo > z + 2.55 for k, i, lo, hi in hits), (
                    'start interference',
                    test,
                    hits,
                )
                outcomes['spawn_probes'] += 1
    graph = []
    max_error = 0.0
    for s, t, label in zip(
        pair[0]['sections'][nav['original_sections'] :],
        pair[1]['sections'][nav['original_sections'] :],
        nav['paths'],
        strict=True,
    ):
        walk = s['modes'] == [4]
        for lane in t['lanes']:
            rules = [] if walk else t['rules_a'] if lane['id'] < 0 else t['rules_b']
            velocity = rules[0]['values'][2] if rules else 0
            points = [fromworld(x, y, s0) for x, y, s0, *v in lane['samples']]
            line = LineString(points)
            if not walk:
                graph.append((line, velocity, label))
            for x, y, h in sample_line(line, 0.35):
                hits = list(grid.cast(x, y))
                roles = ('walk',) if walk else ('asphalt', 'return')
                err = min((abs(hi - h) for k, i, lo, hi in hits if k in roles), default=100.0)
                assert err < 0.1, ('BMAP', label, round(x, 3), round(y, 3), round(h, 3), err)
                max_error = max(max_error, err)
                outcomes['navigation_probes'] += 1
    for kind, x, y, z, _, _, _, a, _ in scene['boxes']:
        if not kind.startswith('speed'):
            continue
        pos = Point(x, y)
        num = int(kind[5:])
        ds = []
        for line, value, label in graph:
            if value != num:
                continue
            u = line.project(pos)
            p = line.interpolate(max(u - 1, 0))
            q = line.interpolate(min(line.length, u + 1))
            if (q.x - p.x) * cos(a) + (q.y - p.y) * sin(a) > -0.5:
                continue
            ds.append(line.distance(pos))
        # A lane ends well before a wide avenue, so the sign of a short link may stand past its end.
        assert ds and min(ds) < 6.0, (kind, x, y, min(ds, default=200))
        outcomes['matching_speed_signs'] += 1
    assert outcomes['matching_speed_signs'] >= 20
    for c in scene['crossings']:
        x, y = c['x'], c['y']
        assert any(line.distance(Point(x, y)) < 3.1 and name == c['road'] for line, _, name in graph), c
        outcomes['crossings'] += 1
    return dict(**outcomes, max_lane_z_error_m=round(max_error, 4))


if __name__ == '__main__':
    from bmap import loads

    s = json.loads(Path('work/scene.json').read_text('utf8'))
    nav = json.loads(Path('work/nav.json').read_text('utf8'))
    pair = [
        loads(Path('work/stage/CityDriveUnion_Part_1' + x + '.bmap').read_bytes()) for x in ('', '.add')
    ]
    print(sweep(s, pair, nav))
