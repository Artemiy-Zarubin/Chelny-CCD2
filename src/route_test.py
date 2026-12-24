"""Verify specified trips in the serialized district, including turn and signal permissions."""

from network import NAME
from bmap import loads
from flow import COURTS
from scene import *
from heapq import heappop, heappush
from collections import defaultdict


def one_way(section):
    return all(l['id'] < 0 for l in section['lanes'])


def regulated(pair, meta):
    """Moves at signals that still have a straight-on exit, with their turn angle."""
    import bends

    signals = {n for s in pair[1]['signals'][meta['original_signals'] :] for n in [s['header'][2]]}
    nodes = {}
    for joint in pair[1]['junctions'][meta['original_junctions'] :]:
        ids = {e[0] for e in joint['endpoints']}
        if ids & signals:
            nodes.update({n: joint['name'] for n in ids})
    moves = defaultdict(list)
    for a, b, i, j, w, path, start in bends.paths(pair, meta):
        if start in nodes:
            u, v = add(path[1], path[0], -1), add(path[-1], path[-2], -1)
            moves[start].append((a, b, atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])))
    return [m for rows in moves.values() if any(abs(t) < 0.79 for *_, t in rows) for m in rows]


def trips(scene=None, pair=None, meta=None):
    if scene is None:
        scene = json.loads(Path('work/scene.json').read_text('utf8'))
        meta = json.loads(Path('work/nav.json').read_text('utf8'))
        pair = [loads((Path('work/stage') / (NAME + x)).read_bytes()) for x in ('.bmap', '.add.bmap')]
    start = meta['original_sections']
    j0 = meta['original_junctions']
    names = {}
    sinks = {}
    directions = defaultdict(list)
    costs = {}
    routes = defaultdict(set)
    driver = defaultdict(set)
    for spec, aux, code in zip(
        pair[0]['sections'][start:], pair[1]['sections'][start:], meta['paths'], strict=True
    ):
        if spec['modes'] == [4]:
            continue
        i, j = (spec['points'][t]['id'] for t in (0, -1))
        for l in aux['lanes']:
            u, v = (i, j) if l['id'] > 0 else (j, i)
            sinks[u] = v
            costs[u] = l['samples'][-1][-1]
            names[u] = code
            if u not in directions[code] and (l["id"] > 0 or one_way(spec)):
                directions[code].append(u)
    import bends

    turn_lengths = {}
    for a, b, i, j, w, trace, src in bends.paths(pair, meta):
        cost = LineString(trace).length
        turn_lengths[(src, b)] = min(cost, turn_lengths.get((src, b), math.inf))
    phases = {s['header'][2]: s for s in pair[1]['signals'][meta['original_signals'] :]}
    lights = {item['node']: item['code'] for item in scene['lamps']}
    for joint in pair[1]['junctions'][j0:]:
        seq = [e[0] for e in joint['endpoints']]
        signal = phases.get(seq[0])
        allowed = {tuple(x) for p in signal['phases'] for x in p['moves']} if signal else None
        for r in joint['routes']:
            for option in r['choices']:
                for dest, w in option['destinations']:
                    if signal:
                        assert (seq.index(r['node']), seq.index(dest)) in allowed
                    driver[r['node']].add(dest)
                    if w > 0:
                        routes[r['node']].add(dest)

    def trip(src, target):
        use_driver = target.startswith('Bread') or src.startswith('Bread')
        origin = directions[src][-1] if src == 'EssenOut' else directions[src][0]
        dest = directions[target][-1]
        q = [(0, origin, [])]
        seen = set()
        while q:
            d, u, prev = heappop(q)
            if u in seen:
                continue
            seen.add(u)
            if u == dest:
                path = prev + [u]
                codes = [names[k] for k in path]
                codes = [c for n, c in enumerate(codes) if not n or codes[n - 1] != c]
                signals = [lights[sinks[k]] for k in prev if sinks[k] in lights]
                return dict(
                    origin=src,
                    destination=target,
                    route=codes,
                    signals=signals,
                    mode='player' if use_driver else 'traffic',
                    sectionMeters=round(d + costs[dest]),
                )
            for k in (driver if use_driver else routes)[sinks[u]]:
                if src not in COURTS and target not in COURTS and names[k] in COURTS:
                    continue
                if k not in seen:
                    heappush(q, (d + costs[u] + turn_lengths[sinks[u], names[k]], k, prev + [u]))
        raise ValueError((src, target))

    tests = [
        ('M+', 'Ala+'),
        ('M+', 'EssenIn'),
        ('O2+', 'EssenIn'),
        ('M3+', 'Kutuy'),
        ('O2+', 'Kutuy'),
        ('Kutuy', 'M-'),
        ('EssenIn', 'M-'),
        ('M3+', 'VP+'),
        ('VP-', 'O2-'),
        ('Y+', 'Y2+'),
        ('Abs+', 'Forty-'),
        ('Forty+', 'VP-'),
        ('Ala2+', 'VP-'),
        ('EssenOut', 'M3-'),
        ('Kamal', 'Lenin'),
        ('M+', 'VP+'),
        ('MiraEast', 'Lenin'),
        ('Y-', 'Yfront'),
    ]
    tests.extend(
        [
            ('M3+', 'BreadIn'),
            ('BreadIn', 'Y+'),
            ('O2+', 'School'),
            ('M3+', 'Mosaic'),
            ('MosaicWest', 'M-'),
            ('SchoolEast', 'M-'),
            ('ArchCourt', 'Y-'),
            ('Amber', 'VP-'),
            ('PolyCourt', 'M-'),
        ]
    )
    tests.extend(
        [
            ('M3+', 'BrickSouth'),
            ('BrickSouth', 'M3-'),
            ('M3+', 'Rainbow'),
            ('Rainbow', 'O2-'),
            ('Mosaic', 'Blossom'),
            ('Blossom', 'MosaicWest'),
            ('SyuIn', 'M3-'),
            ('Yreturn', 'SyuOut'),
            ('Y-', 'Yreturn'),
            ('Yreturn', 'O2+'),
            ('SyuRamp', 'Tat+'),
        ]
    )
    result = [trip(u, v) for u, v in tests]
    for item in result:
        print(item['origin'], item['destination'], item['route'], item['signals'])
    assert result[0]['route'] == ['M+', 'M1+', 'M2+', 'M3+', 'Ala+']
    assert {'AV', 'MY'} <= set(result[0]['signals'])
    assert {'MY', 'OY'} <= set(result[7]['signals'])
    forbidden = [(a, b) for a, b, turn in regulated(pair, meta) if turn > 0.79]
    assert not forbidden, forbidden[:5]
    assert 'EssenIn' in result[2]['route'] and 'Y-' in result[2]['route']
    assert 'Circle1' in result[10]['route'] and 'Circle2' in result[10]['route']
    assert {'Circle0', 'Circle1'} <= set(result[12]['route'])
    assert 'Yfront' in result[13]['route']
    assert all(
        not any(x.startswith('Bread') for x in trip['route'])
        for trip in result
        if trip['mode'] == 'traffic'
    )
    assert result[18]['route'] == ['M3+', 'BreadIn']
    assert result[19]['route'] == ['BreadIn', 'BreadRow', 'BreadOut', 'Y+']
    assert {'MY', 'OY'} <= set(result[27]['signals'])
    assert 'BrickIn' in result[28]['route'] or 'BrickGate' in result[28]['route']
    assert {'SY', 'Yenter'} <= set(result[33]['route'])
    assert result[34]['route'][:3] == ['Yreturn', 'Ystart', 'SyuRamp']
    assert result[35]['route'] == ['Y-', 'YSouthwest', 'Yreturn']
    return result


if __name__ == '__main__':
    Path('work/routes.json').write_text(json.dumps(trips(), indent=2), 'utf8')
