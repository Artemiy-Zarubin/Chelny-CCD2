"""Drive every lane over the final tilted colliders, in real heights instead of the flat scene."""

from collections import Counter, defaultdict
from math import floor
import json
from pathlib import Path

from relief import basis, lift, place
from scene import SHIFT, invert

ROAD = ('asphalt', 'return')
SOFT = ('paint', 'window', 'lamp', 'board', 'walk')


class Ground:
    def __init__(self, colliders):
        self.cells = defaultdict(list)
        for role, x, y, z, lx, ly, lz, *angles in colliders:
            f, s, u = basis(*angles)
            half = (lx / 2, ly / 2, lz / 2)
            reach = [sum(abs(v[k]) * h for v, h in zip((f, s, u), half)) for k in (0, 1)]
            row = (role, (x, y, z), (f, s, u), half)
            for i in range(floor((x - reach[0]) / 20), 1 + floor((x + reach[0]) / 20)):
                for j in range(floor((y - reach[1]) / 20), 1 + floor((y + reach[1]) / 20)):
                    self.cells[i, j].append(row)

    def cast(self, x, y):
        """Height interval of every box crossed by a vertical line."""
        for role, c, axes, half in self.cells[floor(x / 20), floor(y / 20)]:
            low, high = -1e9, 1e9
            dx, dy = x - c[0], y - c[1]
            for axis, h in zip(axes, half):
                flat = dx * axis[0] + dy * axis[1]
                if abs(axis[2]) < 1e-9:
                    if abs(flat) > h + 1e-6:
                        break
                    continue
                a, b = sorted(((-h - flat) / axis[2], (h - flat) / axis[2]))
                low, high = max(low, a), min(high, b)
                if low > high:
                    break
            else:
                yield role, c[2] + low, c[2] + high


def check(colliders, pair, meta, stride=2.4):
    ground = Ground(colliders)
    totals = Counter()
    worst = dict(height=0.0, step=0.0)
    first = {}
    for part, code, base in zip(
        pair[1]['sections'][meta['original_sections'] :],
        meta['paths'],
        pair[0]['sections'][meta['original_sections'] :],
        strict=True,
    ):
        if base['modes'] == [4]:
            continue
        for lane in part['lanes']:
            pts = []
            for X, Y, Z, *_ in lane['samples']:
                pts.append((*invert(X - SHIFT[0], SHIFT[2] - Z), Y - SHIFT[1]))
            previous = None
            for a, b in zip(pts, pts[1:]):
                length = ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5
                count = max(1, round(length / stride))
                for k in range(count):
                    t = k / count
                    x, y, z = (p + (q - p) * t for p, q in zip(a, b))
                    hits = list(ground.cast(x, y))
                    tops = [h for role, _, h in hits if role in ROAD and abs(h - z) < 0.3]
                    totals['probes'] += 1
                    if not tops:
                        totals['gaps'] += 1
                        first.setdefault('gap', (code, round(x, 2), round(y, 2), round(z - lift(x, y), 2)))
                        previous = None
                        continue
                    top = max(tops)
                    worst['height'] = max(worst['height'], abs(top - z))
                    if previous is not None:
                        # The step left after removing the slope of the lane itself.
                        jump = abs((top - previous[0]) - (z - previous[1]))
                        if jump > worst['step']:
                            worst['step'] = jump
                            first['step'] = (code, round(x, 2), round(y, 2))
                    previous = top, z
                    for role, low, high in hits:
                        if role not in SOFT and role not in ROAD and high > top + 0.1 and low < top + 4.0:
                            totals['obstacles'] += 1
                            first.setdefault(
                                'obstacle', (code, role, round(x, 2), round(y, 2), round(high - top, 2))
                            )
    report = dict(
        colliders=len(colliders),
        **{k: totals[k] for k in ('probes', 'gaps', 'obstacles')},
        worst_height_m=round(worst['height'], 4),
        worst_step_m=round(worst['step'], 4),
        places=first,
    )
    print('Relief', report)
    assert not totals['gaps'] and not totals['obstacles'], report
    assert worst['height'] < 0.09 and worst['step'] < 0.06, report
    return report


if __name__ == '__main__':
    import traffic

    scene = json.loads(Path('work/built.json').read_text('utf8'))
    pair, meta = traffic.assemble(scene)
    check(place(scene['boxes'], scene.get('anchors', ())), pair, meta)
