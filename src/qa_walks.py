from scene import *
from check_surface import Surface
from distance import sample_line


def walk_issues(model):
    grid = Surface(model['boxes'])
    issues = {}
    for spec in model['walks']:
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
    print('Walks', len(issues), list(issues.items())[:25])
    return issues


if __name__ == '__main__':
    walk_issues(json.loads(Path('work/built.json').read_text('utf8')))
