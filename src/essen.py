"""Yashlek 14. Building 52106038, forecourt 56670987, measured entrance stations and parking aisles."""

from scene import *
from random import Random
from shapely import STRtree
from math import tau
from architecture import polygon, roundhouse

ANCHOR = (1986.32, 2944.7)
TURN = -0.528
U = (cos(TURN), sin(TURN))
V = (-sin(TURN), cos(TURN))


def pt(u, v):
    return add(add(ANCHOR, U, u), V, v)


def front_promenade(ped):
    center = pt(106.5, -0.22)
    block('walk', *center, H - 0.104, 182, 3.83, 0.276, TURN)
    for i, (l, r) in enumerate([(46, 72), (72, 109), (109, 150.5), (150.5, 192)]):
        ped.append(dict(id='EssenPromenade' + str(i), p=[(*pt(x, -0.29), H + 0.034) for x in (l, r)]))


def facade(a, p):
    def volume(color, u, v, z, w, d, h, lid=False):
        a.box(color, *pt(u, v), H + z, w, d, h, TURN, lid)

    def face(tag, u, v, mid, width, height):
        a.panel(tag, pt(u - width / 2, v), pt(u + width / 2, v), H + mid - height / 2, H + mid + height / 2)

    def beam(tag, u, v, z, w, d, h):
        volume(tag, u, v, z, w, d, h, True)

    base = 2.28
    volume('snow', 97.32, 55.55, 4.59, 194, 106.34, 9.95)
    volume('silver', 97.32, 55.55, 9.61, 194.29, 106.57, 0.23)
    volume('warmgrey', 97.32, 55.55, 9.75, 193, 105.6, 0.15)
    for i in range(10):
        x = 15 + 17.5 * i
        volume('alum', x, 73, 10.43, 5.1, 3.6, 1.34)
        volume('steel', x, 73, 11.16, 4.89, 3.43, 0.14)
        volume('shingle', x + 6, 44, 10.28, 1.47, 1.23, 0.99)
    for w in range(4):
        beam('silver', 97, base + 0.04, 2.4 * w + 2.37, 194, 0.072, 0.054)
    for j in range(82):
        beam('alum', 0.35 + j * 2.39, base, 4.86, 0.043, 0.115, 9.38)
    beam('cobalt', 97.45, base - 0.098, 0.51, 194, 0.201, 1.07)
    beam('cobalt', 178.54, base - 0.21, 4.75, 31.76, 0.36, 9.52)
    volume('cobalt', 194.44, 26.02, 4.71, 0.42, 47.41, 9.53)
    from facades import pane

    for h in [3.19, 7.63]:
        for i in range(9):
            face(pane('@blues', 6 + i % 4), 165.03 + i * 3.48, 1.84, h, 3.37, 1.53)
        for i in range(11):
            a.panel(
                pane('@blues', 8 + i % 4),
                pt(194.94, 2.91 + i * 4.07),
                pt(194.94, 6.83 + i * 4.07),
                H + h - 0.86,
                H + h + 0.86,
            )
    for x in (52.46, 150.49):
        h = 4.75 if x > 100 else 4.37
        w = 15.8 if x > 100 else 13.42
        beam('brightblue', x, 1.65, h / 2, w, 0.94, h)
        beam('snow', x, 1.05, 1.93, w - 1.6, 0.36, 3.95)
        for i in range(8):
            c = x + (w - 2.85) * (i - 3.5) / 8
            face(pane('@retail', 4 + i % 4), c, 0.806, 1.75, (w - 2.85) / 8 - 0.021, 3.23)
            beam('alum', c - 0.5 * (w - 2.85) / 8, 0.748, 1.75, 0.058, 0.081, 3.25)
            if i in (2, 3, 4, 5):
                beam('cinnabar', c, 0.718, 1.15, (w - 2.85) / 8, 0.04, 0.088)
        beam('white', x, 0.84, 3.45, w - 2.17, 0.085, 0.19)
        beam('blue', x, 0.99, 4.05, w - 1.67, 0.88, 0.19)
        for j in [-1, 1]:
            for n in range(3):
                t = x + j * (2.06 + 1.79 * n)
                roundhouse(a, *pt(t, -2.16), 0.081, 9, H - 0.12, H + 0.81, 'cranberry', 'marble')
                roundhouse(a, *pt(t, -2.16), 0.086, 9, H + 0.56, H + 0.639, 'snow', 'snow')
        for side in (-1, 1):
            t = x + side * (w * 0.5 - 0.71)
            beam('black', t, 0.83, h + 0.27, 0.31, 0.52, 0.21)
            beam('light', t, 0.54, h + 0.25, 0.29, 0.12, 0.17)
    for t, name, width in [
        (13.0, 'mv', 12.4),
        (28.0, 'kari', 9.2),
        (44.0, 'dns', 10.4),
        (71.0, 'coffee', 12.0),
        (89.0, 'dodo', 13.0),
        (106.0, 'burger', 12),
        (125.1, 'kids', 17.2),
    ]:
        beam('parapet', t, 1.91, 8.52, width + 0.21, 0.5, 2.55)
        face(name, t, 1.62, 8.52, width, 2.41)
    for tag, c, z, w, h, bg in [
        ('essen', 150.5, 10.34, 20.36, 5.02, 'cranberry'),
        ('crossroads', 178.2, 11.21, 26.2, 4.05, 'snow'),
    ]:
        for x in [c - w * 0.411, c, c + w * 0.411]:
            beam('steel', x, 3.04, 10.68, 0.17, 0.22, 4.6)
            a.panel('steel', pt(x - 0.11, 3.17), pt(x + 0.11, 3.17), H + 8.81, H + 12.75)
        beam(bg, c, 1.51, z, w + 0.14, 0.71, h + 0.14)
        face(tag, c, 1.127, z, w, h)
    for t in [133, 164, 39.3, 72.2]:
        for j in range(5):
            x = t + 0.69 * j
            for b in (-0.31, 0.31):
                beam('rim', x, -0.06 + b, 0.48, 0.052, 0.052, 0.86)
            beam('rim', x, -0.06, 0.92, 0.054, 0.73, 0.05)
    for k in range(10):
        x = 16 + 17.8 * k
        volume('dust', x, 108.81, 2.03, 4.46, 0.27, 4.21)
        volume('shadow', x, 108.98, 2.09, 4.05, 0.12, 3.93)
        volume('cranberry', x, 109.06, 5.41, 17.92, 0.17, 0.13)
        volume('silver', x, 109.36, 4.17, 4.92, 1.58, 0.11, True)
    from mall_detail import entrance

    entrance(a)
    return 12.97
