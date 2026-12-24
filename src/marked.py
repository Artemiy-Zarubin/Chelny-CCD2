"""Zebras and signs at the crossings surveyed in OSM away from the signals.

These are markings and signs only. Walking pedestrians stay on the linked crossings of zebras.py.
"""

from scene import *
from avenues import STOP

SKIP = ('no', 'unmarked')


def surveyed(model):
    """Crossing nodes on modelled carriageways that have no zebra yet."""
    lines = [
        (r, LineString(r['p'])) for r in roads if r['kind'] not in ('access', 'ring', 'return', 'turn')
    ]
    done = [Point(z['point'][:2]) for z in model['zebraLinks']]
    done += [Point(c['x'], c['y']) for c in model['crossings']]
    joints = [Point(n['loc'][:2]) for n in model['nodes'] if len(n['arms']) > 2 or n.get('uturn')]
    rows = []
    for key, (_, _, tags) in nodes.items():
        if tags.get('highway') != 'crossing' or tags.get('crossing') in SKIP:
            continue
        p = Point(local(key))
        if min(p.distance(Point(c)) for c, *_ in STOP.values()) < 62:
            continue
        near = [(line.distance(p), r, line) for r, line in lines]
        gap, r, line = min(near, key=lambda t: t[0])
        half = (r['width'] + r['median']) / 2
        if gap > (half if not r['one'] else 1.5) or min((p.distance(d) for d in done), default=99) < 14:
            continue
        s = line.project(p)
        if not 16 < s < line.length - 16 or min((p.distance(j) for j in joints), default=99) < 15:
            continue
        q = line.interpolate(s)
        if abs(q.z - H) > 0.02:
            continue
        a, b = line.interpolate(s - 1), line.interpolate(s + 1)
        u, v = norm((b.x - a.x, b.y - a.y))
        side = (p.x - q.x) * v - (p.y - q.y) * u
        if r['one'] or r['median'] < 3:
            lanes = (-half, half)
        else:
            lanes = (r['median'] / 2, half) if side > 0 else (-half, -r['median'] / 2)
        if any(o['road'] == r['id'] and abs(o['station'] - s) < 12 and o['span'] == lanes for o in rows):
            continue
        rows.append(dict(node=key, road=r['id'], station=s, span=lanes, point=(q.x, q.y), axis=(u, v)))
    return rows


def draw(a, model, index):
    from streetscape import sign

    table = {r['id']: r for r in roads}
    rows = surveyed(model)
    boards = 0
    for row in rows:
        r = table[row['road']]
        x, y = row['point']
        u, v = row['axis']
        low, high = row['span']

        def at(along, right):
            return x + u * along + v * right, y + v * along - u * right, H

        count = max(3, round((high - low) / 0.9))
        for i in range(count):
            right = low + (i + 0.5) * (high - low) / count
            a.line('zebra', at(-1.9, right), at(1.9, right), 0.45, 0.03)
            if i + 1 < count:
                gap = right + (high - low) / count / 2
                a.line('gold', at(-1.9, gap), at(1.9, gap), 0.4, 0.029)
        yaw = atan2(v, u)
        # Traffic keeps right: +1 drives along the axis on its right side, -1 comes back.
        ways = [1] if r['one'] else [1, -1] if low < 0 < high else [1 if high > 0 else -1]
        for way in ways:
            edge = high if way > 0 else low
            for back in (2.6, 3.2, 3.9, 4.8, 5.8):
                spot = at(-way * back, edge + way * 1.5)
                if sign(index, a, 'crossing', *spot, yaw + (pi if way > 0 else 0), 0.98):
                    boards += 1
                    break
    model['markedCrossings'] = [dict(node=q['node'], road=q['road'], point=q['point']) for q in rows]
    print('Marked crossings', len(rows), 'signs', boards)
