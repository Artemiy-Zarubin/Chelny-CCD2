"""The land beyond the edge of the map and the woods: Kama, forest, districts and plants from OSM.

Nothing here can be driven on. Before this module the ground simply ended in the sky.
"""

from functools import lru_cache
from math import floor
from pathlib import Path
from random import Random
import json

import numpy as np
from shapely import STRtree, contains_xy, prepare

from finishes import corners
from relief import lifts
from scene import *

LAND = json.loads(Path('data/surroundings.json').read_text('utf8'))
LEFT, RIGHT, NEAR, FAR = LAND['margins']
KAMA = -64.0
STEP = 80.0
CROWN = 12.0
SIZE = 2048


def shapes(rings):
    return [Polygon(q[0], q[1:]).buffer(0) for q in rings]


@lru_cache(None)
def woods():
    return unary_union(shapes(LAND['woods'])).buffer(0)


@lru_cache(None)
def rivers():
    """Only the water beyond the edge, ponds inside the city belong to other modules."""
    return unary_union(shapes(LAND['water'])).difference(world_clip(-1)).buffer(0)


def turn(u, v):
    """Arrays from the axes of the map to local metres."""
    u, v = np.asarray(u, dtype=np.float64) + ASIDE, np.asarray(v, dtype=np.float64) + REDUCE
    return cos(ROT) * u + sin(ROT) * v, -sin(ROT) * u + cos(ROT) * v


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


@lru_cache(None)
def soil():
    """Ground heights on a regular grid. Outside the map the ground falls to the river."""
    us = np.arange(-W - LEFT, W + RIGHT + STEP, STEP)
    vs = np.arange(-L - NEAR, L + FAR + STEP, STEP)
    u, v = np.meshgrid(us, vs)
    x, y = turn(np.clip(u, -W, W), np.clip(v, -L, L))
    base = lifts(x, y)
    x, y = turn(u, v)
    import shapely

    far = shapely.distance(rivers(), shapely.points(x, y))
    out = np.hypot(np.maximum(0, abs(u) - W), np.maximum(0, abs(v) - L))
    keep = np.maximum(smooth(far / 420), 1 - smooth(out / 150))
    return us, vs, KAMA - 1.5 + (base - KAMA + 1.5) * keep


def ground(x, y):
    """Height of the land for any point, in and out of the map."""
    x, y = np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64)
    u = cos(ROT) * x - sin(ROT) * y - ASIDE
    v = sin(ROT) * x + cos(ROT) * y - REDUCE
    us, vs, z = soil()
    i = np.clip(((u - us[0]) / STEP).astype(int), 0, len(us) - 2)
    j = np.clip(((v - vs[0]) / STEP).astype(int), 0, len(vs) - 2)
    p, q = (u - us[i]) / STEP, (v - vs[j]) / STEP
    outer = (z[j, i] * (1 - p) + z[j, i + 1] * p) * (1 - q) + (
        z[j + 1, i] * (1 - p) + z[j + 1, i + 1] * p
    ) * q
    return np.where((abs(u) < W) & (abs(v) < L), lifts(x, y), outer)


def meadows(a):
    us, vs, z = soil()
    river = rivers()
    prepare(river)
    # The first cells start exactly at the edge of the map.
    us = np.unique(np.concatenate([us[(us < -W - 5) | (us > W + 5)], [-W, W], us[abs(us) < W - 5]]))
    vs = np.unique(np.concatenate([vs[(vs < -L - 5) | (vs > L + 5)], [-L, L], vs[abs(vs) < L - 5]]))
    u, v = np.meshgrid(us, vs)
    x, y = turn(u, v)
    # A whisker outside, so that the seam takes the outer surface.
    ux, uy = turn(np.where(abs(u) >= W, u * 1.00001, u), np.where(abs(v) >= L, v * 1.00001, v))
    z = ground(ux, uy)
    count = 0
    for j in range(len(vs) - 1):
        for i in range(len(us) - 1):
            mu, mv = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
            if abs(mu) < W and abs(mv) < L:
                continue
            corner = [(j, i), (j, i + 1), (j + 1, i), (j + 1, i + 1)]
            points = [(float(x[k]), float(y[k]), H - 0.16 + float(z[k])) for k in corner]
            if all(contains_xy(river, p[0], p[1]) for p in points) and max(p[2] for p in points) < H + KAMA:
                continue
            a.quad('@turf', *points)
            count += 1
    return count


def kama(a):
    from architecture import polygon

    count = 0
    for i in range(int((LEFT + RIGHT + 2 * W) // 170) + 1):
        for j in range(int((NEAR + FAR + 2 * L) // 170) + 1):
            u, v = -W - LEFT + 170 * i, -L - NEAR + 170 * j
            x, y = turn([u, u + 170, u + 170, u], [v, v, v + 170, v + 170])
            tile = Polygon(list(zip(x.tolist(), y.tolist()))).intersection(rivers())
            for part in getattr(tile, 'geoms', [tile]):
                if part.geom_type == 'Polygon' and part.area > 25:
                    polygon(a, '@river', part, H + KAMA - 0.4)
                    count += 1
    return count


def crown(i, j):
    """Height of the treetops in one grid node: gentle hills and separate crowns."""
    own = Random(i * 92821 + j * 68917).random()
    hill = sin(i * 0.21 + 1.3 * sin(j * 0.13)) + sin(j * 0.17 + 0.8 * cos(i * 0.11))
    return 11.5 + 1.5 * hill + 5.5 * (own - 0.5)


def canopy(a, area, step=CROWN):
    """Closed treetops of a dense wood with walls at its edge."""
    prepare(area)
    x0, y0, x1, y1 = area.bounds
    i = np.arange(floor(x0 / step), ceil(x1 / step) + 1)
    j = np.arange(floor(y0 / step), ceil(y1 / step) + 1)
    if not len(i) or not len(j):
        return 0
    gi, gj = np.meshgrid(i, j)
    inside = contains_xy(area, (gi + 0.5) * step, (gj + 0.5) * step)
    cells = {(int(p), int(q)) for p, q in zip(gi[inside], gj[inside])}
    if not cells:
        return 0
    nodes = sorted({(p + s, q + t) for p, q in cells for s in (0, 1) for t in (0, 1)})
    # Nodes leave the grid a little, otherwise the edge of the wood looks like stairs.
    shift = {n: Random(n[0] * 7127 + n[1] * 104651) for n in nodes}
    at = {
        n: ((n[0] + r.uniform(-0.27, 0.27)) * step, (n[1] + r.uniform(-0.27, 0.27)) * step)
        for n, r in shift.items()
    }
    level = ground([at[n][0] for n in nodes], [at[n][1] for n in nodes])
    foot = {n: H + float(z) - 0.4 for n, z in zip(nodes, level)}
    top = {n: (*at[n], foot[n] + crown(*n)) for n in nodes}
    for p, q in cells:
        a.quad('@forest', top[p, q], top[p + 1, q], top[p, q + 1], top[p + 1, q + 1])
        for (s, t), (n, m) in {
            (0, -1): ((p, q), (p + 1, q)),
            (1, 0): ((p + 1, q), (p + 1, q + 1)),
            (0, 1): ((p + 1, q + 1), (p, q + 1)),
            (-1, 0): ((p, q + 1), (p, q)),
        }.items():
            if (p + s, q + t) not in cells:
                wall = (*at[n], foot[n]), (*at[m], foot[m]), top[n], top[m]
                a.quad(('@forest', corners('@forest', None, False, wall)), *wall)
    return len(cells)


def thickets(index, houses, paved):
    """The parts of the city woods where nobody walks and closed treetops are enough."""
    city = woods().intersection(world_clip(4))
    wide = unary_union([p for p in getattr(city, 'geoms', [city]) if p.area > 5200])
    near = STRtree([*houses, *paved])
    taken = [near.geometries[k] for k in near.query(wide, predicate='intersects')]
    core = wide.difference(index.exclusion.buffer(34, quad_segs=2)).buffer(-9)
    if taken:
        core = core.difference(unary_union([g.buffer(9, quad_segs=1) for g in taken]))
    return unary_union([p for p in getattr(core, 'geoms', [core]) if p.area > 900])


def plant(model, index, tree, houses, paved):
    """Real trees of the game at the edges of the woods and in small groves."""
    core = thickets(index, houses, paved)
    model['thickets'] = [list(p.exterior.coords) for p in getattr(core, 'geoms', [core]) if p.area > 0]
    city = woods().intersection(world_clip(9)).difference(core.buffer(-3))
    spots = []
    rng = Random(3307)
    for p in getattr(city, 'geoms', [city]):
        x0, y0, x1, y1 = p.bounds
        x, y = np.meshgrid(np.arange(x0, x1 + 9, 9.0), np.arange(y0, y1 + 9, 9.0))
        jitter = np.random.default_rng(int(p.area)).uniform(-2.6, 2.6, (2, *x.shape))
        x, y = x + jitter[0], y + jitter[1]
        inside = contains_xy(p, x, y)
        spots += zip(x[inside].tolist(), y[inside].tolist())
    rng.shuffle(spots)
    done = 0
    for x, y in spots:
        if done >= 3600:
            break
        done += bool(tree(x, y, rng.uniform(0.85, 1.25), rng.random() < 0.3))
    model['woodTrees'] = done
    return done


def facade(a, p, q, z, floors, group):
    """Two floors and up to eight rooms per face, taken from the sheet with window drawings."""
    length = dist(p, q)
    rooms = max(1, round(length / 3.1))
    n = 0
    while n < rooms:
        m = min(8, rooms - n)
        u, v = add(p, add(q, p, -1), n / rooms), add(p, add(q, p, -1), (n + m) / rooms)
        for f in range(0, floors, 2):
            rows = min(2, floors - f)
            top, low = (group * 2) / 8 + 0.0022, (group * 2 + rows) / 8 - 0.0022
            l, r = 0.0022, m / 8 - 0.0022
            tag = ('@flats', ((l, low), (r, low), (l, top), (r, top)))
            a.panel(tag, u[:2], v[:2], z + f * 3.04, z + (f + rows) * 3.04)
        n += m


def districts(a):
    from architecture import polygon

    rng = Random(5521)
    count = Counter()
    for kind, floors, ring in LAND['blocks']:
        p = Polygon(ring).buffer(0)
        if p.geom_type != 'Polygon' or p.area < 60:
            continue
        p = Polygon(p.exterior.coords[::-1]) if not p.exterior.is_ccw else p
        points = list(p.exterior.coords)
        z = H + float(ground([p.centroid.x], [p.centroid.y])[0])
        count[kind] += 1
        group = rng.randrange(4)
        if kind == 'plant':
            tall = max(9.0, min(26.0, floors * 3.8 + p.area**0.5 / 22))
            for u, v in segments(points):
                if dist(u, v) < 0.4:
                    continue
                a.panel('@sheet' if group % 2 else '@pale', u, v, z - 2, z + tall)
                if dist(u, v) > 14:
                    s = norm((v[0] - u[0], v[1] - u[1]))
                    off = 0.12 * s[1], -0.12 * s[0]
                    g, h = (
                        (u[0] + s[0] * 3 + off[0], u[1] + s[1] * 3 + off[1]),
                        (
                            v[0] - s[0] * 3 + off[0],
                            v[1] - s[1] * 3 + off[1],
                        ),
                    )
                    a.panel('glaze', g, h, z + tall * 0.55, z + tall * 0.55 + 2.4)
            polygon(a, 'storm', p, z + tall)
            continue
        floors = max(1, min(25, floors))
        for u, v in segments(points):
            if dist(u, v) > 0.6:
                facade(a, u, v, z, floors, group)
                a.panel('@plinth', u, v, z - 3.5, z)
        tall = z + floors * 3.04
        if p.area < 190 and floors <= 3:
            c = (p.centroid.x, p.centroid.y, tall + 2.7)
            tag = rng.choice(('wine', 'clay', 'steel', 'moss', 'cedar2', 'pacific'))
            for u, v in segments(points):
                if dist(u, v) > 0.1:
                    a.quad(tag, (*u[:2], tall), (*v[:2], tall), c, c)
        else:
            polygon(a, 'storm', p, tall)
    return dict(count)


def build(a, model):
    a.anchor = 'raw'
    outer = woods().difference(world_clip(-6)).buffer(-4)
    inner = [Polygon(p) for p in model.get('thickets', ())]
    model['horizon'] = dict(
        ground=meadows(a),
        water=kama(a),
        forest=sum(canopy(a, p, 16.0) for p in getattr(outer, 'geoms', [outer]) if p.area > 500),
        woods=sum(canopy(a, p) for p in inner),
        blocks=districts(a),
    )
    a.anchor = None
    print('Horizon', model['horizon'], 'trees', model.get('woodTrees'))


def waves(rng, count, low, high):
    """Seamless ripples: a sum of plane waves that fit the tile a whole number of times."""
    y, x = np.mgrid[:SIZE, :SIZE].astype(np.float32) / SIZE * 2 * np.pi
    total = np.zeros((SIZE, SIZE), np.float32)
    for _ in range(count):
        k = rng.integers(low, high)
        t = rng.normal(0.5, 0.55)
        total += np.sin(round(k * np.cos(t)) * x + round(k * np.sin(t)) * y + rng.uniform(0, 6.28)) / k**0.8
    return total / total.std()


def design(used):
    """Treetops and water. Both are drawn by code."""
    from PIL import Image, ImageDraw, ImageFilter

    from flats import Sheet

    if '@river' in used:
        rng = np.random.default_rng(53)
        ripple = waves(rng, 26, 5, 60)
        sheet = Sheet()
        tone = 1 + 0.07 * waves(rng, 6, 1, 4)[..., None] + 0.025 * ripple[..., None]
        color = np.clip(np.array([44, 66, 72]) * tone, 0, 255).astype(np.uint8)
        sheet.color = Image.fromarray(color)
        sheet.height = Image.fromarray(np.clip(128 + 26 * ripple, 0, 255).astype(np.uint8))
        sheet.rough = Image.new('L', (SIZE, SIZE), 26)
        sheet.save('River')
    if '@forest' in used:
        rng = Random(1787)
        sheet = Sheet()
        sheet.rough = Image.new('L', (SIZE, SIZE), 236)
        sheet.color = Image.new('RGB', (SIZE, SIZE), '#1d2a17')
        sheet.height = Image.new('L', (SIZE, SIZE), 40)
        paint, relief = ImageDraw.Draw(sheet.color), ImageDraw.Draw(sheet.height)
        crowns = [(rng.random(), rng.random() * SIZE, rng.random() * SIZE) for _ in range(620)]
        for depth, x, y in sorted(crowns):
            radius = rng.uniform(46, 92)
            base = rng.choice([(62, 84, 40), (52, 76, 38), (74, 92, 44), (40, 62, 36), (84, 98, 52)])
            for _ in range(70):
                t, r = rng.uniform(0, 6.283), radius * rng.random() ** 0.6
                px, py = x + r * cos(t), y + r * sin(t)
                leaf = rng.uniform(5, 15)
                light = 0.62 + 0.34 * depth - 0.34 * (py - y) / radius + rng.uniform(-0.1, 0.1)
                shade = tuple(int(max(0, min(255, c * light * 1.15))) for c in base)
                level = int(max(0, min(255, 60 + 95 * depth + 70 * (1 - r / radius))))
                for ox in (-SIZE, 0, SIZE):
                    for oy in (-SIZE, 0, SIZE):
                        box = (px + ox - leaf, py + oy - leaf, px + ox + leaf, py + oy + leaf)
                        if box[2] > 0 and box[0] < SIZE and box[3] > 0 and box[1] < SIZE:
                            paint.ellipse(box, fill=shade)
                            relief.ellipse(box, fill=level)
        grain = np.random.default_rng(9).normal(0, 7, (SIZE, SIZE, 1))
        color = np.asarray(sheet.color.filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32) + grain
        sheet.color = Image.fromarray(np.clip(color, 0, 255).astype(np.uint8))
        sheet.save('Forest')
