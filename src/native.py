"""Cooked data authoring for the user's build 262 only. No executable patches."""

from pathlib import Path
import math, struct, uuid, json
from district import create, ATLAS, texture
from props import PAINTED, SHAPES, paint_ref, pivot, imports as extra_imports
from level import Package, loadmap
from overlay import make, pack
from inspectpak import index, pak, chunks
from relief import place, rotator
from scene import placed, ue

CITY = 'CityCarDriving2/Content/CCD2/Levels/Level_CityDriveUnion/CCD_2_Location_CityDriveUnion'
START = 'CityCarDriving2/Content/CCD2/UI/MainMenu/Regions/Coastal/DA_SandboxStartpoint_Coastal_Avenue'
MATERIALS = dict(
    subbase=-526,
    grass=-776,
    asphalt=-858,
    local=-829,
    concrete=-526,
    rail=-890,
    window=-839,
    roof=-865,
    retail=-640,
    house=-516,
    facade=-671,
    walk=-772,
    steps=-831,
    lamp=-892,
    pole=-526,
    paint=-498,
    curb=-890,
    board=-679,
)
MATERIALS['return'] = -858
MATERIALS['parking'] = -829
MATERIALS['garden'] = -778
NONSOLID = {'paint', 'window', 'lamp', 'board'}
ORIGINAL = 9196
LEVEL = 2804
SPAWN = 3620
ACTOR = 4193
MESH = 4648


def dependencies(m, i):
    e = m.exp[i]
    return list(struct.unpack_from('<' + 'i' * sum(e[20:]), m.h, m.hdr[43] + 4 * e[19]))


def property_header(blocks):
    idx = 0
    h = b''
    for j, (k, n) in enumerate(blocks):
        if not (0 <= k - idx < 128 and 0 < n < 128):
            raise ValueError((k, n))
        h += pack('H', k - idx | (256 if j == len(blocks) - 1 else 0) | (n << 9))
        idx = k + n
    return h


def component(m, b, paint=None):
    role, x, y, z, sx, sy, sz, a, p, roll = b
    pos = placed(x, y, z)
    turn = rotator(a, p, roll)
    if role in SHAPES:
        template = bytearray(m.body(4608))
        assert struct.unpack_from('<i', template, 12)[0] == -2316
        struct.pack_into('<i', template, 12, SHAPES[role][0])
        base, scale = pivot(b[:9])
        if paint is not None:
            assert template[:12] == property_header([(4, 1), (18, 1), (32, 1), (53, 1), (57, 1), (170, 3)])
            header = property_header([(4, 1), (18, 1), (32, 1), (46, 1), (53, 1), (57, 1), (170, 3)])
            return (
                header
                + bytes(template[12:21])
                + pack('2i', 1, paint)
                + bytes(template[21:26])
                + pack('9d', *placed(*base), 0, 60 - math.degrees(a), 0, *scale)
                + template[-20:]
            )
        return (
            bytes(template[:26])
            + pack('9d', *placed(*base), 0, 60 - math.degrees(a), 0, *scale)
            + template[-20:]
        )
    material = MATERIALS[role]
    props = [(4, 1), (18, 1), (32, 1), (46, 1)]
    raw = pack('iBiii', -2029, 1, 4, 1, material)
    if role in NONSOLID:
        props.append((146, 1))
        template = m.body(4450)
        start = template.index(bytes.fromhex('8304190503'))
        end = template.index(pack('i', 2105), start)
        raw += template[start:end]
    props.append((170, 3))
    raw += pack('9d', *pos, *turn, sx, sy, sz)
    return property_header(props) + raw + m.body(MESH)[-20:]


def actor(i, component_id):
    label = ('Chelny_' + str(i)).encode() + b'\0'
    ident = uuid.uuid5(uuid.NAMESPACE_URL, 'citydrive.local/chelny/v1/' + str(i)).bytes_le
    return (
        property_header([(0, 1), (61, 1)])
        + pack('iiiii', component_id, component_id, 0, 1, len(label))
        + label
        + ident
        + bytes(16)
    )


def rebuild(m, exp, contents, dependencies_map, extra_tables=(0, b'', b'')):
    before = m.hdr[8]
    after = m.hdr[12]
    assert after - before == 96 * len(m.exp)
    assert m.hdr[37] - after == 4 * len(m.exp) and not any(m.h[after : m.hdr[37]])
    assert m.hdr[43] == m.hdr[37] + 4 and m.hdr[43] + 4 * m.hdr[42] == m.hdr[47]
    assert m.d[-4:] == bytes.fromhex('c1832a9e')
    extra = len(exp) - len(m.exp)
    newcount = len(exp)
    newdeps = sum(len(v) for v in dependencies_map.values())
    nc, nt, it = extra_tables
    shift = len(nt) + len(it)
    hdrsize = len(m.h) + 100 * extra + 4 * (newdeps - m.hdr[42]) + shift
    assert m.hdr[4] == m.hdr[10]
    hdr = bytearray(m.h[: m.hdr[4]] + nt + m.h[m.hdr[4] : before] + it)
    table = bytearray()
    preload = bytearray()
    out = bytearray()
    for i in range(1, newcount + 1):
        e = list(exp[i])
        body = contents[i]
        e[7] = len(body)
        e[9] = hdrsize + len(out)
        e[19] = len(preload) // 4
        deps = dependencies_map[i]
        assert sum(e[20:]) == len(deps)
        preload += pack(str(len(deps)) + 'i', *deps)
        table += pack('24i', *e)
        out += body
    assert len(preload) == newdeps * 4

    def update(n, v):
        struct.pack_into('<i', hdr, m.base + 4 * n, v)

    for n in (7, 24):
        update(n, newcount)
    for n in (1, 25):
        update(n, m.hdr[n] + nc)
    for n in (4, 10):
        update(n, m.hdr[n] + len(nt))
    update(9, m.hdr[9] + len(it) // 40)
    update(8, m.hdr[8] + shift)
    for n in (12, 14, 16):
        update(n, m.hdr[n] + 96 * extra + shift)
    for n in (37, 43):
        update(n, m.hdr[n] + 100 * extra + shift)
    update(38, hdrsize + len(out))
    update(42, newdeps)
    update(47, hdrsize - (len(m.h) - m.hdr[47]))
    struct.pack_into('<i', hdr, 44, hdrsize)
    hdr += table + bytes(4 * newcount) + m.h[m.hdr[37] : m.hdr[43]] + preload + m.h[m.hdr[47] :]
    assert len(hdr) == hdrsize
    return bytes(hdr), bytes(out + m.d[-4:])


def compile_level(m, scene):
    if len(m.exp) != ORIGINAL or len(m.h) != 1989003 or len(m.d) != 20494996:
        raise ValueError('This overlay targets CCD2 build 262 only')
    assert m.name(m.exp[MESH][0]) == 'StaticMeshComponent'
    assert m.name(m.exp[ACTOR][0]) == 'StaticMeshActor'
    assert m.name(-2029) == 'Cube' and m.name(SPAWN) == 'DefaultSceneRoot'
    assert m.names[6900] == 'NoCollision'
    assert m.body(MESH)[-20:] == m.body(4535)[-20:]
    exp = {i: list(e) for i, e in m.exp.items()}
    contents = {i: m.body(i) for i in exp}
    refs = {i: dependencies(m, i) for i in exp}
    # Require a byte-for-byte reconstruction before authoring any new actors.
    ident = rebuild(m, exp, contents, refs)
    if ident != (m.h, m.d):
        raise ValueError('Unsupported export layout, roundtrip failed')
    lv = contents[LEVEL]
    count = struct.unpack_from('<i', lv, 7309)[0]
    assert count == 1398 and struct.unpack_from('<5i', lv, 7313) == (3724, 0, 0, 4840, 2323)
    actor_ids = []
    for n, b in enumerate(place(scene['boxes'], scene.get('anchors', ()))):
        aid = len(exp) + 1
        cid = aid + 1
        actor_ids.append(aid)
        exp[aid] = list(m.exp[ACTOR])
        exp[aid][4] = m.names.index('StaticMeshActor')
        exp[aid][5] = 710000 + n
        exp[cid] = list(m.exp[MESH])
        exp[cid][3] = aid
        contents[aid] = actor(n, cid)
        paint = paint_ref(scene, b[0]) if b[0] in PAINTED else None
        contents[cid] = component(m, b, paint)
        refs[aid] = [cid, *dependencies(m, ACTOR)[1:]]
        if b[0] in SHAPES:
            exp[cid] = list(m.exp[4608])
            exp[cid][3] = aid
            refs[cid] = [SHAPES[b[0]][0], *([paint] if paint else []), -340, -2371, aid]
            if paint:
                exp[cid][21] += 1
        else:
            refs[cid] = [-2029, MATERIALS[b[0]], -340, -2371, aid]
    for n, item in enumerate(scene['starts']):
        sources = (2198, 1431, 403, 1021, 3620)
        mapping = {j: len(exp) + a + 1 for a, j in enumerate(sources)}
        actor_ids.append(mapping[2198])
        for srcid, newid in mapping.items():
            entry = list(m.exp[srcid])
            entry[3] = mapping.get(entry[3], entry[3])
            body = bytearray(m.body(srcid))
            if srcid == 2198:
                entry[5] = 610000 + n
                for pos in (6, 10, 14, 18, 22, 30, 34, 38, 42):
                    val = struct.unpack_from('<i', body, pos)[0]
                    struct.pack_into('<i', body, pos, mapping[val])
                label = ('BP_VehicleStartPoint_Chelny_' + item['road']).encode() + b'\0'
                ident = uuid.uuid5(uuid.NAMESPACE_URL, 'citydrive.local/chelny/spawn/' + str(n)).bytes_le
                body = body[:54] + pack('i', len(label)) + label + ident + bytes(16)
            if srcid == SPAWN:
                x, y, z, yaw = item['pose']
                struct.pack_into('<6d', body, 7, *ue(x, y, z + 0.45), item['pitch'], yaw - 30.0, 0)
            if srcid in (403, 1021):
                assert struct.unpack_from('<i', body, 10)[0] == SPAWN
                struct.pack_into('<i', body, 10, mapping[SPAWN])
            exp[newid] = entry
            contents[newid] = bytes(body)
            refs[newid] = [mapping.get(v, v) for v in dependencies(m, srcid)]
    from props import batch_ref, material_ref

    for j, batch in enumerate(scene.get('batches', [])):
        aid = len(exp) + 1
        cid = aid + 1
        actor_ids.append(aid)
        exp[aid] = list(m.exp[ACTOR])
        exp[aid][4] = m.names.index('StaticMeshActor')
        exp[aid][5] = 930000 + j
        exp[cid] = list(m.exp[MESH])
        exp[cid][3] = aid
        contents[aid] = actor(200000 + j, cid)
        body = bytearray(component(m, ['paint', *batch['center'], 1, 1, 1, 0, 0, 0]))
        h = body.index(pack('iBiii', -2029, 1, 4, 1, MATERIALS['paint']))
        struct.pack_into('<iBiii', body, h, batch_ref(j), 1, 4, 1, material_ref(scene, batch))
        contents[cid] = bytes(body)
        refs[aid] = [cid, *dependencies(m, ACTOR)[1:]]
        refs[cid] = [batch_ref(j), material_ref(scene, batch), -340, -2371, aid]
    from light import signals

    signals(scene, m, exp, contents, refs, actor_ids, dependencies)
    at = 7313 + 4 * count
    contents[LEVEL] = (
        lv[:7309]
        + pack('i', count + len(actor_ids))
        + lv[7313:at]
        + pack(str(len(actor_ids)) + 'i', *actor_ids)
        + lv[at:]
    )
    end = exp[LEVEL][21]
    refs[LEVEL][end:end] = actor_ids
    exp[LEVEL][21] += len(actor_ids)
    return rebuild(m, exp, contents, refs, extra_imports(m, index(pak), scene))


def compile_overlay(scene):
    m = loadmap()
    out = compile_level(m, scene)
    entries = index(pak)
    files = {CITY + '.umap': out[0], CITY + '.uexp': out[1], **create(entries, scene['starts'])}
    head, data = texture(entries)
    meta = json.loads(Path('work/carto.json').read_text('utf8'))
    tile = Path('work/carto.bin').read_bytes()
    target = bytearray(data)
    left, top, w, h = [meta[k] for k in ('x0', 'y0', 'W', 'H')]
    assert all(v % 4 == 0 for v in (left, top, w, h)) and w * h == len(tile) * 2
    # The roads and coast of the original city start further east on the shared map.
    assert 0 <= left < left + w < 3900 and 0 <= top < top + h < 5900
    for j in range(h // 4):
        row = 113 + (top // 4 + j) * 16384 + left * 2
        target[row : row + 2 * w] = tile[j * 2 * w : (j + 1) * 2 * w]
    assert len(target) == len(data)
    files[ATLAS + '.uasset'] = head
    files[ATLAS + '.uexp'] = bytes(target)
    if scene.get('batches'):
        from artmesh import read_assets

        files.update(read_assets(scene))
        import sky

        files.update(sky.assets())
    return make(files)


if __name__ == '__main__':
    folder = Path('work/stage')
    folder.mkdir(exist_ok=True)
    data = compile_overlay(json.loads(Path('work/scene.json').read_text('utf8')))
    print('PAK', len(data))
    (folder / 'Chelny_Mira_1_P.pak').write_bytes(data)
