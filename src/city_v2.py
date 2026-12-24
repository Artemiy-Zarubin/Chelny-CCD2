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
    from streetside import fences

    fences(a, scene, index)
    import landmarks

    landmarks.build(a, scene, index)
    import decor

    decor.build(a, scene, index, homes)
    import horizon

    horizon.build(a, scene)
    from carpet import carriageways

    carriageways(a, scene)
    print(
        'Geometry complete',
        round(perf_counter() - start, 1),
        Counter(b[0] for b in boxes),
        sum(a.counts.values()),
    )
    from exam import solve
    from traffic import assemble

    copy = dict(scene)
    scene['exam'] = solve(copy, *assemble(copy))
    Path('work/built.json').write_text(json.dumps(scene, ensure_ascii=False, separators=(',', ':')), 'utf8')
    if preview:
        a.emit(scene, preview=Path('work/preview'))
        from relief import lift, place

        data = {key: scene[key] for key in ('batches', 'images', 'reliefs')}
        data['boxes'] = [b[:9] for b in place(scene['boxes'], scene.get('anchors', ()))]
        data['lamps'] = [
            dict(q, xyz=[*q['xyz'][:2], q['xyz'][2] + lift(*q['xyz'][:2])]) for q in scene['lamps']
        ]
        views = json.loads(Path('data/views.json').read_text('utf8'))
        data['views'] = {
            k: [x, y, z + lift(x, y), u, v, w + lift(u, v), f] for k, (x, y, z, u, v, w, f) in views.items()
        }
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
