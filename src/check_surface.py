from pathlib import Path
from math import *
from distance import sample_line
import math
from scene import offset
from shapely.geometry import LineString
from collections import defaultdict, Counter
import json


class Surface:
    def __init__(self, boxes):
        self.grid = defaultdict(list)
        for i, b in enumerate(boxes):
            role, x, y, z, l, w, d, a, p = b
            u, v = cos(a), sin(a)
            c, s = cos(p), sin(p)
            aabb_x = (abs(u) * (c * l + abs(s) * d) + abs(v) * w) / 2
            aabb_y = (abs(v) * (c * l + abs(s) * d) + abs(u) * w) / 2
            for ix in range(floor((x - aabb_x) / 20), 1 + floor((x + aabb_x) / 20)):
                for iy in range(floor((y - aabb_y) / 20), 1 + floor((y + aabb_y) / 20)):
                    self.grid[ix, iy].append((role, i, x, y, z, l / 2, w / 2, d / 2, u, v, c, s))

    def cast(self, px, py):
        for role, i, x, y, z, l, w, d, u, v, c, s in self.grid[floor(px / 20), floor(py / 20)]:
            dx = px - x
            dy = py - y
            if abs(dx * v - dy * u) > w + 0.00001:
                continue
            t = dx * u + dy * v
            if abs(t) > l * c + d * abs(s) + 0.00001:
                continue
            bottom, high = z + (s * t - d) / c, z + (s * t + d) / c
            if abs(s) > 1e-10:
                mn, mx = sorted([z + (l - c * t) / s, z + (-l - c * t) / s])
                bottom = max(bottom, mn)
                high = min(high, mx)
            yield role, i, bottom, high


def check(scene, step=0.5, side=0):
    grid = Surface(scene['boxes'])
    errors = Counter()
    examples = {}
    count = 0
    least = float('inf')
    largest = 0
    length = 0
    for road in scene['roads']:
        n = road['n']
        for k in range(n):
            line = LineString(
                offset(
                    road['p'],
                    road['width'] * ((k + 0.5) / n - 0.5)
                    + math.copysign(road.get('median', 0.0) * 0.5, k + 0.5 - n / 2)
                    + side,
                )
            )
            length += line.length
            previous = None
            for px, py, h in sample_line(line, step):
                hits = list(grid.cast(px, py))
                count += 1

                def error(reason):
                    key = (road['id'], k, reason)
                    errors[key] += 1
                    examples.setdefault(key, (round(px, 2), round(py, 2), round(h, 2)))

                floorh = max(
                    (t for role, _, z, t in hits if role in ('asphalt', 'return') and abs(t - h) < 0.2),
                    default=None,
                )
                if floorh is None:
                    error('gap')
                    continue
                if previous is not None:
                    jump = abs(floorh - previous)
                    largest = max(largest, jump)
                    if jump > 0.1:
                        error('step')
                previous = floorh
                for role, i, z, t in hits:
                    if t <= floorh + 0.05:
                        continue
                    least = min(least, z - floorh)
                    if z - floorh < 4.4:
                        error('collision ' + role)
    x, y, h, yaw = scene['spawn']
    print('start', x, y, h, yaw, list(grid.cast(x, y)))
    print(
        'measurements',
        count,
        'lane km',
        round(length / 1000, 3),
        'minimum clearance',
        round(least, 3),
        'largest height step',
        round(largest, 4),
    )
    print('failures', sum(errors.values()), [(k, n, examples[k]) for k, n in errors.most_common(12)])
    if errors:
        raise ValueError('surface checks failed')
    return dict(
        samples=count,
        lane_km=round(length / 1000, 3),
        min_clearance=round(least, 3),
        max_height_change_m=round(largest, 4),
        step_m=step,
        failures=0,
    )


if __name__ == '__main__':
    check(json.loads(Path('work/scene.json').read_text('utf8')))
