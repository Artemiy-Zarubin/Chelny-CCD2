from scene import *
import sys
from check_surface import Surface
from distance import sample_line


def quick(s):
    grid = Surface(s['boxes'])
    issues = {}
    for spec in s['walks']:
        for at in (-0.64, 0, 0.64):
            line = LineString(offset(spec['p'], at))
            for x, y, h in sample_line(line, 0.15):
                hits = list(grid.cast(x, y))
                if not any(k == 'walk' and abs(hi - h) < 0.12 for k, i, lo, hi in hits):
                    issues[(spec['id'], 'gap')] = (x, y, h)
                for k, i, lo, hi in hits:
                    if k in ('paint', 'walk', 'window', 'lamp', 'board'):
                        continue
                    if hi > h + 0.12 and lo < h + 2.25:
                        issues[(spec['id'], k, i)] = (round(x, 2), round(y, 2), round(h, 2))
    print('Walks', len(issues), list(issues.items())[-12:])
    from traffic import assemble
    from network import validate

    pair, meta = assemble(s)
    start = meta['original_sections']
    graph = []
    for sec, lab in zip(pair[1]['sections'][start:], meta['paths']):
        if sec['rules_a']:
            for lane in sec['lanes']:
                line = LineString([fromworld(x, y, s0) for x, y, s0, *v in lane['samples']])
                graph.append((line, sec['rules_a'][0]['values'][2], lab))
    for k, b in enumerate(s['boxes']):
        kind, x, y, z, _, _, _, a, _ = b
        if not kind.startswith('speed'):
            continue
        pos = Point(x, y)
        num = int(kind[5:])
        ds = []
        for line, value, label in graph:
            if value != num:
                continue
            u = line.project(pos)
            p = line.interpolate(max(u - 1, 0))
            q = line.interpolate(min(line.length, u + 1))
            if (q.x - p.x) * cos(a) + (q.y - p.y) * sin(a) > -0.5:
                continue
            ds.append((round(line.distance(pos), 2), label))
        if min(ds)[0] > 5.4:
            print(k, kind, round(x), round(y), min(ds))


if __name__ == '__main__':
    quick(json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else 'work/test-roads.json').read_text('utf8')))
