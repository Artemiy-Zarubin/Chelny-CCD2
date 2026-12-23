"""Road markings interpolated along matching lane boundaries, inside the signalised pavement."""

from scene import *
from avenues import bezier
from math import floor


def junction_lanes(a, scene):
    table = {r['id']: r for r in scene['roads']}
    signals = {l['node']: l for l in scene['lamps']}
    curves = []
    for node in scene['nodes']:
        approaches = [arm for arm in node['arms'] if arm[1] in signals]
        if len(approaches) < 3:
            continue
        axis = sorted(
            {signals[b[1]]['phase'] for b in approaches},
            key=lambda p: (-sum(b[5] for b in approaches if signals[b[1]]['phase'] == p), p),
        )[0]
        for src in approaches:
            key, id, point, v, width, lanes, _ = src
            lamp = signals[id]
            if lamp['phase'] != axis or lanes < 2:
                continue
            u = (-v[0], -v[1])
            exits = [(u[0] * b[3][0] + u[1] * b[3][1], b) for b in node['arms'] if b[6] > 1 and b[1] != id]
            if not exits:
                continue
            dot, dst = max(exits, key=lambda tup: tup[0])
            if dot < 0.896 or dst[6] != lanes:
                continue
            end, other, q, w, wid, _, leaving = dst
            x0 = -width if table[key]['one'] else table[key].get('median', 0.0) / 2
            x1 = -wid if table[end]['one'] else table[end].get('median', 0.0) / 2
            if dist(point, q) < 33 or abs(point[2] - H) > 0.01 or abs(q[2] - H) > 0.01:
                continue
            for j in range(1, lanes):
                if not all(0 in lamp['turns'][k] for k in (j - 1, j)):
                    continue
                head = x0 + (width - x0) * j / lanes
                tail = x1 + (wid - x1) * j / leaving
                start = (point[0] + u[1] * head, point[1] - u[0] * head, H)
                stop = (q[0] + w[1] * tail, q[1] - w[0] * tail, H)
                gap = dist(start, stop)
                lead = gap * 0.366
                spline = bezier(
                    start, add(start, (*u, 0), lead), add(stop, (*w[:2], 0), -lead), stop, ceil(gap / 0.53)
                )
                line = LineString(spline)
                begin = 5.1
                length = line.length - 10.2
                n = max(1, floor(length / 2.09))
                count = 0
                for m in range(n):
                    t = begin + m * length / n
                    p = line.interpolate(t)
                    r = line.interpolate(t + 1.02)
                    a.line('zebra', p.coords[0], r.coords[0], 0.114, 0.035)
                    count += 1
                curves.append(
                    dict(
                        code=lamp['code'],
                        entry=key,
                        exit=end,
                        lane=j,
                        marks=count,
                        trace=[
                            [round(value, 3) for value in xyz[:2]] for xyz in line.simplify(0.122).coords
                        ],
                    )
                )
    scene['guides'] = curves
    print('Through lanes', len(curves), 'marks', sum(s['marks'] for s in curves))
