"""Only cars in surveyed parking lots are static. All clearances are measured in metres."""

from scene import *
from math import floor
from random import Random
from shapely import STRtree, prepare
from architecture import polygon
from parked import car
from carpet import flat_rect
import complex48

LOTS = set(
    '124950848 1205911398 1205911385 1205911386 1205976799 983580190 1205911356 1205324568 1205911384 1205911388 983580193 1205911405 1286749890 1205029551 1205029554 1205029560 1505387325'.split()
) | set(complex48.LOTS)


def rect(x, y, yaw, length, width):
    u, v = cos(yaw), sin(yaw)
    return Polygon(
        [
            (x + l * u - t * v, y + l * v + t * u)
            for l, t in (
                (-0.5 * length, -0.5 * width),
                (0.5 * length, -0.5 * width),
                (0.5 * length, 0.5 * width),
                (-0.5 * length, 0.5 * width),
            )
        ]
    )


def bounds(pad):
    r = pad.minimum_rotated_rectangle
    q, s, t = list(r.exterior.coords)[:3]
    w, h = dist(q, s), dist(s, t)
    yaw = atan2(s[1] - q[1], s[0] - q[0])
    if w < h:
        w, h = h, w
        yaw += pi / 2
    return *r.centroid.coords[0], w, h, yaw


def populate(a, model, index, houses, paved):
    home = complex48.zone().buffer(160)
    prepare(home)
    quiet = STRtree(
        [
            *houses,
            *[Point(x, y).buffer(0.4) for x, y, h in index.placed],
            *[LineString(q['p']).buffer(1.86) for q in model['walks']],
            *[
                LineString(v).buffer(2.56 if car else 1.074, quad_segs=3)
                for _, v, car in model['paths']
                if 1180 < v[0][0] < 3280 and 2050 < v[0][1] < 3650 or home.contains(Point(v[0][:2]))
            ],
            *[
                flat_rect(b)
                for b in boxes
                if b[0] in ('streetlight', 'bench', 'pole', 'rail', 'stop', 'trash', 'steps')
                and (b[1] > 1250 and b[2] > 2060 or home.contains(Point(b[1], b[2])))
            ],
        ]
    )
    main = unary_union(
        [
            index.exclusion,
            *[Polygon(p) for p in model['junctionContours'] if p[0][0] > 1280 and p[0][1] > 2060],
        ]
    )
    prepare(main)
    obs = []
    records = []
    occupied = []
    entries = []

    for code in sorted(LOTS):
        rng = Random(26542 + int(code))
        ns, t = byid[code]
        assert t.get('amenity') == 'parking'
        shape = Polygon([local(k) for k in ns]).buffer(0)
        if not world_clip(5).contains(shape):
            continue
        X, Y, w, h, yaw = bounds(shape)
        street = t.get('parking') == 'street_side'
        surface = shape.difference(index.exclusion.buffer(-0.21))
        for p in parts(surface):
            if p.area > 0.75:
                polygon(a, '@repair', p, H - 0.041)
                paved.append(p)
        if shape.distance(index.highway) < 10.3:
            entries.append(list(shape.exterior.coords))
        u, v = cos(yaw), sin(yaw)

        def site(l, t):
            return X + l * u - t * v, Y + l * v + t * u

        if w * h < 1.035 * shape.area and not shape.intersects(index.exclusion):
            block('parking', X, Y, H - 0.184, w - 0.19, h - 0.12, 0.264, yaw)
        num = 0
        placed = 0
        parallel = False
        allowed = shape.buffer(0.12)
        prepare(allowed)

        def reserve(along, lateral, parallel):
            nonlocal num, placed
            x, y = site(along, lateral)
            angle = yaw if parallel else yaw + pi / 2
            size = 6.01 if parallel else min(h - 0.16, 4.73)
            width = 2.295 if parallel else 2.52
            if size < 4.42:
                return False
            bay = rect(x, y, angle, size, width)
            if not allowed.covers(bay) or main.intersects(bay):
                return False
            if len(quiet.query(bay, predicate='intersects')):
                return False
            if any(other.distance(bay) < 0.045 for other in obs):
                return False
            obs.append(bay)
            for side in (-1, 1):
                if parallel:
                    a.flat('line', *site(along + 3.073 * side, lateral), H - 0.024, 0.09, width, yaw)
                    for edge in (-1, 1):
                        a.flat(
                            'line',
                            *site(along + 2.831 * side, lateral + 1.123 * edge),
                            H - 0.024,
                            0.552,
                            0.09,
                            yaw,
                        )
                else:
                    a.flat(
                        'line',
                        *site(along + 1.285 * side, lateral),
                        H - 0.024,
                        0.097,
                        min(h - 0.21, 4.715),
                        yaw,
                    )
            num += 1
            if rng.random() > (0.53 if street else 0.42):
                return True
            lift = rng.uniform(-0.027 if parallel else -0.041, 0.027 if parallel else 0.041)
            theta = angle + (pi if rng.random() > 0.5 else 0) + lift
            shift = 0.308 if parallel else 0.073
            cx, cy = site(along + rng.uniform(-shift, shift), lateral)
            envelope = rect(cx, cy, theta, 4.655, 2.104)
            if not shape.buffer(0.177).covers(envelope) or main.distance(envelope) < 0.136:
                return True
            if len(quiet.query(envelope, predicate='dwithin', distance=0.117)):
                return True
            if any(other.distance(envelope) < 0.302 for other in occupied):
                return True
            style, scale = car(a, cx, cy, theta, rng, H - 0.043)
            occupied.append(envelope)
            placed += 1
            records.append(
                dict(osm=code, x=cx, y=cy, yaw=theta, style=style, length=4.36 * scale, parallel=parallel)
            )
            return True

        n = floor((w - 0.4) / 2.69)
        for lateral in [0.0] if street else [h * 0.5 - 2.8, -h * 0.5 + 2.8]:
            for i in range(n):
                reserve((i - (n - 1) * 0.5) * 2.69, lateral, False)
        if num == 0 and w >= 6.3 and h >= 3.65:
            n = floor(w / 6.175)
            shifts = sorted(
                [0.0, 0.085, -0.085, 0.15, -0.15, 0.22, -0.22, 0.265, -0.265, 0.332, -0.332],
                key=lambda t: (abs(t), -main.distance(Point(site(0, t * h)))),
            )
            for i in range(n):
                along = (i - (n - 1) * 0.5) * 6.175
                for shift in shifts:
                    if reserve(along, h * shift, True):
                        break
            parallel = num > 0
        model.setdefault('lots', []).append(dict(osm=code, bays=num, placed=placed, parallel=parallel))
    model['lotMouths'] = entries
    model['staticCars'] = records
    print('Local lots', len(LOTS), 'marked', len(obs), 'parked', len(records))
    return occupied
