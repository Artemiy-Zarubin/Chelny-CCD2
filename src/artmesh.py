"""Cook authored surfaces as spatial render batches. One atlas and one draw section per batch."""

from math import *
from pathlib import Path
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
import json, struct, uuid
from resources import raw, get, full, uepath
from district import cooked, dependency
from overlay import pack
from level import Package
from relief import lift, lifts
from scene import H
import numpy as np
from shapely import contains_xy, prepare

ROOT = '/Game/Common/Chelny/'
MATERIAL = 'MI_ChelnyCladding'
ATLAS = 'T_ChelnyCladding'
DEST = Path('work/art')
SIZE = 2048
# Thousands of small files: waiting for the disk one by one took most of the export time.
WRITERS = ThreadPoolExecutor(8)
PENDING = []


def flush():
    while PENDING:
        PENDING.pop().result()


def save_asset(model, name, binary, bulk):
    key = full(ROOT + name)
    model['custom'].append(key)
    dest = DEST / name
    for ext, data in zip(['uasset', 'uexp', 'ubulk'], [*binary, bulk]):
        if data is not None:
            PENDING.append(WRITERS.submit(dest.with_suffix('.' + ext).write_bytes, data))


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


GROUND_ERROR = 0.004
SOFT_ERROR = 0.01
ORDER = [0, 1, 2, 2, 1, 3]


def texture_uv(faces, coords, finish):
    """Texture corners in the a, b, c, d order. NaN marks metric mapping resolved after the split."""
    uv = np.full((len(faces), 4, 2), np.nan)
    if finish == MATERIAL:
        table = {}
        index = np.fromiter(
            (table.setdefault(f[0], len(table)) for f in faces), dtype=np.int64, count=len(faces)
        )
        rows = [coords[tag] for tag in table]
        corners = np.array([[(l, h), (r, h), (l, t), (r, t)] for l, r, t, h in rows])
        return corners[index]
    explicit = [i for i, f in enumerate(faces) if isinstance(f[0], tuple)]
    if explicit:
        uv[explicit] = [faces[i][0][1] for i in explicit]
    return uv


def halves(p, first, second, last, side):
    """Split quads along a-b or along a-c. Works for positions and texture corners alike."""
    a, b, c, d = (p[:, k] for k in range(4))
    if side == 0:
        m, n = (a + b) / 2, (c + d) / 2
        return np.stack([a, m, c, n], 1), np.stack([m, b, n, d], 1)
    m, n = (a + c) / 2, (b + d) / 2
    return np.stack([a, b, m, n], 1), np.stack([m, n, c, d], 1)


def settle(faces, uv, limit):
    """Put faces on the relief. Ground is split until chords stay within the limit, walls move as one."""
    p = np.array([f[1:5] for f in faces], dtype=np.float64)
    owners = [f[5] for f in faces]
    fixed = np.array([type(o) is tuple for o in owners])
    ground = np.array([o is None for o in owners])
    done = []
    if fixed.any():
        spots = {o for o in owners if type(o) is tuple}
        height = {o: lift(*o) for o in spots}
        q = p[fixed].copy()
        base = np.array([height[o] for o in owners if type(o) is tuple])[:, None]
        soil = lifts(q[..., 0], q[..., 1])
        foot = q[..., 2] <= H + 0.02
        q[..., 2] += np.where(foot, np.minimum(base, soil), base)
        done.append((q, uv[fixed]))
    rest = ~fixed & ~ground
    if rest.any():
        q = p[rest].copy()
        q[..., 2] += lifts(q[..., 0], q[..., 1])
        done.append((q, uv[rest]))
    q, t = p[ground], uv[ground]
    for _ in range(12):
        if not len(q):
            break
        z = lifts(q[..., 0], q[..., 1])
        pairs = [(0, 1), (2, 3), (0, 2), (1, 3), (0, 3), (1, 2)]
        gap = np.zeros(len(q))
        for i, j in pairs:
            mid = (q[:, i, :2] + q[:, j, :2]) / 2
            gap = np.maximum(gap, abs(lifts(mid[:, 0], mid[:, 1]) - (z[:, i] + z[:, j]) / 2))
        fine = gap <= limit
        ready = q[fine].copy()
        ready[..., 2] += z[fine]
        done.append((ready, t[fine]))
        q, t = q[~fine], t[~fine]
        if not len(q):
            break
        wide = np.maximum(
            np.linalg.norm(q[:, 1, :2] - q[:, 0, :2], axis=1),
            np.linalg.norm(q[:, 3, :2] - q[:, 2, :2], axis=1),
        )
        deep = np.maximum(
            np.linalg.norm(q[:, 2, :2] - q[:, 0, :2], axis=1),
            np.linalg.norm(q[:, 3, :2] - q[:, 1, :2], axis=1),
        )
        parts = []
        for side, mask in ((0, wide >= deep), (1, wide < deep)):
            if mask.any():
                one = halves(q[mask], 0, 1, 2, side)
                two = halves(t[mask], 0, 1, 2, side)
                parts.extend(zip(one, two))
        q = np.concatenate([x for x, _ in parts])
        t = np.concatenate([x for _, x in parts])
    else:
        assert not len(q), 'relief split did not converge'
    return np.concatenate([x for x, _ in done]), np.concatenate([x for _, x in done])


def metric_uv(uv, p, finish_role):
    """Metric mapping for ground without explicit corners, kept close to zero for half floats."""
    missing = np.isnan(uv[:, 0, 0])
    if missing.any():
        from finishes import SURFACE

        step = SURFACE[finish_role][-1]
        co, si = cos(0.5235987755982988) / step, sin(0.5235987755982988) / step
        x, y = p[missing][..., 0], p[missing][..., 1]
        flat = np.stack([x * co - y * si, x * si + y * co], -1)
        uv[missing] = flat - np.rint(flat[:, :1])
    return uv


def mesh(model, name, p, uv, finish=MATERIAL, preview=None):
    num = len(p) * 4
    assert 0 < num <= 65532
    flat = p.reshape(-1, 3)
    mins, maxs = flat.min(0), flat.max(0)
    center = ((mins + maxs) * 0.5).tolist()
    scale = (50 * (maxs - mins) + 2).tolist()
    radius = hypot(*scale)
    mirror = np.array([1.0, -1.0, 1.0])

    def units(v):
        size = np.linalg.norm(v, axis=1, keepdims=True)
        assert (size > 1e-8).all(), (name, 'degenerate face')
        return v / size

    u = units(p[:, 1] - p[:, 0])
    normal = units(np.cross(u, units(p[:, 2] - p[:, 0])))
    pos = ((flat - np.array(center)) * mirror * 100).astype('<f4').tobytes()
    code = np.zeros((len(p), 8), dtype=np.int8)
    code[:, 0:3] = np.clip(np.rint(u * mirror * 127), -127, 127)
    code[:, 4:7] = np.clip(np.rint(normal * mirror * 127), -127, 127)
    code[:, 3] = code[:, 7] = 127
    tangents = np.repeat(code, 4, axis=0).tobytes()
    tex = np.repeat(uv.reshape(-1, 2), 2, axis=0).astype('<f2').tobytes()
    first = (np.arange(len(p), dtype=np.uint32) * 4)[:, None]
    indices = (first + np.array(ORDER, dtype=np.uint32)).astype('<u2').tobytes()
    reverse = (first + np.array([3, 1, 2, 2, 1, 0], dtype=np.uint32)).astype('<u2').tobytes()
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
        # None: ground, (x, y): rigid body standing at a point, 'follow': move without splitting.
        self.anchor = None
        self.held = None
        self.solid = False
        self.culled = 0

    def quad(self, tag, a, b, c, d):
        if dist(a, b) < 0.0001 or dist(a, c) < 0.0001:
            return
        if self.held is not None:
            self.held.append((tag, a, b, c, d, self.solid))
            return
        x, y, _ = a
        item = tag[0] if isinstance(tag, tuple) else tag
        role = item if item.startswith('@') else ''
        edge = 460 if role else 240
        self.parts[(role, floor(x / edge + 0.5), floor(y / edge + 0.5))].append(
            (tag, a, b, c, d, self.anchor)
        )
        self.counts[item] += 1

    def hold(self):
        """Collect the faces of one building until its outline is known to hide some of them."""
        self.held = []

    def release(self, outline, roof=0.0):
        """Drop the sides of closed boxes that are sunk into the wall and look further inside."""
        faces, self.held = self.held, None
        if not faces:
            return
        hidden = np.zeros(len(faces), dtype=bool)
        if outline is not None:
            prepare(outline)
            p = np.array([f[1:5] for f in faces], dtype=np.float64)
            n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            size = np.linalg.norm(n, axis=1)
            flat = np.hypot(n[:, 0], n[:, 1])
            solid = np.array([f[5] for f in faces]) & (p[:, :, 2].max(1) < roof)
            upright = solid & (size > 1e-9) & (flat > 0.99 * size)
            # Every corner has to be inside, a face crossing the wall may still be visible.
            inside = upright.copy()
            step = np.where(flat[:, None] > 0, n[:, :2] / np.maximum(flat, 1e-9)[:, None], 0) * 0.12
            for k in range(4):
                for shift in (0.0, 1.0):
                    q = p[:, k, :2] * 0.98 + p[:, :, :2].mean(1) * 0.02 + step * shift
                    inside[inside] = contains_xy(outline, q[inside, 0], q[inside, 1])
            hidden = inside
        self.culled += int(hidden.sum())
        for face, skip in zip(faces, hidden.tolist()):
            if not skip:
                self.quad(*face[:5])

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
        self.solid = True
        for p, q in zip(points, points[1:] + points[:1]):
            self.panel(tag, p, q, z - h / 2, z + h / 2)
        self.solid = False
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
        total = 0
        model['faces'] = Counter()
        for (role, _, _), fs in sorted(self.parts.items()):
            finish = materials[role] if role else MATERIAL
            limit = SOFT_ERROR if role == '@turf' else GROUND_ERROR
            p, uv = settle(fs, texture_uv(fs, coords, finish), limit)
            if role:
                uv = metric_uv(uv, p, role)
            total += len(p)
            model['faces'][finish] += len(p)
            for i in range(0, len(p), 14500):
                mesh(
                    model,
                    'SM_ChelnyTile' + str(len(model['batches'])).zfill(4),
                    p[i : i + 14500],
                    uv[i : i + 14500],
                    finish,
                    preview,
                )
        flush()
        model['surface_count'] = total
        model['colors'] = dict(self.counts)
        print('3D meshes', len(model['batches']), model['surface_count'], 'hidden', self.culled)
