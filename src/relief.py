"""Ground relief of the district. The scene stays flat, heights are added on export.

A cubic B-spline follows the avenues, so roads, buildings, navigation and markings share one
smooth surface. Everything is relative to the Mira and Tufana interchange.
"""

import json
from functools import lru_cache
from math import asin, atan2, ceil, cos, degrees, floor, hypot, sin, sqrt
from pathlib import Path

import numpy as np

DATA = json.loads(Path('data/relief.json').read_text('utf8'))
STEP = DATA['step']
U0, V0 = DATA['origin']
GRID = np.array(DATA['values'])
ROWS = GRID.tolist()
ANGLE = np.pi / 6
CA, SA = cos(ANGLE), sin(ANGLE)
REDUCE = 1310.0
TILTED = frozenset(
    'subbase grass asphalt return local concrete rail walk curb paint parking garden'.split()
)


def weights(t):
    r = 1 - t
    return (
        r * r * r / 6,
        (3 * t * t * t - 6 * t * t + 4) / 6,
        (-3 * t * t * t + 3 * t * t + 3 * t + 1) / 6,
        t * t * t / 6,
    )


@lru_cache(maxsize=1 << 17)
def lift(x, y):
    a = (CA * x - SA * y - U0) / STEP
    b = (SA * x + CA * y - REDUCE - V0) / STEP
    # Beyond the survey the land keeps the height of its edge.
    a, b = min(max(a, 1.0), len(ROWS[0]) - 2.0), min(max(b, 1.0), len(ROWS) - 2.0)
    i = min(max(floor(a), 1), len(ROWS[0]) - 3)
    j = min(max(floor(b), 1), len(ROWS) - 3)
    p = weights(a - i)
    total = 0.0
    for row, q in zip(ROWS[j - 1 : j + 3], weights(b - j)):
        total += q * (p[0] * row[i - 1] + p[1] * row[i] + p[2] * row[i + 1] + p[3] * row[i + 2])
    return total


def lifts(x, y):
    """Vectorised lift with the same arithmetic order as the scalar version."""
    a = (CA * x - SA * y - U0) / STEP
    b = (SA * x + CA * y - REDUCE - V0) / STEP
    a, b = np.clip(a, 1.0, GRID.shape[1] - 2.0), np.clip(b, 1.0, GRID.shape[0] - 2.0)
    i = np.clip(np.floor(a).astype(int), 1, GRID.shape[1] - 3)
    j = np.clip(np.floor(b).astype(int), 1, GRID.shape[0] - 3)
    p = weights(a - i)
    total = 0.0
    for k, q in enumerate(weights(b - j)):
        row = j - 1 + k
        total = total + q * (
            p[0] * GRID[row, i - 1]
            + p[1] * GRID[row, i]
            + p[2] * GRID[row, i + 1]
            + p[3] * GRID[row, i + 2]
        )
    return total


def corners(box):
    _, x, y, z, sx, sy, sz, a, p = box
    c, s = cos(a), sin(a)
    u = cos(p)
    return [
        (x + c * u * i * sx / 2 - s * j * sy / 2, y + s * u * i * sx / 2 + c * j * sy / 2)
        for i in (-1, 0, 1)
        for j in (-1, 0, 1)
    ]


def misfit(box):
    """Largest distance between the relief and the plane carried by a tilted box."""
    pts = corners(box)
    h = [lift(*q) for q in pts]
    mean = sum(h) / 9
    du = sum(h[6:9]) / 6 - sum(h[0:3]) / 6
    dv = (h[2] + h[5] + h[8] - h[0] - h[3] - h[6]) / 6
    error = 0.0
    for k, value in enumerate(h):
        i, j = divmod(k, 3)
        error = max(error, abs(value - mean - du * (i - 1) - dv * (j - 1)))
    return error, mean, du, dv


def tolerance(role):
    return 0.05 if role == 'grass' else 0.1 if role == 'subbase' else 0.012


def pieces(box):
    """Split a ground box until every part lies on the relief."""
    error, *_ = misfit(box)
    if error <= tolerance(box[0]):
        return [box]
    role, x, y, z, sx, sy, sz, a, p = box
    n = max(2, ceil(sqrt(error / tolerance(role)) * 0.9))
    out = []
    along = sx * cos(p) >= sy
    for k in range(n):
        t = (k + 0.5) / n - 0.5
        if along:
            d = t * sx
            part = [
                role,
                x + cos(a) * cos(p) * d,
                y + sin(a) * cos(p) * d,
                z + sin(p) * d,
                sx / n + 0.12,
                sy,
                sz,
                a,
                p,
            ]
        else:
            d = t * sy
            part = [role, x - sin(a) * d, y + cos(a) * d, z, sx, sy / n + 0.12, sz, a, p]
        out.extend(pieces(part))
    return out


def anchored(boxes, anchors):
    owner = [None] * len(boxes)
    for start, stop, x, y in anchors:
        for i in range(start, stop):
            owner[i] = (x, y)
    return owner


def place(boxes, anchors=()):
    """Final colliders and props: role, centre, size, heading, pitch and roll, in local metres."""
    from props import SHAPES

    result = []
    for box, owner in zip(boxes, anchored(boxes, anchors), strict=True):
        role, x, y, z, sx, sy, sz, a, p = box
        if role in TILTED and owner is None:
            for part in pieces(box):
                _, mean, du, dv = misfit(part)
                _, px, py, pz, lx, ly, lz, a, p = part
                c, s, u = cos(a), sin(a), cos(p)
                forward = (c * u * lx, s * u * lx, sin(p) * lx + 2 * du)
                side = (-s * ly, c * ly, 2 * dv)
                result.append([role, px, py, pz + mean, lx, ly, lz, *attitude(forward, side)])
            continue
        if owner is not None:
            height = lift(*owner)
            if role == 'house':
                # The hidden shell reaches the ground on the downhill side.
                low = min(0.0, min(lift(*q) for q in corners(box)) - height)
                z, sz = z + low / 2, sz - low
            result.append([role, x, y, z + height, sx, sy, sz, a, p, 0.0])
            continue
        result.append([role, x, y, z + lift(x, y), sx, sy, sz, a, p, 0.0])
        assert role in SHAPES or role not in TILTED
    return result


def attitude(forward, side):
    """Heading, pitch and roll of a box spanned by two edge vectors."""
    size = sqrt(sum(v * v for v in forward))
    fx, fy, fz = (v / size for v in forward)
    k = sum(a * b for a, b in zip((fx, fy, fz), side))
    sx, sy, sz = (b - k * a for a, b in zip((fx, fy, fz), side))
    size = sqrt(sx * sx + sy * sy + sz * sz)
    sz /= size
    return atan2(fy, fx), asin(fz), asin(max(-1.0, min(1.0, sz / hypot(fx, fy))))


def rotator(heading, pitch, roll):
    """Unreal pitch, yaw and roll in degrees. The engine mirrors the lateral axis."""
    return degrees(pitch), 60 - degrees(heading), degrees(roll)


def basis(heading, pitch, roll):
    """Unit axes of a placed box, local right-handed metres."""
    c, s, u, v = cos(heading), sin(heading), cos(pitch), sin(pitch)
    k, m = cos(roll), sin(roll)
    forward = (c * u, s * u, v)
    side = (-s * k - c * v * m, c * k - s * v * m, u * m)
    up = (
        forward[1] * side[2] - forward[2] * side[1],
        forward[2] * side[0] - forward[0] * side[2],
        forward[0] * side[1] - forward[1] * side[0],
    )
    return forward, side, up
