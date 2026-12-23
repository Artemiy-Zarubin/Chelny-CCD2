"""Yashlek 10A–10G/2. Light brick, horizontal belts and dark glazed street bays."""

from scene import *
from facades import walls, plate, opening, pane
from polyakova import PETERS
from architecture import polygon
from functools import lru_cache

CENTER = (2702.0, 2468.0)


@lru_cache(None)
def neighbours(k):
    return unary_union([Polygon([local(n) for n in byid[x][0]]).buffer(0.146) for x in PETERS if x != k])


def door(w, x, label, outer):
    w.tile('charcoal', x, 0.118, H + 1.709, 2.573, 0.381, 3.519)
    w.patch(pane('@retail', 1), x - 1.159, x + 1.159, H + 0.038, H + 3.263, 0.328)
    for dx in (-1.132, -0.81, 0, 0.81, 1.132):
        w.tile('bronze', x + dx, 0.361, H + 1.536, 0.069, 0.081, 3.098)
    for z in (0.143, 1.023, 2.361, 3.181):
        w.tile('charcoal', x, 0.382, H + z, 2.308, 0.115, 0.076)
    for dx in (-0.148, 0.148):
        w.tile('silver', x + dx, 0.477, H + 1.197, 0.039, 0.096, 0.786)
    for dx in (-1.415, 1.415):
        w.tile('tobacco', x + dx, 0.382, H + 1.589, 0.294, 0.895, 3.332)
        w.tile('pearlpaint', x + dx, 0.861, H + 2.35, 0.144, 0.143, 0.43, True)
    w.panel(plate(label), x + 1.955, 0.093, H + 1.864, 0.734, 0.417, 'steel', 0.118)
    w.tile('granite', x, 1.114, H - 0.028, 3.859, 2.373, 0.255)
    w.tile('silver', x, 2.49, H - 0.102, 3.949, 0.45, 0.205)
    if outer:
        ring = (
            [(x - 1.904, -0.034)]
            + [(x + 1.904 * cos(pi * i / 12), 1.236 + 1.723 * sin(pi * i / 12)) for i in range(12, -1, -1)]
            + [(x + 1.904, -0.034)]
        )
        for p, q in segments(ring):
            a, b = w.pt(*p), w.pt(*q)
            mid = w.pt(x, 0.379)
            w.a.panel('bronze', a, b, H + 3.09, H + 3.278)
            w.a.panel('pearlpaint', a, b, H + 3.278, H + 3.396)
            for tag, h, top in [('slate', 3.399, True), ('sandstone', 3.087, False)]:
                u, v = (a, b) if top else (b, a)
                w.a.quad(tag, (*u, H + h), (*v, H + h), (*mid, H + h), (*mid, H + h))
        for dx in (-1.759, 1.759):
            w.tile('bronze', x + dx, 1.543, H + 1.607, 0.121, 0.121, 3.273)
    else:
        w.tile('tobacco', x, 1.258, H + 3.111, 3.86, 2.628, 0.194, True)
        w.tile('pearlpaint', x, 1.259, H + 3.247, 3.934, 2.655, 0.089, True)
    w.tile('white', x, 0.72, H + 3.019, 0.72, 0.272, 0.052, True)


def panes(w, l, r, z, t, e, outer, seed, f, edge):
    c = (l + r) / 2
    b = z + (0.31 if outer else 1.032)
    h = t - 0.227
    tint = '@brick' if f >= 2 else '@kiln'
    if outer:
        w.patch('charcoal', l, r, z, b, e)
        w.patch('coal', l, r, h, t, e)
    else:
        w.plaster(tint, l, r, z, b, e)
        w.plaster(tint, l, r, h, t, e)
        w.patch('sandstone' if f >= 2 else 'tobacco', l, r, b - 0.082, b + 0.024, e + 0.05)
    n = 2 if r - l > 4.5 else 1
    for i in range(n):
        x = l + (r - l) * i / n
        y = l + (r - l) * (i + 1) / n
        w.patch(pane('@blues', ((seed + f + i) % 4) + 4 * (int(f < 6) + int(f < 3))), x, y, b, h, e - 0.089)
    w.cheeks('bronze', l, r, b, h, e - 0.093, e + 0.02)
    w.slab('charcoal', l, r, e + 0.051, e - 0.097, b)
    w.slab('coal', l, r, e - 0.097, e + 0.045, h)
    count = max(4, round((r - l) / 0.952))
    for j in range(count + 1):
        m = l + (r - l) * j / count
        thick = 0.042 if j % 2 == 0 else 0.03
        w.patch('charcoal', m - thick, m + thick, b - 0.01, h + 0.026, e + 0.014)
    for k in (b, 0.5 * (b + h), h - 0.474):
        if k != b and (not outer and k < h - 0.53 or outer and k == 0.5 * (b + h)):
            continue
        w.patch('charcoal', l, r, k - 0.044, k + 0.044, e + 0.022)
    if outer and f in (2, 3) and not edge or not outer and f < 3:
        for i in range(2):
            s = z + 1.02 + i * 0.316
            w.patch('charcoal', l, r, s, s + 0.069, e + 0.148)
        for j in range(round((r - l) / 0.176)):
            m = l + j * 0.176
            w.patch('charcoal', m, m + 0.024, z + 0.732 if outer else b, z + 1.345, e + 0.14)
    if f in (1, 7, 9):
        w.tile('pearlpaint', c, e + 0.09, t - 0.059, r - l + 0.052, 0.182, 0.199, True)


def wing(w, k, record, base, roof, step, seed, entry_ends):
    L = w.len
    outer = sum((c - a) * u for c, a, u in zip(CENTER, w.o, w.f)) < 0
    party = neighbours(k).distance(Point(w.pt(L * 0.5))) < 0.072
    if party:
        return
    endwall = 14.32 < L < 16.86 and not w.entries and k not in ('1266079067', '1266079068')
    short = L < 2.86 or endwall
    parts = max(1, round(L / (19.55 if k in ('1186479757', '1089016946') else 24.44)))
    block = L / parts
    w.patch('basalt', 0, L, H - 0.254, base)
    if not short and L >= 18.11 and not outer and k in entry_ends and L >= entry_ends[k] - 0.01:
        for i in range(parts):
            w.entries.append(((i + 0.5) * block, None))
    for part in range(parts):
        left = part * block
        right = left + block
        if short:
            pattern = [('blind', 1)]
        elif block < 6.55:
            pattern = [('room', 1)]
        elif block < 11.77:
            pattern = [('room', 1), ('room', 1)] if outer else [('glaze', 1), ('room', 0.55)]
        elif block < 16.98:
            pattern = [('room', 0.49), ('glaze', 1), ('room', 0.49), ('room', 0.49)]
        else:
            pattern = [
                ('room', 0.54),
                ('glaze', 1),
                ('room', 0.51),
                ('room', 0.51),
                ('glaze', 1),
                ('room', 0.54),
            ]
        span = block / sum(v for kind, v in pattern)
        l = left
        for j, (kind, scale) in enumerate(pattern):
            r = l + scale * span
            m = (l + r) * 0.5
            projection = 0.287 if outer else 0.424
            bay = kind == 'glaze'
            for f in range(10):
                z = base + step * f
                t = z + step
                skin = '@kiln' if f < 2 else '@brick'
                doors = f == 0 and any(abs(x - m) < (r - l) / 2 + 0.928 for x, _ in w.entries)
                if kind == 'blind' or doors:
                    w.plaster(skin, l, r, z, t)
                elif bay:
                    record['balconies'] += 1
                    pad = 0.319
                    for a, b in ((l, l + pad), (r - pad, r)):
                        w.plaster(skin, a, b, z, t, projection)
                        w.cheeks('tobacco' if f < 2 else 'sandstone', a, b, z, t, 0, projection)
                    panes(
                        w, l + pad, r - pad, z, t, projection - 0.042, outer, seed + j * 5 + part, f, j == 0
                    )
                    if f in (0, 1):
                        w.slab('tobacco', l, r, projection, 0, z)
                else:
                    width = min((r - l) * 0.65, 1.678 if j % 3 != 0 else 1.329)
                    opening(w, l, r, z, t, skin, width, 0.764, 0.531, (part + f * 7 + j + seed) % 16, True)
                    record['rooms'] += 1
                    for a in (m - width / 2, m + width / 2):
                        w.patch('bronze', a - 0.045, a + 0.045, z + 0.719, t - 0.47, 0.015)
                    w.patch('tobacco', m - width / 2, m + width / 2, t - 0.582, t - 0.447, 0.03)
                if bay:
                    continue
                if f in (1, 7, 9):
                    w.patch('pearlpaint', l, r, t - 0.163, t + 0.117, 0.043)
                if f in (2, 6) and (not outer or endwall):
                    w.patch('pearlpaint', l, r, t - 0.107, t + 0.063, 0.047)
            if bay:
                for x in (l + 0.153, r - 0.153):
                    w.tile('sandpaint', x, 0.332, (base + roof) / 2, 0.172, 0.137, roof - base + 0.22)
                w.tile('pearlpaint', m, 0.12, roof + 0.351, r - l + 0.106, 0.672, 0.791, True)
                w.tile('silver', m, 0.139, roof + 0.78, r - l + 0.145, 0.689, 0.077)
            l = r
        if not short and block > 4.35 and w.entries:
            for x, node in w.entries:
                if x < left or x >= right:
                    continue
                door(w, x, PETERS[k], outer)
                if node:
                    record['entry_nodes'].append(dict(node=node, point=[round(v, 2) for v in w.pt(x)]))
                else:
                    record['estimated_entries'].append(dict(point=[round(v, 2) for v in w.pt(x)]))
    for f in (2, 8, 10):
        z = base + f * step
        w.tile('pearlpaint', L / 2, 0.067, z - 0.018, L + 0.049, 0.244, 0.234, True)
        w.tile('cream3', L / 2, 0.094, z - 0.202, L + 0.064, 0.312, 0.118, True)
    if endwall:
        w.panel(plate(PETERS[k]), L * 0.5, 0.087, roof - 4.771, 2.212, 1.039, 'parapet', 0.097)
    w.cornice(roof, 'pearlpaint', 0.583)


def build(a, p, k, t, floors, seed):
    assert floors == 10
    base = H + 0.284
    step = 3.012
    roof = base + step * 10
    record = dict(
        osm=k,
        address=PETERS[k],
        style='peters',
        entry_nodes=[],
        estimated_entries=[],
        rooms=0,
        balconies=0,
        roof_m=round(roof - H, 3),
        detail=2,
    )
    exterior = walls(a, p, k)
    inner = [w for w in exterior if sum((c - o) * b for c, o, b in zip(CENTER, w.o, w.f)) > 0]
    entry_ends = {} if any(w.entries for w in exterior) else {k: max(w.len for w in inner)}
    polygon(a, 'storm', p, roof + 0.034)
    for w in exterior:
        wing(w, k, record, base, roof, step, seed, entry_ends)
    main = max(inner, key=lambda w: w.len)
    n = max(1, round(main.len / (21 if k == '1089016946' else 24.48)))
    for i in range(n):
        m = main.len * (i + 0.5) / n
        pt = Point(main.pt(m, -5.192))
        if not p.contains(pt.buffer(2.867)):
            continue
        main.tile('faded', m, -5.192, roof + 1.303, 4.573, 4.098, 2.613)
        main.tile('steel', m, -5.192, roof + 2.669, 4.86, 4.37, 0.138)
        main.tile('snow', m, -5.192, roof + 2.784, 4.747, 4.286, 0.106)
        for j in range(5):
            main.patch(
                'steel', m - 0.681, m + 0.681, roof + 1.42 + j * 0.105, roof + 1.473 + j * 0.105, -3.135
            )
    return roof - H + 0.842, record
