"""Moskovsky Avenue, including the covered passages under 27/14, 27/16 and 52/34."""

from scene import *
from facades import Wall, walls, pane, entry, plate, opening, ac
from architecture import recessed_shell, polygon
from shapely import orient_polygons
from polyakova import MOSCOW
from functools import lru_cache
from random import Random

TUNNELS = {
    '54224564': ('370137857', '383768901'),
    '50715162': ('387577274',),
    '54224551': ('370137859', '370137870'),
}
PORCH_WAYS = {
    '387577274',
    '55483313',
    '387577271',
    '50715188',
    '50715212',
    '54224598',
    '370137865',
    '370137859',
    '54224557',
    '370137870',
    '370137833',
}


@lru_cache(None)
def passages(k):
    result = []
    for ident in TUNNELS.get(k, ()):
        ns, t = byid[ident]
        assert t.get('tunnel') == 'building_passage'
        start, finish = [local(i) for i in ns]
        along = norm(add(finish, start, -1))
        axis = LineString([add(start, along, -3.22), add(finish, along, 3.22)])
        span = 7.82 if k == '54224564' else 5.84
        result.append(
            dict(
                osm=ident,
                mask=axis.buffer(span / 2, cap_style='flat'),
                width=span,
                start=start,
                finish=finish,
                head=float(t.get('maxheight', 5.724)),
            )
        )
    return result


def portal_shell(a, k, p, rec):
    holes = passages(k)
    void = unary_union([q['mask'] for q in holes])
    recessed_shell(p.difference(void) if holes else p)
    for tunnel in holes:
        v, u = tunnel['start'], tunnel['finish']
        w = tunnel['width']
        cap = H + tunnel['head']
        l = dist(u, v)
        x, y = (u[0] + v[0]) / 2, (u[1] + v[1]) / 2
        ang = atan2(u[1] - v[1], u[0] - v[0])
        section = p.intersection(tunnel['mask'])
        assert section.geom_type == 'Polygon' and abs(section.area - w * l) < 3
        block('concrete', x, y, cap + 0.173, l - 0.513, w + 0.168, 0.319, ang)
        section = orient_polygons(section, exterior_cw=True)
        a.flat('basalt', x, y, cap, l + 0.075, -w - 0.076, ang)
        for q, r in segments(list(section.exterior.coords)):
            run = dist(q, r)
            if run < 1.0:
                continue
            if run > w + 0.45:
                wall = Wall(a, q, r)
                wall.plaster('@cast', 0, run, H - 0.182, cap)
                wall.patch('storm', 0, run, H - 0.047, H + 0.931, 0.015)
                count = max(5, round(run / 0.81))
                for i in range(count):
                    xx = (i + 0.5) * run / count
                    wall.patch('granite', xx - 0.019, xx + 0.022, H + 0.912, cap, 0.023)
                for end in (0.431, run - 0.431):
                    wall.tile('rail', end, 0.128, H + 0.519, 0.116, 0.232, 1.29)
                    wall.tile('reflect', end, 0.133, H + 1.092, 0.131, 0.246, 0.146)
            else:
                wall = Wall(a, r, q)
                for pos in (-0.166, run + 0.166):
                    wall.tile('concrete', pos, 0.075, H + (cap - H) * 0.5, 0.314, 0.174, cap - H + 0.035)
                wall.tile('granite', run * 0.5, 0.087, cap + 0.132, run + 0.591, 0.196, 0.294, True)
                if tunnel['head'] == 5.0:
                    for m in range(10):
                        wall.patch(
                            'black' if m % 2 else 'butter',
                            m * run / 10,
                            (m + 1) * run / 10,
                            cap,
                            cap + 0.256,
                            0.202,
                        )
        for t in (0.23, 0.49, 0.77):
            x0, y0 = add(v, add(u, v, -1), t)
            a.box('shadow', x0, y0, cap - 0.042, 0.384, 1.592, 0.081, ang, True)
            a.flat('ivory', x0, y0, cap - 0.088, 0.307, -1.471, ang)
        rec['passages'].append({n: q for n, q in tunnel.items() if n != 'mask'})
    return holes


def cuts(w, holes):
    line = LineString([w.o, w.end])
    spans = []
    for portal in holes:
        common = portal['mask'].intersection(line)
        if common.length < 0.05:
            continue
        lo, hi = sorted(w.station(pt)[1] for pt in [common.coords[0], common.coords[-1]])
        spans.append((lo, hi, portal))
    x = 0
    for start, end, portal in sorted(spans):
        if start - x > 0.01:
            yield x, start, None
        yield start, end, portal
        x = end
    if w.len - x > 0.01:
        yield x, w.len, None


def loggia(w, l, r, z, t, reach, tone, seed, bright=False, open_air=False):
    depth = reach
    edge = 'faded' if not bright else tone
    seed = Random(seed + 1327).randrange(100000)
    bottom = z + 0.993
    top = t - 0.133
    w.patch(tone, l, r, z, bottom, depth)
    w.patch(edge, l, r, top, t, depth)
    frame = 'white' if seed % 8 > 1 else 'sandstone' if seed % 2 else 'steel'
    if open_air:
        w.patch('shadow', l, r, bottom, top, 0.009)
        w.patch(
            pane('@windows', seed % 16),
            l + (r - l) * 0.14,
            r - (r - l) * 0.14,
            bottom + 0.037,
            top - 0.12,
            0.023,
        )
        w.slab('cream3', l, r, depth, 0.0, bottom)
        w.slab('warmgrey', l, r, 0, depth, top)
        for i in range(1, 8):
            c = l + i * (r - l) / 8
            w.patch('steel', c - 0.019, c + 0.019, bottom, bottom + 0.296, depth + 0.029)
        w.patch('steel', l, r, bottom + 0.288, bottom + 0.33, depth + 0.029)
    else:
        n = max(1, round((r - l) / 3.08))
        for i in range(n):
            xa = l + (r - l) * i / n
            xb = l + (r - l) * (i + 1) / n
            w.patch(
                pane('@blues' if seed % 6 == 0 else '@windows', (seed + i) % 16),
                xa,
                xb,
                bottom,
                top,
                depth - 0.079,
            )
        for i in range(4 * n + 1):
            m = l + (r - l) * i / (n * 4)
            sx = 0.049 if i % 4 == 0 else 0.024
            w.patch(frame, m - sx, m + sx, bottom, top, depth + 0.013)
        if seed % 7 in (2, 3, 6):
            w.patch(frame, l, r, top - 0.444, top - 0.391, depth + 0.011)
        w.patch(frame, l, r, bottom - 0.048, bottom + 0.067, depth + 0.017)
        w.cheeks('warmgrey', l, r, bottom, top, depth - 0.086, depth + 0.032)
    if bright:
        w.tile(tone, (l + r) / 2, depth + 0.092, z + 0.067, r - l, 0.242, 0.224, True)
    else:
        w.patch('seam', l, r, z + 0.004, z + 0.041, depth + 0.028)


def patchwork(w, base, roof):
    l = w.len
    w.patch('white', 0, l, base, roof)

    def fill(t, x, y, b, c):
        w.patch(
            t,
            x * l,
            y * l,
            base + b * (roof - base),
            base + c * (roof - base),
            0.026 if y - x > 0.16 else 0.042,
        )

    fill('grass52', 0, 0.268, 0.0, 0.672)
    fill('tangerine', 0.268, 0.748, 0, 0.52)
    fill('grass52', 0.492, 1, 0, 0.341)
    for x, z, t in [
        (0.268, 0.671, 'tangerine'),
        (0.36, 0.472, 'grass52'),
        (0.746, 0.514, 'grass52'),
        (0.636, 0.797, 'tangerine'),
    ]:
        fill(t, x, x + 0.114, z, z + 0.09)
    for x, color in ((0, 'grass52'), (l, 'tangerine')):
        w.tile(color, x, 0.033, (base + roof) / 2, 0.341, 0.282, roof - base + 0.346)
    w.panel(plate('52/34'), l * 0.804, 0.135, base + 3.29, 1.604, 0.594, 'steel', 0.12)


def vivid(w, l, r, base, roof, step, begin, rec, seed):
    L = r - l
    if not begin and not w.entries and 9.91 < L < 10.55:
        patchwork(w, base, roof)
        return
    n = max(1, round(L / 3.197))
    width = L / n
    for i in range(n):
        xx = l + width * i
        end = xx + width
        mid = (xx + end) / 2
        cut = any(abs(x - mid) < width * 0.5 + 1.12 for x, _ in w.entries)
        group = (i // 2 + seed) % 2
        color = 'tangerine' if not group else 'grass52'
        side = (
            not w.entries and n > 7 and i % 10 in (0, 1, 2, 3, 4, 5) or w.entries and i % 7 in (1, 2, 4, 5)
        )
        shade = color if not w.entries or i % 4 in (1, 2) else 'panel'
        reach = 0.799
        for f in range(begin, 5):
            z = base + step * f
            t = z + step
            if f == 0 and cut:
                w.patch('apple' if i % 2 else 'grass52', xx, end, z, t)
                continue
            if side and not cut:
                loggia(
                    w,
                    xx,
                    end,
                    z,
                    t,
                    reach,
                    shade,
                    seed * 33 + i * 229 + f * 7,
                    True,
                    f > 1 and (7 * f + seed + 3 * i) % 19 == 0,
                )
                rec['balconies'] += 1
                continue
            tint = 'white' if f >= 2 else color if not w.entries else 'grass52'
            if width < 1.46:
                w.patch(tint, xx, end, z, t)
            else:
                opening(
                    w,
                    xx,
                    end,
                    z,
                    t,
                    tint,
                    min(1.75, width * 0.536),
                    0.762,
                    0.523,
                    (f * 3 + seed + i * 3) % 16,
                    True,
                )
                rec['rooms'] += 1
                if f in (2, 3, 4):
                    shift = 0.008 if (f + i) % 2 else width - 0.77
                    w.patch(
                        'tangerine' if f % 2 else 'grass52',
                        xx + shift,
                        xx + shift + 0.762,
                        z,
                        z + 0.776,
                        0.047,
                    )
                w.patch('seam', xx, end, z, z + 0.031, 0.021)
        if side and not cut:
            h0 = base + step * begin
            w.cheeks(color, xx, end, h0, roof, 0.0, reach)
            w.slab('granite', xx, end, 0, reach, h0)
            w.slab('faded', xx, end, reach, 0, roof)
            if i % 2 == 0:
                w.tile(color, xx, 0.348, (h0 + roof) / 2, 0.192, 1.285, roof - h0 + 0.495, True)
            if i % 2 == 1 or i == n - 1:
                w.tile(color, end, 0.444, (h0 + roof) / 2, 0.203, 1.115, roof - h0 + 0.496, True)


def old_panels(w, l, r, z0, roof, step, begin, rec, seed):
    size = r - l
    n = max(1, round(size / 3.035))
    span = size / n
    zigzag = rec['address'] == '27/14'
    for i in range(n):
        xx = l + span * i
        end = xx + span
        m = (xx + end) / 2
        stair = any(abs(x - m) < span * 0.5 + 1.062 for x, _ in w.entries)
        group = (i + (seed % 2)) % 8
        side = group < 4 and not stair and n >= 5 and span >= 2.062
        reach = 1.006 if not zigzag or group in (1, 2) else 0.562
        main = 'white' if zigzag else 'plaster'
        low = z0 + step * begin
        if side:
            w.cheeks('panel', xx, end, low, roof, 0.0, reach)
            w.slab('concrete', xx, end, 0, reach, low)
            w.slab('white', xx, end, reach, 0, roof)
            w.tile('parapet', m, reach - 0.052, roof + 0.197, span + 0.007, 0.138, 0.416, True)
        for f in range(begin, 9):
            z = z0 + f * step
            t = z + step
            if side:
                loggia(
                    w,
                    xx,
                    end,
                    z,
                    t,
                    reach,
                    'faded' if (i + seed) % 7 else 'panel',
                    i * 117 + seed * 7 + f,
                    False,
                    f > 0 and (5 * i + 2 * f + seed) % 17 == 0,
                )
                rec['balconies'] += 1
                continue
            if (f == 0 and stair) or span < 1.418:
                w.patch(main, xx, end, z, t)
            else:
                width = min(span * 0.64, 1.53 if stair else 1.786)
                opening(w, xx, end, z, t, main, width, 0.709, 0.539, (7 * f + i + seed) % 16, f < 3)
                rec['rooms'] += 1
                if f in (2, 3) and i % 9 == 4:
                    ac(w, m + 0.512, z + 0.376)
            w.patch('seam' if not zigzag else 'rosy', xx, end, z, z + 0.034, 0.019)
            w.patch('seam', xx, xx + 0.03, z + 0.032, t, 0.019)
        if not side and not stair and i % 8 == 4 and begin == 0:
            w.tile('faded', xx, 0.087, (roof + low) / 2, 0.183, 0.296, roof - low + 0.25)
        if begin == 0 and i % 4 == 0:
            w.patch('storm', m - 0.318, m + 0.318, H + 0.165, H + 0.402, 0.036)


def slab_tower(w, base, roof, step, rec, seed):
    length = w.len
    wing = 6.01 < length < 7.01
    main = length > 30.0
    if wing or main:
        n = 1 if wing else 6
        pitch = length / n
        reach = 0.262 if main else 0.183
        for f in range(16):
            z = base + step * f
            t = z + step
            for i in range(n):
                xx = pitch * i
                end = xx + pitch
                occupied = f == 0 and any(xx - 1.153 < x < end + 1.153 for x, _ in w.entries)
                if occupied:
                    w.patch('cream2', xx, end, z, t)
                else:
                    loggia(
                        w,
                        xx,
                        end,
                        z,
                        t,
                        reach,
                        'white' if f % 3 else 'plaster',
                        seed + i * 117 + f * 7,
                        False,
                        f > 1 and (7 * f + i * 3 + seed) % 15 == 0,
                    )
                    rec['balconies'] += 1
                w.patch('seam', xx, xx + 0.036, z, z + 0.97, reach + 0.001)
                if f == 15:
                    w.patch('alum', xx, end, t - 0.1, t + 0.164, reach + 0.032)
        w.cheeks('white', 0, length, base, roof, 0.0, reach)
        w.slab('granite', 0, length, 0, reach, base)
        w.slab('white', 0, length, reach, 0, roof)
        if wing:
            for x in (0.12, length - 0.12):
                w.tile('white', x, 0.04, (base + roof) / 2, 0.29, 0.514, roof - base + 0.413)
            for x in (length * 0.252, length * 0.75):
                w.tile('cream', x, -0.334, roof + 1.22, length * 0.48, 0.86, 1.236)
            w.tile('storm', length / 2, -0.357, roof + 1.934, length + 0.017, 1.024, 0.192)
        else:
            for k in range(n):
                x = pitch * (k + 0.5)
                w.patch(
                    'sandstone', x - pitch * 0.449, x + pitch * 0.449, roof + 0.157, roof + 0.817, 0.325
                )
    else:
        for f in range(16):
            z = base + step * f
            t = z + step
            if length > 8.6:
                m = length - 1.083 if w.f[0] > 0 else 1.083
                w.patch('white', 0, length, z, t)
                w.patch('butter', m - 0.78, m + 0.78, z, z + 0.69, 0.026)
                w.patch(
                    pane('@windows', (f + seed) % 16), m - 0.645, m + 0.645, z + 0.701, t - 0.425, 0.031
                )
                rec['rooms'] += 1
                w.patch('seam', length / 2, length / 2 + 0.033, z, t, 0.023)
            else:
                w.patch('white', 0, length, z, t)
            w.patch('seam', 0, length, z, z + 0.039, 0.022)


def build(a, p, k, t, floors, seed):
    label = MOSCOW[k]
    vivid52 = label == '52/34'
    high = label == '27/15'
    step = 2.879 if high else 2.814
    base = H + (1.032 if vivid52 else 0.663)
    roof = base + step * floors
    rec = dict(
        osm=k,
        address=label,
        style='citrus' if vivid52 else 'strip_tower' if high else 'mos_panel',
        rooms=0,
        balconies=0,
        entry_nodes=[],
        shopfronts=[],
        detail=2,
        passages=[],
        roof_m=round(roof - H, 3),
    )
    gates = portal_shell(a, k, p, rec)
    polygon(a, 'storm', p, roof + 0.017)
    exterior = walls(a, p, k)
    caps = []
    mouths = 0
    for j, w in enumerate(exterior):
        L = w.len
        sections = list(cuts(w, gates))
        for x, y, gate in sections:
            if gate:
                mouths += 1
                w.patch('white', x, y, H + gate['head'], base + step * 2)
            else:
                w.patch('scarlet' if vivid52 and not w.entries else 'basalt', x, y, H - 0.256, base)
            if vivid52:
                vivid(w, x, y, base, roof, step, 2 if gate else 0, rec, j)
            elif high:
                slab_tower(w, base, roof, step, rec, seed + j)
            else:
                old_panels(w, x, y, base, roof, step, 2 if gate else 0, rec, j)
        w.cornice(roof, 'white', 0.834 if high else 0.56)
        for x, key in w.entries:
            entry(w, x, label, True, step)
            if high:
                w.tile('parapet', x, 0.672, H + 2.921, 5.738, 2.117, 0.341, True)
                w.patch('cream2', x - 2.82, x + 2.82, H + 2.75, H + 3.06, 1.751)
            elif vivid52:
                w.tile('grass52', x, 2.084, H + 2.766, 3.368, 0.142, 0.289, True)
            rec['entry_nodes'].append(dict(node=key, point=[round(v, 3) for v in w.pt(x)]))
            pos = w.pt(x, -5.192)
            if high or any(dist(v, pos) < 8 for v in caps) or not p.contains(Point(pos).buffer(1.998)):
                continue
            caps.append(pos)
            h = 2.738 if floors >= 9 else 0.797
            w.tile('parapet', x, -5.192, roof + h / 2, 4.111, 3.23, h + 0.041)
            w.tile('steel', x, -5.192, roof + h + 0.074, 4.36, 3.473, 0.177)
            for i in range(4):
                w.patch(
                    'slate',
                    x - 0.647,
                    x + 0.647,
                    roof + h - 0.591 + i * 0.101,
                    roof + h - 0.542 + i * 0.101,
                    -3.563,
                )
            if len(caps) % 3 == 1:
                w.tile('alum', x, -5.13, roof + h + 1.42, 0.067, 0.067, 3.074)
                for i in range(5):
                    w.tile('steel', x, -5.13, roof + h + 2.23 + 0.151 * i, 0.985 + i * 0.151, 0.028, 0.043)
    assert mouths == 2 * len(gates), (k, mouths)
    if high:
        c = p.centroid
        angle = max(exterior, key=lambda q: q.len).ang
        a.box('concrete', c.x, c.y, roof + 1.504, 8.096, 6.418, 3.01, angle)
        a.box('steel', c.x, c.y, roof + 3.107, 8.46, 6.732, 0.212, angle)
        a.box('silver', c.x, c.y, roof + 5.733, 0.077, 0.077, 5.793, angle)
    return roof - H + 0.724, rec
