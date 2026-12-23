"""Local fast iteration on a subset of the baked buildings; no game invocation."""

from architecture import *
import artmesh
import sys
import facades
from collections import Counter
import housing
from shapely import STRtree
from time import perf_counter


def run():
    start = perf_counter()
    meta = json.loads(Path('work/built.json').read_text('utf8'))
    roads = STRtree([LineString(r['p']) for r in meta['roads']])
    lookup = {k: i + 262 for i, (k, _, _) in enumerate(ways)}
    allhits = not sys.argv[1:] or sys.argv[1] == 'all'

    class Counts(artmesh.Surfaces):
        def quad(self, key, *x):
            self.counts[key[0] if isinstance(key, tuple) else key] += 1

    a = Counts() if allhits else artmesh.Surfaces()
    model = dict(boxes=[], lamps=[], elevations=[])
    total = Counter()
    seen = set()
    for b in meta['buildings']:
        k = b['osm']
        if not allhits and k not in sys.argv[1:]:
            continue
        p = Polygon(b['outline'])
        t = byid[k][1]
        if k in CUSTOM:
            if k in seen:
                continue
            seen.add(k)
            p = orient_polygons(Polygon([local(node) for node in byid[k][0]]).buffer(0).simplify(0.22))
        d = p.distance(roads.geometries[roads.nearest(p)])
        style = facades.classify(k, t, b['floors'], housing.typology(k, t, b['floors']))
        if allhits and not facades.detailed(k, t, style, d, p):
            continue
        before = a.counts.total()
        ht = envelope(a, p, k, t, b['floors'], d, lookup[k], model['elevations'])
        total[style] += a.counts.total() - before
        if not allhits:
            print(k, b['name'], style, ht, round(d, 2), a.counts.total() - before)
    print(
        total,
        len(model['elevations']),
        a.counts.total(),
        [(k, v) for k, v in a.counts.items() if k[0] == '@'],
        round(perf_counter() - start, 1),
    )
    print('entries', sum(len(q.get('entry_nodes', [])) for q in model['elevations']))
    print('shops', sum(len(q.get('shopfronts', [])) for q in model['elevations']))
    if not allhits:
        a.flat('@turf', 2010.0, 2640.0, H - 0.115, 2304.0, 2304.0, 0)
        existing = {v['osm'] for v in meta['buildings']}
        unknown = set(sys.argv[1:]) - existing
        if unknown:
            raise ValueError(f'Нет контуров в сцене: {sorted(unknown)}')
        a.emit(model, preview=Path('work/preview'))
        Path('work/preview.json').write_text(json.dumps(model, ensure_ascii=False), 'utf8')


if __name__ == '__main__':
    run()
