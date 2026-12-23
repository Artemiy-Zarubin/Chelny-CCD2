"""Compile the expanded Naberezhnye Chelny district for CCD2 build 262."""

from streetscape import *
import district_detail, architecture, artmesh
from time import perf_counter


def build(full=True, preview=False):
    start = perf_counter()
    scene = layout()
    a = artmesh.Surfaces()
    index = RoadIndex()
    paint(a, scene, index)
    equipment(a, scene, index)
    print('Roads ready', round(perf_counter() - start, 1), len(boxes), scene['signs'])
    district_detail.plaza(a, scene, index)
    main = unary_union(
        [
            *[b for r, b in zip(roads, index.bodies) if not r.get('residential')],
            *index.pads,
            box(-201, -22.1, 201, 27.1),
        ]
    )
    boundary = main.buffer(2.93, quad_segs=3).union(index.exclusion.buffer(0.56, quad_segs=3))
    prepare(boundary)
    homes = architecture.build_footprints(a, scene, boundary, index.highway)
    assert architecture.SPECIAL <= {r['osm'] for r in scene['buildings']}
    district_detail.streets(a, scene, index, homes)
    from carpet import carriageways

    carriageways(a, scene)
    print(
        'Geometry complete',
        round(perf_counter() - start, 1),
        Counter(b[0] for b in boxes),
        sum(a.counts.values()),
    )
    Path('work/built.json').write_text(json.dumps(scene, ensure_ascii=False, separators=(',', ':')), 'utf8')
    if preview:
        a.emit(scene, preview=Path('work/preview'))
        data = {key: scene[key] for key in ('boxes', 'lamps', 'batches', 'images')}
        Path('work/preview.json').write_text(
            json.dumps(data, ensure_ascii=False, separators=(',', ':')), 'utf8'
        )
    elif full:
        from qa_walks import walk_issues

        assert not walk_issues(scene)
        a.emit(scene)
    print('Build time', round(perf_counter() - start, 1))
    return scene


if __name__ == '__main__':
    import sys

    if '--preview' in sys.argv:
        build(full=False, preview=True)
    else:
        world = build()
        Path('work/scene.json').write_text(
            json.dumps(world, ensure_ascii=False, separators=(',', ':')), 'utf8'
        )
