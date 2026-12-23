"""Bay markings, barriers, parked traffic and parking furniture for the shopping centre."""

from essen import *
from streetscape import sign
from parked import car


def parking(a, model, index):
    from mall_detail import directory

    directory(a, index, model)
    pad = Polygon([local(i) for i in byid['56670987'][0]]).buffer(0)
    polygon(a, '@repair', pad, H - 0.037)
    rng = Random(52065)
    parked = 0
    slots = []
    block('parking', *pt(109, -88.0), H - 0.214, 190, 154, 0.321, TURN)
    gaps = STRtree([p.buffer(0.68, quad_segs=2) for p in index.bodies])

    def create_rows(cx, lo, hi, side):
        nonlocal parked
        l = 4.96
        for n in range(int((hi - lo) / 2.65)):
            v = lo + (n + 0.5) * 2.65
            u = cx + side * (l * 0.5 + 3.19)
            x, y = pt(u, v)
            rect = Polygon(
                [
                    pt(u + dx, v + dy)
                    for dx, dy in ((-2.45, -1.32), (2.45, -1.32), (2.45, 1.32), (-2.45, 1.32))
                ]
            )
            if not pad.contains(rect) or len(gaps.query(rect, predicate='intersects')):
                continue
            for d in (-1.325, 1.325):
                a.flat('line', *pt(u, v + d), H - 0.018, l, 0.088, TURN)
            a.flat('line', *pt(u + side * 2.39, v), H - 0.017, 0.09, 2.63, TURN)
            slots.append((round(x, 2), round(y, 2)))
            if rng.random() > (0.44 if v > -60 else 0.168) or parked > 132:
                continue
            theta = TURN + (pi if rng.random() > 0.48 else 0) + rng.uniform(-0.041, 0.041)
            car(a, x + rng.uniform(-0.104, 0.104), y + rng.uniform(-0.119, 0.119), theta, rng)
            parked += 1

    for aisle in (30.4, 44.21, 59.9, 75.8, 92.4, 108.7, 126.4, 177.1):
        for side in (-1.0, 1.0):
            if side < 0 and aisle == 44.21:
                continue
            create_rows(aisle, -48.9, -12.0, side)
    for aisle in (40.0, 56.4, 72.8, 89.2, 105.6, 122.0, 175.0, 191.4):
        for side in (-1.0, 1.0):
            create_rows(aisle, -165.0, -87.0, side)
    for x in (22.0, 53.0, 84.0, 116.0, 180.0):
        for y in (-10.37, -59.0, -170.0):
            q = pt(x, y)
            if not index.free(*q, H, 1.0):
                continue
            sign(index, a, 'parkingSign', *q, H, TURN - pi / 2, 1.08)
            if y < -50:
                block('streetlight', *q, H + 4.57, 3.8, 0.52, 9.3, TURN)
    for x in (39.0, 75.0, 106.0, 134.0, 174.0, 188.0):
        for i in range(4):
            q = pt(x + i * 1.1, -10.51)
            if index.free(*q, H, 0.25):
                roundhouse(a, *q, 0.26, 9, H - 0.11, H + 0.082, 'lemon', 'lemon', topwidth=0.197)
                roundhouse(a, *q, 0.197, 9, H + 0.078, H + 0.172, 'lemon', 'lemon', topwidth=0.062)
    for j in range(10):
        u = 147.0 + 0.82 * j
        a.flat('zebra', *pt(u, -6.02), H + 0.026, 0.451, 6.92, TURN)
    for j in range(12):
        t = -25 - j * 12.7
        a.flat('line', *pt(151.2, t), H - 0.015, 0.11, 4.91, TURN)
    for t in (-16, -80, -174):
        a.flat('lemon', *pt(150.61, t), H - 0.016, 2.1, 1.09, TURN)
    model['parkingEssen'] = {'osm': '56670987', 'slots': slots, 'parked': parked}
    model['parkingEssen']['outline'] = list(pad.exterior.coords)
    return pad
