"""Read the actual driver profiles and priority bits back from the two BMAP files."""

from math import dist, isclose
from collections import defaultdict, Counter
from flow import CLOSED, OPEN, QUIET
from pathlib import Path
import json


def verify_rules(scene, pair, nav):
    base, data = pair
    arms = {}
    road = {}
    paths = {}
    totals = Counter()
    for code, s, t in zip(
        nav['paths'],
        base['sections'][nav['original_sections'] :],
        data['sections'][nav['original_sections'] :],
        strict=True,
    ):
        if s['modes'] == [4]:
            continue
        incoming = [l for l in t['lanes'] if l['id'] > 0]
        reverse = [l for l in t['lanes'] if l['id'] < 0]
        if code in QUIET:
            assert s['modes'] == [0, 3] and all(l['modes'] == [0, 3] for l in t['lanes'])
            assert abs(t['meta'][1] - (0.0 if code in CLOSED else OPEN)) < 1e-6
            totals['parking_no_spawn_sections'] += 1
        for i, lanes, exits in ((0, reverse, incoming), (-1, incoming, reverse)):
            n = s['points'][i]['id']
            arms[n] = (code, len(lanes), len(exits))
            if exits:
                paths[n] = s['points'][-1 - i]['id']
            road[n] = (s, t)
    pairs = []
    at_ring = set()
    inbound = set()
    signs = {v['node']: v for v in scene['give_way']}
    positive = defaultdict(set)
    for j in data['junctions'][nav['original_junctions'] :]:
        ends = {v[0]: v[1] for v in j['endpoints']}
        if not (set(ends) & arms.keys()):
            continue
        for r in j['routes']:
            for c in r['choices']:
                for d, w in c['destinations']:
                    if w > 0:
                        positive[r['node']].add(d)
                assert any(w > 0 for d, w in c['destinations'])
            total = sum(w for c in r['choices'] for d, w in c['destinations'])
            assert isclose(total, 1.0, abs_tol=0.00001)
        ring = {n for n in ends if arms[n][0].startswith(('Circle', 'Ring'))}
        if ring:
            assert len(ring) == 2 and len(ends) == 3
            assert ring == {n for n, flag in ends.items() if flag}
            source = next(n for n in ring if arms[n][1])
            target = next(n for n in ring if arms[n][2])
            assert target in positive[source]
            labels = {arms[n][0] for n in ring}
            assert len(labels) == 1
            r = labels.pop()
            at_ring.add(r)
            entering = next(n for n in ends if n not in ring)
            if arms[entering][1]:
                assert signs[entering]['ring'] == r
                assert positive[entering] == {target}
                x, y, h = signs[entering]['sign']
                boards = {k for k, u, v, z, *_ in scene['boxes'] if abs(u - x) < 0.01 and abs(v - y) < 0.01}
                assert {'circleSign', 'yield'} <= boards
                inbound.add(entering)
                pairs.append(
                    dict(
                        ring=r,
                        road=arms[entering][0],
                        entry=entering,
                        priority=sorted(ring),
                        boards=sorted(boards),
                    )
                )
            totals['roundabout_nodes'] += 1
        front = {n for n in ends if arms[n][0] == 'Yfront'}
        if len(front) == 2:
            assert front == {n for n, f in ends.items() if f}
            thru = next(n for n in front if arms[n][2])
            src = next(n for n in front if arms[n][1])
            assert thru in positive[src]
            assert all(arms[n][0] not in ('Dock', 'EssenEntry') for n in positive[src])
            for n in ends.keys() - front:
                if arms[n][1]:
                    assert thru in positive[n], (arms[n], j['name'])
            totals['mall_priority_junctions'] += 1
    # Three small rings of the 65th complex and three on Mashinostroitelnaya and Zalesny.
    assert len(at_ring) == 6 and len(inbound) == 16
    assert totals['mall_priority_junctions'] == 4
    starts = {n for n in paths if arms[n][0] not in ('Dock', 'KamalCourt')}

    def reach(start):
        seen = set()
        todo = [start]
        while todo:
            u = todo.pop()
            if u in seen:
                continue
            seen.add(u)
            todo.extend(positive[paths[u]] - seen)
        return seen

    def verify_route(a, b):
        for n in starts:
            if arms[n][0] == a and any(arms[m][0] == b for m in reach(n)):
                return
        raise AssertionError((a, b))

    for a, b in [
        ('M+', 'EssenIn'),
        ('EssenIn', 'Yfront'),
        ('Yfront', 'M-'),
        ('VP+', 'Forty-'),
        ('M3+', 'Abs+'),
        ('AbsEast+', 'M-'),
        ('O2+', 'Kutuy'),
        ('Kutuy', 'M-'),
    ]:
        verify_route(a, b)
    for n in starts:
        assert any(arms[t][0] in ('M+', 'M-') for t in reach(n)), arms[n]
    totals.update(
        roundabouts=len(at_ring), signed_give_way=len(inbound), ai_positive_return_routes=len(starts)
    )
    Path('work/priority-report.json').write_text(
        json.dumps(dict(**totals, entrances=pairs), indent=2), 'utf8'
    )
    return dict(totals)


if __name__ == '__main__':
    import traffic

    s = json.loads(Path('work/test-roads.json').read_text('utf8'))
    pair, meta = traffic.assemble(s)
    print(verify_rules(s, pair, meta))
