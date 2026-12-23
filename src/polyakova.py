"""Apartment houses east of Poliakova. Finish groups follow street photographs of the respective blocks."""

from scene import H

BRICK = {'357665961', '357665960', '357665962'}
COMFORT = {'729143292', '729143293', '1001060697', '1001060698'}
PANELS = {
    '612231017',
    '612231018',
    '612231016',
    'rel16282511_1204977862',
    '612231011',
    'rel16280633_612231010',
}
PETERS = {
    '1416811420': '10А',
    '1186479757': '10Б',
    '1186479756': '10В',
    '1089016946': '10Г/1',
    '1266079067': '10Г/2',
    '1266079068': '10Г',
}
MOSCOW = {'50715162': '52/34', '54224554': '27/15', '54224564': '27/14', '54224551': '27/16'}
CUSTOM = PETERS | MOSCOW
MAPPED = BRICK | PANELS | COMFORT | CUSTOM.keys()


def paint(label, f, i):
    if label == '63/07':
        return 'brick3' if f < 2 else 'rosy' if f < 5 else 'butter' if f < 8 else 'white'
    if label == '63/08':
        group = (i // 2 + abs(4 - f) // 2) % 5
        return ('aqua', 'lilac', 'white', 'pinktile', 'white')[group]
    if label == '63/09':
        return 'orange2' if i % 7 in (1, 2, 4, 5) and f % 4 in (0, 1, 2) else 'white'
    if label == '63/13':
        return 'wheat' if i % 5 in (0, 1) and 1 <= f <= 8 else 'white'
    return 'azure' if f == 0 else 'butter' if i % 6 in (0, 1, 2, 3) and f <= 8 else 'white'


def apron(label, f, i):
    if label == '63/07':
        return paint(label, f, i)
    if label == '63/08':
        return 'azure' if f % 2 else 'frost'
    if label == '63/09':
        return 'brick3' if f % 2 else 'orange2'
    return 'azure' if f % 2 else 'white'


def relief(w, l, r, z, t, label, f, i, stair):
    if label == '63/07' and stair:
        for x in (l, r - 0.19):
            w.patch('plaster', x, x + 0.19, z, t, 0.044)
        w.patch('white', l, r, z, z + 0.291, 0.048)
    if label == '63/09':
        if stair:
            w.patch('brick3', l, l + 0.369, z, t, 0.044)
        if i % 7 in (1, 2, 4, 5) and f % 4 in (0, 2):
            lo = z if f % 4 == 0 else t - 0.289
            w.patch('white', l, r, lo, lo + 0.289, 0.041)
    if label in ('63/10', '63/15', '63/13') and i % 6 < 4:
        if i % 6 == 0:
            w.patch('azure', l, l + 0.192, z, t, 0.041)
        if i % 6 == 3:
            w.patch('azure', r - 0.192, r, z, t, 0.041)
        if f in (1, 8):
            lo = z if f == 1 else t - 0.17
            w.patch('azure', l, r, lo, lo + 0.17, 0.041)
    if label == '63/08' and i % 2 == 0:
        w.patch('plaster', l, l + 0.092, z, t, 0.041)


def bay(w, l, r, z, t, e, f, i, label, pane, seed, deep):
    mid = (l + r) / 2
    wide = label == '63/3'
    trim = 'wine' if wide else 'redbrick'
    sill = z + (0.871 if wide else 0.954)
    bottom = '@kiln' if wide or (i // 2) % 2 else '@brick'
    w.plaster(bottom, l, r, z, sill, e)
    if wide and f in (1, 2, 3):
        for j in range(10):
            if (j + i) % 2 == f % 2:
                continue
            u = l + (r - l) * j / 10
            for row in (0, 1):
                h = z + 0.285 + 0.152 * row
                v = u + (r - l) * row / 10
                if v >= r - 0.01:
                    continue
                w.patch('cream', v, min(r, v + 0.251), h, h + 0.139, e + 0.016)
    w.patch('cream2', l, r, z, z + 0.126, e + 0.037)
    w.patch('coal', l, r, sill - 0.067, sill + 0.122, e + 0.029)
    w.patch('coal', l, r, t - 0.144, t, e)
    w.patch(
        pane('@blues', min(3, max(1, 3 - f // 4)) * 4 + (i * 3 + f + seed) % 4),
        l,
        r,
        sill + 0.096,
        t - 0.118,
        e - 0.047,
    )
    for j in range(5):
        v = l + (r - l) * j / 4
        w.patch('coal' if j % 2 == 0 else 'slate', v - 0.034, v + 0.034, sill + 0.029, t - 0.055, e + 0.029)
    w.patch('slate', l, r, t - 0.627, t - 0.575, e + 0.022)
    for x in (l, r):
        w.patch(trim, x - 0.089, x + 0.089, z, t, e + 0.046)
    if deep:
        w.cheeks('coal', l, r, sill, t - 0.108, e - 0.056, e + 0.028)
        w.slab('silver', l, r, e + 0.124, e - 0.052, sill + 0.041)
        if f <= 3 and (i + seed + f) % 11 == 1:
            w.tile('wood', mid, e + 0.198, sill - 0.291, r - l - 0.387, 0.332, 0.236, True)
            w.tile('hedge', mid, e + 0.198, sill - 0.108, r - l - 0.339, 0.353, 0.142, True)


def end(w, style, label, base, roof, floors, step, record, opening, plate):
    mid = w.len / 2
    brick = style in ('polybrick', 'comfort')
    for f in range(floors):
        z = base + step * f
        skin = ('@brick' if f else '@kiln') if brick else paint(label, f, 0)
        if brick:
            opening(w, 0, w.len, z, z + step, skin, 1.187, 0.877, 0.569, (f * 7 + 3) % 16, True)
            record['rooms'] += 1
            if label == '63/3' and f <= 2:
                for x in (0.0, w.len - 1.024):
                    w.plaster('@kiln', x, x + 1.024, z, z + step, 0.015)
        else:
            w.plaster(skin, 0, w.len, z, z + step)
            w.patch('seam', 0, w.len, z, z + 0.038, 0.011)
            if label in ('63/10', '63/15', '63/13'):
                for x in (0.238, w.len - 0.583):
                    w.patch('azure', x, x + 0.345, z, z + step, 0.021)
            for i in range(1, 4):
                x = w.len * i / 4
                w.patch('seam', x - 0.02, x + 0.021, z + 0.034, z + step, 0.012)
    w.panel(
        plate(label),
        mid * 0.482 if brick else mid,
        0.137,
        roof - 4.1,
        min(3.69, w.len * 0.365),
        1.724,
        'alum',
        0.174,
    )
    w.cornice(roof, 'white')
