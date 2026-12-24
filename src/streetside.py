"""Worn asphalt and galvanised pedestrian fences, matched to street panoramas and route videos."""

from random import Random

from avenues import *
from shapely import STRtree

# The fast roads keep their edge lines, city avenues with kerbs have none.
EDGED = ('Mash', 'Tuf', 'Clo', 'Dru', 'Ring', 'T+', 'T-')


def edged(r):
    return r['kind'] not in ('belt', 'avenue') or r['id'].startswith(EDGED)


def cracks(a):
    """Sealed cracks along the paving seams and across the lanes."""
    rng = Random(20261224)
    total = 0
    for r in roads:
        if r['kind'] not in ('belt', 'avenue'):
            continue
        lane = r['width'] / r['n']
        line = LineString(r['p'])
        half = r.get('median', 0.0) / 2
        for j in range(1, r['n']):
            d = r['width'] * (j / r['n'] - 0.5)
            if not r['one'] and 2 * j == r['n']:
                continue
            seam = LineString(offset(r['p'], d + math.copysign(half, d) + rng.uniform(-0.3, 0.3)))
            s = rng.uniform(4, 30)
            while s < seam.length - 8:
                size = rng.uniform(5, 13)
                if rng.random() < 0.42:
                    # A crack wanders around the seam and is never one clean stroke.
                    last = None
                    wide = rng.uniform(0.016, 0.036)
                    pieces = max(2, round(size / 3.4))
                    for i in range(pieces + 1):
                        t = min(seam.length - 1, s + size * i / pieces)
                        p, q = seam.interpolate(t), seam.interpolate(t + 0.5)
                        u, v = norm((q.x - p.x, q.y - p.y))
                        k = rng.uniform(-0.09, 0.09)
                        spot = (p.x + v * k, p.y - u * k, p.z)
                        if last:
                            a.line('shadow', last, spot, wide, 0.0165)
                            total += 1
                        last = spot
                s += size
        s = rng.uniform(10, 40)
        while s < line.length - 10:
            k = rng.randrange(r['n'])
            side = lane * (k + 0.5) - r['width'] / 2
            side += math.copysign(half, side) if not r['one'] else 0
            p, q = line.interpolate(s), line.interpolate(s + 0.5)
            u, v = norm((q.x - p.x, q.y - p.y))
            last = None
            slope = rng.uniform(-0.35, 0.35)
            for i in range(3):
                l = side + lane * (i / 2 - 0.5) * 0.96
                t = slope * (l - side) + rng.uniform(-0.22, 0.22)
                spot = (p.x + u * t + v * l, p.y + v * t - u * l, p.z)
                if last:
                    a.line('shadow', last, spot, rng.uniform(0.016, 0.034), 0.0165)
                    total += 1
                last = spot
            s += rng.uniform(9, 34)
    print('Asphalt cracks', total)


def fences(a, model, index):
    """Fences that lead pedestrians to the signals, two metres a panel."""
    walks = [LineString(q['p']) for q in model['walks']]
    walks += [
        LineString(series([k])) for k, ns, t in ways if t.get('footway') == 'crossing' and len(ns) > 1
    ]
    walks += [LineString(q) for _, q, _ in model.get('paths', ())]
    walks += [LineString(series([k])) for k, ns, t in ways if t.get('railway') == 'tram' and len(ns) > 1]
    gates = STRtree(walks)
    table = {r['id']: r for r in roads}
    panels = 0
    for lamp in model['lamps']:
        r = table[lamp['roadId']]
        if r['kind'] not in ('belt', 'avenue'):
            continue
        side = lamp['width'] + 0.92
        px, py, _ = lamp['point']
        posts = [q for q in index.placed if abs(q[0] - px) < 80 and abs(q[1] - py) < 80]
        reach = min(64.0, LineString(r['p']).length * 0.42)
        d = 9.0
        run = last = None
        while d + 2 <= reach:
            ends = []
            for t in (d, d + 2.0):
                (x, y, z), theta = index.sample(r, t, not lamp['begins'])
                u, v = cos(theta), sin(theta)
                if u * lamp['dir'][0] + v * lamp['dir'][1] < 0.9:
                    break
                ends.append((x - side * v, y + side * u, z))
            clear = len(ends) == 2 and all(index.free(*p, 0.5) for p in ends)
            if clear:
                span = LineString([p[:2] for p in ends])
                clear = not len(gates.query(span, predicate='dwithin', distance=1.7)) and all(
                    span.distance(Point(q[:2])) > 0.7
                    for q in posts
                    if abs(q[0] - ends[0][0]) < 4 and abs(q[1] - ends[0][1]) < 4
                )
            if not clear:
                if run and dist(run[:2], last[:2]) > 0.5:
                    strip('rail', run, last, 0.06, 0.1, 0.02, 0.42)
                run = None
                d += 2.0
                continue
            p, q = ends
            yaw = atan2(q[1] - p[1], q[0] - p[0])
            if run is None:
                a.box('silver', *p[:2], p[2] + 0.52, 0.06, 0.06, 1.14, yaw)
            a.box('silver', *q[:2], q[2] + 0.52, 0.06, 0.06, 1.14, yaw)
            for lo, hi in ((0.2, 0.245), (0.985, 1.035)):
                a.panel('silver', p, q, p[2] + lo, p[2] + hi)
                a.panel('silver', q, p, p[2] + lo, p[2] + hi)
            for i in range(1, 10):
                m = add(p, add(q, p, -1), i / 10)
                n = add(m, add(q, p, -1), 0.011)
                a.panel('silver', m, n, p[2] + 0.22, p[2] + 1.0)
                a.panel('silver', n, m, p[2] + 0.22, p[2] + 1.0)
            run = run or p
            last = q
            if dist(run[:2], q[:2]) > 9.5:
                strip('rail', run, q, 0.06, 0.1, 0.02, 0.42)
                run = q
            panels += 1
            d += 2.0
        if run and dist(run[:2], last[:2]) > 0.5:
            strip('rail', run, last, 0.06, 0.1, 0.02, 0.42)
    model['signalFences'] = panels
    print('Signal fences', panels, 'panels')
