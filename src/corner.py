"""Frontage of the low shops at Mira–Yashlek and the adjacent service garage."""

from facades import *
from street_atlas import labels

STREETS = {'1177177955': 'annex', '1563661912': 'magnit', '107177735': 'milesh', '107177734': 'auto'}
HEIGHT = {'annex': 4.35, 'magnit': 5.4, 'milesh': 3.88, 'auto': 4.68}


def junction(a, faces, k, roof):
    from complexes import cladding, door, canopy

    layout = STREETS[k]
    doors = []
    for w in faces:
        L = w.len
        x = L * 0.5
        cx, cy = w.pt(x)

        def entry(m, style, wide, brand):
            door(w, m, wide, 2.822, style, 0.421)
            canopy(w, m, min(wide + 1.754, L - 0.11), 3.037, 1.764, style, 0.167)
            doors.append(dict(label=brand, point=[round(v, 3) for v in w.pt(m)]))

        if layout == 'annex':
            if w.f[1] < -0.1:
                continue
            cladding(w, H - 0.24, roof, 'ivory', 1.084, 0.834)
            w.cornice(roof, 'white', 0.52)
            w.tile('meadow', x, 0.154, H + 3.912, L + 0.046, 0.404, 0.946)
            w.patch('granite', 0, L, H - 0.186, H + 0.42, 0.043)
            w.glass(0.11, L - 0.11, H + 0.429, H + 3.227, 0.137, 2, 1.441)
            w.tile('ivory', x, 0.311, H + 3.34, L + 0.04, 0.765, 0.092, True)
            w.tile('alum', x, 0.093, H + 0.393, L + 0.052, 0.295, 0.073)
            for i in range(1, round(L / 3.6)):
                c = i * L / round(L / 3.6)
                w.tile('cream3', c, 0.148, H + 1.651, 0.23, 0.464, 3.54)
                w.tile('alum', c, 0.241, H + 0.263, 0.303, 0.336, 0.548)
            if L > 30:
                entry(L * 0.64, 'meadow', 3.31, 'bread28')
                w.panel(labels['bread28'], L * 0.64, 0.486, H + 3.924, 9.313, 1.062, 'green', 0.171)
                w.panel(labels['dairy'], L * 0.325, 0.478, H + 3.937, 6.835, 0.892, 'meadow', 0.154)
                w.panel(labels['food'], L * 0.898, 0.478, H + 3.922, 6.45, 0.896, 'meadow', 0.153)
                for c in (3.4, 8.75, 16.62, 28.92, 34.61):
                    w.tile('coal', c, 0.295, H + 0.442, 2.11, 0.217, 0.128)
                    w.tile('steel', c, 0.404, H + 0.791, 2.18, 0.144, 0.082)
            if 12 < L < 14:
                w.panel(labels['bayram'], x, 0.491, H + 3.94, 8.721, 1.157, 'red', 0.179)
                entry(x, 'cranberry', 2.91, 'bayram')
        if layout in ('magnit', 'milesh'):
            large = layout == 'magnit'
            accent = 'cranberry' if large else 'meadow'
            cladding(w, H - 0.19, roof, 'faded' if large else 'butter', 1.37, 0.91)
            w.cornice(roof, accent, 0.375)
            w.patch('granite', 0, L, H - 0.24, H + 0.63, 0.045)
            w.tile(accent, x, 0.142, roof - 0.327, L + 0.11, 0.394, 0.836)
            if w.f[0] > 0.4 and L > 5:
                w.glass(0.51, L - 0.51, H + 0.622, H + 3.372, 0.142, 1 if large else 2, 1.414)
                if w.f[0] > 0.75:
                    entry(x, accent, 2.88 if large else 2.013, layout)
                    w.panel(
                        sign('magnit') if large else labels['milesh'],
                        x,
                        0.487,
                        roof - 0.194,
                        min(L - 1.6, 10.32),
                        1.436 if large else 1.058,
                        accent,
                        0.243,
                    )
                else:
                    w.panel(
                        sign('magnit') if large else labels['milesh'],
                        x,
                        0.433,
                        roof - 0.146,
                        min(L - 1.48, 7.953),
                        1.083,
                        accent,
                        0.144,
                    )
            elif L > 10:
                w.tile('storm', x, 0.076, H + 1.545, 3.026, 0.32, 3.343)
                for j in range(16):
                    w.tile('seam', x, 0.236, H + 0.12 + 0.189 * j, 2.86, 0.05, 0.024)
                for s in (-1, 1):
                    w.tile('steel', x + 2.01 * s, 0.211, H + 0.46, 0.17, 0.185, 1.0)
                    w.tile('sun', x + 2.01 * s, 0.221, H + 0.724, 0.18, 0.184, 0.146)
        if layout == 'auto':
            cladding(w, H - 0.224, roof, 'silver', 0.767, 1.221)
            w.cornice(roof, 'azure', 0.315)
            w.patch('slate', 0, L, H - 0.224, H + 0.485, 0.053)
            if w.f[0] < -0.73:
                for i in range(7):
                    c = L * (i + 0.5) / 7
                    w.tile('coal', c, 0.069, H + 1.77, 3.949, 0.32, 3.77)
                    for j in range(11):
                        w.tile('bluegrey', c, 0.221, H + 0.157 + 0.313 * j, 3.674, 0.071, 0.296)
                    w.glass(c - 1.63, c + 1.63, H + 2.212, H + 2.68, 0.288, 0, 0.783)
                    w.tile('light', c, 0.261, H + 3.685, 0.821, 0.356, 0.133, True)
                w.panel(labels['service'], 0.705 * L, 0.365, H + 4.19, 7.416, 0.842, 'blue', 0.176)
                w.panel(labels['tire'], 0.219 * L, 0.365, H + 4.19, 7.416, 0.842, 'slate', 0.176)
            elif L < 10:
                w.panel(labels['service'], x, 0.245, H + 3.888, 6.638, 0.973, 'blue', 0.18)
                w.glass(1.7, L - 1.7, H + 1.4, H + 2.91, 0.132, 0, 0.87)
    return doors
