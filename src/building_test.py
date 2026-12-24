"""Independent scene/source and post-compilation checks for architectural details."""

from scene import *
from shapely import STRtree
from collections import Counter
import hashlib
from carpet import flat_rect
from facades import ARTWORK
from complexes import MODELS
from polyakova import MAPPED
import arcades_test
from math import degrees


def geometry(s):
    def key(row):
        # A drive under a house splits it into parts, each part has its own walls and doors.
        return row['osm'] + (f"/{row['part']}" if row.get('part') else '')

    houses = {key(b): b for b in s['buildings']}
    elevations = {key(r): r for r in s['elevations']}
    expected = {
        '52106038',
        '55483336',
        '55483296',
        '55483319',
        '52506863',
        '52506866',
        '52506867',
        '813684341',
        '813684342',
        '95860712',
        '430468354',
        '160955145',
        '160955147',
        '160955148',
        '160955149',
        '67195335',
        'rel16300971_1205976806',
        *MODELS,
        *MAPPED,
    }
    assert not expected - elevations.keys(), sorted(expected - elevations.keys())
    assert len(elevations) == len(s['elevations'])
    assert Counter({k: v.get('murals', 0) for k, v in elevations.items() if v.get('murals')}) == {
        '55483336': 1
    }
    candidates = {k: byid[k.split('/')[0]][1].get('building:levels') for k in elevations}
    walls = {k: Polygon(houses[k]['outline']) for k in elevations}
    count = 0
    worst = 0.0
    commercial = 0
    fronts = []
    lift = Counter()
    for k, data in elevations.items():
        p = walls[k]
        levels = candidates[k]
        lift[data['style']] += 1
        if levels and levels.isdigit():
            assert houses[k]['floors'] == int(levels), (k, levels)
        outline = Polygon([local(i) for i in byid[k.split('/')[0]][0]]).buffer(0)
        if k in expected:
            assert p.area / outline.area > 0.953, (k, p.area, outline.area)
        for door in data.get('entry_nodes', []):
            count += 1
            q = Point(door['point'])
            assert p.boundary.distance(q) < 0.017
            delta = q.distance(Point(local(door['node'])))
            assert delta < 2.1, (k, delta)
            worst = max(delta, worst)
        for spec in data.get('shopfronts', []):
            assert p.boundary.distance(Point(spec['point'])) < 0.017
            commercial += 1
    assert count > 350 and commercial > 20
    assert walls['55483336'].boundary.distance(Point(ARTWORK)) < 1.6
    collision = STRtree([flat_rect(b) for b in s['boxes'] if b[0] == 'house'])
    for k, p in walls.items():
        if not elevations[k].get('rooms'):
            continue
        contour = p.buffer(-0.178, join_style='mitre')
        if not contour.is_empty:
            ids = collision.query(contour.boundary, predicate='intersects')
            if len(ids):
                fronts.append((k, len(ids)))
    guides = s['guides']
    ground = unary_union([Polygon(p) for p in s['junctionContours']]).buffer(0.128)
    for guide in guides:
        assert ground.covers(LineString(guide['trace'])), guide
    assert {'MY', 'OY'} <= {k['code'] for k in guides}
    print('Window clearance', len(fronts), fronts[:8])
    assert len(s.get('islandBarriers', [])) == 4
    for b in s['islandBarriers']:
        assert nodes[b['node']][2]['barrier'] == 'jersey_barrier' and b['shift'] < 4.6
    assert not fronts, fronts
    return dict(
        **arcades_test.check(s),
        unique_buildings=len(elevations),
        essential_footprints=len(expected),
        elevations=lift,
        entries=count,
        worst_entry_shift_m=round(worst, 3),
        storefronts=commercial,
        projected_rooms=sum(q.get('rooms', 0) for q in elevations.values()),
        balconies=sum(q.get('balconies', 0) for q in elevations.values()),
        artwork='26/08',
        conflict_candidates=len(fronts),
        guided_junctions=len({r['code'] for r in guides}),
        guides=len(guides),
        marks=sum(t['marks'] for t in guides),
        pylon=s.get('mallPylon'),
        porches=s['porches'],
        shrubs=s['frontPlanting']['bushes'],
        trees=s['trees'],
    )


def packed(s):
    key = {item['role']: item for item in s['finishes']}
    assert {
        '@windows',
        '@blues',
        '@mir',
        '@storeboards',
        '@retail',
        '@cast',
        '@brick',
        '@kiln',
        '@stucco',
        '@asphalt',
        '@repair',
        '@kerb',
        '@path',
        '@turf',
    } <= key.keys()
    assert s['colors']['@mir'] == 1
    histogram = Counter()
    for batch in s['batches']:
        histogram[batch['material']] += batch['vertices'] // 4
    for role, info in key.items():
        # Ground is split along the relief, so the cooked count may only grow.
        assert histogram[info['material']] == s['faces'][info['material']] >= s['colors'][role], role
        if info['source'].startswith(('assets/textures/', 'work/textures/')):
            assert hashlib.sha256(Path(info['source']).read_bytes()).hexdigest() == info['sha256']
    return dict(materials=len(key), textured_faces=sum(histogram[rec['material']] for rec in key.values()))


if __name__ == '__main__':
    import sys

    s = json.loads(
        Path('work/' + ('built' if '--quick' in sys.argv else 'scene') + '.json').read_text('utf8')
    )
    result = geometry(s)
    if '--quick' not in sys.argv:
        result.update(packed(s))
        Path('work/building-report.json').write_text(
            json.dumps(result, ensure_ascii=False, indent=2), 'utf8'
        )
    print(result)
