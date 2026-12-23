"""Recognisable civic and roadside landmarks along Yashlek and Kutuy."""

from facades import *
from architecture import polygon, roundhouse
import corner

WAREHOUSE = '329362274'
SHOP_MIRA = '55483337'
GARAGES = {'612231020', '1122145102'}
PUBLIC = {
    'rel556128_1325468042': 'klin4',
    'rel18178372_1325468054': 'klin7',
    '813684346': 'school',
    '1309056233': 'liceum',
}
SHOPS = {'107177741': 'udacha', '107177738': 'med', '50822467': 'kama', '55483266': 'five'}
MODELS = {
    **PUBLIC,
    **SHOPS,
    **corner.STREETS,
    WAREHOUSE: 'metal',
    SHOP_MIRA: 'bread',
    **{k: 'park' for k in GARAGES},
}


def cladding(w, base, roof, skin, step=2.18, course=1.285):
    L = w.len
    w.plaster(skin, 0, L, base, roof)
    n = max(1, round(L / step))
    for j in range(1, n):
        c = j * L / n
        w.patch('silver', c - 0.013, c + 0.013, base, roof, 0.009)
        w.patch('alum', c + 0.013, c + 0.034, base, roof, 0.014)
    for j in range(1, round((roof - base) / course)):
        z = base + course * j
        w.patch('rail', 0, L, z, z + 0.012, 0.018)


def door(w, x, width, z, paint='slate', reach=0.69):
    wid = width * 0.5
    w.tile(paint, x, reach / 2, H + z / 2, width + 0.42, reach + 0.044, z + 0.125)
    w.glass(x - wid, x + wid, H + 0.07, H + z, reach + 0.036, 1, 1.02)
    for c in [x - 0.1, x + 0.1]:
        w.tile('alum', c, reach + 0.117, H + 1.285, 0.033, 0.08, 0.578)
    w.tile('alum', x, reach + 0.112, H + 2.375, width, 0.12, 0.064)
    w.tile('cranberry', x, reach + 0.116, H + 1.17, width, 0.1, 0.041)
    for side in (-1, 1):
        w.tile('light', x + side * wid, reach + 0.093, H + z + 0.036, 0.272, 0.131, 0.163)
    w.tile('granite', x, reach + 0.377, H - 0.052, width + 0.36, 1.237, 0.236)


def canopy(w, x, width, z, deep=2.68, paint='blue', h=0.323):
    w.tile('slate', x, deep / 2, H + z, width, deep, 0.16, True)
    w.tile(paint, x, deep / 2, H + z + h / 2 - 0.063, width + 0.16, deep + 0.096, h, True)
    for s in (-1, 1):
        c = x + s * (width / 2 - 0.448)
        w.tile('coal', c, deep - 0.458, H + z / 2, 0.132, 0.178, z + 0.12)
        w.tile('granite', c, deep - 0.458, H + 0.136, 0.376, 0.39, 0.44)
        w.tile('alum', c, deep - 0.574, H + z - 0.124, 0.566, 0.242, 0.112)
    for j in range(1, ceil(width / 2.6)):
        c = x - width / 2 + j * width / ceil(width / 2.6)
        w.tile('silver', c, deep * 0.5, H + z - 0.123, 0.079, deep - 0.111, 0.084, True)
        w.tile('light', c + 0.44, deep * 0.557, H + z - 0.101, 0.557, 0.272, 0.076, True)


def deck(a, p, roof, seed):
    polygon(a, 'dust', p, roof + 0.026)
    rng = Random(seed)
    x0, y0, x1, y1 = p.bounds
    for _ in range(max(2, round(p.area / 315))):
        x = rng.uniform(x0, x1)
        y = rng.uniform(y0, y1)
        if not p.contains(Point(x, y)) or p.boundary.distance(Point(x, y)) < 3.19:
            continue
        ang = -pi / 6
        a.box('parapet', x, y, roof + 0.533, 2.29, 1.677, 0.987, ang)
        a.box('alum', x, y, roof + 1.063, 2.38, 1.791, 0.137, ang)
        roundhouse(a, x, y, 0.565, 12, roof + 1.112, roof + 1.329, 'rail', 'slate')
        roundhouse(a, x, y, 0.292, 10, roof + 1.33, roof + 1.388, 'black', 'silver')


def metal(w, roof):
    L = w.len
    mid = L / 2
    cladding(w, H - 0.23, roof, 'parapet', 2.21, 1.21)
    w.patch('slate', 0, L, H - 0.214, H + 0.652, 0.028)
    w.patch('blue', 0, L, roof - 1.566, roof - 0.29, 0.028)
    w.tile('brightblue', mid, 0.075, roof - 0.246, L + 0.02, 0.174, 0.379)
    w.cornice(roof, 'parapet', 0.34)
    if w.entries:
        x = w.entries[0][0]
        width = min(L - 0.23, 2 * min(x - 0.11, L - x - 0.11))
        w.tile('blue', x, 0.396, H + 4.57, width, 0.841, 9.3)
        w.tile('brightblue', x, 0.646, H + 7.396, width + 0.158, 0.693, 3.664, True)
        for j in range(1, 10):
            c = x + (j / 10 - 0.5) * width
            w.patch('azure', c - 0.015, c + 0.015, H + 5.661, H + 9.175, 1.01)
        for i in range(2):
            w.glass(
                x - width / 2 + 0.577,
                x + width / 2 - 0.577,
                H + 0.249 + 2.59 * i,
                H + 2.836 + 2.59 * i,
                0.862,
                1 - i,
                1.38,
            )
        door(w, x, 4.59, 2.853, 'slate', 1.486)
        canopy(w, x, width + 0.23, 3.384, 4.113, 'brightblue', 0.424)
        for n in (-1, 1):
            w.tile('brightblue', x + n * (width / 2 - 0.308), 0.837, H + 3.082, 0.681, 1.131, 6.53, True)
            w.tile('granite', x + n * (width / 2 - 0.308), 0.904, H + 0.266, 0.758, 1.35, 0.651)
        for j in (-3, -2, -1, 1, 2, 3):
            roundhouse(w.a, *w.pt(x + j * 1.796, 4.754), 0.124, 10, H - 0.12, H + 0.838, 'steel', 'silver')
            roundhouse(w.a, *w.pt(x + j * 1.796, 4.754), 0.129, 10, H + 0.521, H + 0.645, 'snow', 'alum')
        w.panel(sign('access'), x, 1.628, H + 3.066, 1.81, 0.442, 'blue', 0.386)
    elif abs(w.ang + 2.099) < 0.1 and L > 25:
        for i in range(1, round(L / 0.4)):
            c = i * 0.4
            w.patch('silver', c, c + 0.034, H + 0.694, roof - 1.638, 0.032)
        w.glass(1.122, L - 1.122, H + 3.32, H + 4.915, 0.062, 1, 2.316)
        for q in (1.09, L - 1.09):
            w.tile('steel', q, 0.142, H + 4.07, 0.244, 0.21, 8.35)
        w.tile('blue', mid, 0.347, H + 5.022, L - 0.57, 0.679, 0.193, True)
    elif L > 28:
        for i in range(1, round(L / 0.48)):
            c = i * 0.48
            w.patch('silver', c, c + 0.041, H + 0.734, roof - 1.611, 0.031)
        if abs(w.ang - 2.616) < 0.06:
            for xi in (L * 0.338, L * 0.628):
                w.tile('storm', xi, 0.225, H + 1.928, 4.14, 0.499, 4.24)
                w.patch('alum', xi - 1.83, xi + 1.83, H + 0.34, H + 3.949, 0.501)
                for j in range(1, 14):
                    w.patch(
                        'steel', xi - 1.82, xi + 1.82, H + 0.36 + j * 0.248, H + 0.386 + j * 0.248, 0.536
                    )
                canopy(w, xi, 4.577, 4.322, 1.982, 'blue', 0.215)


def mira(w, roof):
    l = w.len
    x = l / 2
    y = w.pt(x)
    front = y[1] > 2810 and y[0] < 1559 or y[0] < 1513
    cladding(w, H - 0.222, roof, 'cream3', 1.44, 0.934)
    w.cornice(roof, 'alum', 0.541)
    w.patch('granite', 0, l, H - 0.224, H + 0.5, 0.043)
    w.tile('meadow', x, 0.153, H + 4.216, l + 0.03, 0.351, 0.764)
    w.tile('meadow', x, 0.044, roof - 0.313, l + 0.031, 0.167, 0.575)
    if y[1] > 2833 and w.f[1] > 0.8 and y[0] > 1525:
        if l > 4.1:
            w.glass(0.176, l - 0.176, H + 5.046, roof - 0.98, 0.131, 0, 1.7)
        if y[0] > 1550 and l > 9:
            w.panel(sign('bread'), x, 0.55, H + 8.38, l - 0.573, 1.543, 'meadow', 0.265)
        return
    if l > 3 and front:
        w.glass(0.158, l - 0.158, H + 0.458, H + 3.705, 0.127, 2 if y[0] > 1525 else 3, 1.36)
        w.glass(0.18, l - 0.18, H + 5.043, roof - 0.97, 0.118, 0, 1.73)
        w.tile('ivory', x, 0.249, H + 4.761, l + 0.072, 0.696, 0.118, True)
        w.tile('green', x, 0.973, H + 3.796, l + 0.025, 1.936, 0.182, True)
        n = max(1, round(l / 4.27))
        for i in range(n):
            c = 0.21 + i * l / n
            w.tile('white', c, 0.132, H + 2.08, 0.296, 0.542, 4.29)
            w.tile('granite', c, 0.226, H + 0.482, 0.343, 0.561, 1.07)
        if 1508 < y[0] < 1515 and 2813 < y[1] < 2818 and l > 5.0:
            w.panel(corner.labels['atm'], x, 0.411, H + 4.222, l - 0.43, 0.957, 'meadow', 0.226)
        if 1520 < y[0] < 1530 and 2825 < y[1] < 2839:
            w.panel(sign('vprok'), x, 0.424, H + 4.238, 7.44, 0.959, 'meadow', 0.281)
            door(w, x, 2.811, 3.105, 'green', 0.763)
        if 1515 < y[0] < 1522 and 2818 < y[1] < 2826:
            w.panel(sign('pharma'), x, 0.424, H + 4.217, 9.19, 1.063, 'meadow', 0.281)
            door(w, x, 2.896, 3.13, 'alum', 1.11)
    elif l > 8:
        n = max(1, round(l / 4.43))
        for i in range(n):
            c = (i + 0.5) * l / n
            w.patch(pane('@retail', i % 4), c - 1.16, c + 1.16, H + 5.634, H + 7.429, 0.043)
        if l > 40:
            for i in (6, l - 8):
                w.tile('storm', i, 0.139, H + 1.86, 3.43, 0.394, 3.93)
                canopy(w, i, 4.288, 4.227, 1.69, 'green')


def parking(w, roof, floors):
    L = w.len
    step = (roof - H) / floors
    n = max(1, round(L / 5.69))
    c = L / n
    w.patch('granite', 0, L, H - 0.48, H + 0.163)
    for j in range(floors):
        z = H + j * step
        w.tile('granite', L / 2, 0.026, z + 0.115, L + 0.038, 0.43, 0.273, True)
        w.patch('coal', 0, L, z + 0.121, z + step, -0.77)
        w.tile('parapet', L / 2, 0.019, z + 0.565, L + 0.047, 0.31, 0.825)
        w.tile('bluegrey', L / 2, 0.113, z + 0.927, L + 0.04, 0.29, 0.135)
        w.tile('steel', L / 2, 0.067, z + step - 0.212, L + 0.047, 0.244, 0.342)
    for i in range(n + 1):
        w.tile(
            'parapet', min(L - 0.162, 0.162 + i * c), 0.029, (H + roof) / 2, 0.338, 0.512, roof - H + 0.211
        )
    w.cornice(roof, 'rail', 0.342)
    if L > 24:
        w.panel(sign('park'), L * 0.16, 0.379, roof - 1.361, 1.97, 1.82, 'alum', 0.22)
    if L > 100:
        for j in (1, 9, 16):
            mid = c * (j + 0.5)
            w.tile('navy', mid, 0.264, H + 1.56, 4.83, 0.32, 3.21)
            w.patch('coal', mid - 2.26, mid + 2.26, H - 0.033, H + 2.428, 0.447)
            w.panel(sign('auto' if j == 16 else 'in'), mid, 0.511, H + 2.86, 2.973, 0.636, 'blue', 0.18)


def institution(w, roof, floors, kind, front):
    old = kind in ('klin4', 'klin7')
    palette = {
        'school': ['alum', 'lime', 'alum', 'lemon', 'parapet', 'mint', 'parapet', 'alum'],
        'liceum': ['plaster', 'orange2', 'alum', 'lime', 'parapet', 'plaster', 'orange2', 'green'],
        'klin4': ['ivory', 'aqua', 'aqua', 'ivory', 'ivory', 'aqua'],
        'klin7': ['plaster', 'parapet', 'teal', 'plaster', 'parapet', 'aqua'],
    }[kind]
    c = {'school': 'green', 'liceum': 'orange2', 'klin4': 'turquoise', 'klin7': 'teal'}[kind]
    L = w.len
    w.patch('granite', 0, L, H - 0.27, H + 0.577)
    step = (roof - H - 0.52) / floors
    n = max(1, round(L / (3.064 if old else 3.554)))
    size = L / n
    for j in range(floors):
        z = H + 0.52 + step * j
        for i in range(n):
            l = size * i
            r = l + size
            x = (l + r) / 2
            pane_color = palette[(i * 3 + j + int(w.o[0])) % len(palette)]
            w.patch(pane_color, l, r, z, z + step)
            if L > 2.7:
                tinted = not old and n > 5 and i < 2
                span = size - 0.143 if tinted else size * 0.728
                lo = x - span / 2
                hi = x + span / 2
                b = z + (0.108 if tinted else 0.631)
                t = z + step - (0.084 if tinted else 0.531)
                w.patch('slate', lo - 0.074, hi + 0.074, b - 0.083, t + 0.084, 0.052)
                if old:
                    w.patch(pane('@windows', i % 5 + 4 * j), lo, hi, b, t, 0.093)
                else:
                    w.patch(pane('@blues', 8 + i % 4 if j == 0 else 4 + i % 4), lo, hi, b, t, 0.093)
                    w.tile('coal', x, 0.13, (b + t) / 2, 0.048, 0.12, t - b)
                    w.tile('rail', x, 0.13, t - 0.45, span, 0.122, 0.051)
                w.tile('silver', x, 0.127, b - 0.077, span + 0.16, 0.378, 0.087)
                if not tinted:
                    w.patch('alum' if old else 'rail', l, l + 0.017, z, z + step, 0.019)
                    w.patch('alum' if old else 'rail', l, r, z + 0.217, z + 0.241, 0.023)
    for i in range(1, floors):
        w.tile('alum' if old else 'slate', L * 0.5, 0.071, H + 0.577 + step * i, L + 0.04, 0.202, 0.171)
    w.cornice(roof, 'white' if old else 'rail', 0.596)
    for x, _ in w.entries:
        door(w, x, min(3.233, L - 0.599), 2.812, c)
        canopy(w, x, min(L - 0.361, 7.621), 3.327, 2.911, c, 0.381)
    if front:
        x = w.entries[0][0] if w.entries else L * 0.5
        width = min(L * 0.94, 14.515 if old else 7.151)
        x = max(width / 2, min(x, L - width / 2))
        if not w.entries:
            door(w, x, min(3.461, L * 0.75), 2.91, c)
            canopy(w, x, min(8.556, L + 0.199), 3.509, 3.072, c, 0.333)
        w.panel(
            sign(kind),
            x,
            0.585,
            H + 4.384 if old else H + 4.372,
            width,
            0.803 if old else 1.061,
            'slate',
            0.631,
        )


def shop(w, k, kind, roof, front):
    L = w.len
    x = L * 0.5
    classic = kind == 'udacha'
    main = {'med': 'teal', 'udacha': 'cedar2', 'kama': 'azure', 'five': 'red'}[kind]
    if classic:
        w.plaster('@kiln', 0, L, H - 0.237, roof)
    else:
        cladding(w, H - 0.224, roof, 'ivory', 1.731, 1.171)
    w.patch('granite', 0, L, H - 0.224, H + 0.521, 0.068)
    w.cornice(roof, main, 0.653)
    if classic:
        w.tile('cedar2', x, 0.309, roof - 0.19, L + 0.073, 0.801, 0.331, True)
        n = max(1, round(L / 2.331))
        size = L / n
        for i in range(n):
            c = (i + 0.5) * size
            r = size * 0.364
            w.glass(c - r, c + r, H + 0.48, H + 2.797, 0.101, 3, 1.965)
            for j in range(12):

                def spot(t, diam, e):
                    theta = pi * t / 12
                    return (*w.pt(c + diam * cos(theta), e), H + 2.78 + diam * sin(theta))

                w.a.quad(
                    'buff',
                    spot(j, r, 0.128),
                    spot(j, r + 0.139, 0.128),
                    spot(j + 1, r, 0.128),
                    spot(j + 1, r + 0.139, 0.128),
                )
                w.a.quad(
                    'glaze',
                    (*w.pt(c, 0.113), H + 2.78),
                    spot(j, r, 0.113),
                    spot(j + 1, r, 0.113),
                    spot(j + 1, r, 0.113),
                )
            for s in (-1, 1):
                w.tile('buff', c + s * (r + 0.069), 0.098, H + 1.559, 0.132, 0.123, 2.419)
    elif L > 3.1:
        w.glass(0.231, L - 0.231, H + 0.57, H + 3.478, 0.092, 2 if kind == 'five' else 1)
        if roof - H > 6:
            w.glass(0.248, L - 0.248, H + 5.137, roof - 0.776, 0.097, 0)
        w.tile(main, x, 0.107, H + 3.906, L + 0.03, 0.291, 0.708)
    if front:
        door(w, x, min(2.94, L / 2), 2.773, main)
        canopy(w, x, min(L - 0.073, 5.896), 3.11, 2.474, main, 0.221)
        w.panel(
            sign(kind), x, 0.463, H + 4.099, min(L - 0.155, 11.2 if classic else 8.717), 1.16, main, 0.502
        )


def landmark(a, p, k, t, floors, seed, audit):
    kind = MODELS[k]
    faces = walls(a, p, k)
    h = {
        **corner.HEIGHT,
        'metal': 8.764,
        'bread': 8.942,
        'park': 3.217 * floors,
        'udacha': 4.387,
        'med': 4.329,
        'kama': 8.175,
        'five': 8.612,
        'school': 12.63,
        'liceum': 12.876,
        'klin4': 10.961,
        'klin7': 11.12,
    }[kind]
    roof = H + h
    targets = {
        'school': (2311, 3020),
        'liceum': (2186, 3085),
        'klin4': (1762, 2604),
        'klin7': (1835, 2649),
        'udacha': (1608, 2969),
        'med': (1509, 3038),
        'five': (2290, 2384),
        'kama': (2310, 2175),
    }
    newdoors = corner.junction(a, faces, k, roof) if k in corner.STREETS else []
    primary = None
    if kind in targets:
        q = targets[kind]
        primary = min((w for w in faces if w.len > 6.0), key=lambda w: w.station(q)[0])
    for w in faces:
        if kind == 'metal':
            metal(w, roof)
        elif kind == 'bread':
            mira(w, roof)
        elif kind == 'park':
            parking(w, roof, floors)
        elif k in PUBLIC:
            institution(w, roof, floors, kind, w == primary)
        elif k in SHOPS:
            shop(w, k, kind, roof, w == primary)
    for ring in p.interiors:
        for i, j in segments(list(ring.coords)):
            if dist(i, j) > 0.066:
                w = Wall(a, i, j)
                if w.len >= 3 and k in PUBLIC:
                    institution(w, roof, floors, kind, False)
                else:
                    w.plaster('@stucco', 0, w.len, H - 0.23, roof + 0.66)
    if kind == 'park':
        polygon(a, 'road', p, roof + 0.016)
    else:
        deck(a, p, roof, seed)
    audit.append(
        dict(
            osm=k,
            address=t.get('addr2:housenumber', t.get('addr:housenumber')),
            style=kind,
            roof_m=round(h, 3),
            shopfronts=newdoors,
            entry_nodes=[
                dict(node=n, point=[round(v, 2) for v in w.pt(x)]) for w in faces for x, n in w.entries
            ],
        )
    )
    return h + 0.726
