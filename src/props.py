"""Additional references to mesh assets already installed by the user."""

from overlay import pack, string
from district import name_tag
from math import sin, cos, pi

HOLDER = 'Infastructure/RoadSign/Meshes/'
ADDITIONS = [
    ('speed60', HOLDER + 'ProhibitionSigns/SM_Sign_274_60', (0.01, 0.90, 0.90), (0.0, 0.0, 0.0)),
    ('speed30', HOLDER + 'ProhibitionSigns/SM_Sign_274_30', (0.01, 0.90, 0.90), (0.0, 0.0, 0.0)),
    ('speed20', HOLDER + 'ProhibitionSigns/SM_Sign_274_20', (0.01, 0.90, 0.90), (0.0, 0.0, 0.0)),
    ('crossing', HOLDER + 'SpecialSigns/SM_Sign_350', (0.01, 0.9, 0.9), (0.0, 0.0, 0.0)),
    ('bench', 'Enviroment/Atlas_03/SM_Bench01_LOD0', (2.0, 0.3542, 0.45), (0, 0.006, 0.225)),
    ('trash', 'Enviroment/Atlas_03/SM_Trashbin_LOD0', (0.43, 0.4206, 0.838), (0.0, 0.0, 0.419)),
    ('stop', 'Enviroment/Busstop/SM_Busstop_LOD0', (4.06, 1.158, 2.387), (0, 0.0154, 1.1935)),
    (
        'fountain',
        'Enviroment/Atlas_08/SM_Fountain_circle_SM_Fountain_circle',
        (4.04, 4.04, 0.78),
        (0.0, 0.0, 0.2613),
    ),
    ('shrub', 'Foliage/Teucrium/SM_TeucriumBush', (2.5984, 2.7762, 1.5508), (-0.1078, -0.0271, 0.6198)),
    ('canopy', 'Foliage/Tree_01/SM_Tree_01', (16.4658, 16.2754, 14.2396), (0.1482, -0.1824, 7.025)),
    ('birch', 'Foliage/SM_Populus/SM_Populus_lod0', (1.97, 2.11, 3.87), (0.037, -0.046, 1.931)),
    ('linden', 'Foliage/Platan/SM_Platan_lod0', (4.16, 4.11, 6.92), (0.0, 0.0, 3.461)),
    ('spruce', 'Foliage/Cypress/SM_Cypress_Lod0', (1.64, 1.63, 8.13), (-0.038, -0.016, 4.065)),
]
for key, group, num in [
    ('speed40', 'Prohibition', '274_40'),
    ('yield', 'Priority', '205'),
    ('priority', 'Priority', '306'),
    ('noentry', 'Prohibition', '267'),
    ('keepRight', 'Mandatory', '222'),
    ('signalWarn', 'Warning', '131'),
    ('parkingSign', 'Directions', '314'),
    ('transit', 'Directions', '224'),
    ('aheadRight', 'Mandatory', '214'),
    ('mustRight', 'Mandatory', '209'),
    ('turnWarn', 'Warning', '103'),
    ('stopSign', 'Priority', '206'),
    ('circleSign', 'Mandatory', '215'),
]:
    a, b = (
        (1.14, 0.996)
        if group == 'Warning' or key == 'yield'
        else (1.222, 1.222)
        if key == 'priority'
        else (0.83, 0.83)
        if key == 'stopSign'
        else (0.72, 0.72)
        if key == 'transit'
        else (0.9, 0.9)
    )
    ADDITIONS.append((key, HOLDER + group + 'Signs/SM_Sign_' + num, (0.01, a, b), (0.0, 0.0, 0.0)))
SHAPES = {key: (-2402 - 2 * n, dims, pivot) for n, (key, path, dims, pivot) in enumerate(ADDITIONS)}
SHAPES['streetlight'] = (-2170, (2.7598, 0.3644, 6.5072), (0.0, 0.0, 3.2536))
SHAPES['tree'] = (-2316, (7.64, 8.24, 6.67), (0.0, 0.0, 3.335))


def batch_ref(i):
    return -2402 - 2 * (len(ADDITIONS) + i + 1)


def material_ref(model, batch):
    from artmesh import MATERIAL

    name = batch.get('material', MATERIAL)
    if name == MATERIAL:
        return batch_ref(-1)
    return batch_ref(
        len(model['batches']) + next(i for i, s in enumerate(model['finishes']) if s['material'] == name)
    )


def imports(m, entries, model=None):
    assert len(m.imp) == 2400 and m.name(-2322) == 'SM_Sign_274'
    names = list(m.names)
    records = []
    labels = [(role, asset, -2322) for role, asset, _, _ in ADDITIONS]
    if model and model.get('batches'):
        from artmesh import MATERIAL

        labels.append(('material', 'Chelny/' + MATERIAL, -839))
        labels.extend(('batch', 'Chelny/' + b['name'], -2322) for b in model['batches'])
        labels.extend(('material', 'Chelny/' + s['material'], -839) for s in model.get('finishes', []))
    for j, (role, asset, base_type) in enumerate(labels):
        if (
            not asset.startswith('Chelny/')
            and 'CityCarDriving2/Content/Common/' + asset + '.uasset' not in entries
        ):
            raise ValueError(asset)
        idx = -2402 - 2 * j
        assert idx == -len(m.imp) - len(records) - 2
        for label, base, outer in [
            ('/Game/Common/' + asset, -1742, 0),
            (asset.rsplit('/', 1)[1], base_type, idx + 1),
        ]:
            last = label.rsplit('_', 1)[-1]
            number = 0
            if last.isnumeric() and str(int(last)) == last:
                label = label.rsplit('_', 1)[0]
                number = int(last) + 1
            if label not in names:
                names.append(label)
            imp = list(m.imp[base])
            imp[4] = outer
            imp[5] = imp[7] = names.index(label)
            imp[6] = imp[8] = number
            records.append(imp)
    added = names[len(m.names) :]
    return (
        len(added),
        b''.join(string(a) + name_tag(a) for a in added),
        b''.join(pack('10i', *imp) for imp in records),
    )


def pivot(box):
    role, x, y, z, sx, sy, sz, a, p = box
    _, size, centre = SHAPES[role]
    scale = [a / b for a, b in zip((sx, sy, sz), size)]
    dx, dy, dz = [v * s for v, s in zip(centre, scale)]
    return [x - dx * cos(a) - dy * sin(a), y - dx * sin(a) + dy * cos(a), z - dz], scale
