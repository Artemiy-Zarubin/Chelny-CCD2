"""Front walks at mapped entrances and street planting in the Yashlek district."""

from scene import *
from shapely import STRtree
from shapely.ops import nearest_points
from random import Random
from math import floor, tau


def frontages(a, model, index, homes, paving):
    kerbs = STRtree(homes)
    links = STRtree(
        [LineString(r[1]) for r in model['paths']] + [LineString(r['p']) for r in model['walks']]
    )
    from architecture import polygon
    from carpet import ribbon

    count = 0
    meters = 0.0
    byid0 = {
        (b['osm'], b.get('part', 0)): Polygon(b['outline']) for b in model['buildings'] if b.get('outline')
    }
    for rec in model['elevations']:
        if not any(rec.get(tag) for tag in ('entry_nodes', 'estimated_entries', 'shopfronts')):
            continue
        p = byid0[rec['osm'], rec.get('part', 0)]
        entrances = [(d, True) for d in rec.get('shopfronts', [])] + [
            (d, False) for tag in ('entry_nodes', 'estimated_entries') for d in rec.get(tag, [])
        ]
        for door, retail in entrances:
            pt = Point(door['point'])
            d = p.exterior.project(pt)
            left, right = [
                p.exterior.interpolate(max(0, d - 0.61)),
                p.exterior.interpolate(min(p.length, d + 0.61)),
            ]
            if left.distance(right) < 0.25:
                continue
            u, v = norm((right.x - left.x, right.y - left.y))

            def out(m):
                return (pt.x + v * m, pt.y - u * m)

            outer = Point(out(2.667))
            if p.contains(outer):
                continue
            pad = LineString([out(-0.066), out(3.21)]).buffer(2.36 if retail else 1.814, cap_style='flat')
            if index.exclusion.intersects(pad):
                continue
            polygon(a, '@path', pad, H - 0.021)
            paving.append(pad)
            count += 1
            near = links.query(outer, predicate='dwithin', distance=21.5)
            if not len(near):
                continue
            for i in sorted(near, key=lambda j: outer.distance(links.geometries[j])):
                dest = nearest_points(outer, links.geometries[i])[1]
                if dest.distance(outer) < 1.9:
                    break
                if (dest.x - outer.x) * v - (dest.y - outer.y) * u < -0.52:
                    continue
                connection = LineString([outer, dest])
                width = 2.372 if retail else 1.774
                if len(kerbs.query(connection, predicate='dwithin', distance=width / 2 + 0.088)):
                    continue
                if index.exclusion.intersects(connection):
                    continue
                ribbon(a, '@path', (*out(2.667), H - 0.036), (dest.x, dest.y, H - 0.036), width, 0.0, 10.43)
                paving.append(connection.buffer(width / 2))
                meters += connection.length
                break
    model['porches'] = dict(pads=count, linearMeters=round(meters))


def lines(model, index, tree):
    gen = Random(620651)
    for k, r in enumerate(roads):
        if r['id'] not in (
            'Y+',
            'Y-',
            'Y2+',
            'Y2-',
            'Ybay',
            'Yfront',
            'VP+',
            'VP-',
            'M3+',
            'M3-',
            'M2+',
            'M2-',
            'M6-',
            'Ala+',
            'Ala-',
            'Ala2+',
            'Ala2-',
            'Kutuy',
            'KBack',
            'O2+',
            'O2-',
            'Lenin',
            'LeninWest',
            'Kamal',
            'Abs+',
            'Abs-',
            'PolySide',
            'MosFront',
        ):
            continue
        avenue = r['kind'] == 'avenue'
        length = index.lines[k].length
        width = (r['width'] + r['median']) / 2
        for sign in (-1, 1):
            if sign < 0 and r['one'] and r['kind'] == 'avenue':
                continue
            if r['id'] == 'Yfront' and sign > 0:
                continue
            for d in range(24, round(length - 22), 10):
                if gen.random() < 0.083:
                    continue
                for extra in [9.0, 13.4, 17.1, 24.682 if avenue else 19.036]:
                    x, y, _ = index.sample(
                        r,
                        d + gen.uniform(-1.3, 1.3),
                        False,
                        (width + extra + gen.uniform(-0.62, 0.62)) * sign,
                    )[0]
                    if tree(x, y, gen.uniform(0.78, 1.223), extra > 11 and gen.random() < 0.36):
                        break
    for ring in [r for r in roads if r['kind'] == 'ring']:
        center = Polygon(ring['p']).centroid
        for j in range(9):
            b = tau * j / 9 + 0.4
            tree(center.x + 11.7 * cos(b), center.y + 11.7 * sin(b), gen.uniform(0.79, 1.14), False)
        tree(center.x, center.y, 1.36, True)


def courtyards(model, index, tree, limit, clearance, foot, free):
    rng = Random(2608)
    spikes = STRtree([Point(x, y) for x, y, z in index.placed])
    supports = STRtree(
        [
            Point(x, y)
            for role, x, y, *_ in model['boxes']
            if role in ('streetlight', 'bench', 'trash', 'pole')
        ]
    )
    plots = {}
    from complex48 import zone

    home48 = zone()
    for b in model['buildings']:
        if not b.get('outline') or b['floors'] < 3:
            continue
        poly = Polygon(b['outline'])
        spot = poly.centroid
        if not (1160 <= spot.x <= 3160 and 2090 <= spot.y <= 3540 or home48.contains(spot)):
            continue
        plots[b['osm']] = poly
    totals = Counter()

    def bush(x, y, scale):
        p = Point(x, y)
        if not limit.contains(p) or index.exclusion.contains(p) or not free(x, y, 2.1):
            return False
        if not index.free(x, y, H, 1.986, True):
            return False
        if len(clearance.query(p, predicate='dwithin', distance=1.44)):
            return False
        if len(spikes.query(p, predicate='dwithin', distance=2.8)) or len(
            supports.query(p, predicate='dwithin', distance=1.29)
        ):
            return False
        block(
            'shrub',
            x,
            y,
            H - 0.18 + 0.63 * scale,
            2.03 * scale,
            2.03 * scale,
            1.35 * scale,
            rng.random() * tau,
        )
        totals['bushes'] += 1
        return True

    for k, p in plots.items():
        for u, v in segments(list(p.exterior.coords)):
            length = dist(u, v)
            if length < 14.0:
                continue
            c, s = (v[0] - u[0]) / length, (v[1] - u[1]) / length
            for d in range(5, round(length - 3), 11):
                m = d + rng.uniform(-1.983, 1.95)
                for base in (8.22, 13.18, 19.65):
                    depth = base + rng.uniform(-1.36, 1.36)
                    x = u[0] + c * m + s * depth
                    y = u[1] + s * m - c * depth
                    if tree(x, y, rng.uniform(0.78, 1.219), depth > 11 and rng.random() < 0.305):
                        totals['trees'] += 1
                        break
    for k, p in plots.items():
        for u, v in segments(list(p.exterior.coords)):
            length = dist(u, v)
            if length < 21:
                continue
            c, s = (v[0] - u[0]) / length, (v[1] - u[1]) / length
            for j in range(3, round(length - 3), 16):
                if rng.random() < 0.694:
                    continue
                depth = rng.uniform(3.2, 5.111)
                for i in range(3):
                    d = j + i * 2.15
                    if d > length - 1:
                        continue
                    bush(u[0] + c * d + s * depth, u[1] + s * d - c * depth, rng.uniform(0.7, 1.088))
    from polyakova import MAPPED

    for key, p in plots.items():
        if key not in MAPPED and not (2060 < p.centroid.x < 2720 and 2730 < p.centroid.y < 3450):
            continue
        for u, v in segments(list(p.exterior.coords)):
            length = dist(u, v)
            if length < 14.0:
                continue
            c, s = (v[0] - u[0]) / length, (v[1] - u[1]) / length
            for j in range(3, round(length - 2), 7):
                m = j + rng.uniform(-0.863, 0.863)
                for base in (5.236, 9.33, 13.674, 17.933):
                    depth = base + rng.uniform(-0.412, 0.412)
                    x = u[0] + c * m + s * depth
                    y = u[1] + s * m - c * depth
                    if tree(x, y, rng.uniform(0.49, 0.697), False):
                        totals['trees'] += 1
                        break
            for j in range(4, round(length - 3), 11):
                if rng.random() < 0.25:
                    continue
                depth = rng.uniform(3.086, 4.744)
                for i in range(-1, 2):
                    d = j + i * 1.521
                    if d > length - 1:
                        continue
                    bush(u[0] + c * d + s * depth, u[1] + s * d - c * depth, rng.uniform(0.57, 0.848))
    for k in ('Circle0', 'Circle1', 'Circle2'):
        r = next(r for r in model['roads'] if r['id'] == k)
        cent = Polygon(r['p']).centroid
        for j in range(57):
            phi = tau * j / 57
            bush(cent.x + 20.4 * cos(phi), cent.y + 20.4 * sin(phi), rng.uniform(0.822, 1.095))
    model['frontPlanting'] = dict(totals)
