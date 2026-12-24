"""The whole 48th complex between Chulman, Avtozavodsky, Usmanov and Tatarstan streets.

Drives behind closed gates stay paved, but traffic does not use them.
"""

from random import Random

# code: OSM ways from end to end
DRIVES = {
    'Dom48': [100963261, 1208642983, 1208642982],
    'Yard48': [55892969, 1212219598, 101320430, 123041742, 123041736, 55892962, 1213816102],
    'South48': [
        1208497183,
        55892980,
        1220575407,
        1220575400,
        1220575399,
        1220575406,
    ],
    'East48': [1208642964, 1218986796, 1208642966],
    'West48': [1208642963, 1208642962, 100969719],
}
SIDE = {'Side48': [42392247], 'SideIn48': [740846311]}
CODES = frozenset(DRIVES)
LOTS = frozenset('1208642976 1228400442 52141121 100634194 1208482031'.split())
AREA = (-1700.0, 650.0, -1310.0, 1605.0)


HOUSES = '48/01 48/03 48/04 48/05 48/06 48/06А 48/06Б 48/06В 48/06Г 48/06Д 48/07 48/08 48/08А 48/11 48/13 48/14 48/15 48/16 48/17 48/18 48/19 48/20 48/21 48/22'.split()


def plate(label):
    from frontsigns import uvtag

    i = HOUSES.index(label)
    x, y = i % 4 / 4, i // 4 / 8
    return uvtag('@number48', x + 0.004, y + 0.004, x + 0.246, y + 0.121)


def design():
    """House numbers of the complex, drawn like the plates of the other complexes."""
    from pathlib import Path
    from frontsigns import Image, ImageDraw, blue, font, snow

    img = Image.new('RGB', (2048, 2048), blue)
    d = ImageDraw.Draw(img)
    for i, label in enumerate(HOUSES):
        x, y = i % 4 * 512, i // 4 * 256
        d.rounded_rectangle((x + 14, y + 14, x + 497, y + 241), 20, outline=snow, width=7)
        size = 190
        while size > 40:
            f = font(size, True)
            l, t, r, b = f.getbbox(label)
            if r - l < 430 and b - t < 180:
                break
            size -= 4
        d.text((x + 256 - (r + l) / 2, y + 128 - (b + t) / 2), label, fill=snow, font=f)
    path = Path('work/textures/Number48.png')
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path


def zone():
    """Outline of the complex in local metres."""
    from scene import Polygon, invert

    # Chulman bends west to the north of Domostroiteley boulevard.
    ring = [(-1640, 690), (-1318, 690), (-1318, 880), (-1356, 1600), (-1840, 1600), (-1825, 1480)]
    ring += [(-1690, 1235), (-1640, 1060)]
    return Polygon([invert(u, v) for u, v in ring])


def through(ids):
    """Longest simple way over the listed OSM ways, from an end of the first to an end of the last."""
    from heapq import heappop, heappush
    from scene import byid, dist, local

    near = {}
    for k in ids:
        ns = byid[str(k)][0]
        for i, j in zip(ns, ns[1:]):
            near.setdefault(i, set()).add(j)
            near.setdefault(j, set()).add(i)
    first, last = byid[str(ids[0])][0], byid[str(ids[-1])][0]
    best = (0.0, ())
    for start in (first[0], first[-1]):
        queue, seen = [(0.0, start, (start,))], {}
        while queue:
            length, node, path = heappop(queue)
            if node in seen:
                continue
            seen[node] = (length, path)
            for other in near[node]:
                heappush(queue, (length + dist(local(node), local(other)), other, (*path, other)))
        best = max(best, seen[last[0]], seen[last[-1]])
    return [local(n) for n in best[1]]


def drives():
    from extension import service

    for code, ids in DRIVES.items():
        r = service(code, ids, False, 5.7 if code != 'Dom48' else 7.0, 20, through(ids))
        r['residential'] = True
    for code, ids in SIDE.items():
        r = service(code, ids, True, 5.6, 40, kind='service')
        r['name'] = 'chul' if code == 'Side48' else ''
    from scene import LineString, dist, roads

    # Kinks shorter than a wheelbase would fold the inner lane over itself.
    r = next(r for r in roads if r['id'] == 'Yard48')
    height = r['p'][0][2]
    line = [(*q, height) for q in LineString([q[:2] for q in r['p']]).simplify(0.7).coords]
    keep = [line[0]]
    for q in line[1:-1]:
        if dist(q, keep[-1]) > 4.0 and dist(q, line[-1]) > 4.0:
            keep.append(q)
    r['p'] = [*keep, line[-1]]

    next(r for r in roads if r['id'] == 'Dom48')['name'] = 'complex48'


def roadside(a, model, index, houses, paved, area=None, share=0.42, limit=None):
    """Cars parked with two wheels off the yard drives, as on the panoramas of the complex.

    Without an area it fills complex 48. Other yards pass their own area, a lower share and a limit.
    """
    from lots import rect
    from parked import car
    from shapely import STRtree
    from collections import defaultdict
    from math import floor
    from shapely import prepare
    from scene import H, LineString, Point, atan2, norm, pi
    from carpet import flat_rect
    from scene import boxes

    home = area is None
    area = area or zone()
    prepare(area)
    rng = Random(480048 if home else 480049)
    # Axis and the distance from it to the middle of a parked car.
    lanes = [
        (LineString([q[:2] for q in p]), 3.72)
        for _, p, iscar in model['paths']
        if iscar and area.intersects(LineString(p))
    ]
    lanes += [
        (LineString([q[:2] for q in r['p']]), r['width'] / 2 + 1.36)
        for r in model['roads']
        if r['id'] in ('Yard48', 'South48', 'East48', 'West48')
    ]
    walls = STRtree(
        [
            *[h for h in houses if area.intersects(h)],
            *[
                LineString(q['p']).buffer(1.2)
                for q in model['walks']
                if area.intersects(LineString(q['p']))
            ],
            *[
                flat_rect(b)
                for b in boxes
                if b[0] in ('streetlight', 'pole', 'rail', 'bench', 'trash')
                and area.contains(Point(b[1], b[2]))
            ],
        ]
    )
    corridor = STRtree([l.buffer(k - 1.1, cap_style='flat') for l, k in lanes])
    taken = [
        rect(q['x'], q['y'], q['yaw'], 5.0, 2.3) for q in model['staticCars'] + model.get('yardCars', [])
    ]
    nearby = defaultdict(list)
    for bay in taken:
        nearby[floor(bay.centroid.x / 12), floor(bay.centroid.y / 12)].append(bay)
    records = []
    if not home:
        rng.shuffle(lanes)
    for line, reach in lanes:
        if limit is not None and len(records) >= limit:
            break
        if line.length < 26:
            continue
        s = 9.0
        side = rng.choice((-1, 1))
        while s < line.length - 9:
            p, q = line.interpolate(s - 0.6), line.interpolate(s + 0.6)
            u, v = norm((q.x - p.x, q.y - p.y))
            c = line.interpolate(s)
            step = rng.uniform(5.4, 6.4)
            if rng.random() < 0.07:
                side = -side
            if rng.random() > share:
                s += step
                continue
            for k in (side, -side):
                x, y = c.x + v * reach * k, c.y - u * reach * k
                yaw = atan2(v, u) + (pi if rng.random() < 0.5 else 0)
                bay = rect(x, y, yaw, 4.9, 2.1)
                if not area.contains(bay) or index.exclusion.intersects(bay):
                    continue
                if len(walls.query(bay, predicate='dwithin', distance=0.9)):
                    continue
                cell = floor(x / 12), floor(y / 12)
                around = [
                    t
                    for i in (-1, 0, 1)
                    for j in (-1, 0, 1)
                    for t in nearby.get((cell[0] + i, cell[1] + j), ())
                ]
                if len(corridor.query(bay, predicate='intersects')) or any(
                    t.distance(bay) < 0.35 for t in around
                ):
                    continue
                pad = rect(x, y, yaw, 5.6, 2.5)
                from architecture import polygon

                polygon(a, '@repair', pad, H - 0.043)
                style, scale = car(a, x, y, yaw + rng.uniform(-0.03, 0.03), rng, H - 0.045)
                nearby[floor(bay.centroid.x / 12), floor(bay.centroid.y / 12)].append(bay)
                paved.append(pad)
                records.append(
                    dict(
                        osm='48' if home else 'yard',
                        x=x,
                        y=y,
                        yaw=yaw,
                        style=style,
                        length=4.36 * scale,
                        parallel=True,
                    )
                )
                break
            s += step
    if home:
        model['yardCars'] = records
        model['yard48'] = dict(cars=len(records), lanes=len(lanes))
        print('Complex 48', model['yard48'])
    else:
        model['yardCars'] = model['yardCars'] + records
        print('Other yards', len(records))


def other_yards(a, model, index, houses, paved):
    """Drives beside the blocks of flats in the rest of the city."""
    from shapely import unary_union
    from scene import Polygon, world_clip

    blocks = [
        Polygon(b['outline']).buffer(34, quad_segs=2)
        for b in model['buildings']
        if b['floors'] >= 5 and len(b['outline']) > 3
    ]
    area = unary_union(blocks).intersection(world_clip(40)).difference(zone().buffer(12))
    roadside(a, model, index, houses, paved, area, 0.3, 520)


# House 48/11 stands over the drive to its yard.
ARCHES = {'55892992': '123041736'}


def archway(a, whole, sections, passage, floors):
    """Close the upper floors above a mapped drive that splits a house in two."""
    from shapely import unary_union
    from scene import H, LineString, byid, dist, local, norm, atan2, block, parts
    from architecture import polygon
    from facades import pane, wrap

    start, end = (local(byid[passage][0][k]) for k in (0, -1))
    axis = LineString([start, end])
    gap = whole.difference(unary_union([p for p, _ in sections]))
    gap = next(q for q in parts(gap) if q.geom_type == 'Polygon' and q.distance(axis.centroid) < 0.01)
    u, v = norm((end[0] - start[0], end[1] - start[1]))
    rows = [
        ((x - start[0]) * u + (y - start[1]) * v, (x - start[0]) * v - (y - start[1]) * u)
        for x, y in gap.exterior.coords
    ]
    a0, a1 = 0.0, dist(start, end)
    b0, b1 = (
        min(r[1] for r in rows if 1 < r[0] < a1 - 1 or abs(r[1]) < 9),
        max(r[1] for r in rows if 1 < r[0] < a1 - 1 or abs(r[1]) < 9),
    )

    def at(along, across):
        return start[0] + u * along + v * across, start[1] + v * along - u * across

    # The driver checks ask for 4.4 metres of clear height under any structure.
    low = H + 4.95
    top = H + min(h for _, h in sections) - 0.86
    count = max(1, round((top - low) / 3.04))
    step = (top - low) / count
    for along, flip in ((a0, False), (a1, True)):
        p, q = at(along, b0), at(along, b1)
        if not flip:
            p, q = q, p
        size = dist(p, q)
        a.panel(wrap('@panel48', 0, size, low - 0.5, top + 0.62), p, q, low - 0.5, top + 0.62)
        n = max(2, round(size / 2.9))
        out = -0.05 if along == a0 else 0.05
        for f in range(count):
            for i in range(n):
                m = size * (i + 0.5) / n
                d = norm((q[0] - p[0], q[1] - p[1]))
                l = (p[0] + d[0] * (m - 0.72) + u * out, p[1] + d[1] * (m - 0.72) + v * out)
                r = (p[0] + d[0] * (m + 0.72) + u * out, p[1] + d[1] * (m + 0.72) + v * out)
                z = low + f * step + 0.92
                a.panel(pane('@windows', (i * 5 + f * 3) % 16), l, r, z, z + 1.5)
    middle = at((a0 + a1) / 2, (b0 + b1) / 2)
    block('concrete', *middle, low - 0.25, a1 - a0 - 0.2, b1 - b0, 0.4, atan2(v, u))
    from scene import Polygon

    polygon(a, 'slate', Polygon([at(a0, b0), at(a1, b0), at(a1, b1), at(a0, b1)]), top + 0.6)


def groves(tree):
    """Trees inside the mapped green patches of the complex."""
    from math import floor
    from scene import Point, Polygon, local, ways

    area = zone()
    rng = Random(4848)
    planted = 0
    for k, ns, t in ways:
        if t.get('natural') not in ('wood', 'shrubbery') or len(ns) < 4 or ns[0] != ns[-1]:
            continue
        p = Polygon([local(n) for n in ns]).buffer(0)
        if not area.contains(p.centroid):
            continue
        x0, y0, x1, y1 = p.bounds
        for i in range(floor((x1 - x0) / 6.6) + 1):
            for j in range(floor((y1 - y0) / 6.6) + 1):
                x, y = x0 + 6.6 * i + rng.uniform(0.6, 3.4), y0 + 6.6 * j + rng.uniform(0.6, 3.4)
                if p.contains(Point(x, y)) and tree(x, y, rng.uniform(0.62, 1.0)):
                    planted += 1
    return planted


def grounds(a, model, index, houses, paved):
    """Play areas in the open middle of the yards. OSM has only the sports pitches here."""
    from shapely import STRtree, unary_union
    from lots import rect
    from math import floor
    from scene import LineString, Point, byid, dist
    from yards import play

    area = zone().buffer(-14)
    solid = [p for p in [*houses, *paved] if p.intersects(area)]
    solid += [LineString(q['p']).buffer(1.6) for q in model['walks'] if area.intersects(LineString(q['p']))]
    tree = STRtree(solid)
    x0, y0, x1, y1 = area.bounds
    spots = []
    for i in range(floor((x1 - x0) / 6)):
        for j in range(floor((y1 - y0) / 6)):
            p = Point(x0 + 6 * i, y0 + 6 * j)
            if not area.contains(p) or index.exclusion.distance(p) < 12:
                continue
            gap = tree.geometries[tree.nearest(p)].distance(p)
            if 10.5 < gap < 24:
                spots.append((gap, p.x, p.y))
    chosen = []
    for gap, x, y in sorted(spots, reverse=True):
        if all(dist((x, y), q[1:]) > 78 for q in chosen):
            chosen.append((gap, x, y))
        if len(chosen) == 9:
            break
    key = '1215733537'
    assert byid[key][1].get('natural') == 'sand'
    mask = unary_union([p.buffer(0.4) for p in solid])
    for n, (gap, x, y) in enumerate(chosen):
        patch = rect(x, y, 0.52 + pi_half(n), min(19.0, 1.5 * gap), min(13.0, 1.15 * gap)).difference(mask)
        if patch.geom_type != 'Polygon' or patch.area < 60:
            continue
        play(a, patch, key, mask, 480 + n)
        paved.append(patch)
        model['courtyardFeatures'].append(dict(osm='48', feature='playground', area=round(patch.area)))
    print('Yards 48', len(chosen), 'play areas')


def pi_half(n):
    return 1.5707963 * (n % 2)


def fences(a, index, houses, paved):
    """Low steel fences of the school yards and lawns, taken from OSM."""
    from shapely import STRtree
    from scene import H, LineString, add, atan2, dist, local, strip, ways

    area = zone()
    blocks = STRtree([p for p in paved if p.intersects(area)] + [h for h in houses if h.intersects(area)])
    total = 0
    for k, ns, t in ways:
        if t.get('barrier') != 'fence' or len(ns) < 2:
            continue
        line = LineString([local(n) for n in ns])
        if not area.contains(line.centroid):
            continue
        count = max(1, round(line.length / 2.5))
        run = []

        def close():
            for u, v in zip(run, run[1:]):
                strip('rail', (*u, H), (*v, H), 0.06, 0.4, 0.02, 0.4)
            run.clear()

        for i in range(count):
            p, q = (line.interpolate(line.length * j / count).coords[0] for j in (i, i + 1))
            span = LineString([p, q])
            if index.exclusion.distance(span) < 0.5 or len(
                blocks.query(span, predicate='dwithin', distance=0.25)
            ):
                close()
                continue
            if dist(p, q) < 0.4:
                continue
            yaw = atan2(q[1] - p[1], q[0] - p[0])
            a.box('storm', *p, H + 0.56, 0.05, 0.05, 1.2, yaw)
            for z in (0.16, 1.06):
                for u, v in ((p, q), (q, p)):
                    a.panel('storm', u, v, H + z, H + z + 0.045)
            for j in range(1, 8):
                m = add(p, add(q, p, -1), j / 8)
                n = add(m, add(q, p, -1), 0.012)
                a.panel('storm', m, n, H + 0.18, H + 1.08)
                a.panel('storm', n, m, H + 0.18, H + 1.08)
            if not run:
                run.append(p)
            if (
                len(run) > 1
                and dist(run[-2], q) < 9.0
                and LineString([run[-2], q]).distance(_point(run[-1])) < 0.04
            ):
                run[-1] = q
            else:
                run.append(q)
            total += 1
        close()
    print('Fences 48', total, 'panels')


def _point(p):
    from scene import Point

    return Point(p)
