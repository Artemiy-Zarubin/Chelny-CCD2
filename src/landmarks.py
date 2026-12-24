"""Landmarks of the training routes that the route videos show: the kart track, pipes and the tram bridge.

The tram bridge comes from OSM. The stand, masts and pipe rack are placed by eye from the videos.
"""

from avenues import *

TRAM_BRIDGE = (1790.0, -3033.0)
TRAM_RISE = 6.4
PIPES = -2596.0
KART = -1965.0


def tram_level(x, y):
    """Height of the tram bed: it climbs an embankment to cross Druzhby Narodov avenue."""
    u, v = project(x, y)
    if abs(u - TRAM_BRIDGE[0]) > 46:
        return 0.0
    return TRAM_RISE * smooth((164 - abs(v - TRAM_BRIDGE[1])) / 128)


def on_bridge(x, y):
    return tram_level(x, y) > 1 and abs(project(x, y)[1] - TRAM_BRIDGE[1]) < 33


def tram_bank(a, u, v):
    """Fill, slopes and deck under one eight-metre length of raised track."""
    mid = add(u, add(v, u, -1), 0.5)
    h = mid[2] - H
    if h < 0.35:
        return
    dx, dy = norm((v[0] - u[0], v[1] - u[1]))
    angle = atan2(dy, dx)
    if on_bridge(*mid[:2]):
        strip('concrete', (*u[:2], u[2] - 0.12), (*v[:2], v[2] - 0.12), 4.1, 0.72, 0.03)
        for side in (-1, 1):
            p, q = [(x + side * 1.98 * dy, y - side * 1.98 * dx, z) for x, y, z in (u, v)]
            strip('rail', p, q, 0.08, 0.95, 0.03, 0.95)
        return
    strip('concrete', (*u[:2], u[2] - 0.14), (*v[:2], v[2] - 0.14), 4.4, h + 0.2, 0.05)
    lines = [(r, LineString([p[:2] for p in r['p']])) for r in roads if r['id'].startswith(('Dru', 'Mash'))]
    for side in (-1, 1):
        edge = (mid[0] + side * dy * 2.2, mid[1] - side * dx * 2.2)
        foot = (edge[0] + side * dy * 1.5 * h, edge[1] - side * dx * 1.5 * h)
        ray = LineString([edge, foot])
        if any(line.distance(ray) < r['width'] / 2 + 1.2 for r, line in lines):
            continue
        strip('grass', (*edge, mid[2] - 0.16), (*foot, H - 0.12), dist(u[:2], v[:2]) + 0.7, 0.4, 0.4)
    if any(abs(abs(project(*p[:2])[1] - TRAM_BRIDGE[1]) - 33) < 4 for p in (u, v)):
        block('concrete', *mid[:2], H + h / 2 - 0.4, 1.2, 4.6, h + 0.1, angle)


def lattice(a, x, y, height, base, tip, yaw):
    """Four-legged lattice mast with a lamp frame, as at the kart track."""
    c, s = cos(yaw), sin(yaw)

    def at(i, j, z):
        r = base + (tip - base) * z / height
        return x + r * (c * i - s * j), y + r * (s * i + c * j), H + z

    steps = 9
    for k in range(steps):
        z0, z1 = height * k / steps, height * (k + 1) / steps
        for (i, j), (m, n) in zip(
            ((1, 1), (1, -1), (-1, -1), (-1, 1)), ((1, -1), (-1, -1), (-1, 1), (1, 1))
        ):
            for p, q, w in [
                (at(i, j, z0), at(i, j, z1), 0.13),
                (at(i, j, z0), at(m, n, z1), 0.07),
                (at(m, n, z0), at(i, j, z1), 0.07),
                (at(i, j, z1), at(m, n, z1), 0.07),
            ]:
                bar(a, 'silver', p, q, w)
    block('pole', x, y, H + height / 2, 2 * tip, 2 * tip, height, yaw)
    for row in range(3):
        a.box('steel', x, y, H + height + 0.5 + row * 0.75, 0.3, 4.6, 0.12, yaw, True)
        for k in range(6):
            q = (k - 2.5) * 0.82
            a.box(
                'light',
                x - s * q + 0.28 * c,
                y + c * q + 0.28 * s,
                H + height + 0.78 + row * 0.75,
                0.26,
                0.6,
                0.5,
                yaw,
                True,
            )


def bar(a, tag, p, q, w):
    """Thin member drawn as two crossed double-sided strips."""
    d = norm(add(q, p, -1))
    side = norm((-d[1], d[0], 0.0)) if abs(d[2]) < 0.98 else (1.0, 0.0, 0.0)
    up = (d[1] * side[2] - d[2] * side[1], d[2] * side[0] - d[0] * side[2], d[0] * side[1] - d[1] * side[0])
    for axis in (side, up):
        b, c, e, f = add(p, axis, w / 2), add(q, axis, w / 2), add(p, axis, -w / 2), add(q, axis, -w / 2)
        a.quad(tag, b, c, e, f)
        a.quad(tag, e, f, b, c)


def kart(a, model, index):
    road = next(r for r in roads if r['id'] == 'Pob0')
    line = LineString(road['p'])
    middle = line.project(Point(invert(1300.0, KART)))
    half = (road['width'] + road['median']) / 2

    def at(along, out):
        p, q = line.interpolate(middle + along - 0.5), line.interpolate(middle + along + 0.5)
        u, v = norm((q.x - p.x, q.y - p.y))
        return ((p.x + q.x) / 2 + v * out, (p.y + q.y) / 2 - u * out), atan2(v, u)

    placed = 0
    for section in range(-3, 4):
        (x, y), yaw = at(section * 11.2, half + 19.0)
        c, s = cos(yaw), sin(yaw)
        if not index.free(x, y, H, 6.0, True):
            continue

        def spot(l, w, z):
            return x + c * l - s * w, y + s * l + c * w, H + z

        for step in range(6):
            w = 2.9 - step * 1.0
            z = 0.75 + step * 0.42
            a.box('concrete', *spot(0, w, z / 2), 10.9, 1.0, z, yaw)
            for k in range(18):
                l = (k - 8.5) * 0.6
                a.box('cobalt', *spot(l, w - 0.12, z + 0.09), 0.46, 0.42, 0.09, yaw, True)
                a.box('cobalt', *spot(l, w - 0.32, z + 0.3), 0.46, 0.07, 0.4, yaw, True)
        for l in (-5.4, 0, 5.4):
            bar(a, 'silver', spot(l, 3.5, 0), spot(l, 3.5, 1.9), 0.07)
        for z in (1.15, 1.85):
            bar(a, 'silver', spot(-5.4, 3.5, z), spot(5.4, 3.5, z), 0.06)
        block('concrete', *spot(0, 0.3, 1.25), 10.9, 6.2, 2.5, yaw)
        placed += 1
    masts = 0
    for along, out in ((-62, 22), (62, 22), (-62, 96), (62, 96)):
        (x, y), yaw = at(along, half + out)
        if index.free(x, y, H, 3.0, True):
            lattice(a, x, y, 24.0, 1.7, 0.75, yaw)
            index.placed.append((x, y, H))
            masts += 1
    model['kartTrack'] = dict(stands=placed, masts=masts)


def pipes(a, model, index):
    """Steel rack with two insulated mains over Mashinostroitelnaya, south of the pedestrian signal."""
    a0, b0 = 1893.0, 1973.0
    p, q = invert(a0, PIPES), invert(b0, PIPES)
    dx, dy = norm((q[0] - p[0], q[1] - p[1]))
    yaw = atan2(dy, dx)
    length = dist(p, q)

    def at(l, w, z):
        return p[0] + dx * l - dy * w, p[1] + dy * l + dx * w, H + z

    for w in (-0.85, 0.85):
        for z, tag in ((7.55, 'silver'), (7.55, 'alum')):
            for turn in range(8):
                t0, t1 = 2 * pi * turn / 8, 2 * pi * (turn + 1) / 8
                r = 0.52
                quad = [at(l, w + r * cos(t), z + r * sin(t)) for t in (t0, t1) for l in (0, length)]
                a.quad('silver' if turn % 2 else 'alum', *quad)
        for z in (6.55, 8.35):
            bar(
                a,
                'steel',
                at(0, 1.6 * (1 if w > 0 else -1), z),
                at(length, 1.6 * (1 if w > 0 else -1), z),
                0.2,
            )
    n = round(length / 3.2)
    for k in range(n):
        l, m = length * k / n, length * (k + 1) / n
        for w in (-1.6, 1.6):
            bar(a, 'steel', at(l, w, 6.55), at(m, w, 8.35) if k % 2 else at(l, w, 8.35), 0.11)
            bar(a, 'steel', at(l, w, 8.35), at(m, w, 6.55), 0.11)
        bar(a, 'steel', at(l, -1.6, 6.55), at(l, 1.6, 6.55), 0.12)
    # Legs stand on both verges and in the median.
    legs = 0
    for u in (1896.0, 1911.0, 1932.5, 1953.5, 1969.0):
        x, y = invert(u, PIPES)
        if not index.free(x, y, H, 0.9, True):
            continue
        l = dist(p, (x, y))
        for w in (-1.6, 1.6):
            bar(a, 'steel', at(l, w * 1.5, 0), at(l, w, 6.6), 0.26)
            block('pole', *at(l, w * 1.25, 3.2), 0.3, 0.3, 6.5, yaw)
        bar(a, 'steel', at(l, -2.4, 0.2), at(l, 1.6, 6.4), 0.12)
        bar(a, 'steel', at(l, 2.4, 0.2), at(l, -1.6, 6.4), 0.12)
        index.placed.append((x, y, H))
        legs += 1
    model['pipeRack'] = legs


def mosque(a, model):
    """Minaret and dome of the Nur-Ikhlas mosque by Chulman avenue. Shapes are simplified."""
    from architecture import roundhouse

    house = next(b for b in model['buildings'] if b['osm'] == '101290376')
    p = Polygon(house['outline'])
    x, y = p.representative_point().coords[0] if not p.contains(p.centroid) else p.centroid.coords[0]
    roof = H + house['height'] - 0.9
    roundhouse(a, x, y, 5.2, 16, roof - 0.2, roof + 2.2, 'white', 'white')
    for k in range(5):
        # Five shrinking rings read as a dome from the street.
        z0, z1 = roof + 2.2 + 3.4 * math.sin(k * pi / 10), roof + 2.2 + 3.4 * math.sin((k + 1) * pi / 10)
        r0, r1 = 4.9 * math.cos(k * pi / 10), 4.9 * math.cos((k + 1) * pi / 10)
        roundhouse(a, x, y, r0, 16, z0, z1, 'turquoise', 'turquoise', topwidth=max(r1, 0.05))
    corner = min(p.exterior.coords, key=lambda q: project(*q)[0])
    d = norm((x - corner[0], y - corner[1]))
    mx, my = corner[0] + d[0] * 2.4, corner[1] + d[1] * 2.4
    roundhouse(a, mx, my, 1.7, 10, H - 0.2, roof + 9.0, 'white', 'white', topwidth=1.35)
    roundhouse(a, mx, my, 2.1, 10, roof + 9.0, roof + 9.7, 'ivory', 'ivory')
    roundhouse(a, mx, my, 1.15, 10, roof + 9.7, roof + 13.2, 'white', 'white')
    roundhouse(a, mx, my, 1.45, 10, roof + 13.2, roof + 18.4, 'turquoise', 'turquoise', topwidth=0.06)
    block('pole', mx, my, roof + 6.0, 1.6, 1.6, 12.0)


def build(a, model, index):
    mosque(a, model)
    kart(a, model, index)
    pipes(a, model, index)
    print('Landmarks', model['kartTrack'], 'pipe legs', model['pipeRack'])
