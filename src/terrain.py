"""One arc-second source heights. Grade-separated roads need their own deck heights."""

import gzip, struct, math, statistics, json
from functools import lru_cache
from pathlib import Path
from math import floor, cos, sin

CACHE = Path('data/elevation.json')
GRID = 3600
ROTATION = 0.28
CENTER = (52.408 + 1.2233221249018023 / 62815, 55.7415 - 1.347214000119088 / 111340)


def make_grid():
    raw = gzip.decompress(Path('work/osm/N55E052.hgt.gz').read_bytes())
    assert len(raw) == (GRID + 1) ** 2 * 2
    x0 = round((CENTER[0] - 52) * GRID) - 92
    y0 = round((56 - CENTER[1]) * GRID) - 54
    rows = [list(struct.unpack_from('>185h', raw, 2 * ((GRID + 1) * j + x0))) for j in range(y0, y0 + 109)]
    assert min(map(min, rows)) > 20 and max(map(max, rows)) < 340
    cache = dict(
        source='Mapzen Terrain Tiles, Skadi N55E052. SRTM terrain data courtesy of USGS.',
        url='https://s3.amazonaws.com/elevation-tiles-prod/skadi/N55/N55E052.hgt.gz',
        attribution='https://github.com/tilezen/joerd/blob/master/docs/attribution.md',
        x0=x0,
        y0=y0,
        samples=rows,
    )
    CACHE.write_text(json.dumps(cache, separators=(',', ':')), 'utf8')
    return cache


grid = json.loads(CACHE.read_text('utf8')) if CACHE.exists() else make_grid()


def dem(x, y):
    lon = CENTER[0] + (x * cos(ROTATION) + y * sin(ROTATION)) / 62815
    lat = CENTER[1] + (y * cos(ROTATION) - x * sin(ROTATION)) / 111340
    c = (lon - 52) * GRID - grid['x0']
    r = (56 - lat) * GRID - grid['y0']
    j, i = floor(r), floor(c)
    assert 0 <= j < len(grid['samples']) - 1 and 0 <= i < len(grid['samples'][0]) - 1
    fx, fy = c - i, r - j
    row, nextrow = grid['samples'][j : j + 2]
    return (row[i] * (1 - fx) + row[i + 1] * fx) * (1 - fy) + (
        nextrow[i] * (1 - fx) + nextrow[i + 1] * fx
    ) * fy


@lru_cache(maxsize=16384)
def surface(x, y):
    return statistics.median(dem(x + i, y + j) for i in (-22, 0, 22) for j in (-22, 0, 22))


def fit():
    bottom = statistics.median(dem(x, y) for x in range(-60, 61, 10) for y in (-7, 0, 7))
    central = statistics.median(
        surface(x, y) for x in (-30, 0, 30) for y in (-200, -150, -100, 100, 150, 200)
    )
    span = 7.2
    result = {}
    for side in (-1, 1):
        p = [statistics.median(dem(side * x, y) for y in (-12, 0, 12)) for x in range(60, 201, 10)]
        approach = statistics.median(dem(side * x, y) for x in range(215, 351, 15) for y in (-10, 0, 10))
        delta = max(1.0, approach - bottom)
        smooth = [
            sum(p[max(0, min(i + j, 14))] * w for j, w in zip(range(-2, 3), (1, 2, 3, 2, 1))) / 9
            for i in range(15)
        ]
        knots = []
        for i, k in enumerate(smooth):
            t = i / 14
            f = t * t * (3 - 2 * t)
            q = max(0, min(1, (k - bottom) / delta))
            h = span * (f + 0.20 * (q - f) * 4 * f * (1 - f))
            knots.append(h)
        for _ in range(4):
            knots = (
                [0.0] + [(a + 2 * b + c) * 0.25 for a, b, c in zip(knots, knots[1:], knots[2:])] + [span]
            )
        for i, k in enumerate(knots):
            t = i / 14
            f = t * t * (3 - 2 * t)
            knots[i] = span * f + (k - span * f) * (4 * t * (1 - t)) ** 1.4
        assert all(0 < b - a <= 0.84 for a, b in zip(knots, knots[1:]))
        result[side] = dict(
            approach_m=round(approach, 3),
            raw_m=[round(v, 3) for v in p],
            profile_m=[round(v, 5) for v in knots],
        )
    return dict(bottom_m=round(bottom, 3), reference_m=round(central, 3), bridge_rise_m=span, sides=result)


FIT = fit()


def deck(x):
    d = abs(x)
    if d <= 60:
        return 0.0
    if d >= 200:
        return FIT['bridge_rise_m']
    v = FIT['sides'][1 if x > 0 else -1]['profile_m']
    t = (d - 60) / 10
    k = int(t)
    return v[k] + (v[k + 1] - v[k]) * (t - k)


if __name__ == '__main__':
    print(FIT)
