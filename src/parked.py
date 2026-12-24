"""Static vehicles for marked bays. X points to the front axle.

The map uses the cars of the game. The previewer has no game files, it draws the original models below.
"""

import sys

from scene import *
from math import tau
from street_atlas import part, plate


DRAWN = '--preview' in sys.argv


def car(a, x, y, theta, rng, z0=H - 0.045):
    if DRAWN:
        return drawing(a, x, y, theta, rng, z0)
    from props import CARS, PAINTS

    style = rng.randrange(len(CARS))
    model, (_, size, middle, axles, track, radius, _) = list(CARS.items())[style]
    colour = rng.choice((0, 0, 0, 1, 1, 1, 2, 2, 3, 3, 4, 5, 6))
    assert colour < len(PAINTS)
    c, s = cos(theta), sin(theta)

    def at(l, w):
        return x + l * c - w * s, y + l * s + w * c

    shift = -(axles[0] + axles[1]) / 2 * 0.4
    block('auto' + model + str(colour), *at(middle[0] + shift, 0), z0 + middle[2], *size, theta)
    for l in axles:
        for side in (1, -1):
            single = model == 'Tigris'
            role = 'wheelLeft' if side == 1 or single else 'wheelRight'
            turn = pi if single and side == -1 else 0.0
            block(
                role + model,
                *at(l + shift, side * track),
                z0 + radius,
                2 * radius,
                0.23,
                2 * radius,
                theta + turn,
            )
    block('rail', *at(shift, 0), z0 + 0.497, size[0] * 0.86, 1.36, 0.42, theta)
    return style, size[0] / 4.36


def drawing(a, x, y, theta, rng, z0):
    style = rng.randrange(6)
    paint = rng.choice(
        [
            'snow',
            'silver',
            'alum',
            'white',
            'parapet',
            'steel',
            'shadowblue',
            'navy',
            'coal',
            'slate',
            'red',
            'wine',
            'pacific',
            'brick3',
            'glaze',
            'white',
            'silver',
            'frost',
            'pearl',
            'white',
            'storm',
            'basalt',
        ]
    )
    size = [1.046, 0.933, 1.049, 1.013, 0.909, 1.017][style]
    high = [1.0, 1.0, 1.142, 1.096, 1.033, 0.965][style]
    cs = cos(theta)
    sn = sin(theta)

    def site(l, w, t):
        return x + size * l * cs - w * sn, y + size * l * sn + w * cs, z0 + t * high

    def vol(tag, l, w, t, sx, sy, sz):
        a.box(tag, *site(l, w, t), sx * size, sy, sz * high, theta, True)

    def face(tag, s, l, w, t, width, height):
        a.quad(
            tag,
            *[
                site(l, w + u * s, t + v)
                for u, v in (
                    (-width * 0.5, -height * 0.5),
                    (width * 0.5, -height * 0.5),
                    (-width * 0.5, height * 0.5),
                    (width * 0.5, height * 0.5),
                )
            ],
        )

    def ring(x0, x1, w, z):
        return [
            site(*p, z)
            for p in [
                (x0 + 0.38, -w),
                (x1 - 0.392, -w),
                (x1 - 0.154, -w + 0.043),
                (x1 - 0.033, -w + 0.167),
                (x1, -w + 0.327),
                (x1, w - 0.327),
                (x1 - 0.033, w - 0.167),
                (x1 - 0.154, w - 0.043),
                (x1 - 0.392, w),
                (x0 + 0.38, w),
                (x0 + 0.146, w - 0.043),
                (x0 + 0.031, w - 0.167),
                (x0, w - 0.327),
                (x0, -w + 0.327),
                (x0 + 0.031, -w + 0.167),
                (x0 + 0.146, -w + 0.043),
            ]
        ]

    back = [-1.446, -1.944, -1.987, -1.874, -1.899, -1.638][style]
    roof = [-1.049, -1.487, -1.695, -1.549, -1.623, -0.995][style]
    fwd = [1.112, 1.294, 1.17, 1.123, 1.355, 1.119][style]
    end = [0.454, 0.564, 0.58, 0.549, 0.562, 0.338][style]
    bumper = 'rubber' if style in (2, 3, 4) else paint
    layers = [
        (-2.01, 2.01, 0.779, 0.155),
        (-2.125, 2.096, 0.863, 0.28),
        (-2.148, 2.13, 0.887, 0.414),
        (-2.121, 2.079, 0.899, 0.66),
        (-2.057, 1.971, 0.867, 0.79),
        (-1.939, 1.634, 0.839, 0.866),
        (back, fwd, 0.827, 0.942),
        (roof, end, 0.698, 1.346),
        (roof + 0.09, end - 0.137, 0.641, 1.413),
        (roof + 0.224, end - 0.26, 0.5, 1.459),
    ]
    rings = [ring(*q) for q in layers]
    variant = int(abs(x * 11 + y * 3)) % 64
    for j, (u, v) in enumerate(segments(rings)):
        for t in range(16):
            k = (t + 1) % 16
            tag = bumper if j == 0 else paint
            if j == 6:
                if t in (0, 1, 7, 8, 9, 15):
                    tag = part(1 + (variant + t) % 3)
                elif t in (3, 4, 5):
                    tag = part(variant % 2)
                elif t in (11, 12, 13):
                    tag = part(2)
                elif t in (2, 6):
                    tag = 'coal'
            a.quad(tag, u[t], u[k], v[t], v[k])
    peak = site((roof + end) / 2, 0, 1.483)
    for i in range(16):
        a.quad(paint, rings[-1][i], rings[-1][(i + 1) % 16], peak, peak)
    for k in (-1, 1):
        for l in (-1.354, 1.313):
            hub = site(l, 0.943 * k, 0.318)

            def rim(r, i, out):
                f = i * tau / 16
                return site(l + r * cos(f) / size, k * out, 0.318 + r * sin(f))

            for i in range(16):
                s = i
                t = i - k
                for r, b, outer, inner, tag in [
                    (0.354, 0.298, 0.903, 0.905, bumper),
                    (0.315, 0.315, 0.912, 0.753, 'tire'),
                    (0.315, 0.289, 0.912, 0.937, 'rubber'),
                    (0.289, 0.195, 0.937, 0.937, 'tire'),
                    (0.195, 0.172, 0.937, 0.941, 'alum'),
                ]:
                    if r == 0.354 and sin(tau * (i - 0.5 * k) / 16) < -0.15:
                        continue
                    a.quad(tag, rim(r, s, outer), rim(r, t, outer), rim(b, s, inner), rim(b, t, inner))
                a.quad(
                    'alum' if (i + variant) % 2 else 'slate',
                    rim(0.172, s, 0.941),
                    rim(0.172, t, 0.941),
                    hub,
                    hub,
                )
            vol('rim', l, 0.943 * k, 0.318, 0.118, 0.016, 0.106)
        vol(paint, 0.747, 0.927 * k, 0.996, 0.147, 0.229, 0.109)
        vol('shutter', 0.699, 0.889 * k, 0.955, 0.091, 0.18, 0.076)
        vol('wet', 0.669, 0.94 * k, 1.005, 0.014, 0.194, 0.073)
        for tag, l, z, dx in [('alum', 0.04, 0.792, 0.183), ('alum', -0.921, 0.792, 0.186)]:
            vol(tag, l, 0.867 * k, z, dx, 0.05, 0.038)

        def pillar(x1, x2, wd):
            a.quad(
                'rubber',
                site(x1 + k * wd, k * 0.834, 0.935),
                site(x1 - k * wd, k * 0.834, 0.935),
                site(x2 + k * wd, k * 0.708, 1.35),
                site(x2 - k * wd, k * 0.708, 1.35),
            )

        pillar(-0.252, -0.357, 0.06)
        if style in (1, 2, 3, 4):
            pillar(-1.215, -1.135, 0.038)
        vol(
            'alum' if style in (0, 2, 5) else 'rubber',
            (back + fwd) / 2,
            k * 0.83,
            0.933,
            fwd - back - 0.416,
            0.026,
            0.018,
        )
        vol('rubber', 0, 0.864 * k, 0.26, 2.119, 0.061, 0.062)
        if style in (2, 3):
            vol('rubber', -0.57, 0.518 * k, 1.452, 1.856, 0.069, 0.096)
            vol('alum', -0.57, 0.518 * k, 1.505, 1.967, 0.072, 0.062)
        vol('brake', -2.092, 0.57 * k, 0.705, 0.128, 0.449, 0.156)
        face(part(8 + style % 4), -1, -2.16, 0.57 * k, 0.705, 0.443, 0.151)
        vol('brake', -1.968, 0.831 * k, 0.694, 0.236, 0.065, 0.114)
        vol('daylight', 2.043, 0.556 * k, 0.693, 0.14, 0.488, 0.128)
        face(part(12 + style % 4), 1, 2.117, 0.556 * k, 0.693, 0.479, 0.13)
        vol('rubber', 2.096, 0.589 * k, 0.381, 0.097, 0.285, 0.122)
        vol('daylight', 2.144, 0.589 * k, 0.366, 0.036, 0.201, 0.045)
        vol('brake', -2.132, 0.619 * k, 0.344, 0.048, 0.224, 0.046)
        vol('steel', -2.111, 0.52 * k, 0.209, 0.081, 0.163, 0.068)
    vol('rubber', 2.127, 0, 0.532, 0.076, 1.027, 0.254)
    face(part(4 + variant % 4), 1, 2.17, 0, 0.537, 1.0, 0.232)
    vol('rubber', -2.144, 0, 0.531, 0.036, 0.656, 0.183)
    vol('silver', -2.123, 0, 0.717, 0.038, 0.127, 0.067)
    vol('alum', 2.173, 0, 0.653, 0.03, 0.127, 0.069)
    for k in (-1, 1):
        face(plate(variant), k, 2.176 * k, 0, 0.515, 0.526, 0.12)
    if style in (1, 2, 3, 4):
        vol(paint, roof, 0.0, 1.416, 0.347, 1.255, 0.062)
    block('rail', x, y, z0 + 0.497, size * 3.89, 1.54, 0.56, theta)
    return style, size
