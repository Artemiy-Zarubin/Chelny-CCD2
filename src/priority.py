"""Paired signs, yield lines and junction approach rules on the local road network."""

from math import *
from collections import Counter
from shapely.geometry import LineString, Point
from scene import roads, block, H, offset, dist, norm, add
from flow import QUIET


def local_frame(road, anchor, outward):
    line = LineString(road['p'])
    origin = line.project(Point(anchor))
    a = line.interpolate(max(0, origin - 0.6))
    b = line.interpolate(min(line.length, origin + 0.6))
    sign = 1 if (b.x - a.x) * outward[0] + (b.y - a.y) * outward[1] > 0 else -1

    def at(metres, side=0.0, height=0.0):
        st = min(line.length, max(0.0, origin + sign * metres))
        p = line.interpolate(max(0.0, st - 0.28))
        q = line.interpolate(min(line.length, st + 0.28))
        dx, dy = norm((sign * (q.x - p.x), sign * (q.y - p.y)))
        center = line.interpolate(st)
        return center.x - side * dy, center.y + side * dx, center.z + height

    return at


def sharks(a, at, width, left, distance):
    n = max(1, int((width - left) / 0.73))
    for j in range(n):
        lat = left + (j + 0.5) * (width - left) / n
        x = at(distance, lat - 0.27, 0.032)
        y = at(distance, lat + 0.27, 0.032)
        z = at(distance + 0.51, lat, 0.032)
        a.quad('line', y, x, z, z)


def advance(a, at, count, w, left, d):
    for i in range(count):
        v = left + (i + 0.5) * (w - left) / count
        if d < 14:
            continue
        for tr in (-1, 1):
            a.line('line', at(d, v + tr * 0.76), at(d + 2.92, v), 0.172, 0.036)
        a.line('line', at(d, v - 0.84), at(d, v + 0.84), 0.21, 0.036)


def junction_equipment(a, model, index):
    from streetscape import sign

    labels = {r['id']: r for r in roads}
    record = []
    ringnodes = []
    entry = set()
    for node in model['nodes']:
        arms = node['arms']
        if len(arms) < 3:
            continue
        roundabout = next((k for k, *_ in arms if labels[k]['kind'] == 'ring'), None)
        if roundabout:
            ringnodes.append(node)
        if not node['priority']:
            continue
        if any(leg[1] in {v['node'] for v in model['lamps']} for leg in arms):
            continue
        for code, number, anchor, outward, w, arriving, leaving in arms:
            r = labels[code]
            if not arriving or number in node['priority']:
                continue
            if roundabout:
                assert sum(1 for k, n, *_ in arms if n in node['priority'] and k == roundabout) == 2
                assert not any(n in node['priority'] and k != roundabout for k, n, *_ in arms)
                assert code not in entry
                entry.add(code)
            elif r['kind'] == 'avenue' or r['kind'] == 'belt':
                continue
            at = local_frame(r, anchor, outward)
            left = -w if r['one'] else r['median'] * 0.5
            yaw = atan2(outward[1], outward[0])
            exitOnly = (
                code in ('Dock', 'EssenOut', 'EssenEntry', 'Yfront', 'Ybay', 'Yspur')
                and any(v[0] == 'Yfront' and v[5] for v in arms)
                and code != 'Yfront'
            )
            space = LineString(r['p']).length
            if not roundabout and space < 24.0:
                continue
            lead = 1.5 if roundabout else 0.73
            placed = False
            for shift in (1.3, 1.9, 2.52, 3.8, 5.2, 7.4, 8.3, 9.4):
                for j in (0, 1.7, 3.35, 6.41, 9.23):
                    x, y, z = at(lead + j, w + shift)
                    if not index.free(x, y, z, 0.74, True) or not index.vacancy(x, y, z, 1.75):
                        continue
                    p = at(lead + j)
                    q = at(lead + j + 0.4)
                    heading = atan2(q[1] - p[1], q[0] - p[0]) if dist(p, q) > 0.12 else yaw
                    index.placed.append((x, y, z))
                    two = roundabout or exitOnly
                    block(
                        'pole',
                        x - 0.09 * cos(heading),
                        y - 0.09 * sin(heading),
                        z + (1.93 if two else 1.335),
                        0.09,
                        0.09,
                        4.36 if two else 3.17,
                        heading,
                    )
                    block('yield', x, y, z + (3.67 if two else 2.61), 0.02, 1.22, 1.055, heading)
                    if two:
                        block(
                            'circleSign' if roundabout else 'mustRight',
                            x,
                            y,
                            z + 2.53,
                            0.022,
                            0.96,
                            0.96,
                            heading,
                        )
                    record.append(
                        dict(
                            code=code,
                            node=number,
                            ring=roundabout,
                            sign=[x, y, z],
                            yaw=heading,
                            point=at(0.0),
                        )
                    )
                    placed = True
                    break
                if placed:
                    break
            if roundabout:
                assert placed, code
            if not placed:
                continue
            if (
                roundabout
                or exitOnly
                or code
                in (
                    'Yfront',
                    'Ybay',
                    'Lenin',
                    'Kamal',
                    'MiraEast',
                    'LeninWest',
                    'KamalMos',
                    'PolySide',
                    'Kutuy',
                    'MiraWest',
                )
            ):
                sharks(a, at, w - 0.14, left + 0.14, 0.0)
            if roundabout:
                advance(a, at, arriving, w, left, 19.5)
            if exitOnly:
                for k in (3.0, 5.0, 8.0):
                    if sign(index, a, 'noentry', *at(k, left - 1.11), yaw + pi, 1.0, 2.33):
                        break
    for ring in [r for r in roads if r['kind'] == 'ring']:
        from shapely.geometry import Polygon

        poly = Polygon(ring['p'])
        center = poly.centroid
        for node in ringnodes:
            if not any(k == ring['id'] for k, *_ in node['arms']):
                continue
            for code, n, p, u, w, count, other in node['arms']:
                if not count or code == ring['id']:
                    continue
                q = Point(p[0] - u[0] * 15, p[1] - u[1] * 15)
                dx, dy = norm((q.x - center.x, q.y - center.y))
                gap = poly.exterior.distance(center) - 6.4
                x, y = center.x + dx * gap, center.y + dy * gap
                if index.free(x, y, H, 1.45):
                    sign(index, a, 'mustRight', x, y, H, atan2(u[1], u[0]), 1.06, 1.71)
    model['give_way'] = record
    model['roundaboutApproaches'] = sorted(entry)
    print('Approaches', sorted(entry), 'yield boards', len(record))
