"""Exercise the same street geometry and routing on empty worlds, without game files."""

import json
import os
from pathlib import Path
import sys


def check(mode):
    if not __debug__:
        raise RuntimeError("Включите assert. Запускайте Python без -O.")
    os.environ['CHELNY_OFFLINE'] = '1'
    os.environ.pop('CHELNY_PAK', None)
    import bmap, bends, check_surface, certify, network, pedestrian_test
    import priority_test, qa, route_test, traffic, vehicle_test
    import streetscape as streets
    from artmesh import Surfaces
    from district import POINTS

    fields = {}
    if mode == 'roads':
        scene = streets.layout()
        mesh = Surfaces()
        index = streets.RoadIndex()
        streets.paint(mesh, scene, index)
        streets.equipment(mesh, scene, index)
    else:
        import building_test, city_v2, qa_walks, survey_test

        scene = city_v2.build(full=False)
        fields['buildings'] = building_test.geometry(scene)
        assert not qa_walks.walk_issues(scene)
        assert len(scene['buildings']) > 0
    assert len(POINTS) == len(scene['starts'])
    pair, meta = traffic.assemble(scene)
    pair = [bmap.loads(bmap.dumps(world)) for world in pair]
    fields['graph'] = network.validate(pair, meta)
    fields['graph'].update(certify.validate_network(scene, pair, meta))
    fields['graph'].update(priority_test.verify_rules(scene, pair, meta))
    checks = vehicle_test.directions(pair, meta)
    fields['graph']['vehicle_lane_checks'] = checks['checks']
    fields['crossings'] = pedestrian_test.check(scene, pair, meta)
    fields['surface'] = check_surface.check(scene, 0.55)
    fields['geometry'] = qa.sweep(scene, pair, meta)
    fields['turns'] = bends.inspect(scene, pair, meta, True)
    fields['trips'] = len(route_test.trips(scene, pair, meta))
    if mode != 'roads':
        fields['survey'] = survey_test.check(scene, pair, meta)
    fields['mode'] = mode
    fields['game_runtime_tested'] = False
    report = Path('work/offline-' + mode + '.json')
    report.write_text(json.dumps(fields, ensure_ascii=False, indent=2), 'utf8')
    print(
        f"OK • {report} • {fields['trips']} маршрутов, "
        f"{checks['checks']} проверок полос, {len(scene['starts'])} стартов."
    )


if __name__ == '__main__':
    check(sys.argv[1])
