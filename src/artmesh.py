"""Cook authored surfaces as spatial render batches. One atlas and one draw section per batch."""

from math import *
from pathlib import Path
from collections import defaultdict, Counter
import json, struct, uuid
from resources import raw, get, full, uepath
from district import cooked, dependency
from overlay import pack
from level import Package

ROOT = '/Game/Common/Chelny/'
MATERIAL = 'MI_ChelnyCladding'
ATLAS = 'T_ChelnyCladding'
DEST = Path('work/art')
SIZE = 2048


def save_asset(model, name, binary, bulk):
    key = full(ROOT + name)
    model['custom'].append(key)
    dest = DEST / name
    for ext, data in zip(['uasset', 'uexp', 'ubulk'], [*binary, bulk]):
        if data is not None:
            dest.with_suffix('.' + ext).write_bytes(data)


def read_assets(model):
    assets = {}
    for path in model['custom']:
        for ext in ('.uasset', '.uexp', '.ubulk'):
            f = DEST / (path.rsplit('/', 1)[1] + ext)
            if f.exists():
                assets[path + ext] = f.read_bytes()
    return assets


def convert(pt):
    return pt[0], -pt[1], pt[2]


def subtract(p, q):
    return (p[0] - q[0], p[1] - q[1], p[2] - q[2])


def unit(p):
    size = hypot(*p)
    if size < 1e-8:
        raise ValueError(('degenerate', p))
    return (p[0] / size, p[1] / size, p[2] / size)


def cross(u, v):
    return (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])


def encode(v):
    return [int(max(-127, min(127, round(x * 127)))) for x in convert(v)]


def ident(name):
    return uuid.uuid5(uuid.NAMESPACE_URL, 'citydrive.local/chelny/content/' + name).bytes_le


def bake_cladding(
    model, texture, ATLAS=ATLAS, MATERIAL=MATERIAL, source='MI_BuildBanner_01', albedo='T_BuildBanner_01'
):
    m = raw('T_BuildBanner_01')
    name = m.h[56 : m.base - 1].decode()
    data = bytearray(m.body(1))
    data[12:28] = ident(ATLAS)
    assert len(texture) == 12
    bulk = bytearray()
    for i, chunk in enumerate(texture):
        header = m.hdr[47] + 8 + 45 * i
        _, _, offset, _, size, unpacked, export, flag = struct.unpack_from('<ibqqqqii', m.h, header)
        assert len(chunk) == size == unpacked and export == 1, (i, size, len(chunk))
        if flag == 66817:
            assert len(bulk) == offset
            bulk += chunk
        else:
            assert flag == 72
            data[offset : offset + size] = chunk
    renamed = {name: ROOT + ATLAS, 'T_BuildBanner_01': ATLAS}
    tex = cooked(m, rename=renamed, overrides={1: (data, dependency(m, 1))})
    assert len(tex[1]) == len(m.d)
    save_asset(model, ATLAS, tex, bulk)
    src = raw(source)
    original = next(n for n in src.names if n.endswith('/' + albedo))
    renamed = {
        original: ROOT + ATLAS,
        albedo: ATLAS,
        src.h[56 : src.base - 1].decode(): ROOT + MATERIAL,
        source: MATERIAL,
    }
    head, b = cooked(src, rename=renamed)
    assert b == src.d and ATLAS in Package(head, b).names and ROOT + ATLAS in Package(head, b).names
    save_asset(model, MATERIAL, (head, b), None)


def mesh(model, name, faces, coords, finish=MATERIAL, preview=None):
    pos = bytearray()
    tangents = bytearray()
    tex = bytearray()
    indices = bytearray()
    reverse = bytearray()
    num = len(faces) * 4
    assert 0 < num <= 65532
    mins = [min(v[k] for f in faces for v in f[1:]) for k in range(3)]
    maxs = [max(v[k] for f in faces for v in f[1:]) for k in range(3)]
    center = [(a + b) * 0.5 for a, b in zip(mins, maxs)]
    scale = [50 * (b - a) + 2 for a, b in zip(mins, maxs)]
    radius = hypot(*scale)
    for i, (tag, a, b, c, d) in enumerate(faces):
        u = unit(subtract(b, a))
        v = unit(subtract(c, a))
        normal = unit(cross(u, v))
        if finish == MATERIAL:
            l, r, t, h = coords[tag]
            tex += pack('16e', l, h, l, h, r, h, r, h, l, t, l, t, r, t, r, t)
        else:
            from finishes import planar

            uv = tag[1] if isinstance(tag, tuple) else planar(tag, a, b, c, d)
            tex += pack('16e', *(f for q in uv for f in (*q, *q)))
        for q in (a, b, c, d):
            pos += pack('3f', *(x * 100 for x in convert(subtract(q, center))))
        tangents += pack('8b', *encode(u), 127, *encode(normal), 127) * 4
        j = 4 * i
        indices += pack('6H', j, j + 1, j + 2, j + 2, j + 1, j + 3)
        reverse += pack('6H', j + 3, j + 1, j + 2, j + 2, j + 1, j)
    if preview is not None:
        (preview / (name + '.bin')).write_bytes(pack("I", num) + pos + tex)
        model['batches'].append(
            dict(name=name, material=finish, center=center, extent=[f / 100 for f in scale], vertices=num)
        )
        return
    m = raw('Engine/Content/BasicShapes/Plane')
    template = m.body(3)
    assert len(template) == 1708
    header = bytearray(template[:251])
    struct.pack_into('<4d', header, 57, *scale, radius)
    header[107:123] = ident(name)
    struct.pack_into('<I', header, 145, num // 2)
    struct.pack_into('<I', header, 153, num - 1)
    bounds = pack('7d', 0.0, 0.0, 0.0, *scale, radius)
    header[177:233] = bounds
    v = bytearray(pack('4I', 12, num, 12, num) + pos)
    v += template[315:317] + pack('6I', 2, num, 0, 0, 8, num) + tangents + pack('2I', 4, num * 2) + tex
    v += template[413:423]
    for buf in (indices, reverse, indices, reverse):
        v += pack('3I', 0, 1, len(buf)) + buf + pack('I', 0)
    v += template[535:559] + pack('3I', num * 40, num * 3, num * 6)
    delta = len(v) - (571 - 251)
    end = bytearray(template[571:])
    end[1537 - 571 : 1593 - 571] = bounds
    body = header + v + end
    assert len(body) == len(template) + delta
    assert body[249:251] == b'\x05\x08' and body[251:255] == pack('I', 12) and len(header) == 251
    out, data = cooked(
        m,
        rename={'/Engine/BasicShapes/Plane': ROOT + name, 'Plane': name},
        overrides={3: (body, dependency(m, 3))},
    )
    out = bytearray(out)
    p = Package(out, data)
    offset = p.hdr[47] + 8 + 45 * 2 + 5
    assert struct.unpack_from('<q', out, offset)[0] == 582
    struct.pack_into('<q', out, offset, 582 + delta)
    save_asset(model, name, (bytes(out), data), get('Engine/Content/BasicShapes/Plane.ubulk'))
    model['batches'].append(
        dict(
            name=name,
            material=finish,
            center=center,
            extent=[f / 100 for f in scale],
            vertices=num,
            triangles=num // 2,
        )
    )


class Surfaces:
    def __init__(self):
        self.parts = defaultdict(list)
        self.counts = Counter()

    def quad(self, tag, a, b, c, d):
        if dist(a, b) < 0.0001 or dist(a, c) < 0.0001:
            return
        x, y, _ = a
        item = tag[0] if isinstance(tag, tuple) else tag
        role = item if item.startswith('@') else ''
        edge = 460 if role else 240
        self.parts[(role, floor(x / edge + 0.5), floor(y / edge + 0.5))].append((tag, a, b, c, d))
        self.counts[item] += 1

    def panel(self, tag, a, b, bottom, top):
        x, y = a[:2]
        u, v = b[:2]
        self.quad(tag, (x, y, bottom), (u, v, bottom), (x, y, top), (u, v, top))

    def flat(self, tag, x, y, z, w, l, a=0):
        u = cos(a) * w / 2
        v = sin(a) * w / 2
        s = -sin(a) * l / 2
        t = cos(a) * l / 2
        self.quad(
            tag,
            (x - u - s, y - v - t, z),
            (x + u - s, y + v - t, z),
            (x - u + s, y - v + t, z),
            (x + u + s, y + v + t, z),
        )

    def box(self, tag, x, y, z, w, l, h, a=0, base=False):
        u = cos(a) * w / 2
        v = sin(a) * w / 2
        s = -sin(a) * l / 2
        t = cos(a) * l / 2
        points = [
            (x - u - s, y - v - t),
            (x + u - s, y + v - t),
            (x + u + s, y + v + t),
            (x - u + s, y - v + t),
        ]
        for p, q in zip(points, points[1:] + points[:1]):
            self.panel(tag, p, q, z - h / 2, z + h / 2)
        self.flat(tag, x, y, z + h / 2, w, l, a)
        if base:
            self.flat(tag, x, y, z - h / 2, w, -l, a)

    def line(self, tag, a, b, width, z=0):
        x, y, h = a
        u, v, k = b
        d = hypot(u - x, v - y)
        if d < 0.001:
            return
        i, j = (v - y) * width * 0.5 / d, (x - u) * width * 0.5 / d
        self.quad(
            tag, (x + i, y + j, h + z), (u + i, v + j, k + z), (x - i, y - j, h + z), (u - i, v - j, k + z)
        )

    def emit(self, model, preview=None):
        from cladding import draw

        (preview or DEST).mkdir(exist_ok=True)
        model['custom'] = []
        model['batches'] = []
        coords, rgba = draw()
        if preview is None:
            bake_cladding(model, rgba)
        from finishes import build

        materials = build(model, self.counts, preview=preview)
        for (role, _, _), fs in sorted(self.parts.items()):
            for i in range(0, len(fs), 14500):
                mesh(
                    model,
                    'SM_ChelnyTile' + str(len(model['batches'])).zfill(4),
                    fs[i : i + 14500],
                    coords,
                    materials[role] if role else MATERIAL,
                    preview,
                )
        model['surface_count'] = sum(self.counts.values())
        model['colors'] = dict(self.counts)
        print('3D meshes', len(model['batches']), model['surface_count'])
