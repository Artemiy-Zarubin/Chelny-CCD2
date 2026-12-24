"""Recognisable local housing series. Facade relief is placed in each surveyed wall plane."""

from scene import *
from cladding import PLATES
from random import Random


def typology(k, t, floors):
    id = t.get('addr:housenumber', '')
    if t['building'] != 'apartments':
        return
    if id in ('65/20', '65/21'):
        return 'mosaic'
    if id in ('65/04', '65/05', '65/06', '65/07'):
        return 'loft'
    if id in ('65/01', '65/02', '65/03', '65/10') or k == '160955146':
        return 'gold'
    if id.startswith('65/'):
        return 'arch'
    if id.startswith('64/') or k in (
        '1079793457',
        '1079793458',
        '1079793459',
        '851453958',
        '1002418573',
        '430468186',
        'rel16300622_729110478',
        'rel16300625_729110477',
    ):
        return 'curtain' if floors > 12 else 'ochre'
    if id.startswith('48/') and floors >= 5 and t.get('building') == 'apartments':
        return 'panel'
    if id.startswith(('63/', '69/')) and floors >= 9:
        return 'ochre'
    if id in (
        '25/08',
        '25/09',
        '25/15Н',
        '26/08',
        '26/12',
        '26/15',
        '26/18А',
        '26/18Б',
        '28/01',
        '28/02',
        '28/05',
        '28/06',
        '27/01',
    ):
        return 'panel'
    if t.get('addr2:street') in ('проспект Мира', 'проспект Яшьлек', 'Московский проспект') and floors >= 5:
        return 'panel'


def arch_profile(a, pt, center, top, w, e):
    for i in range(14):
        s = i * pi / 14
        t = (i + 1) * pi / 14

        def arc(u, r):
            return (*pt(center + cos(u) * r, e), top + sin(u) * r)

        a.quad('orange2', arc(s, 0.78 * w), arc(s, w), arc(t, 0.78 * w), arc(t, w))


def side(a, k, tag, label, pt, patch, tile, base, roof, floors, length, angle, rng, seed):
    if length < 1.6:
        patch('buff' if tag in ('gold', 'ochre') else 'plaster', 0, length, H - 0.27, roof + 0.5)
        return
    step = (roof - base) / floors
    n = max(1, round(length / (2.95 if tag != 'curtain' else 2.64)))
    if tag == 'mosaic' and length > 26:
        n = 12
    if tag == 'loft' and length > 17:
        n = max(8, n)
    size = length / n
    short = tag == 'panel' and 8.5 < length < 15.2
    shell = 'wheat' if tag == 'gold' else 'brick' if tag == 'ochre' else 'plaster'

    def tilewall(tag, x, width, y0, y1, reach, depth, cap=False):
        tile(tag, x, reach - depth * 0.5, (y0 + y1) / 2, width, depth, y1 - y0, cap)

    def framed(x, span, z, ht, tag, v):
        tilewall('shadow', x, span + 0.16, z - 0.077, z + ht + 0.077, v, 0.17, True)
        patch(tag, x - span * 0.5, x + span * 0.5, z, z + ht, v + 0.022)

    patch('warmgrey' if tag != 'gold' else 'brick3', 0, length, H - 0.28, base)
    if short:
        patch('faded', 0, length, base, roof + 0.8)
        for j in range(floors):
            patch('seam', 0, length, base + j * step, base + j * step + 0.069, 0.024)
        for i in range(1, 4):
            patch('seam', i * length / 4 - 0.041, i * length / 4 + 0.018, base, roof, 0.029)
        if label == '26/08':
            for j in range(floors):
                color = ['blue', 'aqua', 'cobalt', 'orange2', 'aqua', 'snow'][j % 6]
                left = (1 + sin(j * 0.8)) * 0.22 * length
                patch(color, left, left + 0.45 * length, base + j * step, base + (j + 1) * step, 0.088)
        if label in PLATES:
            framed(length / 2, min(6.0, length * 0.6), roof - 7.82, 3.98, 'num' + label, 0.24)
        return
    for i in range(n):
        l = i * size
        r = l + size
        mid = (l + r) * 0.5
        col = min(i, n - 1 - i)
        bay = False
        fold = False
        vertical = 0
        if tag == 'mosaic':
            bay = length > 26 and col in (3, 4, 5)
            if length < 26:
                bay = col == 1
        elif tag == 'gold':
            bay = n >= 4 and i % 6 in (1, 3, 4)
            fold = bay and i % 6 == 1
        elif tag == 'loft':
            bay = n >= 4 and i % 8 in (2, 3, 4, 5, 6)
            fold = bay and i % 8 in (2, 6)
        elif tag == 'curtain':
            bay = col % 6 in (0, 1, 2, 4, 5)
        elif tag == 'arch':
            bay = i % 8 in (0, 1, 3, 4) and n >= 5
        elif tag == 'ochre':
            bay = i % 6 in (2, 3, 5) and n >= 4
        elif tag == 'panel':
            bay = n > 5 and i % 9 in (
                (0, 1, 2, 6, 7) if label in ('25/08', '26/12', '26/08') else (1, 4, 7, 8)
            )
        extra = (
            (0.62 if tag == 'loft' else 0.78 if tag == 'gold' else 0.59 if tag == 'arch' else 0.46)
            if bay
            else 0
        )
        offsetdepth = extra
        if bay:
            if tag == 'mosaic' and col == 5:
                extra = 0.115
            if tag == 'curtain':
                extra = 0.22
            offsetdepth = extra
            for g, h in [(pt(l), pt(l, extra)), (pt(r, extra), pt(r))]:
                a.panel(shell, g, h, base + step, roof)
            a.flat('slate', *pt(mid, extra / 2), base + step, size, -extra, angle)
            a.flat('silver', *pt(mid, extra / 2), roof, size, extra, angle)
        for f in range(floors):
            z = base + f * step
            terr = 0
            variant = rng.choice([0, 2, 3, 0, 1, 3, 0, 2])
            window = 12
            trim = None
            if tag == 'mosaic':
                if bay:
                    window = 40
                if col == 5 and length > 26:
                    window = 44
                    trim = 'panel'
            if tag == 'gold':
                window = 0 if label != '65/02' or col < 2 else 12
                if bay:
                    window = (
                        36
                        if label == '65/01' and f >= floors - 4
                        else 32
                        if label == '65/01' or f % 4
                        else 40
                    )
                if label == '65/02' and f == 0:
                    trim = 'red'
            if tag == 'loft':
                window = 12
                if bay:
                    window = 40
                    trim = 'red' if i % 8 in (4, 5, 6) else 'snow'
            if tag == 'curtain':
                window = 44 if f != 0 else 40
                if not bay:
                    window = 12
                if f in (0, 1):
                    trim = 'storm'
            if tag == 'arch':
                window = 16 if f <= 1 else 12
                if i % 8 == 6:
                    window = 20
                if bay:
                    window = 32
                    trim = 'redorange' if i % 8 in (0, 1) and f % 3 == 0 else 'snow'
            if tag == 'ochre':
                window = 4 if f > 0 else 8
                if bay:
                    window = 44 if (i + seed) % 3 else 32
                if f in (2, floors - 3):
                    trim = 'snow'
            if tag == 'panel':
                window = (32 if label != '26/12' else 40) if bay else 12
                if label in ('25/08', '25/15Н'):
                    window = 32 if bay else 24
                if label == '25/09':
                    window = 32 if bay else 28
                if (f == 1 or f == floors - 1) and bay:
                    trim = 'aqua'
            mat = 'mod' + str(window + variant)
            if tag == 'panel' and f > 0:
                if bay and rng.random() < 0.57:
                    mat = 'bal' + str(rng.randrange(16))
                elif not bay and rng.random() < 0.45:
                    mat = 'apt' + str(rng.randrange(16))
            if f == 0 and tag not in ('curtain', 'gold') and bay:
                mat = 'mod' + str(12 + variant)
            reach = extra if f > 0 else 0
            if fold and f > 0:
                a.panel(mat, pt(l, reach), pt(mid, reach + 0.39), z, z + step)
                a.panel(mat, pt(mid, reach + 0.39), pt(r, reach), z, z + step)
            else:
                patch(mat, l, r, z, z + step, reach)
            if trim and not fold:
                patch(
                    trim, l, r, z, z + (0.905 if tag in ('loft', 'arch', 'mosaic') else 0.41), reach + 0.026
                )
            if bay and not fold and f > 0:
                patch('silver' if tag == 'curtain' else 'snow', l, r, z - 0.014, z + 0.108, reach + 0.055)
        if tag == 'arch' and i % 8 == 6:
            for k1 in [-1, 1]:
                tilewall('orange2', mid + k1 * size * 0.591, 0.43, base, roof + 0.59, 0.19, 0.207)
            arch_profile(a, pt, mid, roof - 1.42, size * 0.605, 0.22)
        if tag == 'gold' and label == '65/01' and not i % 9:
            tilewall('buff', mid, size + 0.05, roof, roof + 2.06, 0.53, 1.35)
            framed(mid, 0.88, roof + 0.37, 1.29, 'mod42', 0.58)
        if tag == 'curtain' and not bay:
            color = 'meadow' if (i // 6 + seed) % 2 else 'lemon'
            for e in [l + 0.147, r - 0.147]:
                tilewall(color, e, 0.366, base + 2 * step, roof + 0.52, 0.35, 0.365)
            for e in [l + 0.57, r - 0.57]:
                tilewall('lime', e, 0.523, base + 2 * step, roof + 0.52, 0.17, 0.19)
        if tag == 'mosaic' and col <= 2:
            index = i if i < 3 else i - n
            for t in range(3):
                x = l + (0.5 + t) * size / 3
                if abs(t - 1) < 0.01:
                    continue
                for j in range(3):
                    v = (i * 3 + t + 4 * j) % 8
                    z = base + step * (0.5 + 5.33 * j + v * 0.45)
                    h = step * (1.71 + ((v + 1) % 3) * 0.51)
                    patch(
                        [
                            'cinnabar',
                            'black',
                            'sun',
                            'cinnabar',
                            'cranberry',
                            'black',
                            'redorange',
                            'orange2',
                        ][v],
                        x - size / 6,
                        x + size / 6,
                        z,
                        min(roof, z + h),
                        0.095,
                    )
        if n > 5 and not bay and (i + 1) % 6 == 0:
            tilewall('steel', mid, 2.1, H - 0.03, H + 2.5, 0.293, 0.32)
            framed(mid, 1.58, H + 0.04, 2.36, 'mod45', 0.327)
            tilewall(
                'indigo' if tag == 'panel' else 'storm', mid, 3.34, H + 2.55, H + 2.79, 1.95, 2.07, True
            )
            for j in range(3):
                tile('concrete', mid, 0.46 + j * 0.38, H + 0.23 - 0.128 * j, 2.79, 0.402, 0.36)
            if label in PLATES:
                framed(mid + 1.23, 0.85, H + 1.89, 0.56, 'num' + label, 0.294)
    tile(shell, length * 0.5, 0.135, roof + 0.24, length + 0.062, 0.62, 0.618)
    tile('steel', length * 0.5, 0.096, roof + 0.59, length + 0.1, 0.749, 0.092)
    if length > 16 and label in PLATES:
        x = min(length * 0.23, 4.7)
        framed(x, 3.42, roof - 3.13, 2.28, 'num' + label, 1.21)
    if length > 26 and tag in ('arch', 'mosaic', 'panel'):
        for i in range(max(1, round(length / 32))):
            x = min(length - 3.0, 6 + i * 31)
            tile('concrete', x, -4.34, roof + 1.42, 4.79, 3.17, 2.85)
            tile('slate', x, -4.34, roof + 2.93, 5.1, 3.36, 0.18)
            tile('steel', x + 2.71, -4.26, roof + 3.01, 0.066, 0.066, 5.94)
