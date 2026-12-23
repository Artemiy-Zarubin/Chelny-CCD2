"""Additional sandbox district for the Windows 2.1.1 build 262."""

from pathlib import Path
import struct, zlib, io
from inspectpak import chunks, pak, string as read_name
from level import Package
from overlay import pack, string
from scene import ue, SHIFT

ROOT = 'CityCarDriving2/Content/'
MAIN = 'CCD2/UI/MainMenu/'
BASE = MAIN + 'Regions/'
SELECTOR = ROOT + MAIN + 'Sandbox/WBP_SandboxSettings_Location'
DIST = BASE + 'Chelny/DA_SandboxRegion_Chelny'
from starts import STARTS

POINTS = [BASE + 'Chelny/DA_SandboxStartpoint_Chelny_' + item['id'] for item in STARTS]
ATLAS = ROOT + 'Common/LevelSettings/Maps/Map/Materials/T_Map_8k_Dem_900k'


def texture(entries):
    header = chunks(pak, entries[ATLAS + '.uasset'])
    raw = Path('work/reference/texture_map.bin')
    if not raw.exists():
        raw.write_bytes(chunks(pak, entries[ATLAS + '.uexp']))
    source = raw.read_bytes()
    assert len(source) == 33554573 and source[93:100] == b'PF_DXT1'
    return header, source


def dependency(m, i):
    e = m.exp[i]
    return list(struct.unpack_from('<' + 'i' * sum(e[20:]), m.h, m.hdr[43] + 4 * e[19]))


def name_tag(name):
    h = 0
    for ch in name.upper().encode('ascii'):
        v = ((h ^ ch) & 255) << 24
        for _ in range(8):
            v = ((v << 1) ^ (0x04C11DB7 if v & 0x80000000 else 0)) & 0xFFFFFFFF
        h = (h >> 8) ^ v
    return pack('HH', h & 65535, zlib.crc32(name.encode('utf-32le')) & 65535)


def text_value(s):
    content = (s + '\0').encode('utf-16le')
    return pack('IBiii', 2, 0, 0, 0, -len(content) // 2) + content


def cooked(m, rename=None, extra=(), imports=(), overrides=None):
    rename = rename or {}
    overrides = overrides or {}
    src = m.h
    b = m.hdr
    assert b[2] == m.base + 192 and b[4] == b[10]
    assert b[4] + 40 * len(m.imp) == b[8] and b[8] + 96 * len(m.exp) == b[12]
    end = b[43] + b[42] * 4
    assert (b[47] == -1 and end == len(m.h)) or b[47] == end
    trailing = src[end:]
    title = src[56 : m.base - 1].decode()
    newtitle = string(rename.get(title, title))
    namemap = bytearray()
    stream = io.BytesIO(src)
    stream.seek(b[2])
    for name in m.names:
        assert name == read_name(stream)
        tag = stream.read(4)
        if name.isascii():
            assert name_tag(name) == tag, (name, name_tag(name), tag)
        if name in rename:
            name = rename[name]
            tag = name_tag(name)
        namemap += string(name) + tag
    assert stream.tell() == b[4]
    for name in extra:
        namemap += string(name) + name_tag(name)
    imp = src[b[10] : b[8]] + b''.join(pack('10i', *imp) for imp in imports)
    base = 52 + len(newtitle)
    h = list(b)
    for i in (1, 25):
        h[i] += len(extra)
    h[2] = base + 192
    h[10] = h[4] = h[2] + len(namemap)
    h[9] += len(imports)
    h[8] = h[10] + len(imp)
    for k in (12, 14, 16, 37, 43):
        h[k] += h[8] - b[8]
    table = bytearray()
    tail = src[b[12] : b[43]]
    body = bytearray()
    deps = bytearray()
    rows = {}
    for i, e in m.exp.items():
        raw, links = overrides.get(i, (m.body(i), dependency(m, i)))
        rows[i] = [list(e), raw, links]
    h[42] = sum(len(row[2]) for row in rows.values())
    hdrsize = h[43] + 4 * h[42] + len(trailing)
    if trailing:
        h[47] = hdrsize - len(trailing)
    for i, (exp, raw, links) in rows.items():
        exp[21] += len(links) - sum(exp[20:])
        exp[19] = len(deps) // 4
        deps += pack(str(len(links)) + 'i', *links)
        exp[7] = len(raw)
        exp[9] = hdrsize + len(body)
        table += pack('24i', *exp)
        body += raw
    h[38] = hdrsize + len(body)
    assert m.d[-4:] == bytes.fromhex('c1832a9e')
    head = (
        src[:44]
        + pack('i', hdrsize)
        + src[48:52]
        + newtitle
        + pack('48i', *h)
        + namemap
        + imp
        + table
        + tail
        + deps
        + trailing
    )
    assert len(head) == hdrsize
    return head, bytes(body) + m.d[-4:]


def original(entries, prefix):
    raw = tuple(chunks(pak, entries[prefix + suffix]) for suffix in ('.uasset', '.uexp'))
    m = Package(*raw)
    assert cooked(m) == raw, prefix
    return m


def create(entries, starts):
    out = {}

    def emit(target, raw):
        out[target + '.uasset'], out[target + '.uexp'] = raw

    m = original(entries, SELECTOR)
    row = 41
    assert m.name(row) == 'Default__WBP_SandboxSettings_Location_C'
    assert m.name(-107) == 'DA_SandboxRegion_Coastal' and len(m.imp) == 133
    n = len(m.names)
    imports = []
    for src, id, outer in ((m.imp[-107][4], n, 0), (-107, n + 1, -134)):
        item = list(m.imp[src])
        item[4] = outer
        item[5] = item[7] = id
        imports.append(item)
    orig = m.body(row)
    assert orig[12:28] == pack('4i', 3, -109, -108, -107)
    raw = orig[:12] + pack('5i', 4, -109, -108, -107, -135) + orig[28:]
    links = dependency(m, row)
    links.insert(3, -135)
    emit(
        SELECTOR,
        cooked(
            m, extra=['/Game/' + DIST, DIST.split('/')[-1]], imports=imports, overrides={row: (raw, links)}
        ),
    )

    source = BASE + 'Highway/DA_SandboxRegion_Highway'
    srcpts = [
        BASE + 'Highway/DA_SandboxStartpoint_Highway_' + s for s in ('Checkpoint', 'Rally', 'Sawmill')
    ]
    m = original(entries, ROOT + source)
    rename = {}
    for a, b in zip([source, *srcpts], [DIST, *POINTS]):
        rename['/Game/' + a] = '/Game/' + b
        rename[a.split('/')[-1]] = b.split('/')[-1]
    scale = 808.0
    x = 300.0 - scale * (4500.0 + SHIFT[0]) / 9000.0
    y = 300.0 - scale * (4500.0 + SHIFT[2]) / 9000.0
    orig = m.body(1)
    assert orig[-20:] == pack('5i', 3, -10, -11, -12, 0)
    assert len(starts) == len(POINTS) and len(m.imp) == 14
    imports = []
    extra = []
    point_refs = [-10, -11, -12]
    for target in POINTS[len(point_refs) :]:
        for label, base, outer in [
            ('/Game/' + target, -3, 0),
            (target.split('/')[-1], -10, -len(m.imp) - len(imports) - 1),
        ]:
            item = list(m.imp[base])
            item[4] = outer
            item[5] = item[7] = len(m.names) + len(extra)
            imports.append(item)
            extra.append(label)
        point_refs.append(-len(m.imp) - len(imports))
    raw = (
        orig[:2]
        + text_value('Набережные Челны')
        + pack('3di', scale, x, y, len(point_refs))
        + pack(str(len(point_refs)) + 'i', *point_refs)
        + pack('i', 0)
    )
    links = [-14, *point_refs, -1, -9]
    emit(ROOT + DIST, cooked(m, rename=rename, extra=extra, imports=imports, overrides={1: (raw, links)}))
    for j, (dst, point) in enumerate(zip(POINTS, starts, strict=True)):
        src = srcpts[j % len(srcpts)]
        rename = {'/Game/' + src: '/Game/' + dst, src.split('/')[-1]: dst.split('/')[-1]}
        m = original(entries, ROOT + src)
        xv, yv, z, yaw = point['pose']
        raw = m.body(1)[:2] + text_value(point['title']) + pack('3di', *ue(xv, yv, z + 0.45), 0)
        emit(ROOT + dst, cooked(m, rename=rename, overrides={1: (raw, dependency(m, 1))}))
    return out
