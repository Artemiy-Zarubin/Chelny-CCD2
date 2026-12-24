"""Engineering estimate of the swept corridor at legal turns. The runtime controller chooses its own spline."""

from avenues import *
from check_surface import Surface
from collections import defaultdict, Counter
from math import degrees
from network import NAME
from bmap import loads


def paths(pair, meta):
    depart = defaultdict(list)
    arrive = defaultdict(list)
    codes = {}
    for s, t, code in zip(
        pair[0]['sections'][meta['original_sections'] :],
        pair[1]['sections'][meta['original_sections'] :],
        meta['paths'],
        strict=True,
    ):
        if s['modes'] == [4]:
            continue
        p, q = [s['points'][k]['id'] for k in (0, -1)]
        for l in t['lanes']:
            start, end = (p, q) if l['id'] > 0 else (q, p)
            codes[start] = codes[end] = code
            x, y, z = map(float, l['samples'][0][:3])
            xy = fromworld(x, y, z)
            nxt = fromworld(*l['samples'][1][:3])
            depart[start].append((abs(l['id']), xy, norm(add(nxt, xy, -1))))
            last = fromworld(*l['samples'][-1][:3])
            prev = fromworld(*l['samples'][-2][:3])
            arrive[end].append((abs(l['id']), last, norm(add(last, prev, -1))))
    for j in pair[1]['junctions'][meta['original_junctions'] :]:
        for row in j['routes']:
            start = row['node']
            if start not in arrive:
                continue
            for choice in row['choices']:
                k = choice['lane'] - 1
                _, p, u = sorted(arrive[start])[k]
                for end, weight in choice['destinations']:
                    out = sorted(depart[end])
                    v = out[0][2]
                    angle = atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])
                    dest = len(out) - 1 if angle < -0.59 else 0 if angle > 0.59 else min(k, len(out) - 1)
                    if len(j['endpoints']) == 2 and start != end:
                        dest = min(k, len(out) - 1)
                    elif start == end:
                        dest = next((t for t in range(len(out)) if dist(p, out[t][1]) > 10.4), len(out) - 1)
                    elif len(arrive[start]) == 1 and len(out) > 1:
                        dest = min(range(len(out)), key=lambda t: dist(p, out[t][1]))
                    _, q, v = out[dest]
                    size = dist(p, q)
                    l = size * (0.35 + 0.102 * (1 - cos(angle)))
                    control1 = add(p, u, l)
                    control2 = add(q, v, -l)
                    trace = bezier(p, control1, control2, q, max(12, ceil(size / 0.47)))
                    yield codes[start], codes[end], k, dest, weight, trace, start


def inspect(scene, pair, meta, strict=False):
    grid = Surface(scene['boxes'])
    issues = Counter()
    examples = {}
    count = 0
    n = 0
    bad = set()
    for a, b, i, j, w, path, _ in paths(pair, meta):
        n += 1
        for sign in (-1, 0, 1):
            t = offset(path, sign * 0.91)
            for x, y, z in t:
                count += 1
                hits = list(grid.cast(x, y))
                if not any(k in ('asphalt', 'return') and abs(h - z) < 0.145 for k, idx, l, h in hits):
                    error = 'gap'
                else:
                    error = next(
                        (
                            k
                            for k, idx, l, h in hits
                            if k not in ('paint', 'window', 'lamp', 'board', 'walk')
                            and h > z + 0.13
                            and l < z + 3.89
                        ),
                        None,
                    )
                if error:
                    key = (a, b, error)
                    issues[key] += 1
                    bad.add(n)
                    examples.setdefault(key, (i, j, sign, round(x, 2), round(y, 2), round(z, 2)))
    report = dict(
        connections=n,
        probes=count,
        failedProbes=sum(issues.values()),
        failedTurns=len(bad),
        violations=[(k, v, examples[k]) for k, v in issues.most_common()],
    )
    print('Turn audit', n, count, len(bad), sum(issues.values()), report['violations'][:14])
    if strict:
        assert not issues
    return report


if __name__ == '__main__':
    import sys

    if len(sys.argv) > 1:
        import traffic

        scene = json.loads(Path(sys.argv[1]).read_text('utf8'))
        pair, nav = traffic.assemble(scene)
    else:
        scene = json.loads(Path('work/scene.json').read_text('utf8'))
        nav = json.loads(Path('work/nav.json').read_text('utf8'))
        pair = [loads((Path('work/stage') / (NAME + x)).read_bytes()) for x in ('.bmap', '.add.bmap')]
    result = inspect(scene, pair, nav)
    Path('work/bend-report.json').write_text(json.dumps(result, indent=2), 'utf8')
