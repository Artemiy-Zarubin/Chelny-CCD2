"""Independent checks for spatial batches, directionality and green phases."""

import math, struct
from collections import Counter
from district import dependency
from props import batch_ref, material_ref
from artmesh import ROOT as R, MATERIAL, ATLAS
from resources import full
from light import address
from scene import ue, offset, LineString


def validate_geometry(scene, m, actors, asset, files):
    batches = scene.get('batches', [])
    if batches:
        mat = asset(full(R + MATERIAL))
        tex = asset(full(R + ATLAS))
        assert mat.name(-7) == ATLAS and tex.name(1) == ATLAS
        assert m.name(batch_ref(-1)) == MATERIAL
        assert len(files[full(R + ATLAS) + '.ubulk']) >= 2048**2 // 2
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
            math.dist(trans[:3], ue(*b['center'])) < 1e-4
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
    associated = {}
    for j in ext['junctions'][nav['original_junctions'] :]:
        seq = [x[0] for x in j['endpoints']]
        if seq[0] not in arms:
            continue
        directions = set()
        assert len(j['polygons']) == len(seq)
        for route in j['routes']:
            src = route['node']
            rows = route['choices']
            hits[src] += len(rows)
            assert [v['lane'] for v in rows] == list(range(1, arms[src][0] + 1))
            for choice in rows:
                assert choice['destinations']
                for to, w in choice['destinations']:
                    assert to in seq and to != src and arms[to][1] > 0 and w >= 0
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
    return dict(
        motor_lanes=sum(counts.values()),
        valid_lane_choices=edges,
        green_phases=sum(len(x['phases']) for x in phases.values()),
        stop_lines=len(associated),
        shortest_section_m=round(shortest, 2),
    )
