"""Partition ground cover only inside the four grade-separated interchanges."""

from avenues import *


def floorband(x0, y0, x1, y1):
    if x1 - x0 < 0.01 or y1 - y0 < 0.01:
        return
    nx = ceil((x1 - x0) / 390.0)
    ny = ceil((y1 - y0) / 390.0)
    w = (x1 - x0) / nx
    h = (y1 - y0) / ny
    for i in range(nx):
        for j in range(ny):
            center = invert(x0 + (i + 0.5) * w, y0 + (j + 0.5) * h)
            block('grass', *center, H - 3.991, w + 0.008, h + 0.008, 7.8, -ROT)


def cover():
    roofs = []
    pocket = box(-198, -21.4, 198, 26.5)
    roofs.append(Polygon([project(x, y) for x, y in pocket.exterior.coords]))
    for ref, center, ang in [('BO', EAST, pi / 3), ('VAH', NORTH, pi * 5 / 6), ('BO', BRIDGE, pi / 3)]:
        belt = LineString(next(r['p'] for r in roads if r['id'] == ref))
        chain = belt.project(Point(center))
        path = list(substring(belt, chain - 185, chain + 185).coords)
        path = [
            q
            for i, q in enumerate(path)
            if i in (0, len(path) - 1) or min(dist(q, path[0]), dist(q, path[-1])) > 2
        ]
        half = next((r['width'] + r['median']) / 2 for r in roads if r['id'] == ref)
        cut = LineString([project(x, y) for x, y, z in path]).buffer(half + 3.66, cap_style='flat')
        roofs.append(cut)
        for side in (-1, 1):
            tracks(
                'concrete',
                [(x, y, H - 0.27) for x, y, z in offset(path, side * (half + 5.23))],
                5.5,
                7.49,
                0.28,
            )
            tracks('walk', offset(path, side * (half + 1.49)), 2.52, 0.23, 0.22, 0.11)
            for x1, x2 in segments(offset(path, side * (half + 2.7))):
                if min(x1[2], x2[2]) < H - 0.8 and 38 < dist(x1[:2], center) < 171:
                    strip('rail', (*x1[:2], H), (*x2[:2], H), 0.32, 0.93, 0.12, 0.77)
        block(
            'concrete',
            *belt.interpolate(chain).coords[0][:2],
            H - 0.92,
            2 * half + 12,
            29,
            0.93,
            ang + pi / 2,
        )
    for p in roofs:
        # Safety floor below the underpasses only. The rest of the ground is solid.
        x0, y0, x1, y1 = p.bounds
        block(
            'subbase',
            *invert((x0 + x1) / 2, (y0 + y1) / 2),
            -1.8,
            x1 - x0 + 30,
            y1 - y0 + 30,
            2.4,
            -ROT,
        )
    ys = sorted({-L, L, *(y for r in roofs for x, y in [r.bounds[:2], r.bounds[2:]])})
    for a, b in segments(ys):
        xx = -W
        for l, r in sorted(
            (p.bounds[0], p.bounds[2]) for p in roofs if p.bounds[1] < (a + b) * 0.5 < p.bounds[3]
        ):
            assert l >= xx
            floorband(xx, a, l, b)
            xx = r
        floorband(xx, a, W, b)
    for p in roofs:
        x0, y0, x1, y1 = p.bounds
        if x1 - x0 < y1 - y0:
            n = ceil((y1 - y0) / 2.0)
            for i in range(n):
                b = y0 + i * (y1 - y0) / n
                t = y0 + (i + 1) * (y1 - y0) / n
                l, _, r, _ = p.intersection(box(x0, b, x1, t)).bounds
                floorband(x0, b, l, t)
                floorband(r, b, x1, t)
        else:
            n = ceil((x1 - x0) / 1.82)
            for i in range(n):
                l = x0 + i * (x1 - x0) / n
                r = x0 + (i + 1) * (x1 - x0) / n
                _, b, _, t = p.intersection(box(l, y0, r, y1)).bounds
                floorband(l, y0, r, b)
                floorband(l, t, r, y1)
    for y in (-24.1, 29.2):
        block('concrete', 0, y, 3.14, 399.7, 5.25, 7.24)
    for x in (-W + 0.5, W - 0.5):
        block('rail', *invert(x, 0), H + 1, 0.7, L * 2, 2.5, -ROT)
    for y in (-L + 0.5, L - 0.5):
        block('rail', *invert(0, y), H + 1, W * 2, 0.7, 2.5, -ROT)
