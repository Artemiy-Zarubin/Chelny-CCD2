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
    ('skip', 'Enviroment/Atlas_05/SM_Dumpster01_LOD0', (1.45, 1.17, 1.49), (0.0, 0.0, 0.749)),
    ('kiosk1', 'Enviroment/Atlas_21/SM_foodkiosk1_LOD0', (2.13, 1.12, 2.46), (0.0, 0.0, 1.231)),
    ('kiosk2', 'Enviroment/Atlas_21/SM_foodkiosk3_LOD0', (2.13, 1.12, 2.46), (0.0, 0.0, 1.231)),
    ('yardlamp', 'Enviroment/Atlas_80/SM_Pole_Light_G', (0.49, 0.51, 5.51), (0.004, 0.0, 2.535)),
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
MOTOR = 'Vehicles/MotorCars/'
# Cars of the game parked in the bays: body, its size and centre, axles, half track, wheels and wheel radius.
CARS = {
    'Thund': (
        'Vehicle006_ArmeotThund/SM_ArmeotThund_',
        (4.275, 2.0474, 1.3216),
        (0.2866, 0.0, 0.824),
        (-1.11, 1.49),
        0.755,
        0.315,
        'MI_ArmeotThund_CarBody',
    ),
    'Attonde': (
        'Vehicle009_FrantishAttonde/SM_FrantishAttonde_',
        (4.4424, 1.9428, 1.3031),
        (0.0059, 0.0, 0.7692),
        (-1.18, 1.37),
        0.715,
        0.307,
        'MI_FrantishAttonde_CarBody',
    ),
    'Eho': (
        'Vehicle005_MenataEho/SM_MenatoEho_',
        (4.0843, 2.0798, 1.5174),
        (0.0047, 0.0, 0.923),
        (-1.31, 1.2),
        0.71,
        0.323,
        'MI_Menata_Eho_CarBody',
    ),
    'Tigris': (
        'Vehicle001_UlgaresTigris/SM_UlgaresTigris_',
        (4.6101, 2.2077, 1.4727),
        (0.1207, 0.0011, 0.9645),
        (-1.27, 1.5),
        0.835,
        0.373,
        'MI_UlgaresTigris_CarBody',
    ),
    'Udit': (
        'Vehicle008_UditT4/SM_UditT4',
        (4.4774, 1.9769, 1.2476),
        (0.0055, 0.0, 0.8123),
        (-1.28, 1.37),
        0.735,
        0.335,
        'MI_UditT4_CarBody',
    ),
}
# Linear colours of the body: white, silver, graphite, black, red, blue, beige.
PAINTS = (
    (0.8, 0.8, 0.79),
    (0.4, 0.41, 0.42),
    (0.07, 0.075, 0.08),
    (0.012, 0.012, 0.013),
    (0.27, 0.012, 0.012),
    (0.012, 0.045, 0.17),
    (0.42, 0.35, 0.25),
)
for model, (place, size, middle, _, _, radius, _) in CARS.items():
    ADDITIONS.append(('auto' + model, MOTOR + place + ('Body' if place[-1] == '_' else ''), size, middle))
    for side in ('Left',) if model == 'Tigris' else ('Left', 'Right'):
        part = 'Wheel' if model == 'Tigris' else ('' if place[-1] == '_' else '_') + side + 'Wheel'
        ADDITIONS.append(
            ('wheel' + side + model, MOTOR + place + part, (2 * radius, 0.23, 2 * radius), (0.0, 0.0, 0.0))
        )
SHAPES = {key: (-2402 - 2 * n, dims, pivot) for n, (key, path, dims, pivot) in enumerate(ADDITIONS)}
SHAPES['streetlight'] = (-2170, (2.7598, 0.3644, 6.5072), (0.0, 0.0, 3.2536))
SHAPES['tree'] = (-2316, (7.64, 8.24, 6.67), (0.0, 0.0, 3.335))
# One role per model and colour. The number is the place of the paint after the finishes of the map.
PAINTED = {
    'auto' + model + str(k): len(PAINTS) * i + k for i, model in enumerate(CARS) for k in range(len(PAINTS))
}
SHAPES |= {role: SHAPES[role.rstrip('0123456789')] for role in PAINTED}


def paint_name(number):
    return 'MI_ChelnyCar' + list(CARS)[number // len(PAINTS)] + str(number % len(PAINTS))


def paint_ref(model, role):
    return batch_ref(len(model['batches']) + len(model['finishes']) + PAINTED[role])


def paints(model):
    """Clone the body materials of the cars and change only their colour."""
    from artmesh import ROOT, save_asset
    from district import cooked, dependency
    from resources import raw
    import struct

    for i, (*_, source) in enumerate(CARS.values()):
        src = raw(source)
        body = src.body(1)
        tag = struct.pack('<iibi', src.names.index('BaseColor'), 0, 2, -1)
        assert body.count(tag) == 1, source
        at = body.index(tag) + len(tag)
        assert struct.unpack_from('<4f', body, at)[3] == 1.0
        for k, colour in enumerate(PAINTS):
            name = paint_name(i * len(PAINTS) + k)
            data = body[:at] + struct.pack('<3f', *colour) + body[at + 12 :]
            title = src.h[56 : src.base - 1].decode()
            files = cooked(
                src, rename={title: ROOT + name, source: name}, overrides={1: (data, dependency(src, 1))}
            )
            save_asset(model, name, files, None)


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
        labels.extend(('material', 'Chelny/' + paint_name(k), -839) for k in range(len(PAINTED)))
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
