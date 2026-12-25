"""Street furniture, public space, courtyards, paths and tree rows."""

from streetscape import *
from architecture import roundhouse, polygon
from shapely import contains_xy


def plaza(a, world, index):
    for x, y, w, l in [(-260, -121.15, 409, 83.62), (-114, 122, 93, 61)]:
        block('walk', x, y, H - 0.181, w, l, 0.26)
    for i in range(41):
        x = -459.5 + i * 9.85
        for j in range(8):
            y = -157.1 + j * 10
            a.flat(
                'pink' if j in (0, 1) else 'marble' if j in (3, 5) else '@path', x, y, H - 0.034, 9.85, 10
            )
    basin = Polygon([local(k) for k in byid['809287894'][0]]).buffer(0)
    polygon(a, 'marble', basin.buffer(1.33), H - 0.022)
    polygon(a, 'water', basin, H - 0.014)
    for i in range(9):
        for j in range(6):
            x = -411 + i * 4.12
            y = -129 + j * 4.04
            if basin.contains(Point(x, y)):
                roundhouse(
                    a, x, y, 0.113, 6, H, H + 0.7 + 0.51 * cos(i + j), 'wet', 'white', topwidth=0.042
                )
    for i in range(3):
        block('fountain', -450 + i * 9.66, -99.3, H + 0.44, 8.48, 8.48, 1.51)
    for n in range(16):
        length = 1.84 + 2.118 * n
        t = -158.04 - 0.976 * n
        s = -155.12 + 0.977 * n
        block('steps', t, s, H + 0.128 * n - 0.136, length * 1.52, 1.52, 0.42 + 0.256 * n, 0.805)
        a.box('cedar', t, s, H + 0.262 * n + 0.146, length * 1.52, 1.55, 0.14, 0.805)
        for k in (-0.43, -0.21, 0, 0.21, 0.43):
            a.flat(
                'wood',
                t - sin(0.805) * k,
                s + cos(0.805) * k,
                H + 0.262 * n + 0.218,
                length * 1.52,
                0.18,
                0.805,
            )
    for t in (0, 1):
        a.box(
            'orange',
            -174.9 if t == 0 else -156.8,
            -156.95 if t == 0 else -138.57,
            H + 2.22,
            36 if not t else 0.46,
            0.46 if not t else 36,
            4.52,
        )

    # The steel lookout ring is positioned at the centre of OSM way 809272972.
    def spiral(i, r, side=0):
        phi = -pi / 2 + i * 2 * pi / 73
        h = H + 4.18 * min(1, i / 55) + 0.23
        return (-267.05 + cos(phi) * (r + side), -160.46 + sin(phi) * (r + side), h)

    for i in range(75):
        c, d = spiral(i, 14.61), spiral(i + 1, 14.61)
        a.line('orange', c, d, 3.54, 0.02)
        for s in (-1, 1):
            p, q = spiral(i, 14.61, s * 1.71), spiral(i + 1, 14.61, s * 1.71)
            a.line('orange', p, q, 0.13, 1.31)
            for u, v in [(p, q), (q, p)]:
                a.quad(
                    'orange',
                    (*u[:2], u[2] - 0.26),
                    (*v[:2], v[2] - 0.26),
                    (*u[:2], u[2] + 0.03),
                    (*v[:2], v[2] + 0.03),
                )
            for j in range(6):
                x, y, h = add(p, add(q, p, -1), j / 6)
                a.box('orange', x, y, h + 0.65, 0.054, 0.054, 1.35)
        if i % 7 == 6:
            for n in (-1, 1):
                u = spiral(i, 14.61, n * 1.14)
                block('pole', u[0], u[1], (u[2] + H) / 2 - 0.18, 0.23, 0.23, u[2] - H + 0.35)
                a.box('orange', u[0], u[1], (u[2] + H) / 2 - 0.18, 0.26, 0.26, u[2] - H + 0.35)
    roundhouse(a, -267.05, -160.46, 10.32, 36, H - 0.11, H - 0.019, 'pavement', 'lawn')
    for key, ns, t in ways:
        if len(ns) < 2:
            continue
        pos = local(ns[0])
        if not (-467 < pos[0] < -50 and -169 < pos[1] < -73):
            continue
        if t.get('amenity') == 'bench':
            line = LineString([local(i) for i in ns])
            n = max(1, round(line.length / 3.3))
            if line.length < 1.14 or line.distance(LineString([(-457, -89), (-63, -89)])) < 1.9:
                continue
            for i in range(n):
                b, c = [line.interpolate((i + j) / n, normalized=True) for j in (0, 1)]
                ang = atan2(c.y - b.y, c.x - b.x)
                a.box(
                    'ivory',
                    (b.x + c.x) / 2,
                    (b.y + c.y) / 2,
                    H + 0.122,
                    line.length / n - 0.05,
                    0.68,
                    0.5,
                    ang,
                )
        if (t.get('landuse') == 'grass' or t.get('garden:type') == 'flowerbed') and len(ns) > 3:
            p = Polygon([local(i) for i in ns]).buffer(0)
            if p.area <= 1100:
                polygon(a, 'lawn' if t.get('landuse') else 'flower', p, H - 0.024)
    for x in range(-451, -82, 26):
        for y in (-83, -154):
            if -425 < x < -360 or -285 < x < -245:
                continue
            block('bench', x, y, H + 0.107, 2.4, 0.51, 0.5, pi if y < -120 else 0)
            block('trash', x + 2.26, y, H + 0.311, 0.45, 0.46, 0.85)
    for x in (-32.89, -26.91):
        for y in range(-158, -81, 12):
            block('pole', x, y, H + 2, 0.26, 0.26, 4.35)
    a.box('white', -29.87, -122, H + 4.29, 9, 77, 0.53, 0, True)
    for y in range(-157, -82, 5):
        a.box('teal', -29.87, y, H + 2, 0.115, 4.16, 4.08)
        a.box('slate', -30.92, y, H + 0.39, 0.51, 3.82, 0.18)
    a.panel('azat', (-25.26, -125.92), (-25.26, -118.08), H + 3.45, H + 4.88)
    world['buildings'] += [
        dict(
            osm='809272940',
            name='Амфитеатр',
            floors=1,
            height=4.21,
            outline=[local(i) for i in byid['809272940'][0]],
        ),
        dict(
            osm='809272927',
            name='Остановка',
            floors=1,
            height=4.6,
            outline=[local(i) for i in byid['809272927'][0]],
        ),
    ]


# Crown width and height of a full-grown tree, then the clearance kept from the carriageway.
CROWNS = {
    'tree': (7.9, 6.67, 5.63),
    'canopy': (12.3, 10.66, 8.71),
    'birch': (5.7, 11.0, 3.4),
    'linden': (5.6, 9.2, 3.5),
    'spruce': (3.6, 9.4, 2.6),
}
# Rows seen on the street panoramas. Other avenues are planted with a mix.
ROWS = {'Chu': 'birch', 'Mash': 'linden', 'Avt': 'birch', 'A1': 'linden', 'A2': 'birch', 'O2': 'birch'}


def species(x, y):
    """Neighbouring trees repeat each other, as groves and rows do."""
    patch = Random(floor(x / 38) * 7919 + floor(y / 38) * 104729).random()
    own = Random(round(x * 10) * 31 + round(y * 10)).random()
    pick = patch if own < 0.7 else own
    return next(
        k for k, top in (('birch', 0.34), ('linden', 0.6), ('tree', 0.86), ('spruce', 1.01)) if pick < top
    )


def streets(a, world, index, houses):
    limit = world_clip(8)
    from forecourt import parking
    from islands import barriers, estate_gate
    from moskovsky import PORCH_WAYS
    import lots

    barriers(a, world, index)
    estate_gate(a, world, index)
    pEssen = parking(a, world, index)
    from transit import railways

    paved = [pEssen, *railways(a, world, index)]
    courtyard = index.exclusion.buffer(0.65)
    import complex48

    home48 = complex48.zone()
    prepare(courtyard)
    for k, ns, t in ways:
        hw = t.get('highway')
        car = hw in ('residential', 'service', 'living_street', 'unclassified')
        if not car and hw not in ('path', 'footway', 'pedestrian') and t.get('amenity') != 'parking':
            continue
        if len(ns) < 2:
            continue
        if k in ('809272972', '56670987') or k in lots.LOTS:
            continue
        pts = [local(n) for n in ns]
        center = Point(pts[0])
        if not limit.contains(center):
            continue
        if pEssen.contains(center) and not car:
            continue
        if not car and max(abs(pts[0][0]), abs(pts[0][1])) > 770 and center.distance(index.highway) > 185:
            continue
        if t.get('amenity') == 'parking' and len(pts) > 3:
            park = Polygon(pts).buffer(0).intersection(limit)
            if park.area < 90 or park.intersects(index.exclusion):
                continue
            for pad in parts(park):
                if pad.area < 86:
                    continue
                polygon(a, '@repair', pad, H - 0.046)
                paved.append(pad)
                rect = pad.minimum_rotated_rectangle
                p, q, r = list(rect.exterior.coords)[:3]
                w, l = dist(p, q), dist(q, r)
                yaw = atan2(q[1] - p[1], q[0] - p[0])
                if l > w:
                    w, l = l, w
                    yaw += pi / 2
                cx, cy = rect.centroid.coords[0]
                if w * l < 1.46 * pad.area and l > 5.1:
                    if not rect.intersects(index.exclusion) and w > 16:
                        block('parking', cx, cy, H - 0.186, w - 0.2, l - 0.2, 0.256, yaw)
                    for j in range(1, int(w / 2.63)):
                        px = cx + cos(yaw) * (2.63 * j - w / 2) - sin(yaw) * (l / 2 - 2.67)
                        py = cy + sin(yaw) * (2.63 * j - w / 2) + cos(yaw) * (l / 2 - 2.67)
                        if pad.contains(Point(px, py)):
                            a.flat('line', px, py, H - 0.031, 0.11, 4.76, yaw)
                    if abs(cx) < 560 and abs(cy) < 530 and w > 26:
                        sign(
                            index,
                            a,
                            'parkingSign',
                            cx - sin(yaw) * (l / 2 + 0.63),
                            cy + cos(yaw) * (l / 2 + 0.63),
                            H,
                            yaw - pi / 2,
                        )
            continue
        if not hw:
            continue
        if not car and t.get('footway') == 'crossing':
            continue
        line = LineString(pts).intersection(limit)
        if line.length < 6:
            continue
        if courtyard.intersects(line):
            line = line.difference(courtyard)
        for part in parts(line):
            if part.geom_type != 'LineString' or part.length < (9 if car else 16):
                continue
            p = list(part.simplify(1.62).coords)
            width = 6.18 if hw == 'residential' else 4.81 if car else 2.26
            topZ = H - 0.035 if car else H - 0.055
            near = (
                max(abs(p[0][0]), abs(p[0][1])) < 690
                or 1440 < p[0][0] < 3110
                and 2320 < p[0][1] < 3420
                and not pEssen.intersects(part)
                or home48.contains(Point(p[0]))
            )
            path = [(x, y, topZ) for x, y in p]
            if car and (near or k in PORCH_WAYS):
                tracks('local', path, width, 0.23, 0.47)
            else:
                from carpet import ribbon

                t0 = 0.0
                for u, v in segments(path):
                    ribbon(a, '@asphalt' if car else '@path', u, v, width, 0.012, 6.0 if car else 10.43, t0)
                    t0 += dist(u, v)
            world['paths'].append((k, path, car))
            paved.append(LineString(path).buffer(width * 0.49, quad_segs=2))
    import boulevard

    boulevard.medians(a, world, index)
    paved.extend(boulevard.pedestrian_fences(a, world, index))
    import gardens

    gardens.frontages(a, world, index, houses, paved)
    lots.populate(a, world, index, houses, paved)
    complex48.roadside(a, world, index, houses, paved)
    complex48.other_yards(a, world, index, houses, paved)
    import yards

    yards.build(a, world, index, houses, paved)
    complex48.grounds(a, world, index, houses, paved)
    clearance = STRtree(
        [*paved, *houses, *[LineString(r['p']).buffer(2, quad_segs=3) for r in world['walks']]]
    )
    spots = defaultdict(list)
    foot = STRtree([LineString(r['p']) for r in world['walks']])
    arches = STRtree(
        [LineString([local(n) for n in ns]) for _, ns, t in ways if t.get('tunnel') == 'building_passage']
    )

    def free(x, y, d=5.8):
        cx, cy = floor(x / 10), floor(y / 10)
        for i in range(cx - 1, cx + 2):
            for j in range(cy - 1, cy + 2):
                if any(hypot(x - u, y - v) < d for u, v in spots[i, j]):
                    return False
        return True

    vegetation = 0
    from arterials import raised

    slopes = raised()
    prepare(slopes)
    furnished = STRtree([Point(x, y) for x, y, z in index.placed if abs(z - H) <= 4.0])

    def tree(x, y, scale, specimen=False, kind=None):
        nonlocal vegetation
        if not limit.contains(Point(x, y)) or not free(x, y):
            return False
        if (
            -286 < x < -245
            and -178 < y < -139
            or -193 < x < -152
            and -159 < y < -119
            or -422 < x < -366
            and -146 < y < -94
        ):
            return False
        kind = kind or species(x, y)
        if specimen and kind == 'tree':
            kind = 'canopy'
        across, tall, margin = CROWNS[kind]
        p = Point(x, y)
        if len(index.turning.query(p, predicate='dwithin', distance=across * 0.71 + 1.0)):
            return False
        if slopes.contains(p):
            return False
        radius = margin * scale + 0.61
        if (
            index.exclusion.contains(p)
            or not index.free(x, y, H, radius, True)
            or len(furnished.query(p, predicate='dwithin', distance=4.0))
        ):
            return False
        if len(foot.query(p, predicate='dwithin', distance=across * scale * 0.71 + 0.85)):
            return False
        if len(clearance.query(p, predicate='dwithin', distance=2.61)):
            return False
        if len(arches.query(p, predicate='dwithin', distance=across * scale * 0.72 + 3.2)):
            return False
        vegetation += 1
        spots[floor(x / 10), floor(y / 10)].append((x, y))
        block(kind, x, y, H - 0.27 + tall * scale / 2, across * scale, across * scale, tall * scale, x % pi)
        return True

    rand = Random(11295)

    def plant(p):
        tree(*p, rand.uniform(0.73, 1.18), rand.random() < 0.19)

    for n, (_, _, t) in nodes.items():
        if t.get('natural') == 'tree':
            plant(local(n))
    for k, ns, t in ways:
        if t.get('natural') != 'tree_row':
            continue
        row = LineString([local(i) for i in ns]).intersection(limit)
        if row.length > 0:
            for j in range(2, int(row.length), 10):
                plant(row.interpolate(j).coords[0])
    world['surveyed_trees'] = vegetation
    for x in range(-455, -65, 9):
        for y in (-77.1, -168.7):
            if -286 < x < -245:
                continue
            p = Point(x, y)
            if not index.free(x, y, H, 5.3) or len(clearance.query(p, predicate='dwithin', distance=1.14)):
                continue
            h = rand.uniform(6.0, 9.2)
            a.box('plinth', x, y, H + 0.6, 0.41, 0.38, 1.72)
            for i, r in enumerate((2.44, 2.1, 1.63, 1.23)):
                roundhouse(
                    a,
                    x,
                    y,
                    r,
                    9,
                    H + 0.77 + h * i * 0.168,
                    H + h * (0.525 + i * 0.158),
                    'hedge' if i != 2 else 'moss',
                    None,
                    topwidth=0.09,
                )
    for r in roads:
        if r['kind'] not in ('belt', 'avenue'):
            continue
        line = index.lines[roads.index(r)]
        w = envelope(r) * 0.5
        row = ROWS.get(next((k for k in ROWS if r['id'].startswith(k)), ''), 'mixed')
        for direction in [-1, 1]:
            # The wide median of Chulman carries its own birches.
            if direction < 0 and r['one'] and not r['id'].startswith('Chu'):
                continue
            for j in range(31, int(line.length - 30), 11):
                if rand.random() < 0.13:
                    continue
                shift = rand.uniform(4.6, 6.2) if rand.random() < 0.8 else rand.uniform(9.0, 15.0)
                s, t = index.sample(r, j, False, (w + shift) * direction)
                if -466 < s[0] < -70 and -174 < s[1] < -73 or abs(s[2] - H) > 0.4:
                    continue
                kind = None if row == 'mixed' or rand.random() < 0.22 else row
                tree(*s[:2], rand.uniform(0.8, 1.15), rand.random() < 0.12, kind)
    for n in range(3400):
        if vegetation >= 2300:
            break
        x = rand.uniform(-1320, 1320)
        y = rand.uniform(-1330, 1330)
        if -468 < x < -64 and -176 < y < -71 or abs(x) < 227 and abs(y) < 71:
            continue
        plant((x, y))
    world['groves48'] = complex48.groves(tree)
    complex48.fences(a, index, houses, paved)
    total_before = vegetation
    gardens.lines(world, index, tree)
    world['avenueTrees'] = vegetation - total_before
    gardens.courtyards(world, index, tree, limit, clearance, foot, free)
    import horizon

    horizon.plant(world, index, tree, houses, paved)
    world['trees'] = vegetation
    for tag in ('parkingSign', 'transit'):
        world['signs'][tag] = sum(b[0] == tag for b in boxes)
    print(
        'plants',
        world['surveyed_trees'],
        vegetation,
        'paths',
        len(world['paths']),
        'building footprints',
        len(world['buildings']),
        'components',
        len(boxes),
    )
