"""Junction continuity and traffic profiles for the two service roads at Yashlek."""

from collections import defaultdict
from math import hypot
from network import key
import complex48
from shapely.geometry import LineString

QUIET = {
    'BreadIn',
    'BreadRow',
    'BreadOut',
    'BreadLoop',
    'Essen',
    'EssenIn',
    'EssenOut',
    'EssenEntry',
    'EssenWest',
    'Dock',
    'KamalCourt',
}
APPROACH = {
    'Yfront',
    'Ybay',
    'Yaccess',
    'Yspur',
    'MosFront',
    'MiraEast',
    'MiraWest',
    'LeninMos',
    'Lenin',
    'LeninWest',
    'Kamal',
}
VP_COURTS = set(
    'PineWay Clearway Sports Lime AmberEast Acacia Rainbow Playground63 Lower Western63 Cherry Park63 Sunrise BrickIn BrickFront BrickSouth Blossom BrickGate BrickLink'.split()
)
COURTS = (
    VP_COURTS
    | {'Mosaic', 'MosaicWest', 'Amber', 'School', 'SchoolEast', 'PolyCourt', 'ArchCourt'}
    | complex48.CODES
)
SPINES = {
    'KBack',
    'PolySide',
    'Yfront',
    'Ybay',
    'MosFront',
    'MiraEast',
    'MiraWest',
    'LeninMos',
    'LeninWest',
    'Kamal',
    'Kutuy',
    'Essen',
    'Dom48',
    'Side48',
}
CONTINUATIONS = {'SyuLastTurn', 'Yreturn'}
HGV_FREE = (
    QUIET
    | APPROACH
    | {
        'Yturn',
        'PolySide',
        'Pturn',
        'KBack',
        'Kutuy',
        'TatMira',
        'MosKamal',
        'KamalMos',
        'KamalIn',
        'KamalOut',
        'MiraEastExit',
    }
)


# The driver AI treats a road without traffic density as closed: a car whose only way leads there
# drives to the end of its lane and stands with the hazard lights on. Connectors and rings get
# the smallest density that the game itself uses, so almost nobody appears right on them.
OPEN = 0.01
# Service yards without a public entry stay closed, nobody is sent there.
CLOSED = {'BreadIn', 'BreadLoop', 'BreadOut', 'BreadRow', 'Dock', 'EssenEntry'}


def profile(spec):
    if 'ends_at_crossing' in spec:
        return [4], OPEN
    if spec['id'].startswith('Zebra'):
        return [4], 0.049
    if spec['kind'] == 'pedestrian':
        return [4], 0.13 if spec['id'].startswith('StopOSM') else 0.30
    code = spec['id']
    kind = spec['kind']
    length = LineString(spec['p']).length
    modes = (
        [0, 3]
        if (code in HGV_FREE or kind in ('turn', 'access')) and code not in CONTINUATIONS
        else [0, 1, 2, 3]
    )
    if code in CLOSED:
        rate = 0.0
    elif code in QUIET or kind in ('link', 'turn', 'ring', 'return') or length < 38:
        rate = OPEN
    elif code in COURTS:
        rate = 0.012
    elif code in ('Yfront', 'Ybay', 'Yaccess', 'Yspur'):
        rate = 0.035
    elif kind in ('service', 'access'):
        rate = 0.045
    else:
        rate = 0.2
    return modes, rate


def clusters(roads):
    table = {r['id']: r for r in roads}
    groups = {}
    for across, first, second in [
        ('Yfront', 'EssenIn', 'EssenOut'),
        ('Essen', 'EssenIn', 'EssenOut'),
        ('EssenWest', 'EssenIn', 'EssenOut'),
        ('Yfront', 'Yspur', 'Dock'),
        ('Y-', 'Yaccess', 'Ymall'),
        ('Tat+', 'TatMira', 'MiraWest'),
    ]:
        if not all(code in table for code in (across, first, second)):
            continue
        axis = {key(p) for p in table[across]['p']}
        u, v = (axis & {key(p) for p in table[k]['p']} for k in (first, second))
        candidates = [(hypot(a[0] - b[0], a[1] - b[1]), a, b) for a in u for b in v]
        gap, a, b = min(candidates)
        assert 6.0 < gap < 16.0, (across, first, second, gap)
        groups[a] = groups[b] = tuple((i + j) / 2 for i, j in zip(a, b))
    return groups


def preferred(arms):
    def rank(arm):
        s = arm['spec']
        k = s['kind']
        code = s['id']
        if k == 'ring':
            return 6
        if k in ('avenue', 'belt'):
            return 5
        if code in SPINES:
            return 4
        if k == 'service' or code in ('EssenIn', 'EssenOut'):
            return 3
        if k in ('turn', 'link'):
            return 1
        return 2

    tier = max(map(rank, arms))
    if len(arms) <= 2:
        return set()

    def through():
        # Equal streets: the straightest pair carries the main road, like on the ground.
        pairs = [
            (a['d'][0] * b['d'][0] + a['d'][1] * b['d'][1], a['n'], b['n'])
            for i, a in enumerate(arms)
            for b in arms[i + 1 :]
            if rank(a) == rank(b) == tier
        ]
        best = min(pairs, default=(1, None, None))
        return set(best[1:]) if best[0] < -0.93 else set()

    continuous = {
        a['spec']['id'] for a in arms if sum(b['spec']['id'] == a['spec']['id'] for b in arms) > 1
    }
    if not continuous and all(rank(a) == tier for a in arms):
        return through()
    return {
        a['n']
        for a in arms
        if rank(a) == tier
        and (
            not continuous
            or a['spec']['id'] in continuous
            or not any(rank(b) == tier and b['spec']['id'] in continuous for b in arms)
        )
    }


# Share of traffic that chooses a street, relative to the plain straight-or-turn split.
# Vakhitova ends at Chulman and the ramps have one lane each, so fewer cars head there.
DEMAND = {
    'VahW-': 0.35,
    'TatW-': 0.5,
    'TufE+': 0.6,
    'CloSE': 2.6,
    'CloNE': 2.2,
    'CloES': 0.6,
    'U41576407': 6.0,
    'U45031998': 3.0,
    'U1014025515': 4.0,
    'U41576440': 3.0,
}


def transfer_cost(source, target, turn, default):
    a = source['spec']['id']
    b = target['spec']['id']
    if a == b:
        return default
    if b in CLOSED and a not in CLOSED or b == 'KamalCourt':
        return 0.0
    default *= DEMAND.get(b, 1.0)
    if b in ('BreadIn', 'BreadOut') and a in ('Y+', 'M3+'):
        return 0.0
    if a == 'BreadRow' and b == 'BreadLoop':
        return 0.0
    if b in VP_COURTS and a not in COURTS:
        return 0.0135
    if b in COURTS and a not in COURTS:
        return 0.032
    if a == 'Yfront' and b in QUIET:
        return 0.09 if b == 'EssenIn' else 0.0
    if a == 'EssenIn' and b == 'EssenWest':
        return 0.0
    if a == 'Essen' and b == 'EssenOut' and turn < 0:
        return 0.68
    if a == 'Essen' and b == 'EssenOut':
        return 0.0
    if a == 'EssenEntry' and b == 'EssenWest':
        return 0.0
    if a == 'EssenWest' and b == 'EssenIn':
        return 0.0
    if b == 'Yspur':
        return 0.09
    if b == 'Yaccess':
        return 0.21
    if target['spec']['kind'] == 'turn':
        return 0.068 * DEMAND.get(b, 1.0)
    if target['spec']['kind'] == 'service' and source['spec']['kind'] == 'avenue':
        return 0.12
    return default
