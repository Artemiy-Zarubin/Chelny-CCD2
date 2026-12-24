"""Avenues up to the edge of the map. Axes are midlines of the paired OSM carriageways."""

from avenues import *

CORNER = (-1686.0, 1.0)
USMAN = (-1242.0, -611.0)
DP = (281.0, -2147.0)
LANE = 3.48


def polar(center, degrees, distance):
    t = math.radians(degrees)
    return center[0] + distance * cos(t), center[1] + distance * sin(t)


# code, axis, lanes, first signal, last signal, street, distance between carriageway centres, OSM ways
STREETS = [
    (
        'TC',
        [(-1242.0, 0.0), (-1262.1, -0.7), (-1646.4, 2.1), CORNER],
        6,
        None,
        None,
        'tufana',
        22.2,
        [83802952, 161456018],
    ),
    (
        'CH',
        [CORNER, (-1689.3, -41.6), (-1685.5, -176.0), (-1685.6, -368.4), (-1688.8, -443.0), CB],
        6,
        None,
        'CB',
        'chul',
        32.2,
        [803232212, 161299002, 1182864890, 1182864892, 1182864889, 66486583, 803232211],
    ),
    (
        'CHS',
        [CB, (-1686.0, -780.0), (-1685.5, -1118.0)],
        4,
        'CB',
        None,
        'chul',
        29.0,
        [56457129, 58528987, 1182864883, 1182864884, 161298999],
    ),
    (
        'BC',
        [USMAN, (-1617.1, -611.9), CB],
        4,
        None,
        'CB',
        'bel',
        14.3,
        [161299028, 54139455, 54139453, 78973477, 54139452, 1182864887, 54139454],
    ),
    ('BU', [USMAN, (-832.1, -612.3), SB], 4, None, 'SB', 'bel', 12.6, [54139453, 412079504, 78973477]),
    (
        'MIR',
        [MD, (-593.6, -1621.5), (-525.1, -1508.7), (-147.4, -852.7), SOUTH],
        6,
        'MD',
        'BM',
        'mira',
        21.9,
        [161444631, 69920355, 161298998, 69920363],
    ),
    (
        'DR1',
        [MD, OD],
        6,
        'MD',
        'OD',
        'druz',
        33.5,
        [161444611, 161444616, 411418616, 411418618, 48960403, 161444618],
    ),
    (
        'DR2',
        [OD, DP],
        6,
        'OD',
        None,
        'druz',
        33.5,
        [160906142, 160906143, 49161452, 73622626, 55483263],
    ),
    ('DR3', [DP, polar(DP, -30, 104)], 6, None, None, 'druz', 33.5, [48960418, 55483280]),
    (
        'MOS',
        [OD, (189.7, -1369.0), (245.3, -1275.4), (279.8, -1225.5), (331.0, -1136.1), OB],
        6,
        'OD',
        'OB',
        'mos',
        21.4,
        [160906097, 1182340332],
    ),
    (
        'PS',
        [DP, (297.9, -2117.2), (560.8, -1660.2), (619.0, -1555.3), (725.2, -1367.1), BF],
        4,
        None,
        'BF',
        'pob',
        20.8,
        [29436331, 29493996],
    ),
    ('TS', [TF, polar(TF, -30, 104)], 8, 'TF', None, 'tufana', 17.3, [934188120, 409438213]),
    ('BS', [BF, polar(BF, -30, 98)], 4, 'BF', None, 'bel', 24.1, [44734674]),
    ('VSE', [OF, polar(OF, -30, 104)], 8, 'OF', None, 'vah', 16.6, [166628574, 895545261]),
    ('AS', [AF, polar(AF, -30, 124)], 6, 'AF', None, 'avto', 13.7, [41542809, 691974286]),
    ('YSE', [YF, polar(YF, -30, 104)], 6, 'YF', None, 'yash', 21.4, [98713526, 1039243705]),
    (
        'AN',
        [AY, (204.5, 2160.5), (120.1, 2209.8), (47.8, 2249.7), (-150.9, 2364.4), (-272.0, 2436.0)],
        4,
        'AY',
        None,
        'avto',
        18.2,
        [78973511, 982315809, 982315810],
    ),
    ('VN', [SV, (-268.5, 1338.6), (-712.0, 1594.0)], 6, 'SV', None, 'vah', 22.9, [162741852, 41576403]),
    ('TN', [YS, polar(YS, 150, 545)], 4, 'YS', None, 'tat', 9.6, [412078555, 412078556, 623816289]),
]
LOOPS = ('CHS', 'DR3', 'TS', 'BS', 'VSE', 'AS', 'YSE', 'AN', 'VN', 'TN')


def turnaround(r):
    """Turning loop behind the last section, wide enough for a truck."""
    path = r['p']
    p = path[-1]
    u, v = tangent(path, len(path) - 1)
    d = r['median'] / 2 + r['width'] / 4
    radius = max(d, 11.0)
    lead = 0.0 if d >= radius else 9.0

    def at(along, right):
        return p[0] + u * along + v * right, p[1] + v * along - u * right, H

    pts = [at(0, d)]
    if lead:
        pts += bezier(at(0, d), at(lead * 0.5, d), at(lead * 0.5, radius), at(lead, radius), 5)[1:]
    for k in range(1, 13):
        t = pi * k / 12
        pts.append(at(lead + radius * sin(t), radius * cos(t)))
    if lead:
        pts += bezier(at(lead, -radius), at(lead * 0.5, -radius), at(lead * 0.5, -d), at(0, -d), 5)[1:]
    q = drawroad('End' + r['id'], pts, 2, True, 'return', [], 7.6, limit=30)
    q['joins'] = list(p)
    return q


def build():
    for code, axis, n, first, last, name, gap, ids in STREETS:
        width = n * LANE
        median = max(0.6, gap - width / 2)
        band(code, axis, n, first, last, name, ids, median=round(median, 2), bend=30)
    table = {r['id']: r for r in roads}
    limit = world_clip(24)
    for code in LOOPS:
        r = table[code]
        full = LineString(r['p'])
        for cut in range(0, 90, 6):
            r['p'] = list(substring(full, 0, full.length - cut).coords)
            loop = turnaround(r)
            if limit.contains(LineString(loop['p'])):
                break
            roads.pop()
        else:
            raise ValueError((code, 'no room for a turning loop'))
