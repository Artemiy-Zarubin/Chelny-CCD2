"""Small things a real street is full of: hatches, grates, billboards, waste containers, kiosks and yard lamps.

The posters are drawn here. Positions are chosen by rules, they are not surveyed.
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from shapely import STRtree
import numpy as np
from random import Random

from scene import *
from fonts import BLACK, BOLD
from frontsigns import uvtag
from streetscape import envelope

SIZE = 2048
POSTERS = (
    ('НАБЕРЕЖНЫЕ ЧЕЛНЫ', 'город на Каме', 'river'),
    ('ПРИСТЕГНИСЬ', 'дома ждут', 'road'),
    ('САБАНТУЙ', 'майдан ждёт гостей', 'meadow'),
    ('УСТУПИ ДОРОГУ', 'впереди люди', 'zebra'),
    ('БЕРЕГИ КАМУ', 'увези мусор с собой', 'river'),
    ('АВТОГОРОД', 'здесь делают грузовики', 'road'),
)
HATCH, GRATE, PATCH, STAIN = range(4)


def poster(title, line, scene, seed):
    rng = np.random.default_rng(seed)
    w, h = 1024, 512
    skies = {
        'river': ((36, 92, 150), (246, 196, 140)),
        'road': ((28, 44, 78), (232, 126, 72)),
        'meadow': ((72, 150, 214), (214, 236, 246)),
        'zebra': ((24, 66, 120), (150, 196, 226)),
    }
    top, low = (np.array(c, dtype=np.float32) for c in skies[scene])
    mix = np.linspace(0, 1, h)[:, None, None] ** 1.3
    image = Image.fromarray(np.broadcast_to(top * (1 - mix) + low * mix, (h, w, 3)).astype(np.uint8))
    d = ImageDraw.Draw(image)
    if scene in ('river', 'road'):
        d.ellipse((700, 150, 860, 310), fill=(255, 232, 178))
        x = 0
        while x < w:
            wide, tall = int(rng.integers(36, 92)), int(rng.integers(40, 150))
            d.rectangle((x, 330 - tall, x + wide, 340), fill=(38, 54, 82))
            for i in range(x + 6, x + wide - 6, 11):
                for j in range(338 - tall, 328, 14):
                    if rng.random() < 0.42:
                        d.rectangle((i, j, i + 4, j + 6), fill=(255, 214, 132))
            x += wide + int(rng.integers(0, 14))
    if scene == 'river':
        d.rectangle((0, 336, w, h), fill=(30, 74, 118))
        for _ in range(240):
            x, y, n = int(rng.integers(0, w)), int(rng.integers(342, h)), int(rng.integers(14, 90))
            d.line(
                [x, y, x + n, y], fill=tuple(int(v) for v in rng.integers((60, 110, 150), (240, 210, 190)))
            )
    if scene in ('road', 'zebra'):
        d.polygon([(0, h), (430, 336), (594, 336), (w, h)], fill=(52, 55, 62))
        for k in range(5):
            a, b = (k / 5) ** 1.8, ((k + 0.5) / 5) ** 1.8
            y, z = 336 + a * 176, 336 + b * 176
            d.polygon(
                [(512 - 2 - 9 * a, y), (512 + 2 + 9 * a, y), (512 + 12 * b, z), (512 - 12 * b, z)], 'white'
            )
    if scene == 'zebra':
        for k in range(9):
            d.polygon(
                [(60 + k * 104, h), (124 + k * 104, h), (150 + k * 88, 440), (96 + k * 88, 440)], '#f2f2ec'
            )
        d.ellipse((490, 236, 534, 280), fill='#f7c843')
        d.polygon(
            [
                (476, 286),
                (548, 286),
                (566, 380),
                (540, 440),
                (520, 440),
                (512, 384),
                (500, 440),
                (478, 440),
            ],
            '#f7c843',
        )
    if scene == 'meadow':
        for k, c in enumerate(((112, 168, 78), (84, 146, 62), (62, 122, 52))):
            y = 300 + 56 * k
            points = [(x, y + 26 * sin(x / 150 + 2 * k)) for x in range(0, w + 32, 32)]
            d.polygon([(0, h), *points, (w, h)], fill=c)
        for k, c in enumerate(('#d8332c', '#ffffff', '#1f9a4c', '#f4bf2c', '#2a6fb8', '#d8332c')):
            x = 90 + 160 * k
            d.line([x, 180, x, 400], fill='#6a5140', width=6)
            d.polygon([(x, 184), (x + 96, 204), (x, 236)], fill=c)
    image = image.filter(ImageFilter.GaussianBlur(0.7))
    d = ImageDraw.Draw(image)
    size = 96
    while d.textlength(title, font=ImageFont.truetype(BLACK, size)) > 930:
        size -= 2
    d.text(
        (48, 40),
        title,
        font=ImageFont.truetype(BLACK, size),
        fill='white',
        stroke_width=3,
        stroke_fill='#14283f',
    )
    d.text(
        (52, 52 + size * 1.12),
        line,
        font=ImageFont.truetype(BOLD, 50),
        fill='#ffe9b8',
        stroke_width=2,
        stroke_fill='#14283f',
    )
    return image


def ironwork(kind, seed):
    """Cast iron and road spots: colour and height drawings."""
    rng = np.random.default_rng(seed)
    n = 512
    grain = rng.normal(0, 5, (n, n))
    level = Image.new('L', (n, n), 128)
    d = ImageDraw.Draw(level)
    tone = np.full((n, n), 92.0)
    if kind == HATCH:
        d.ellipse((14, 14, 498, 498), fill=150)
        d.ellipse((44, 44, 468, 468), fill=96)
        d.ellipse((52, 52, 460, 460), fill=140)
        for x in range(60, 460, 40):
            for y in range(60, 460, 40):
                if hypot(x + 14 - 256, y + 14 - 256) < 188:
                    d.rectangle((x, y, x + 26, y + 26), fill=178)
        for x in (120, 392):
            d.ellipse((x - 16, 240, x + 16, 272), fill=70)
        yy, xx = np.mgrid[:n, :n]
        tone = np.where(np.hypot(xx - 256, yy - 256) < 242, 74.0, 90.0)
    elif kind == GRATE:
        d.rectangle((40, 14, 472, 498), fill=152)
        for y in range(46, 460, 46):
            d.rectangle((70, y, 442, y + 24), fill=20)
        tone[14:498, 40:472] = 70.0
    height = np.asarray(level).astype(np.float32)
    if kind in (HATCH, GRATE):
        rgb = np.stack([tone + 0.32 * (height - 128) + grain + v for v in (3, 0, -3)], -1)
        return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)), level
    dark = 62 if kind == PATCH else 74
    rgb = np.stack([dark + 1.6 * grain + v for v in (1, 0, -1)], -1)
    if kind == PATCH:
        for k in range(10):
            rgb[k : n - k, [k, n - 1 - k]] = rgb[[k, n - 1 - k], k : n - k] = 40
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)), level


def design():
    from flats import Sheet

    sheet = Sheet()
    for i, (title, line, scene) in enumerate(POSTERS):
        image = poster(title, line, scene, 700 + i)
        at = i % 2 * 1024, i // 2 * 512
        sheet.color.paste(image, at)
        sheet.rough.paste(120, (*at, at[0] + 1024, at[1] + 512))
        sheet.night.paste(image.point(lambda v: v * 5 // 8), at)
    for kind in range(4):
        image, level = ironwork(kind, 40 + kind)
        at = kind * 512, 1536
        sheet.color.paste(image, at)
        sheet.height.paste(level, at)
        sheet.rough.paste(150 if kind < 2 else 225, (*at, at[0] + 512, 2048))
    sheet.save('Decor')


def cell(l, t, r, b):
    e = 3 / SIZE
    return uvtag('@decor', l / SIZE + e, t / SIZE + e, r / SIZE - e, b / SIZE - e)


def spot(kind):
    return cell(kind * 512 + 6, 1542, kind * 512 + 506, 2042)


def advert(number):
    x, y = number % 2 * 1024, number // 2 * 512
    return cell(x, y, x + 1024, y + 512)


def ironworks(a, index):
    """Hatches stand in the lanes, grates along the kerb, patches where the pipes were repaired."""
    rng = Random(8841)
    count = [0, 0, 0, 0]
    for r in roads:
        if r['kind'] in ('turn', 'ring', 'access') or r.get('bridge'):
            continue
        line = index.lines[roads.index(r)]
        half = envelope(r) / 2
        for kind, first, gap in ((HATCH, 24, 62), (GRATE, 38, 74), (PATCH, 60, 170)):
            s = first + rng.uniform(0, 20)
            while s < line.length - 22:
                if kind == GRATE:
                    over = half - 0.42
                else:
                    lane = r['width'] / max(1, r['n'])
                    over = (rng.randrange(r['n']) - (r['n'] - 1) / 2) * lane + rng.choice((-0.8, 0.0, 0.8))
                p, yaw = index.sample(r, s, False, over)
                size = {HATCH: (0.78, 0.78), GRATE: (0.44, 0.62), PATCH: (rng.uniform(1.3, 3.4), 1.25)}[
                    kind
                ]
                # The deck keeps its slope along the axis, so the small quad follows two sampled points.
                q, _ = index.sample(r, min(line.length, s + 0.5), False, over)
                slope = (q[2] - p[2]) / 0.5
                c, t = cos(yaw), sin(yaw)
                w, l = size[0] / 2, size[1] / 2
                corner = [
                    (p[0] + x * c - y * t, p[1] + x * t + y * c, p[2] + 0.017 + x * slope)
                    for x, y in ((-w, -l), (w, -l), (-w, l), (w, l))
                ]
                a.quad(spot(kind), *corner)
                count[kind] += 1
                s += gap * rng.uniform(0.75, 1.35)
    return count


def billboards(a, index, houses, busy):
    rng = Random(9021)
    placed = []
    # Ramps, bridges and their retaining walls are no place for a post.
    ramps = STRtree([Point(p[:2]) for r in roads for p in r['p'] if abs(p[2] - H) > 0.35])
    for r in roads:
        if r['kind'] not in ('belt', 'avenue') or not r['one']:
            continue
        line = index.lines[roads.index(r)]
        for s in range(140, int(line.length) - 120, 70):
            p, yaw = index.sample(r, s, False, envelope(r) / 2 + rng.uniform(6.2, 7.4))
            x, y = p[:2]
            here = Point(x, y)
            if any(dist((x, y), q) < 380 for q in placed) or len(
                ramps.query(here, predicate='dwithin', distance=36)
            ):
                continue
            if not index.free(x, y, H, 3.3) or len(houses.query(here, predicate='dwithin', distance=9)):
                continue
            if len(busy.query(here, predicate='dwithin', distance=3.4)) or not world_clip(30).contains(
                here
            ):
                continue
            placed.append((x, y))
            face = yaw + 0.14
            c, t = cos(face), sin(face)

            def at(depth, side):
                return x + depth * c + side * t, y + depth * t - side * c

            a.anchor = (x, y)
            a.box('steel', x, y, H + 2.3, 0.42, 0.42, 5.2, face)
            a.box('concrete', x, y, H + 0.12, 1.3, 1.3, 0.42, face)
            a.box('coal', x, y, H + 6.4, 0.34, 6.2, 3.2, face, True)
            for sign in (-1, 1):
                k = rng.randrange(len(POSTERS))
                u, v = at(0.185 * sign, 3.0 * -sign), at(0.185 * sign, 3.0 * sign)
                if sign < 0:
                    a.panel(advert(k), v, u, H + 4.9, H + 7.9)
                else:
                    a.panel(advert((k + 3) % len(POSTERS)), v, u, H + 4.9, H + 7.9)
                for side in (-2, 0, 2):
                    q = at(0.75 * sign, side)
                    a.box('slate', *q, H + 4.72, 0.62, 0.07, 0.07, face)
                    a.box('silver', *at(1.04 * sign, side), H + 4.8, 0.2, 0.34, 0.12, face, True)
            a.anchor = None
            block('pole', x, y, H + 2.2, 0.36, 0.36, 5.0, face)
    return len(placed)


def yards(a, model, index, homes, busy, paved):
    """Containers behind the houses and lamps along the yard paths."""
    rng = Random(9477)
    houses = STRtree(homes)
    tall = [Polygon(b['outline']) for b in model['buildings'] if b['floors'] >= 5 and len(b['outline']) > 3]
    blocks = STRtree(tall)
    ground = STRtree(paved)
    taken, lamps, sites = [], 0, 0

    def clear(shape, margin):
        return (
            not index.exclusion.intersects(shape)
            and not len(ground.query(shape, predicate='intersects'))
            and not len(houses.query(shape, predicate='dwithin', distance=margin))
            and not len(busy.query(shape, predicate='dwithin', distance=1.3))
            and all(q.distance(shape) > 0.5 for q in taken)
        )

    for _, path, car in model['paths']:
        line = LineString([p[:2] for p in path])
        if line.length < 14:
            continue
        s = rng.uniform(4, 16)
        while s < line.length - 3:
            p, q = line.interpolate(s - 0.4), line.interpolate(s + 0.4)
            u, v = norm((q.x - p.x, q.y - p.y))
            m = line.interpolate(s)
            step = 34.0 if car else 27.0
            if not len(blocks.query(m, predicate='dwithin', distance=60)):
                s += step
                continue
            side = rng.choice((-1, 1))
            if (
                car
                and sites < 170
                and all(dist((m.x, m.y), t) > 165 for t in model.setdefault('waste', []))
            ):
                x, y = m.x + side * v * 5.4, m.y - side * u * 5.4
                yaw = atan2(v, u)
                pad = Polygon(
                    [
                        (x + i * u - j * v, y + i * v + j * u)
                        for i, j in ((-3.5, -1.7), (3.5, -1.7), (3.5, 1.7), (-3.5, 1.7))
                    ]
                )
                if clear(pad, 6.0):
                    taken.append(pad)
                    model['waste'].append((m.x, m.y))
                    sites += 1
                    a.anchor = (x, y)
                    a.box('concrete', x, y, H - 0.03, 7.0, 3.4, 0.14, yaw)
                    for i in (-2.1, 0.0, 2.1):
                        block('skip', x + i * u, y + i * v, H + 0.79, 1.45, 1.17, 1.49, yaw)
                    far = side
                    for i, j, w, l in (
                        (0, -1.66 * far, 7.0, 0.06),
                        (-3.47, 0, 0.06, 3.3),
                        (3.47, 0, 0.06, 3.3),
                    ):
                        a.box('fir', x + i * u - j * v, y + i * v + j * u, H + 0.95, w, l, 1.7, yaw)
                    a.anchor = None
                    s += step
                    continue
            if not car or rng.random() < 0.6:
                reach = 3.5 if car else 1.75
                x, y = m.x + side * v * reach, m.y - side * u * reach
                post = Point(x, y).buffer(0.3)
                if lamps < 1500 and clear(post, 2.2):
                    taken.append(post)
                    lamps += 1
                    block('yardlamp', x, y, H - 0.06 + 2.75, 0.49, 0.51, 5.51, atan2(v, u))
            s += step
    return sites, lamps


def kiosks(a, model, index, homes, busy):
    """A food kiosk by every third stop with free ground around."""
    houses = STRtree(homes)
    feet = STRtree([LineString([p[:2] for p in r['p']]) for r in model['walks']])
    count = 0
    for i, b in enumerate([b for b in boxes if b[0] == 'stop']):
        if i % 3:
            continue
        x, y, yaw = b[1], b[2], b[7]
        for along in (8.5, -8.5, 11.5, -11.5):
            q = Point(x + along * cos(yaw), y + along * sin(yaw))
            if (
                index.free(q.x, q.y, H, 1.9)
                and not len(houses.query(q, predicate='dwithin', distance=4))
                and not len(busy.query(q, predicate='dwithin', distance=2.4))
                and not len(feet.query(q, predicate='dwithin', distance=2.7))
            ):
                block('kiosk' + str(count % 2 + 1), q.x, q.y, H - 0.02 + 1.23, 2.13, 1.12, 2.46, yaw)
                block('concrete', q.x, q.y, H - 0.1, 2.9, 2.0, 0.2, yaw)
                count += 1
                break
    return count


def build(a, model, index, homes):
    from carpet import flat_rect

    skip = {'asphalt', 'grass', 'local', 'walk', 'subbase', 'house', 'parking', 'return'}
    busy = STRtree([flat_rect(b) for b in boxes if b[0] not in skip])
    paved = [
        LineString([p[:2] for p in path]).buffer(3.2 if car else 1.25) for _, path, car in model['paths']
    ]
    paved += [LineString([p[:2] for p in r['p']]).buffer(1.9) for r in model['walks']]
    paved += [Point(q['x'], q['y']).buffer(3.1) for q in model['staticCars'] + model['yardCars']]
    iron = ironworks(a, index)
    boards = billboards(a, index, STRtree(homes), busy)
    sites, lamps = yards(a, model, index, homes, busy, paved)
    stands = kiosks(a, model, index, homes, busy)
    model['decor'] = dict(
        hatches=iron[HATCH],
        grates=iron[GRATE],
        patches=iron[PATCH],
        billboards=boards,
        waste=sites,
        lamps=lamps,
        kiosks=stands,
    )
    print('Decor', model['decor'])
