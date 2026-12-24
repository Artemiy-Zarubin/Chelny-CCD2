"""Street-facing architecture for the Chelny district. Metre units, CCW exteriors."""

from scene import *
from shapely import constrained_delaunay_triangles, orient_polygons, STRtree
from shapely.geometry import LinearRing
from random import Random
from polyakova import CUSTOM, PETERS
from math import tau

TOWER = 'rel405508_49964321'
HALL = 'rel287890_42032738'
PALITRA = '42032740'
HOMES = {'51132917': 'a601', '49962272': 'a1703', 'rel18743737_1362304539': 'a301'}
ESSEN = '52106038'
MIRA_STORE = '55483337'
CULTURE = 'rel548852_54844668'
ORGAN = '45535777'
SPECIAL = {TOWER, HALL, PALITRA, *HOMES, ESSEN, MIRA_STORE, CULTURE, ORGAN, '813684342', '95860712'}
LOCAL_SHOPS = {
    MIRA_STORE,
    CULTURE,
    ORGAN,
    '357659205',
    '55483287',
    '45535798',
    '152078677',
    '236266693',
    '1131201156',
    '100706804',
    '81630948',
    'rel556128_1325468042',
    '107177735',
}


def polygon(a, tag, p, z):
    for triangle in constrained_delaunay_triangles(p).geoms:
        q, r, s = [(x, y, z) for x, y in list(orient_polygons(triangle).exterior.coords)[:3]]
        a.quad(tag, q, r, s, s)


def roundhouse(a, x, y, r, n, z0, z1, wall, cap, step=0, topwidth=None):
    points = [(x + r * cos(tau * j / n), y + r * sin(tau * j / n)) for j in range(n)]
    roof = [
        (x + (topwidth or r) * cos(tau * j / n), y + (topwidth or r) * sin(tau * j / n)) for j in range(n)
    ]
    for j in range(n):
        k = (j + 1) % n
        u, v = points[j], points[k]
        p, q = roof[j], roof[k]
        if step:
            for floor in range(step):
                a.panel(
                    'glass' + str((j + floor) % 8),
                    u,
                    v,
                    z0 + (z1 - z0) * floor / step,
                    z0 + (z1 - z0) * (floor + 1) / step,
                )
        else:
            a.quad(wall, (*u, z0), (*v, z0), (*p, z1), (*q, z1))
        if cap:
            a.quad(cap, (*p, z1), (*q, z1), (x, y, z1), (x, y, z1))
    return points


def tower(a):
    x, y = 426.1, 34.4
    for px, py, r, floors in [(388, 51.5, 17, 3), (410, 58, 13, 2), (x, y, 21.5, 3)]:
        roundhouse(a, px, py, r, 32, H - 0.23, H + 3.65 * floors, 'glaze', 'slate', floors)
        for k in range(1, floors + 1):
            z = H + 3.65 * k
            roundhouse(a, px, py, r + 0.38, 32, z - 0.25, z + 0.22, 'white', 'silver')
        block('house', px, py, H + 3, 1.42 * r, 1.42 * r, 6.65)
    a.box('silver', 404, 47, H + 4.25, 28, 12, 8.5, -0.4)
    for k in range(12):
        t = tau * k / 12
        f = pi / 12
        block('house', x + 18.9 * cos(t), y + 18.9 * sin(t), H + 4.46, 2.1, 10.6, 9.42, t)
    roundhouse(a, x, y, 15.75, 48, H + 10.2, H + 71.8, 'glaze', 'slate', 19)
    for j in range(24):
        t = tau * j / 24 + pi / 48
        wide = j % 3 == 0
        a.box(
            'white' if wide else 'ivory',
            x + 15.93 * cos(t),
            y + 15.93 * sin(t),
            H + 41.03,
            0.96 if wide else 0.63,
            1.52 if wide else 0.94,
            61.86,
            t,
        )
    for j in range(1, 19):
        z = H + 10.2 + (71.8 - 10.2) * j / 19
        roundhouse(a, x, y, 15.84, 48, z - 0.12, z + 0.14, 'silver', None)
    for rad, z, h in [
        (16.94, 70.42, 1.47),
        (17.36, 72.27, 0.45),
        (16.76, 75.59, 0.66),
        (15.55, 77.59, 1.15),
        (10.32, 80.58, 0.42),
    ]:
        roundhouse(a, x, y, rad, 48, H + z, H + z + h, 'white', 'steel')
    roundhouse(a, x, y, 16.3, 48, H + 71.81, H + 75.7, 'glaze', None, 1)
    roundhouse(a, x, y, 16.4, 48, H + 76.21, H + 77.65, 'shadowblue', None, topwidth=15.45)
    roundhouse(a, x, y, 14.87, 48, H + 78.69, H + 80.65, 'turquoise', 'bluegrey', topwidth=10.4)
    roundhouse(a, x, y, 2.48, 12, H + 81, H + 83, 'slate', 'silver')
    roundhouse(a, x, y, 0.3, 8, H + 83, H + 96, 'silver', 'light', topwidth=0.095)
    a.box('red', x, y, H + 96, 0.35, 0.35, 0.5)
    for j in range(3):
        t = pi + tau * j / 3
        f = (x + 16.9 * cos(t), y + 16.9 * sin(t))
        u = (-sin(t), cos(t))
        a.panel('tower', add(f, u, -3.96), add(f, u, 3.96), H + 62.5, H + 65.64)


def mall(a):
    a.box('cream', -164.68, -243.42, H + 10.69, 68.53, 74.58, 21.9)
    for z in [3.3, 6.9, 10.5, 14.1, 17.7]:
        for y in [-206.04, -280.80]:
            a.box('glaze', -164.68, y, H + z, 67.63, 0.24, 1.74)
            a.box('silver', -164.68, y, H + z - 1.09, 67.66, 0.29, 0.26)
        a.box('glaze', -199.09, -243.42, H + z, 0.48, 72.77, 1.74)
    a.box('silver', -164.68, -243.42, H + 21.75, 69.1, 75.6, 0.33)
    for x in [-188, -180, -155, -139]:
        a.box('storm', x, -242, H + 22.67, 4.7, 7.53, 1.6)
    for t in (0.0, atan2(62, -17)):
        x, y = (-57.04, -222.6) if t == 0 else (-97.18, -192.21)
        c = (cos(t), sin(t))
        u = (-sin(t), cos(t))
        center = (x, y)
        for i in range(-5, 6):
            pos = add(add(center, c, 0.47), u, i * 3.1)
            a.box('white', *pos, H + 6.6, 0.42, 0.28, 13.3, t)
        p = add(center, c, 1.13)
        a.panel('palitra', add(p, u, -10.9), add(p, u, 10.9), H + 12.48, H + 16.54)
        a.box('parapet', *add(center, c, 0.92), H + 14.52, 0.40, 22.58, 4.34, t)
        a.box('green', *add(center, c, 2.49), H + 3.59, 5.1, 15.45, 0.81, t, True)
        for delta in [-6.8, -1.7, 1.7, 6.8]:
            q = add(add(center, c, 4.62), u, delta)
            a.box('silver', *q, H + 1.5, 0.32, 0.32, 3.66, t)
    roundhouse(a, -70, -199, 10.4, 24, H, H + 13.2, 'glaze', 'parapet', 4)
    for z in [0, 4.35, 8.36, 12.95]:
        roundhouse(a, -70, -199, 10.56, 24, H + z, H + z + 0.3, 'silver', 'silver')


def townhall(a):
    for j in range(15):
        y = -136.65 + j * 5.01
        a.box('marble', -501.27, y, H + 5.51, 1.39, 1.27, 11.38)
        a.box('ivory', -501.27, y, H + 11.4, 2.32, 1.73, 0.74)
    a.box('cream2', -501.48, -101.48, H + 12.85, 8.86, 74.41, 2.8)
    a.box('white', -501.48, -101.48, H + 14.3, 9.52, 74.54, 0.41)
    a.box('storm', -497.02, -100, H + 12.9, 0.26, 9.75, 2.5)
    a.panel('hall', (-496.85, -104.82), (-496.85, -95.18), H + 11.74, H + 14.04)
    for j in range(7):
        a.box('marble', -495.53 - 0.48 * j, -100, H - 0.12 + j * 0.077, 0.69, 35.6, 0.52 + j * 0.154)
    for k in range(6):
        a.box('parapet', -530 - 8.83 * k, -88, H + 16.56, 4.87, 8.73, 2.67)
    for i, c in enumerate(('white', 'blue', 'red')):
        a.box(c, -498.4, -100.8, H + 22.5 - 0.56 * i, 0.09, 3.48, 0.57)
    roundhouse(a, -498.45, -102.5, 0.083, 6, H + 14.49, H + 22.98, 'silver', 'silver')


def recessed_shell(p, depth=0.238):
    from shapely import contains_properly

    boundary = p.buffer(-depth, join_style='mitre')
    if boundary.is_empty:
        return
    inner = boundary.buffer(-0.183, join_style='mitre')
    for section in parts(inner):
        if section.geom_type != 'Polygon' or section.area < 0.22:
            continue
        rect = section.minimum_rotated_rectangle
        if not section.interiors and contains_properly(boundary, rect):
            i, j, k = list(rect.exterior.coords)[:3]
            block(
                'house',
                (i[0] + k[0]) / 2,
                (i[1] + k[1]) / 2,
                H + 1.49,
                dist(i, j),
                dist(j, k),
                3.62,
                atan2(j[1] - i[1], j[0] - i[0]),
            )
            continue
        for ring in [section.exterior, *section.interiors]:
            for i, j in segments(list(ring.coords)):
                d = dist(i, j)
                if d < 0.122:
                    continue
                block(
                    'house',
                    (i[0] + j[0]) / 2,
                    (i[1] + j[1]) / 2,
                    H + 1.69,
                    d,
                    0.31,
                    3.9,
                    atan2(j[1] - i[1], j[0] - i[0]),
                )


def footprint_collision(p, full):
    rect = p.minimum_rotated_rectangle
    compact = p.area / rect.area
    if (
        compact > 0.98
        and p.buffer(0.74).covers(rect)
        or not full
        and compact > 0.82
        and p.buffer(4.0).covers(rect)
    ):
        i, j, k = list(rect.exterior.coords)[:3]
        d = dist(i, j)
        l = dist(j, k)
        f = 0.98 if full else 0.91
        block(
            'house',
            (i[0] + k[0]) / 2,
            (i[1] + k[1]) / 2,
            H + 1.49,
            d * f,
            l * f,
            3.62,
            atan2(j[1] - i[1], j[0] - i[0]),
        )
        return
    if full:
        for i, j in segments(list(p.simplify(1.34).exterior.coords)):
            d = dist(i, j)
            if d < 1.6:
                continue
            u, v = (j[0] - i[0]) / d, (j[1] - i[1]) / d
            block(
                'house',
                (i[0] + j[0]) / 2 - v * 0.53,
                (i[1] + j[1]) / 2 + u * 0.53,
                H + 1.69,
                d - 0.12,
                0.94,
                3.9,
                atan2(v, u),
            )
    else:
        rect = p.minimum_rotated_rectangle
        i, j, k = list(rect.exterior.coords)[:3]
        if compact < 0.98 or not p.buffer(4.0).covers(rect):
            return footprint_collision(p, True)
        d = dist(i, j)
        l = dist(j, k)
        block(
            'house',
            (i[0] + k[0]) / 2,
            (i[1] + k[1]) / 2,
            H + 1.49,
            d * 0.88,
            l * 0.88,
            3.62,
            atan2(j[1] - i[1], j[0] - i[0]),
        )


def rooms(patch, plain, width, base, height, color, rng):
    """Cover equal neighbouring rooms with one face. The sheets hold eight rooms by two floors per finish."""
    done = set()
    for i, j in sorted(plain, key=lambda q: (q[1], q[0])):
        if (i, j) in done:
            continue
        kind = plain[i, j]
        n = 1
        while n < 8 and plain.get((i + n, j)) == kind and (i + n, j) not in done:
            n += 1
        rows = 2 if all(plain.get((i + t, j + 1)) == kind for t in range(n)) else 1
        done |= {(i + t, j + r) for t in range(n) for r in range(rows)}
        sheet, first = ('@bays', 6) if kind[0] else ('@flats', 2 * color)
        x, y = rng.randrange(9 - n), first + (rng.randrange(2) if rows == 1 else 0)
        l, r, t, b = x / 8 + 0.0022, (x + n) / 8 - 0.0022, y / 8 + 0.0022, (y + rows) / 8 - 0.0022
        patch(
            (sheet, ((l, b), (r, b), (l, t), (r, t))),
            i * width,
            (i + n) * width,
            base + j * height,
            base + (j + rows) * height,
            kind[1],
        )


def envelope(a, p, k, t, floors, d, seed, audit):
    rng = Random(seed)
    num = 0
    use = t['building']
    special = k in SPECIAL
    hasShops = k in HOMES or use in ('retail', 'commercial', 'kiosk')
    isGlass = use in ('retail', 'office', 'commercial', 'townhall') or k == PALITRA
    isResidential = use == 'apartments' or k in HOMES
    from housing import typology, side as local_side

    building_style = typology(k, t, floors)
    base = H - 0.28
    plinth = H + 0.45
    flag = 0
    floorHeight = (
        6.3
        if k == CULTURE
        else 6.05
        if k == ORGAN
        else 4.65
        if k == MIRA_STORE
        else 4.4
        if k == PALITRA
        else 3.78
        if k == HALL
        else 3.04
        if isResidential
        else 3.46
    )
    roof = plinth + floorHeight * floors
    color = rng.randrange(4) if not special else 0 if k == '49962272' else 1
    if t.get('addr:housenumber', '').startswith('48/'):
        # The complex is built of bare grey panels.
        color = 2 * (seed % 2)
    shell = ['panel', 'ivory', 'parapet', 'cream2'][color]
    if k == HALL:
        shell = 'marble'
    if k == '674693886':
        shell = 'concrete'
    if k == TOWER:
        tower(a)
        return 81
    import complexes, facades

    local_style = facades.classify(k, t, floors, building_style)
    lod = facades.detailed(k, t, local_style, d, p)
    if k in CUSTOM:
        if k in PETERS:
            from petersburg import build

            recessed_shell(p)
        else:
            from moskovsky import build
        height, record = build(a, p, k, t, floors, seed)
        audit.append(record)
        return height
    if lod or k in complexes.MODELS or k == ESSEN:
        recessed_shell(p, 0.822 if k in complexes.GARAGES else 0.238)
    else:
        footprint_collision(p, d < 112 or special)
    if k == ESSEN:
        from essen import facade

        audit.append(dict(osm=k, address='Яшьлек, 14', style='essen'))
        return facade(a, p)
    if k in complexes.MODELS:
        return complexes.landmark(a, p, k, t, floors, seed, audit)
    if lod:
        height, record = facades.house(a, p, k, t, floors, local_style, lod, seed, plinth)
        audit.append(record)
        return height
    for edge, jump in [(list(p.exterior.coords), False)] + [
        (list(loop.coords), True) for loop in p.interiors
    ]:
        for u, v in segments(edge):
            length = dist(u, v)
            if length < 0.08:
                continue
            s = ((v[0] - u[0]) / length, (v[1] - u[1]) / length)
            f = (s[1], -s[0])
            ang = atan2(s[1], s[0])

            def pt(t, r=0):
                return (u[0] + s[0] * t + f[0] * r, u[1] + s[1] * t + f[1] * r)

            def patch(tag, left, right, bottom, top, r=0):
                a.panel(tag, pt(left, r), pt(right, r), bottom, top)

            def tile(tag, mid, r, midz, span, wide, high, b=False):
                a.box(tag, *pt(mid, r), midz, span, wide, high, ang, b)

            if building_style:
                local_side(
                    a,
                    k,
                    building_style,
                    t.get('addr:housenumber', ''),
                    pt,
                    patch,
                    tile,
                    plinth,
                    roof,
                    floors,
                    length,
                    ang,
                    rng,
                    seed,
                )
                continue
            if k in LOCAL_SHOPS and not jump:
                from storefront import frontage

                frontage(a, k, t, pt, patch, tile, length, floors, plinth, roof, ang)
                continue
            patch('storm' if isGlass else 'plinth', 0, length, base, plinth)
            close = (d < 160 or special) and not jump
            span = 3.12 if d < 240 or special else 3.58
            n = max(1, round(length / span))
            cell = length / n
            blind = length < 2.2 or (
                isResidential and 9.2 < length < 15.2 and floors >= 5 and seed % 4 != 3
            )
            if blind or use in ('construction', 'garages', 'garage', 'service', 'roof'):
                patch(shell, 0, length, plinth, roof)
                if length > 6 and k in HOMES:
                    patch(HOMES[k], length / 2 - 2.9, length / 2 + 2.9, roof - 7.34, roof - 4.9, 0.05)
                if length > 7 and use == 'garages':
                    for i in range(n):
                        patch(
                            'steel' if i % 2 else 'storm',
                            cell * i + 0.21,
                            cell * (i + 1) - 0.21,
                            H - 0.18,
                            H + 2.41,
                            0.03,
                        )
            else:
                plain = {}
                for i in range(n):
                    left = i * cell
                    right = left + cell
                    mid = (left + right) * 0.5
                    bay = isResidential and n > 5 and i % 6 in ((0, 1, 3) if k in HOMES else (0, 3))
                    protrudes = bay and close and floors > 1
                    extra = 0.58 if protrudes else 0
                    if protrudes:
                        a.panel('parapet', pt(left), pt(left, extra), plinth + floorHeight, roof)
                        a.panel('parapet', pt(right, extra), pt(right), plinth + floorHeight, roof)
                        a.flat('shadow', *pt(mid, extra / 2), plinth + floorHeight, cell, -extra, ang)
                        a.flat('slate', *pt(mid, extra / 2), roof, cell, extra, ang)
                    for j in range(floors):
                        z = plinth + j * floorHeight
                        if isGlass or (hasShops and j == 0):
                            tag = 'glass' + str(rng.randrange(8) + (0 if k == PALITRA else 8))
                            patch(tag, left, right, z, z + floorHeight, extra if j > 0 else 0)
                        else:
                            plain[i, j] = j > 0 and bay, extra if j > 0 else 0
                    if close and (i + 2) % 7 == 0 and n > 5 and not isGlass:
                        tile('steel', mid, 0.12, H + 1.24, 1.76, 0.32, 2.77)
                        patch('glass14', mid - 0.73, mid + 0.73, H + 0.11, H + 2.44, 0.32)
                        tile('slate', mid, 1.06, H + 2.64, 3.01, 2.15, 0.22, True)
                        for level in range(3):
                            tile(
                                'concrete',
                                mid,
                                0.36 + 0.37 * level,
                                H + 0.21 - 0.14 * level,
                                2.9,
                                0.43,
                                0.33,
                            )
                        if k in HOMES:
                            patch(HOMES[k], mid + 0.91, mid + 1.49, H + 1.81, H + 2.15, 0.13)
                    if close and isResidential and n > 5 and (i + 4) % 8 == 0:
                        tile('wet', left, 0.09, (plinth + roof) / 2, 0.12, 0.17, roof - plinth)
                rooms(patch, plain, cell, plinth, floorHeight, color, rng)
                if hasShops and length > 12 and close and k != PALITRA:
                    tile('slate', length / 2, 0.67, plinth + floorHeight - 0.15, length, 1.36, 0.21, True)
                    for i in range(0, n - 2, 5):
                        tag = rng.choice(['market', 'cafe', 'bakery', 'drug', 'monday', 'store'])
                        patch(
                            tag,
                            cell * (i + 0.22),
                            cell * (i + 2.6),
                            plinth + floorHeight - 0.82,
                            plinth + floorHeight - 0.03,
                            1.41,
                        )
                if isGlass and close:
                    for j in range(1, floors + 1):
                        z = plinth + j * floorHeight
                        tile(
                            'silver' if k != HALL else 'cream2',
                            length / 2,
                            0.15,
                            z - 0.41,
                            length,
                            0.36,
                            0.83,
                        )
                if k in HOMES and length > 42:
                    patch(HOMES[k], 1, 5.75, roof - 2.32, roof - 0.55, 0.74)
            if close and length > 2:
                tile(shell, length / 2, 0.07, roof + 0.35, length + 0.09, 0.66, 0.72)
                tile('steel', length / 2, 0.05, roof + 0.79, length + 0.15, 0.77, 0.13)
            else:
                patch(shell, 0, length, roof, roof + 0.52)
            if length > 25 and isResidential:
                for i in range(int(length // 23)):
                    q = pt(10 + i * 23, -5.7)
                    if not p.contains(Point(q)):
                        continue
                    a.box('concrete', *q, roof + 1.43, 5.13, 3.72, 2.96, ang)
                    a.box('slate', *q, roof + 3.03, 5.61, 4.14, 0.27, ang)
                    if close:
                        a.box('storm', *pt(13 + i * 23, -7.51), roof + 1.46, 1.72, 1.32, 2.96, ang)
                        a.box('steel', *pt(11 + i * 23, -4.73), roof + 5.73, 0.076, 0.076, 5.41, ang)
    polygon(a, 'storm', p, roof + 0.02)
    if k in (CULTURE, ORGAN):
        from storefront import concert_hall

        concert_hall(a, k, roof)
    if k == HALL:
        townhall(a)
    if k == PALITRA:
        mall(a)
    return roof - H + 0.86


def build_footprints(a, model, collision, distances):
    import complex48

    limits = world_clip(7)
    used = []
    for i, (ident, ns, t) in enumerate(ways):
        if not t.get('building') or len(ns) < 4 or ident in ('809272927', '809272940'):
            continue
        p = Polygon([local(k) for k in ns]).buffer(0)
        if p.area < 27 or not limits.intersects(p):
            continue
        p = p.intersection(limits)
        if p.area < 27:
            continue
        whole = p
        delta = p.distance(distances)
        if delta > 480 and p.area < 430:
            continue
        if p.intersects(collision):
            if ident == '54224564':
                from moskovsky import passages

                protected = unary_union([portal['mask'].buffer(5.2) for portal in passages(ident)])
                assert p.intersection(collision).difference(protected).area < 0.01
            else:
                p = p.difference(collision)
        try:
            floors = int(t.get('building:levels', ''))
        except ValueError:
            floors = (
                9
                if ident in HOMES or t['building'] == 'apartments'
                else 2
                if t['building'] in ('school', 'kindergarten', 'university', 'office')
                else 1
            )
        if t['building'] == 'hospital' and not 'building:levels' in t:
            floors = 3
        if t['building'] == 'construction' and floors > 14:
            floors = 5
        floors = max(1, min(30, floors))
        sections = []
        for piece in parts(p):
            if piece.area < 27:
                continue
            reduced = orient_polygons(
                piece.simplify(
                    0.22 if ident in CUSTOM else 0.42 if delta < 160 or ident in SPECIAL else 1.18
                )
            )
            if reduced.area < 27 or (
                ident not in SPECIAL and reduced.minimum_rotated_rectangle.area > reduced.area * 24
            ):
                continue
            if ident in SPECIAL:
                print(ident, t.get('name', ''), int(piece.area), round(delta, 1), floors)
            spot = reduced.centroid.coords[0]
            slope = max(abs(relief_at(*q) - relief_at(*spot)) for q in reduced.exterior.coords)
            # Compact buildings stand level. Long blocks step along the street with the ground.
            a.anchor = spot if slope < 0.65 else 'follow'
            first = len(boxes)
            records = model.setdefault('elevations', [])
            known = len(records)
            a.hold()
            height = envelope(a, reduced, ident, t, floors, delta, i + 262, records)
            a.release(None if ident in CUSTOM or ident in SPECIAL else reduced, H + height - 1.6)
            if slope < 0.65 and len(boxes) > first:
                model.setdefault('anchors', []).append([first, len(boxes), *spot])
            a.anchor = None
            for record in records[known:]:
                record['part'] = len(sections)
            sections.append((reduced, height))
            model['buildings'].append(
                dict(
                    osm=ident,
                    part=len(sections) - 1,
                    name=t.get('name') or t.get('addr:housenumber', ''),
                    floors=floors,
                    height=round(height, 2),
                    street=t.get('addr2:street') or t.get('addr:street'),
                    address=PETERS.get(ident) or t.get('addr2:housenumber') or t.get('addr:housenumber'),
                    outline=[[round(x, 3), round(y, 3)] for x, y in reduced.exterior.coords],
                )
            )
            used.append(reduced)
        if len(sections) > 1 and ident in complex48.ARCHES:
            complex48.archway(a, whole, sections, complex48.ARCHES[ident], floors)
    return used
