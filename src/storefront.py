"""Architectural accents and individual storefronts along the two main arterial roads."""

from scene import *
from architecture import CULTURE, ORGAN, MIRA_STORE

DESIGN = {
    MIRA_STORE: ('bread', 'meadow', 'white'),
    CULTURE: ('dk', 'steel', 'marble'),
    ORGAN: ('organ', 'sandstone', 'cream'),
    '357659205': ('pyat', 'cranberry', 'white'),
    '55483287': ('temp', 'cobalt', 'silver'),
    '45535798': ('market', 'sun', 'brick2'),
    '152078677': ('vostok', 'orange2', 'cream2'),
    '236266693': ('magnit', 'cranberry', 'plaster'),
    '1131201156': ('dub', 'meadow', 'cream'),
    '100706804': ('clever', 'lime', 'coal'),
    '81630948': ('akibank', 'blue', 'silver'),
    'rel556128_1325468042': ('clinic', 'azure', 'cream'),
    '107177735': ('mil', 'gold', 'cedar'),
}


def frontage(a, k, t, pt, patch, tile, length, floors, base, roof, ang):
    tag, color, cladding = DESIGN[k]
    concert = k in (CULTURE, ORGAN)
    mid = length * 0.5
    major = length > 14 if k != MIRA_STORE else length > 10 and (cos(ang) < 0.57 or sin(ang) < 0)
    patch(cladding, 0, length, H - 0.27, roof + 0.35)
    patch('granite', 0, length, H - 0.22, H + 0.37, 0.03)
    tile('steel', mid, 0.013, roof + 0.47, length + 0.1, 0.44, 0.17)
    if length < 3.2:
        return
    per = (roof - base) / floors
    m = ceil(length / (3.5 if concert else 2.96))
    for j in range(m):
        u = j * length / m
        v = u + length / m
        for i in range(floors):
            x = base + i * per
            if (j in (0, m - 1) and not major) or (not major and i == 0):
                continue
            patch(
                'mod' + str(44 + (i + j) % 4),
                u + 0.063,
                v - 0.061,
                x + 0.03,
                x + per * (0.75 if not concert else 0.83),
                0.071,
            )
        if major:
            tile(
                'silver' if not concert else 'ivory',
                u,
                0.207,
                (roof + base) * 0.5,
                0.1 if not concert else 0.39,
                0.39,
                roof - base,
            )
    for i in range(floors):
        z = base + per * (i + 0.884)
        tile(cladding if i else color, mid, 0.22, z, length + 0.08, 0.45, per * 0.229)
    if not major:
        return
    span = min(length * 0.7, 15.2 if concert else 12.38)
    d = span * 0.43
    center = base + per - 0.52
    if concert:
        tile('marble', mid, 2.38, H + 5.51, span * 1.72, 5.21, 0.49, True)
        for j in range(6):
            tile('marble', mid + (j - 2.5) * span * 0.31, 4.2, H + 2.38, 0.55, 0.72, 5.5)
            tile('steel', mid + (j - 2.5) * span * 0.31, 4.2, H + 0.57, 0.71, 0.86, 1.34)
        for j in range(8):
            tile('granite', mid, 4.7 - j * 0.47, H - 0.12 + j * 0.077, span * 1.73, 0.693, 0.37 + j * 0.14)
        center = roof - 1.11
    else:
        for i in (-1, 1):
            tile(color, mid + i * d, 0.572, H + per * 0.5, 1.31, 1.22, per + 0.3)
        tile(color, mid, 0.848, H + per - 0.07, span + 0.27, 2.01, 1.55, True)
        for j in range(6):
            x = mid + span * (j - 2.5) * 0.117
            tile('snow', x, 0.26, H + 1.49, span * 0.116, 0.32, 2.96)
            patch('mod' + str(44 + j % 4), x - span * 0.051, x + span * 0.051, H + 0.15, H + 2.69, 0.448)
        if k == MIRA_STORE:
            tile('meadow', mid, 0.8, H + per + 0.37, span + 1.73, 2.15, 2.65, True)
            center = H + per + 0.4
    reach = 1.97 if not concert else 0.64
    tile('steel', mid, reach, center, span * 0.837, 0.23, 2.27)
    patch(tag, mid - span * 0.414, mid + span * 0.414, center - 1.08, center + 1.08, reach + 0.123)
    if k == MIRA_STORE:
        patch('num26/10', length - 1.91, length - 0.33, H + 2.69, H + 3.68, 1.52)


def concert_hall(a, k, roof):
    if k == CULTURE:
        x, y, w, l = 791.0, 1973.0, 40.0, 38.0
    else:
        x, y, w, l = 1666.0, 1473.0, 38.0, 21.0
    a.box('marble', x, y, roof + 2.07, w, l, 4.19, pi / 3)
    a.box('slate', x, y, roof + 4.25, w + 0.3, l + 0.3, 0.23, pi / 3)
    a.box('silver', x, y, roof + 4.6, w * 0.44, l * 0.34, 0.5, pi / 3)
