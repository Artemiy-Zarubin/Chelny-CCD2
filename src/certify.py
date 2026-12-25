"""Independent checks for spatial batches, directionality and green phases."""

import math, struct
from collections import Counter
from district import dependency
from props import batch_ref, material_ref
from artmesh import ROOT as R, MATERIAL, ATLAS
from resources import full
from light import address
from scene import placed, ue, offset, LineString


def validate_geometry(scene, m, actors, asset, files):
    batches = scene.get('batches', [])
    if batches:
        mat = asset(full(R + MATERIAL))
        tex = asset(full(R + ATLAS))
        assert ATLAS in mat.names and R + ATLAS in mat.names and tex.name(1) == ATLAS
        assert m.name(batch_ref(-1)) == MATERIAL
        assert len(files[full(R + ATLAS) + '.ubulk']) >= 2048**2 // 2
        import vtex

        # Every picture must sit where the original texture kept its own, checksums included.
        painted = {rec['texture'] for rec in scene['finishes'] if rec['shader'] == 'M_Buildings'}
        for path in scene['custom']:
            name = path.rsplit('/', 1)[1]
            if name == ATLAS or name.startswith('T_Chelny_') or name in painted:
                form, size, levels, _, chunks = vtex.spans(files[path + '.uexp'], files[path + '.ubulk'])
                assert form in vtex.FORMATS and size[0] == size[1] and levels >= 10, name
    for i, channel in enumerate(scene.get('finishes', [])):
        src = channel['texture']
        mt = channel['material']
        mat = asset(full(R + mt))
        tex = asset(full(R + src))
        assert src in mat.names and R + src in mat.names and tex.name(1) == src
        assert mat.name(1) == mt == m.name(batch_ref(len(batches) + i))
        assert len(files[full(R + src) + '.ubulk']) >= 2048**2 // 2
    for j, b in enumerate(batches):
        u = actors[j]
        k = batch_ref(j)
        v = b['vertices']
        assert m.name(k) == b['name'] and m.name(m.imp[k][4]) == R + b['name']
        assert dependency(m, u + 1)[:2] == [k, material_ref(scene, b)]
        assert m.name(material_ref(scene, b)) == b.get("material", MATERIAL)
        assert m.name(m.exp[u][0]) == 'StaticMeshActor' and m.exp[u + 1][3] == u
        p = asset(full(R + b['name']))
        raw = p.body(3)
        assert len(raw) == 1708 + (v - 4) * 40
        assert raw[249:251] == b'\x05\x08' and struct.unpack_from('<4I', raw, 251) == (12, v, 12, v)
        assert struct.unpack_from('<3I', raw, 145) == (v // 2, 0, v - 1)
        assert 4 <= v <= 65532 and v % 4 == 0
        at = 267 + 12 * v
        assert struct.unpack_from('<6I', raw, at + 2) == (2, v, 0, 0, 8, v)
        at += 26 + 8 * v
        assert struct.unpack_from('<2I', raw, at) == (4, v * 2)
        at += 8 + 8 * v + 10
        for direction in (0, 1, 0, 1):
            flags, stride, count = struct.unpack_from('<3I', raw, at)
            assert (flags, stride, count) == (0, 1, 3 * v)
            assert struct.unpack_from('<H', raw, at + 12)[0] == (3 if direction else 0)
            assert struct.unpack_from('<H', raw, at + 10 + count)[0] == (v - 4 if direction else v - 1)
            at += 16 + count
        assert struct.unpack_from('<3I', raw, at + 24) == (v * 40, v * 3, v * 6)
        assert struct.unpack_from('<q', p.h, p.hdr[47] + 8 + 45 * 2 + 5)[0] == 582 + 40 * (v - 4)
        trans = struct.unpack_from('<9d', m.body(u + 1), len(m.body(u + 1)) - 92)
        assert (
            math.dist(trans[:3], placed(*b['center'])) < 1e-4
            and trans[4] == 60
            and trans[-3:] == (1.0, 1.0, 1.0)
        )
    assert len(actors) == len(batches) + len(scene['lamps'])
    for item, k in zip(scene['lamps'], actors[len(batches) :], strict=True):
        assert m.name(m.exp[k][0]) == 'BP_TrafficLightGenerator_C'
        for delta in (0, 4, 6, 8):
            assert address(item['road'], item['side']) in m.body(k + delta)
        x, y, h = item['xyz']
        assert math.dist(struct.unpack_from('<3d', m.body(k + 2), 7), ue(x, y, h - 0.05)) < 1e-6
        assert all(m.exp[k + d][3] == k for d in range(1, 10))


def roundabouts(pair, groups):
    """Rules shared by every roundabout shipped with the game: order, direction and priority."""
    base, ext = pair
    owner = {}
    for s, t in zip(base['sections'], ext['sections'], strict=True):
        if s['modes'] != [4]:
            for k in (0, -1):
                owner[s['points'][k]['id']] = (s, t, k)
    joints = {e[0]: j for j in ext['junctions'] for e in j['endpoints'] if e[0] in owner}
    entries = 0
    for group in groups:
        nodes = group['nodes']
        assert len(nodes) >= 3 and group['data'] == [1, 1, 1, 1, 48, 48, 15.0]
        for node, after in zip(nodes, nodes[1:] + nodes[:1]):
            section, extra, end = owner[node]
            # A ring section is stored against its direction and listed by its arrival point.
            assert end == 0 and all(l['id'] < 0 for l in extra['lanes']), node
            joint = joints[node]
            leaving = owner[after][0]['points'][-1]['id']
            route = next(r for r in joint['routes'] if r['node'] == node)
            assert any(d == leaving for d, w in route['choices'][0]['destinations']), (node, after)
            flags = {e[0]: e[1] for e in joint['endpoints']}
            assert flags[node] == flags[leaving], node
            for row in joint['routes']:
                if row['node'] != node:
                    assert not flags[row['node']], (node, 'entry must give way')
                    entries += 1
    return dict(registered_rings=len(groups), ring_entries=entries)


def validate_network(scene, pair, nav):
    base, ext = pair
    arms = {}
    hits = Counter()
    edges = 0
    shortest = 1000.0
    counts = Counter()
    for r in scene['roads']:
        for k in range(r['n']):
            d = r['width'] * ((k + 0.5) / r['n'] - 0.5) + math.copysign(
                r.get('median', 0.0) / 2, k + 0.5 - r['n'] / 2
            )
            line = LineString(offset(r['p'], d))
            assert line.is_simple, (r['id'], k, 'self-intersection')
    for s, t in zip(
        base['sections'][nav['original_sections'] :],
        ext['sections'][nav['original_sections'] :],
        strict=True,
    ):
        if s['modes'] == [4]:
            continue
        pos = sum(int(obj['id'] > 0) for obj in s['lanes'])
        neg = len(s['lanes']) - pos
        p, q = s['points'][0]['id'], s['points'][-1]['id']
        arms[p] = (neg, pos, s['name'], True)
        arms[q] = (pos, neg, s['name'], False)
        shortest = min(shortest, s['points'][-1]['s'])
        for lane in t['lanes']:
            a, b = (p, q) if lane['id'] > 0 else (q, p)
            counts[b] += 1
            shape = LineString([(x, z) for x, y, z, *_ in lane['samples']])
            assert shape.is_simple, (t['name'], lane['id'], 'sample order')
    phases = {x['header'][2]: x for x in ext['signals'][nav['original_signals'] :]}
    assert len(phases) == len(set(l['code'] for l in scene['lamps'])) == nav['signals']
    closed = {q['id'] for s in ext['sections'] if s['meta'][1] <= 0 for q in s['points']}
    associated = {}
    tips = {}
    for r in base['sections'][nav['original_sections'] :]:
        a, b = r['points'][0], r['points'][-1]
        tips[a['id']] = (r['name'], a['matrix'][12:15], b['matrix'][12:15])
        tips[b['id']] = (r['name'], b['matrix'][12:15], a['matrix'][12:15])
    centres = [j['matrix'][12:15] for j in base['junctions'][nav['original_junctions'] :]]
    for j, centre in zip(ext['junctions'][nav['original_junctions'] :], centres, strict=True):
        seq = [x[0] for x in j['endpoints']]
        if seq[0] not in arms:
            continue
        # The game loses its way on a road that begins and ends at one junction, and it takes
        # the end of a road that lies nearer to the centre of the junction.
        assert len({tips[n][0] for n in seq}) == len(seq), (j['name'], 'a loop without a joint')
        for n in seq:
            name, near, far = tips[n]
            assert math.dist(near, centre) < math.dist(far, centre) - 0.5, (
                j['name'],
                name,
                'wrong end is nearer',
            )
        directions = set()
        assert len(j['polygons']) == len(seq)
        for route in j['routes']:
            src = route['node']
            rows = route['choices']
            hits[src] += len(rows)
            for v in rows:
                for d, w in v['destinations']:
                    assert not w or src in closed or d not in closed, (
                        j['name'],
                        src,
                        d,
                        'leads to a closed road',
                    )
            assert [v['lane'] for v in rows] == list(range(1, arms[src][0] + 1))
            for choice in rows:
                assert choice['destinations']
                for to, w in choice['destinations']:
                    assert to in seq and arms[to][1] > 0 and w >= 0
                    assert to != src or len(seq) == 2 and choice['lane'] == 1
                    edges += 1
                    directions.add((seq.index(src), seq.index(to)))
        if seq[0] in phases:
            ctrl = phases[seq[0]]
            allowed = set()
            mapped = {}
            for k, phase in enumerate(ctrl['phases']):
                assert phase['seconds'] >= 10 and phase['moves']
                for move in phase['moves']:
                    assert tuple(move) not in allowed
                    allowed.add(tuple(move))
                    mapped.setdefault(seq[move[0]], k)
                    assert mapped[seq[move[0]]] == k
            assert allowed == directions
            associated.update(mapped)
    assert hits == counts
    assert {q['node']: q['phase'] for q in scene['lamps']} == associated
    for q in scene['lamps']:
        assert arms[q['node']][2:] == (q['road'], q['side'])
    rings = ext['groups'][nav['original_groups'] :]
    assert len(rings) == sum(r['kind'] == 'ring' for r in scene['roads'])
    return dict(
        **roundabouts(pair, rings),
        motor_lanes=sum(counts.values()),
        valid_lane_choices=edges,
        green_phases=sum(len(x['phases']) for x in phases.values()),
        stop_lines=len(associated),
        shortest_section_m=round(shortest, 2),
    )
