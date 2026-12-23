"""Link the walkable portions of mapped sidewalks to the pedestrian graph."""

from streetscape import *

MEASURED = (
    124950840,
    124950824,
    1317419884,
    1317419883,
    851453931,
    1205968879,
    1205608032,
    504784070,
    851453944,
    216972058,
    1205549937,
    1205954260,
    1205954263,
    1009900963,
    1317419794,
    1317419875,
    1317419877,
    1317419879,
    1205919638,
    623572351,
    1205976808,
    1205919637,
    1011748144,
    1186479764,
    1205080555,
    1206260295,
    1206277652,
    1206277660,
    1317419801,
    1317419804,
    813557013,
    1011748154,
    1011748157,
    1205080529,
    1206243860,
)


def promenades(ped):
    index = RoadIndex()
    region = box(1340, 2230, 3130, 3500)
    exclude = [index.exclusion.intersection(region).buffer(1.644)]
    lines = []
    for k, n, t in ways:
        if len(n) < 2:
            continue
        car = t.get('highway') in ('service', 'residential', 'living_street', 'unclassified')
        home = t.get('building') or t.get('amenity') in ('kindergarten', 'school')
        if not car and not home:
            continue
        x, y = local(n[0])
        if not (1170 < x < 3290 and 2100 < y < 3690):
            continue
        points = [local(i) for i in n]
        if car:
            lines.append(LineString(points).buffer(3.84, quad_segs=3))
        if home and len(n) > 3:
            lines.append(Polygon(points).buffer(1.863, quad_segs=3))
    exclude.extend(lines)
    exclude.extend(LineString(s['p']).buffer(1.98, quad_segs=3) for s in ped)
    avoid = unary_union(exclude)
    placed = []
    count = 0
    meters = 0.0
    for id in MEASURED:
        ns, t = byid[str(id)]
        assert t.get('highway') in ('footway', 'path', 'pedestrian') and t.get('access') not in (
            'no',
            'private',
        )
        shape = LineString([local(i) for i in ns]).intersection(region)
        route = shape.difference(avoid)
        if placed:
            route = route.difference(unary_union(placed))
        for segnum, q in enumerate(parts(route)):
            if q.geom_type != 'LineString' or q.length < 32:
                continue
            base = substring(q, 1.0, q.length - 1.0).simplify(0.24)
            if len(base.coords) > 2 and base.length > 1.17 * dist(*[base.coords[k] for k in (0, -1)]):
                pts = list(base.coords)
                options = []
                for l in range(len(pts) - 1):
                    for r in range(l + 1, len(pts)):
                        line = LineString(pts[l : r + 1])
                        if line.length < 1.035 * dist(pts[l], pts[r]):
                            options.append(line)
                if not options:
                    continue
                base = max(options, key=lambda l: l.length)
            if base.length < 29.0:
                continue
            for i in range(2):
                half = substring(base, i / 2, (i + 1) / 2, normalized=True)
                pts = [(x, y, H + 0.028) for x, y in half.coords]
                ped.append(
                    dict(id='StopOSM' + str(id) + '_' + str(segnum) + '_' + str(i), osm=str(id), p=pts)
                )
                tracks('walk', pts, 2.38, 0.223, 0.171)
                for j, q in enumerate(pts[1:-1], 1):
                    u, v = tangent(pts, j)
                    block('walk', q[0], q[1], H - 0.088, 2.18, 2.18, 0.228, atan2(v, u))
            placed.append(base.buffer(1.43, quad_segs=2))
            meters += base.length
            count += 1
    print('Pedestrian paths', count, round(meters))
    assert count > 5
