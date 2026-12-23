"""Validate classes and positive directions separately. A connected graph alone is insufficient."""

from collections import defaultdict
from pathlib import Path
import json


def directions(pair, nav, strict=True, save=True):
    names = {}
    sinks = {}
    incoming = {}
    modes = defaultdict(set)
    receives = defaultdict(set)
    lane_types = {}
    directions = defaultdict(set)
    for s, t, k in zip(
        pair[0]['sections'][nav['original_sections'] :],
        pair[1]['sections'][nav['original_sections'] :],
        nav['paths'],
        strict=True,
    ):
        if s['modes'] == [4]:
            continue
        start, end = [s['points'][i]['id'] for i in (0, -1)]
        for source, target in zip(s['lanes'], t['lanes'], strict=True):
            assert source['id'] == target['id'] and source['modes'] == target['modes']
            i = target['id']
            src, dest = (start, end) if i > 0 else (end, start)
            names[src] = names[dest] = k
            sinks[src] = dest
            incoming[dest] = src
            modes[src].update(target['modes'])
            lane_types[dest, abs(i)] = set(target['modes'])
    blocked = []
    orphans = []
    checks = 0
    closed = set()
    for j in pair[1]['junctions'][nav['original_junctions'] :]:
        for row in j['routes']:
            src = incoming[row['node']]
            for c in row['choices']:
                node = (row['node'], c['lane'])
                assert node not in closed and node in lane_types
                closed.add(node)
                choices = [(d, w) for d, w in c['destinations'] if w > 0]
                for mode in sorted(lane_types[node]):
                    checks += 1
                    keep = [d for d, w in choices if mode in modes[d]]
                    if not keep:
                        blocked.append(
                            dict(
                                mode=mode,
                                road=names[src],
                                lane=c['lane'],
                                source=src,
                                destinations=[names[d] for d, w in choices],
                            )
                        )
                        continue
                    for d in keep:
                        directions[mode, src].add(d)
                        receives[mode, d].add(src)
    assert closed == set(lane_types)

    def reach(graph, mode, origins):
        seen = set()
        todo = list(origins)
        while todo:
            u = todo.pop()
            if u in seen:
                continue
            seen.add(u)
            todo.extend(graph[mode, u] - seen)
        return seen

    paths = []
    for mode in sorted({m for vals in modes.values() for m in vals}):
        active = {u for u in sinks if mode in modes[u]}
        mira = {u for u in active if names[u] in ('M+', 'M-')}
        returns = reach(receives, mode, mira)
        connected = reach(directions, mode, mira)
        dead = active - returns
        orphans.extend([dict(mode=mode, road=names[u], source=u) for u in sorted(dead)])
        paths.append(
            dict(
                mode=mode,
                allowed=len(active),
                reaches_mira=len(returns),
                from_mira=len(connected),
                no_return=sorted({names[u] for u in dead}),
                player_only=sorted({names[u] for u in active - connected}),
            )
        )
    report = dict(
        lanes=len(lane_types), checks=checks, by_type=paths, dead_end_choices=blocked, no_return=orphans
    )
    if save:
        Path('work/transport-report.json').write_text(json.dumps(report, indent=2), 'utf8')
    if strict:
        assert not blocked and not orphans, (blocked[:2], orphans[:2])
        assert all(
            set(m['player_only'])
            <= {'Dock', 'KamalCourt', 'EssenEntry', 'BreadIn', 'BreadRow', 'BreadLoop', 'BreadOut'}
            for m in paths
        ), paths
    return report


if __name__ == '__main__':
    import sys

    if len(sys.argv) > 1:
        from bmap import loads
        from network import NAME

        folder = Path(sys.argv[1])
        pair = [loads((folder / (NAME + q)).read_bytes()) for q in ('.bmap', '.add.bmap')]
        nav = json.loads((folder / 'nav.json').read_text('utf8'))
    else:
        import traffic

        scene = json.loads(Path('work/built.json').read_text('utf8'))
        pair, nav = traffic.assemble(scene)
    report = directions(pair, nav, False, False)
    print(report['checks'], len(report['dead_end_choices']), len(report['no_return']), report['by_type'])
