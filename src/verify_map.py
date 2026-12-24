from pathlib import Path
import math, struct, hashlib, json
from native import Package, START, CITY, ORIGINAL, LEVEL, SPAWN, dependencies, MATERIALS, NONSOLID, loadmap
from inspectpak import index, chunks, pak
from overlay import key_for, digest
from bmap import loads, dumps
from network import validate, BASE, NAME
from relief import place
from scene import SHIFT, ue, fromworld, invert
from district import ROOT, DIST, POINTS, SELECTOR, ATLAS
from resources import full
from props import SHAPES, ADDITIONS, PAINTED, paint_ref
from collections import Counter


def inspect_archive(path):
    files = index(path)
    blob = path.read_bytes()
    version, start, size, sha = struct.unpack_from('<IQQ20s', blob, len(blob) - 200)
    h = blob[start : start + size]
    assert version == 12 and digest(h) == sha and len(files) >= 14
    count, seed = struct.unpack_from('<IQ', h, 14)
    assert count == len(files)
    for i in [30, 70]:
        a, n, target = struct.unpack_from('<QQ20s', h, i)
        assert digest(blob[a : a + n]) == target
    ph = struct.unpack_from('<Q', h, 30)[0]
    lookup = dict(struct.unpack_from('<QI', blob, ph + 4 + 12 * j) for j in range(count))
    result = {}
    for name, p in files.items():
        key = key_for(name, seed)
        encoded = lookup[key]
        flags, pos, size = struct.unpack_from('<III', h, 110 + encoded)
        assert p == pos and flags == 0xE0000000
        data = chunks(path, p)
        assert digest(data) == blob[p + 28 : p + 48] and len(data) == size
        result[name] = data
    return result


def decode_component(m, i, role, paint=None):
    body = m.body(i)
    p = 0
    last = 0
    idx = 0
    props = []
    while not last:
        mask = struct.unpack_from('<H', body, p)[0]
        p += 2
        assert not mask & 128
        idx += mask & 127
        props.extend(range(idx, idx + (mask >> 9)))
        idx += mask >> 9
        last = mask & 256
    if role in SHAPES:
        extra = [46] if paint else []
        assert props == [4, 18, 32, *extra, 53, 57, 170, 171, 172]
        mesh, dimensions, pivot = SHAPES[role]
        assert dependencies(m, i)[0] == struct.unpack_from('<i', body, p)[0] == mesh
        if paint:
            assert struct.unpack_from('<2i', body, p + 9) == (1, paint) and dependencies(m, i)[1] == paint
            assert m.name(paint).startswith('MI_ChelnyCar')
        x, y, z, pitch, yaw, roll, w, l, h = struct.unpack_from('<9d', body, 34 + 2 if paint else 26)
        a = math.radians(60 - yaw)
        dx, dy, dz = [v * s for v, s in zip(pivot, (w, l, h))]
        xx, yy = invert(y * 0.01 - SHIFT[0], x * 0.01 + SHIFT[2])
        X = xx + dx * math.cos(a) + dy * math.sin(a)
        Y = yy + dx * math.sin(a) - dy * math.cos(a)
        Z = z * 0.01 - SHIFT[1] + dz
        return [role, X, Y, Z, w * dimensions[0], l * dimensions[1], h * dimensions[2], a, 0, 0]
    assert props == [4, 18, 32, 46] + ([146] if role in NONSOLID else []) + [170, 171, 172]
    mesh, _, _, n, mat = struct.unpack_from('<iBiii', body, p)
    p += 17
    assert m.name(mesh) == 'Cube' and mat == MATERIALS[role] and n == 1
    assert dependencies(m, i)[:2] == [mesh, mat]
    if 146 in props:
        assert body[p : p + 5] == bytes.fromhex('8304190503')
        assert m.names[struct.unpack_from('<I', body, p + 5)[0]] == 'NoCollision'
        p += 52
    assert len(body) - p == 92
    x, y, z, pitch, yaw, roll, w, l, height = struct.unpack_from('<9d', body, p)
    assert min(w, l, height) > 0
    return [
        role,
        *invert(y * 0.01 - SHIFT[0], x * 0.01 + SHIFT[2]),
        z * 0.01 - SHIFT[1],
        w,
        l,
        height,
        math.radians(60 - yaw),
        math.radians(pitch),
        math.radians(roll),
    ]


def verify(path, navdir):
    assets = inspect_archive(path)
    scene = json.loads(Path('work/scene.json').read_text('utf8'))
    m = Package(assets[CITY + '.umap'], assets[CITY + '.uexp'])
    ref = loadmap()
    colliders = place(scene['boxes'], scene.get('anchors', ()))
    n = len(colliders)
    starts = scene['starts']
    sz = len(starts)
    nb = len(scene.get('batches', []))
    nl = len(scene['lamps'])
    # Meshes and textures are three files each, materials are two.
    own = sum(2 if name.rsplit('/', 1)[1].startswith('MI_') else 3 for name in scene.get('custom', []))
    assert len(set(scene.get('custom', []))) == len(scene.get('custom', []))
    if nb:
        import sky

        sky.check(assets)
        own += 3
    assert len(assets) == 8 + sz * 2 + own, (len(assets), own)
    assert len(m.exp) == ORIGINAL + n * 2 + sz * 5 + nb * 2 + nl * 10
    assert START + '.uexp' not in assets
    assert m.names[: len(ref.names)] == ref.names and all(m.imp[k] == v for k, v in ref.imp.items())
    assert len(m.imp) == len(ref.imp) + 2 * (
        len(ADDITIONS) + (nb + 1 + len(scene.get('finishes', [])) + len(PAINTED) if nb else 0)
    )
    for role, asset_path, *_ in ADDITIONS:
        k = SHAPES[role][0]

        def fullname(i):
            return m.name(i) + ('_' + str(m.imp[i][6] - 1) if m.imp[i][6] else '')

        assert (
            fullname(k) == asset_path.split('/')[-1]
            and fullname(m.imp[k][4]) == '/Game/Common/' + asset_path
        )
    assert len(set((e[3], e[4], e[5]) for e in m.exp.values())) == len(m.exp)
    pos = len(m.h)
    ptr = 0
    for i, e in m.exp.items():
        assert pos == e[9] and ptr == e[19]
        assert all(-len(m.imp) <= v <= len(m.exp) for v in dependencies(m, i))
        if i <= ORIGINAL and i != LEVEL:
            assert m.body(i) == ref.body(i) and dependencies(m, i) == dependencies(ref, i)
        pos += e[7]
        ptr += sum(e[20:])
    assert pos == m.hdr[38] == len(m.h) + len(m.d) - 4 and ptr == m.hdr[42]
    level = m.body(LEVEL)
    count = struct.unpack_from('<i', level, 7309)[0]
    actors = struct.unpack_from('<' + str(count) + 'i', level, 7313)
    assert count == 1398 + n + sz + nb + nl
    solids = actors[1398 : 1398 + n]
    assert list(solids) == list(range(ORIGINAL + 1, ORIGINAL + 2 * n + 1, 2))
    assert list(actors[1398 + n : 1398 + n + sz]) == list(
        range(ORIGINAL + 2 * n + 1, ORIGINAL + 2 * n + 1 + sz * 5, 5)
    )
    assert set(actors[1398:]).issubset(set(dependencies(m, LEVEL)))
    decoded = []
    for i, b in zip(solids, colliders, strict=True):
        assert m.name(m.exp[i][0]) == 'StaticMeshActor' and m.exp[i][3] == LEVEL
        assert m.name(m.exp[i + 1][0]) == 'StaticMeshComponent' and m.exp[i + 1][3] == i
        assert struct.unpack_from('<2i', m.body(i), 4) == (i + 1, i + 1)
        v = decode_component(m, i + 1, b[0], paint_ref(scene, b[0]) if b[0] in PAINTED else None)
        assert math.dist(b[1:], v[1:]) < 1e-6
        decoded.append(v)

    def asset(key):
        p = Package(assets[key + '.uasset'], assets[key + '.uexp'])
        assert p.hdr[38] == len(p.h) + len(p.d) - 4
        assert p.hdr[42] * 4 + p.hdr[43] == (len(p.h) if p.hdr[47] < 0 else p.hdr[47])
        for i in p.exp:
            assert all(-len(p.imp) <= v <= len(p.exp) for v in dependencies(p, i))
        return p

    # A reference to a missing file shows up in the game as a grey surface, so follow every one of them.
    own_root = '/Game/Common/Chelny/'
    for item in scene.get('custom', []):
        p = asset(item)
        assert '/Game/' + item.split('Content/', 1)[1] == p.h[56 : p.base - 1].decode()
        for i, row in p.imp.items():
            if p.name(i).startswith(own_root):
                assert row[6] == 0 and full(p.name(i)) + '.uasset' in assets, (item, p.name(i), row[6])
            elif p.name(row[4] or i).startswith(own_root):
                assert row[6] == 0 and p.name(row[4]) == own_root + p.name(i), (item, p.name(i))
        # The object itself carries the name of the file and no number.
        assert any(p.name(i) == item.rsplit('/', 1)[1] and e[5] == 0 for i, e in p.exp.items()), item
    for i, row in m.imp.items():
        if m.name(i).startswith(own_root):
            number = f'_{row[6] - 1}' if row[6] else ''
            assert full(m.name(i)) + number + '.uasset' in assets, m.name(i)

    selector = asset(SELECTOR)
    assert struct.unpack_from('<5i', selector.body(41), 12) == (4, -109, -108, -107, -135)
    district = asset(ROOT + DIST)
    assert selector.name(-135) == district.name(1) and selector.name(-134) == '/Game/' + DIST
    assert 'Набережные Челны'.encode('utf-16le') in district.body(1)
    for k, (i, s, q) in enumerate(zip(actors[1398 + n : 1398 + n + sz], starts, POINTS, strict=True)):
        pt = asset(ROOT + q)
        refs = struct.unpack_from(
            '<' + str(sz + 2) + 'i', district.body(1), len(district.body(1)) - (sz + 2) * 4
        )
        assert refs[0] == sz and refs[-1] == 0
        target = refs[k + 1]
        assert (
            pt.name(1) == district.name(target) and district.name(district.imp[target][4]) == '/Game/' + q
        )
        assert s['title'].encode('utf-16le') in pt.body(1)
        assert m.name(m.exp[i][0]) == 'BP_VehicleStartPoint_C'
        assert dependencies(m, i)[:4] == list(range(i + 1, i + 5))
        assert struct.unpack_from('<5i', m.body(i), 6) == (i + 1, i + 2, i + 3, i + 4, i + 4)
        assert struct.unpack_from('<4i', m.body(i), 30) == (i + 4, i + 3, i + 2, i + 1)
        assert all(m.exp[i + j][3] == i for j in range(1, 5))
        assert all(struct.unpack_from('<i', m.body(i + j), 10)[0] == i + 4 for j in (2, 3))
        xyz = m.body(i + 4)[7:31]
        assert pt.body(1)[-28:-4] == xyz
        x, y, z, yaw = s['pose']
        assert math.dist(struct.unpack('<3d', xyz), ue(x, y, z + 0.45)) < 1e-5
        assert struct.unpack_from('<3d', m.body(i + 4), 31) == (s['pitch'], yaw - 30.0, 0)
    original = Path('work/reference/texture_map.bin').read_bytes()
    atlas = bytearray(assets[ATLAS + '.uexp'])
    delta = json.loads(Path('work/carto.json').read_text('utf8'))
    tile = bytearray()
    for j in range(delta['H'] // 4):
        row = 113 + (delta['y0'] // 4 + j) * 16384 + delta['x0'] * 2
        stop = row + delta['W'] * 2
        tile.extend(atlas[row:stop])
        atlas[row:stop] = original[row:stop]
    assert bytes(tile) == Path('work/carto.bin').read_bytes() and bytes(atlas) == original
    nav = json.loads(Path('work/nav.json').read_text('utf8'))
    pair = []
    for ext in ('.bmap', '.add.bmap'):
        raw = (navdir / (NAME + ext)).read_bytes()
        obj = loads(raw)
        assert dumps(obj) == raw
        restored = dict(obj)
        restored['sections'] = obj['sections'][: nav['original_sections']]
        restored['junctions'] = obj['junctions'][: nav['original_junctions']]
        if ext == '.add.bmap':
            restored['streets'] = obj['streets'][: nav['original_streets']]
            restored['signals'] = obj['signals'][: nav['original_signals']]
            restored['groups'] = obj['groups'][: nav['original_groups']]
        assert dumps(restored) == (BASE / (NAME + ext)).read_bytes()
        pair.append(obj)
    result = validate(pair, nav)
    import certify, priority_test

    result.update(priority_test.verify_rules(scene, pair, nav))
    import vehicle_test

    checks = vehicle_test.directions(pair, nav)
    result.update(
        vehicle_lane_checks=checks['checks'],
        no_return=len(checks['no_return']),
        blocked_choices=len(checks['dead_end_choices']),
    )
    result.update(certify.validate_network(scene, pair, nav))
    certify.validate_geometry(scene, m, actors[1398 + n + sz :], asset, assets)
    traces = []
    for part, label in zip(pair[1]['sections'][nav['original_sections'] :], nav['paths'], strict=True):
        for lane in part['lanes']:
            points = [[round(v, 3) for v in fromworld(x, y, z)] for x, y, z, *_ in lane['samples']]
            traces.append([label, lane['id'], points])
    scene['traces'] = traces
    Path('work/decoded.json').write_text(
        json.dumps(scene, ensure_ascii=False, separators=(',', ':')), 'utf8'
    )
    import parallel

    shared = ('scene', 'pair', 'nav')
    jobs = {side: ('check_surface', 'check', ('scene',), (0.15, side)) for side in (-1.05, 0, 1.05)}
    jobs['relief'] = ('relief_test', 'check', ('colliders', 'pair', 'nav'), ())
    jobs['sweep'] = ('qa', 'sweep', shared, ())
    jobs['turns'] = ('bends', 'inspect', shared, (True,))
    done = parallel.run(dict(scene=scene, pair=pair, nav=nav, colliders=decoded), jobs)
    height, extra, swept = done['relief'], done['sweep'], done['turns']
    samples = [done[side] for side in (-1.05, 0, 1.05)]
    Path('work/bend-report.json').write_text(json.dumps(swept, indent=2), 'utf8')
    extra['turns'] = swept
    return dict(
        pak_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        resource_count=len(assets),
        exports=len(m.exp),
        starts=starts,
        added_actors=n + sz + nb + nl,
        render_batches=nb,
        new_triangles=2 * scene.get('surface_count', 0),
        signs=scene['signs'],
        lights=nl,
        original_actor_count=1398,
        roads=len(scene['roads']),
        buildings=len(scene['buildings']),
        surface=samples,
        relief=height,
        other_checks=extra,
        graph=result,
        structural_checks=True,
        game_runtime_tested=False,
    )


if __name__ == '__main__':
    stage = Path('work/stage')
    result = verify(stage / 'Chelny_Mira_1_P.pak', stage)
    Path('work/verified.json').write_text(json.dumps(result, indent=2))
    print(result)
