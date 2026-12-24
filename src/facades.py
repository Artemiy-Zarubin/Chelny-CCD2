"""High-detail street elevations aligned to the actual walls, entry points and shops in OSM."""

from scene import *
import polyakova as vp
import complex48
from dataclasses import dataclass, field
from cladding import PLATES
from frontsigns import sign, plate, numbers, uvtag, extensions
from finishes import SURFACE
from random import Random
from functools import lru_cache

SHOPS = {
    '55483257': [(1379, 2303, 'wb')],
    '55483296': [(1940, 2589, 'opt')],
    '52506868': [(1251, 2685, 'oz'), (1237, 2702, 'pharma')],
    '95860712': [(2520, 2969, 'oz')],
    '357665962': [(2591, 2683, 'oz')],
    '357667937': [(2559, 3181, 'oz'), (2542, 3211, 'magnit')],
    '430468354': [(2272, 2573, 'kas'), (2266, 2579, 'oz'), (2234, 2595, 'kb'), (2234, 2638, 'style')],
    '552174196': [(2509, 3291, 'five'), (2503, 3304, 'vprok')],
    '612231019': [(2429, 2642, 'five')],
    '729143292': [(2481, 2470, 'invitro'), (2486, 2480, 'oz')],
    '851453957': [(2349, 2847, 'medis')],
    '851453958': [(2338, 2813, 'five')],
    '955672642': [(2659, 3013, 'oz')],
    '1002418573': [(2378, 2867, 'oz')],
    'rel2152312_1205986393': [(2403, 3007, 'greenmarket'), (2424, 3030, 'five')],
    'rel16300971_1205976806': [(2391, 3248, 'magnit')],
}
CURVED = {'52506866', '52506867', '160955145'}
PANELTOWERS = {'52506863', '55483267', '55483270', '55483275', '55483290', '55483310', '55483325'}
PROMINENT = {
    '55483336',
    '55483296',
    '55483319',
    '55483284',
    '52506864',
    '52506868',
    '813684341',
    '813684342',
    '95860712',
    '430468354',
    '430468185',
    '430468355',
    '67195335',
    '160955146',
    '955672642',
    '160955147',
    '160955148',
    '160955149',
    'rel16300971_1205976806',
}
ARTWORK = (1583.0, 2811.0)
STREET_TOWERS = {'52506866': '25/07А', '52506867': '25/07Б'}


def numbered(label):
    return label in PLATES or label in numbers or label in extensions or label in complex48.HOUSES


def classify(k, t, floors, style):
    if k in vp.CUSTOM:
        return 'peters' if k in vp.PETERS else 'moskovsky'
    if k in vp.BRICK:
        return 'polybrick'
    if k in vp.PANELS:
        return 'stripes'
    if k in vp.COMFORT:
        return 'comfort'
    if k in PANELTOWERS:
        return 'tower'
    if k in STREET_TOWERS:
        return 'curve'
    if t['building'] == 'apartments' and t.get('addr:housenumber', '').startswith('26/') and floors >= 5:
        return 'panel'
    if style == 'loft' and t.get('addr:housenumber') == '65/07':
        return 'arch'
    return style


def detailed(k, t, style, d, p):
    if not style:
        return 0
    x, y = p.centroid.coords[0]
    if k in vp.MAPPED:
        return 2 if d < 153 or k in vp.BRICK or k in SHOPS else 1
    if k in PROMINENT | PANELTOWERS | CURVED or k in SHOPS:
        return 2
    if 1160 < x < 2780 and 2150 < y < 3485 and (style in ('curtain', 'arch', 'gold', 'loft') or d < 210):
        return 2 if d < 97 else 1
    if style == 'panel' and byid[k][1].get('addr:housenumber', '').startswith('48/'):
        return 1 if d < 150 else 0
    if style in ('panel', 'ochre') and d < 90 and y > 2040:
        return 1
    return 0


@lru_cache(None)
def pane(tag, i, trim=0.004):
    x = i % 4
    y = (i // 4) % 4
    return uvtag(tag, x / 4 + trim, y / 4 + trim, (x + 1) / 4 - trim, (y + 1) / 4 - trim)


def wrap(tag, l, r, z, t):
    if not tag.startswith('@'):
        return tag
    scale = SURFACE[tag][-1]
    u = (l / scale) % 1
    v = ((H - z) / scale) % 1
    return uvtag(tag, u, v - (t - z) / scale, u + (r - l) / scale, v)


@dataclass
class Wall:
    a: object
    o: tuple
    end: tuple
    entries: list = field(default_factory=list)
    stores: list = field(default_factory=list)

    def __post_init__(self):
        self.len = dist(self.o, self.end)
        self.s = norm((self.end[0] - self.o[0], self.end[1] - self.o[1]))
        self.f = self.s[1], -self.s[0]
        self.ang = atan2(self.s[1], self.s[0])

    def pt(self, x, e=0):
        return self.o[0] + self.s[0] * x + self.f[0] * e, self.o[1] + self.s[1] * x + self.f[1] * e

    def station(self, q):
        x = sum((q[i] - self.o[i]) * self.s[i] for i in range(2))
        x = max(0, min(self.len, x))
        return dist(self.pt(x), q), x

    def patch(self, tag, l, r, z, t, e=0):
        if r - l < 0.001 or t - z < 0.001:
            return
        self.a.panel(tag, self.pt(l, e), self.pt(r, e), z, t)

    def plaster(self, tag, l, r, z, t, e=0):
        self.patch(wrap(tag, l, r, z, t), l, r, z, t, e)

    def tile(self, tag, x, e, z, w, d, h, lid=False):
        self.a.box(tag, *self.pt(x, e), z, w, d, h, self.ang, lid)

    def slab(self, tag, l, r, e0, e1, z):
        self.a.quad(
            tag, (*self.pt(l, e0), z), (*self.pt(r, e0), z), (*self.pt(l, e1), z), (*self.pt(r, e1), z)
        )

    def cheeks(self, tag, l, r, z, t, e0, e1):
        self.a.panel(tag, self.pt(l, e0), self.pt(l, e1), z, t)
        self.a.panel(tag, self.pt(r, e1), self.pt(r, e0), z, t)

    def panel(self, tag, x, e, z, w, h, body='slate', depth=0.12):
        self.tile(body, x, e - depth / 2, z, w + 0.077, depth, h + 0.067, True)
        self.patch(tag, x - w / 2, x + w / 2, z - h / 2, z + h / 2, e + 0.012)

    def glass(self, l, r, b, t, e, row=1, span=1.69, frames=True):
        n = max(1, round((r - l) / span))
        c = (r - l) / n
        for i in range(n):
            self.patch(pane('@retail', 4 * row + i % 4), l + i * c, l + (i + 1) * c, b, t, e)
            if frames:
                self.tile(
                    'coal' if row < 2 else 'rail', l + i * c, e + 0.022, (b + t) / 2, 0.057, 0.091, t - b
                )
        if frames:
            self.tile('coal', r, e + 0.022, (b + t) / 2, 0.057, 0.09, t - b)
            for z in [b, t]:
                self.tile('slate', (l + r) / 2, e + 0.047, z, r - l, 0.111, 0.075)

    def cornice(self, roof, shell='parapet', height=0.66):
        self.tile(
            shell, self.len / 2, 0.01, roof + height / 2 - 0.021, self.len + 0.048, 0.394, height + 0.057
        )
        self.tile('steel', self.len / 2, 0.022, roof + height + 0.037, self.len + 0.105, 0.524, 0.096, True)


def walls(a, p, k):
    result = [Wall(a, u, v) for u, v in segments(list(p.exterior.coords)) if dist(u, v) > 0.025]

    def pick(q, minlen):
        options = [(w.station(q)[0], i, w) for i, w in enumerate(result) if w.len > minlen]
        if not options:
            return None, None, None
        d, _, w = min(options)
        return w, w.station(q)[1], d

    found = set()
    for n in byid[k][0]:
        info = nodes[n][-1]
        if n in found or info.get('entrance') not in ('yes', 'main', 'staircase', 'shop', 'home'):
            continue
        found.add(n)
        w, x, d = pick(local(n), 2.69)
        if w and d < 1.6:
            c = min(w.len - 1.3, max(x, 1.3))
            if all(abs(c - dx) > 1.9 for dx, _ in w.entries):
                w.entries.append((c, n))
    for x, y, key in SHOPS.get(k, []):
        w, c, d = pick((x, y), 4.5)
        if w and d < 20:
            c = max(2.15, min(w.len - 2.15, c))
            w.stores.append((c, key))
    return result


def entry(w, x, label, old, step):
    c = 'indigo' if old else 'navy'
    w.tile('concrete', x, 0.201, H + 1.317, 2.38, 0.47, 2.88)
    w.tile(c, x, 0.504, H + 1.303, 1.99, 0.16, 2.47)
    w.patch('shadow', x - 0.79, x + 0.79, H + 0.18, H + 2.42, 0.605)
    w.patch('teal' if old else 'rail', x - 0.727, x + 0.267, H + 0.239, H + 2.32, 0.619)
    w.patch(pane('@retail', 5), x + 0.329, x + 0.731, H + 0.37, H + 2.31, 0.623)
    w.tile('silver', x + 0.179, 0.69, H + 1.35, 0.032, 0.091, 0.54)
    w.tile('coal', x - 0.91, 0.617, H + 1.439, 0.165, 0.12, 0.323)
    w.tile('snow', x, 0.734, H + 2.566, 0.46, 0.165, 0.106)
    w.tile('slate', x, 0.994, H + 2.747, 3.2, 2.08, 0.16, True)
    w.tile(c, x, 2.018, H + 2.749, 3.296, 0.115, 0.218, True)
    for s in (-1, 1):
        w.tile('steel', x + s * 1.374, 1.765, H + 1.258, 0.061, 0.061, 2.913)
        w.tile('rail', x + s * 1.175, 1.35, H + 0.884, 0.055, 1.37, 0.057)
        for u in (0.7, 1.98):
            w.tile('rail', x + s * 1.175, u, H + 0.4, 0.055, 0.055, 0.976)
    for j in range(3):
        w.tile('granite' if old else 'concrete', x, 0.75 + 0.427 * j, H + 0.1 - 0.112 * j, 2.65, 0.53, 0.26)
    if numbered(label):
        w.panel(plate(label), x + 1.397, 0.185, H + 1.853, 0.736, 0.408, 'alum', 0.217)


def storefront(w, x, key, step):
    width = min(
        w.len - 0.26,
        4.0 if key not in ('opt', 'pharma', 'greenmarket') else 5.69,
        2 * min(x, w.len - x) - 0.09,
    )
    l = x - width / 2
    r = x + width / 2
    c = 'navy' if key in ('oz', 'wb', 'medis') else 'storm'
    w.tile(c, x, 0.276, H + 1.36, width, 0.606, 2.86)
    w.glass(l + 0.134, r - 0.134, H + 0.127, H + 2.39, 0.609, 3 if key in ('style', 'kas') else 2, 1.06)
    w.panel(sign(key), x, 0.856, H + 2.766, width - 0.156, 0.652 if key != 'opt' else 0.59, c, 0.33)
    w.tile('alum', x, 1.005, H + 3.16, width + 0.2, 2.01, 0.136, True)
    w.tile('shadow', x, 0.675, H + 1.262, 1.085, 0.14, 2.45)
    w.patch(pane('@retail', 6), x - 0.474, x + 0.474, H + 0.098, H + 2.368, 0.77)
    w.tile('alum', x + 0.365, 0.817, H + 1.1, 0.035, 0.092, 0.62)
    for j in range(2):
        w.tile('granite', x, 1.15 + 0.482 * j, H - 0.015 - 0.12 * j, 2.2, 0.7, 0.261)


def opening(w, l, r, z, t, skin, span, sill, head, i, deep, back=0.0):
    mid = (l + r) / 2
    x = mid - span / 2
    y = mid + span / 2
    b = z + sill
    h = t - head
    w.plaster(skin, l, x, z, t, back)
    w.plaster(skin, y, r, z, t, back)
    w.plaster(skin, x, y, z, b, back)
    w.plaster(skin, x, y, h, t, back)
    inset = back - (0.173 if deep else 0.099)
    w.cheeks('parapet', x, y, b, h, back, inset)
    w.slab('cream3', x, y, back + 0.066, inset, b)
    w.slab('warmgrey', x, y, inset, back, h)
    w.patch(pane('@windows', i), x, y, b, h, inset)
    if deep:
        w.patch('alum', x - 0.053, y + 0.053, b - 0.072, b, back + 0.067)
        w.slab('silver', x - 0.053, y + 0.053, back + 0.067, back - 0.032, b + 0.009)


def ac(w, x, y):
    w.tile('ivory', x, 0.255, y, 0.785, 0.353, 0.527, True)
    w.patch('granite', x - 0.301, x + 0.206, y - 0.206, y + 0.206, 0.441)
    for i in range(5):
        w.patch('plaster', x - 0.3, x + 0.204, y - 0.187 + i * 0.074, y - 0.155 + i * 0.074, 0.456)
    w.tile('steel', x, 0.22, y - 0.3, 0.727, 0.43, 0.048, True)
    w.tile('rail', x + 0.346, 0.089, y + 0.213, 0.035, 0.157, 0.568)


def spandrel(tag, i, f, m, seed):
    if tag == 'stripes':
        return vp.apron(m, f, i)
    if tag == 'comfort':
        return 'brick2' if f % 3 else 'sand'
    if tag == 'panel':
        if m in ('26/15', '26/12', '26/06', '26/08') and i % 3 != 2:
            return ['aqua', 'aqua', 'bluegrey', 'alum', 'aqua', 'ivory', 'alum'][
                (seed + i * 3 + f * 7 + (1 if (seed + i * f) % 9 == 3 else 0)) % 7
            ]
        return ['parapet', 'alum', 'ivory', 'faded', 'silver'][
            (i * 3 + f * 5 + seed + (f if (i * f) % 4 == 2 else 0)) % 5
        ]
    if tag == 'mosaic':
        return 'navy' if (f + i) % 5 else 'glaze'
    if tag == 'curve':
        return 'aqua' if i % 3 else 'ivory'
    if tag == 'curtain':
        return 'glaze' if i % 4 else 'shadowblue'
    if tag == 'gold' and m == '65/01':
        return 'blue' if f >= 6 else 'buff'
    if tag == 'gold':
        return 'cream' if (i + seed) % 3 else 'wheat'
    if tag == 'loft':
        return 'cinnabar' if (i + seed) % 3 else 'ivory'
    if tag == 'arch':
        return 'redorange' if i % 8 in (0, 1) and f % 3 == 0 else 'snow'
    if tag == 'tower':
        return 'ivory' if i % 2 else 'parapet'
    return 'glaze' if (i + seed) % 3 else 'warmgrey'


def balcony(w, l, r, z, t, reach, i, f, style, label, rand, seed, deep):
    old = style in ('panel', 'tower')
    glass = style in ('mosaic', 'curtain', 'loft')
    dark = glass or style == 'ochre'
    sill = 0.45 if glass else 1.051
    cap = t - 0.136
    apron = spandrel(style, i, f, label, seed)
    x = l + 0.066
    y = r - 0.066
    mid = (l + r) * 0.5
    rim = 'rail' if dark else 'white'
    opening = old and rand.randrange(10) == 0
    w.patch(apron, l, r, z, z + sill, reach)
    w.patch(rim, l, r, cap, t, reach)
    if opening:
        w.plaster('@cast', l, r, z + sill - 0.04, t, 0)
        w.patch(
            pane('@windows', rand.randrange(16)), l + 0.366, r - 0.366, z + sill - 0.008, t - 0.216, 0.015
        )
        w.slab('silver', l, r, reach, 0, z + sill)
        w.slab('warmgrey', l, r, 0, reach, t - 0.098)
        for k in range(1, 9):
            c = l + (r - l) * k / 9
            w.patch('rail', c - 0.014, c + 0.014, z + 0.161, z + sill - 0.057, reach + 0.033)
    else:
        w.patch(rim, l, x, z + sill, cap, reach)
        w.patch(rim, y, r, z + sill, cap, reach)
        face = rand.randrange(16) if old or not glass else rand.randrange(8)
        material = '@blues' if glass else '@windows'
        if glass:
            if f <= 2:
                row = 3
            elif f < 7:
                row = 2 if face % 3 else 3
            elif f < 12:
                row = 1 if face % 4 == 0 else 2
            else:
                row = 1 if face % 4 or f < 15 else 0
            face = row * 4 + (i + seed + face) % 4
        m = 2 if r - l > 2.32 and not glass else 1
        for g in range(m):
            lo = x + (y - x) * g / m
            hi = x + (y - x) * (g + 1) / m
            w.patch(pane(material, (face + g) % 16), lo, hi, z + sill, cap, reach - 0.014)
        if dark or deep:
            w.patch(rim, mid - 0.033, mid + 0.033, z + sill, cap, reach + 0.034)
            if glass:
                for q in (x + 0.27 * (y - x), y - 0.27 * (y - x)):
                    w.patch('navy', q - 0.027, q + 0.027, z + sill, cap, reach + 0.026)
                w.patch('rail', x, y, cap - 0.465, cap - 0.436, reach + 0.031)
        if deep:
            w.cheeks(rim, l, r, z + sill, cap, reach - 0.055, reach)
            w.slab(rim, l, r, reach + 0.036, reach - 0.036, z + sill)
    w.patch('silver' if dark else 'white', l, r, z, z + 0.104, reach + 0.048)
    w.patch(rim, l, r, z + sill - 0.079, z + sill + 0.009, reach + 0.045)
    if deep and old and not opening and rand.randrange(12) == 0:
        w.tile('steel', mid, reach + 0.135, z + sill - 0.29, r - l - 0.25, 0.36, 0.076, True)
        w.tile('cedar', mid, reach + 0.188, z + sill - 0.221, r - l - 0.409, 0.268, 0.123)
        w.tile('hedge', mid, reach + 0.209, z + sill - 0.127, r - l - 0.432, 0.302, 0.13)


def color_mosaic(w, l, r, z, t, i, f, seed):
    offset = (f // 2 * 3 + i * 5 + seed) % 17
    clr = ('cinnabar', 'cranberry', 'sun', 'orange2', 'black', 'black', 'cinnabar')[offset % 7]
    if offset in (0, 2, 3, 7, 9, 13, 16):
        if offset % 2 == 0:
            w.patch(clr, l + 0.015, l + 0.427, z + 0.012, t - 0.006, 0.039)
        else:
            w.patch(clr, r - 0.427, r - 0.022, z + 0.012, t - 0.006, 0.039)
    if offset in (1, 2, 5, 7, 10, 12, 16):
        w.patch(clr, l + 0.033, r - 0.028, z + 0.048, z + 0.678, 0.044)


def shortend(w, tag, label, k, base, roof, floors, step):
    wid = w.len
    mid = wid / 2
    skin = '@panel48' if label.startswith('48/') else '@cast'
    w.plaster(skin if tag in ('tower', 'panel') else '@brick', 0, wid, base, roof)
    if tag in ('tower', 'panel'):
        for j in range(1, floors):
            z = base + step * j
            w.patch('seam', 0, wid, z - 0.023, z + 0.015, 0.014)
        for j in range(1, 4):
            c = wid * j / 4
            w.patch('seam', c - 0.022, c + 0.011, base, roof, 0.018)
    art = k == '55483336' and dist(w.pt(mid), ARTWORK) < 2.8
    if art:
        w.patch(
            uvtag('@mir', 0.003, 0.003, 0.997, 0.997), 0.05, wid - 0.05, base + 0.048, roof + 0.57, 0.031
        )
    elif numbered(label):
        w.panel(plate(label), mid, 0.125, roof - 4.1, min(4.05, wid * 0.36), 1.983, 'alum', 0.174)
    w.cornice(roof, 'parapet' if tag in ('panel', 'tower') else 'buff')
    return int(art)


def bay_kind(style, label, n, i, L):
    col = min(n - 1 - i, i)
    if style == 'polybrick':
        return L > 16 and i % 6 in (1, 2, 4, 5) and (label == '63/3' or i % 12 not in (4, 5, 7, 8))
    if style == 'comfort':
        return L > 16 and i % 6 in (1, 4, 5)
    if style == 'stripes':
        return n >= 5 and i % 6 in (1, 4)
    if style == 'panel':
        return n >= 6 and i % 10 in ((1, 2, 6, 7) if label in ('25/08', '26/08') else (1, 4, 7, 8))
    if style == 'curve':
        return L > 5 and i % 3 == 1
    if style == 'tower':
        return (L < 18 and col == 0) or (L >= 18 and col in (0, 2, 3))
    if style == 'mosaic':
        return col >= 3 if L > 26 else col in (1, 2)
    if style == 'loft':
        return (L >= 7 and col <= 1) or 2.8 < L < 4.2
    if style == 'gold' and label == '65/02':
        return col == 0
    if style == 'gold':
        return n >= 4 and i % 6 in (1, 3, 4)
    if style == 'curtain':
        return n > 3 and col % 6 in (0, 1, 2, 4, 5)
    if style == 'arch':
        return n >= 5 and i % 8 in (0, 1, 3, 4)
    if style == 'ochre':
        return n >= 4 and i % 6 in (2, 3, 5)
    return False


def main_skin(tag, label, k, i, f):
    if tag == 'stripes':
        return vp.paint(label, f, i)
    if tag in ('polybrick', 'comfort'):
        return '@brick' if f else '@kiln'
    if tag == 'gold' or tag == 'ochre':
        return '@brick' if f > 0 else '@kiln'
    if label.startswith('48/'):
        return '@panel48'
    if tag == 'panel' or tag == 'tower':
        return '@cast' if f else ('@stucco' if label in ('26/15', '26/08', '26/12') else '@cast')
    if tag == 'curve':
        return 'ivory' if i % 3 else 'aqua'
    if tag == 'loft':
        return 'snow' if i % 4 else 'cinnabar'
    if tag == 'arch' and label not in ('65/13А', '65/13Б', '65/19'):
        return '@brick' if i % 6 not in (2, 3) else '@kiln'
    if tag == 'curtain' and f <= 1:
        return '@stucco'
    return 'white'


def house(a, p, k, t, floors, style, lod, seed, base):
    from architecture import polygon
    from housing import arch_profile

    rng = Random(seed + 799)
    label = STREET_TOWERS.get(k, t.get('addr:housenumber', ''))
    old = style in ('panel', 'tower')
    step = 2.805 if old and floors <= 9 else 2.865 if old else 3.04
    base = H + 0.632 if old else H + 0.406
    roof = base + floors * step
    exterior = walls(a, p, k)
    record = dict(
        osm=k,
        address=label,
        style=style,
        detail=lod,
        entry_nodes=[],
        shopfronts=[],
        murals=0,
        roof_m=round(roof - H, 3),
        rooms=0,
        balconies=0,
    )
    deep = lod == 2
    for ring in p.interiors:
        for u, v in segments(list(ring.coords)):
            if dist(u, v) < 0.05:
                continue
            w = Wall(a, u, v)
            w.plaster('@stucco', 0, w.len, H - 0.28, roof + 0.66)
            n = max(1, round(w.len / 3.2))
            if w.len > 2.58:
                for i in range(n):
                    mid = w.len * (i + 0.5) / n
                    for j in range(floors):
                        w.patch(
                            pane('@windows', rng.randrange(16)),
                            mid - 0.809,
                            mid + 0.809,
                            base + step * j + 0.8,
                            base + step * j + 2.333,
                            0.027,
                        )
    polygon(a, 'storm', p, roof + 0.02)
    for num, w in enumerate(exterior):
        L = w.len
        w.plaster('@stucco' if not old else 'dust', 0, L, H - 0.297, base)
        if old:
            w.patch('bluegrey', 0, L, base - 0.35, base, 0.018)
        if L < 2.1:
            w.plaster(main_skin(style, label, k, 0, 2), 0, L, base, roof)
            w.cornice(roof)
            continue
        if not w.entries and not w.stores and k in vp.MAPPED and 12.35 <= L <= 16.93:
            vp.end(w, style, label, base, roof, floors, step, record, opening, plate)
            continue
        if (
            not w.entries
            and not w.stores
            and (
                style == 'panel'
                and 8.44 < L < 15.2
                or (style in ('gold', 'ochre', 'arch') and 11.6 < L < 14.94 and k not in CURVED)
            )
        ):
            record['murals'] += shortend(w, style, label, k, base, roof, floors, step)
            continue
        n = max(1, round(L / (2.95 if style != 'curtain' else 2.63)))
        if style == 'mosaic' and L > 26:
            n = 12
        if style == 'polybrick' and L > 29:
            n = max(6, round(L / 18.535) * 6)
        if k in CURVED and 6.4 < L < 9.3:
            n = 3
        cell = L / n
        shell = 'buff' if style in ('gold', 'ochre') else 'alum' if old else 'white'
        for i in range(n):
            l = i * cell
            r = l + cell
            mid = (l + r) / 2
            col = min(i, n - 1 - i)
            bay = bay_kind(style, label, n, i, L)
            staircase = any(l <= x < r for x, _ in w.entries)
            if staircase and (old or k in vp.MAPPED):
                bay = False
            reach = {
                'polybrick': 0.985,
                'stripes': 0.866,
                'comfort': 0.737,
                'gold': 0.858,
                'mosaic': 0.126 if col == 5 else 0.411,
                'loft': 0.49,
                'arch': 0.62,
                'curtain': 0.373,
                'panel': 0.966,
                'tower': 0.809,
                'curve': 0.466,
            }.get(style, 0.65)
            if bay:
                w.cheeks('redbrick' if style == 'polybrick' else shell, l, r, base + step, roof, 0, reach)
                w.slab('shadow', l, r, 0, reach, base + step)
                w.slab('alum', l, r, reach + 0.06, 0, roof)
                if deep:
                    for side in [l + 0.035, r - 0.035]:
                        w.tile(
                            'rail'
                            if style in ('mosaic', 'curtain')
                            else 'redbrick'
                            if style == 'polybrick'
                            else 'alum',
                            side,
                            reach + 0.017,
                            (roof + base + step) / 2,
                            0.063,
                            0.099,
                            roof - base - step,
                        )
            for f in range(floors):
                z = base + f * step
                top = z + step
                skin = main_skin(style, label, k, i, f)
                occupied = f == 0 and (
                    any(abs(mid - x) < 1.056 for x, _ in w.entries)
                    or any(abs(mid - x) < 1.775 for x, _ in w.stores)
                )
                if occupied:
                    w.plaster(skin, l, r, z, top)
                elif f and bay:
                    record['balconies'] += 1
                    if style == 'polybrick':
                        vp.bay(w, l, r, z, top, reach, f, i, label, pane, seed, deep)
                    else:
                        balcony(w, l, r, z, top, reach, i, f, style, label, rng, seed, deep)
                else:
                    record['rooms'] += 1
                    wide = min(
                        cell - 0.34,
                        (1.27 if staircase else 1.94 if i % 7 in (1, 3, 6) else 1.532)
                        if old
                        else (1.72 if i % 3 else 1.969),
                    )
                    sill = 0.783 if old else 0.758
                    head = step - sill - (1.468 if old else 1.647)
                    if staircase:
                        sill = 0.966
                        head = 0.438
                    choice = rng.randrange(16)
                    if deep:
                        opening(w, l, r, z, top, skin, wide, sill, head, choice, f < 4 or old)
                    else:
                        w.plaster(skin, l, r, z, top)
                        w.patch(
                            pane('@windows', choice),
                            mid - wide / 2,
                            mid + wide / 2,
                            z + sill,
                            top - head,
                            0.04,
                        )
                    if style == 'mosaic' and col <= 2:
                        color_mosaic(w, l, r, z, top, i, f, seed)
                    if (
                        deep
                        and f
                        and cell > 2.464
                        and rng.randrange(19) == 0
                        and not staircase
                        and style not in ('mosaic', 'curtain')
                    ):
                        ac(w, mid + 0.554, z + 0.362)
                if style == 'stripes' and not (bay and f):
                    vp.relief(w, l, r, z, top, label, f, i, staircase)
                if (old or style == 'stripes') and not (bay and f):
                    w.patch('seam', l, r, z, z + 0.034, 0.019)
                    w.patch('seam', l, l + 0.032, z + 0.034, top, 0.019)
            if style == 'curtain' and not bay:
                color = 'meadow' if (i // 6 + seed) % 2 else 'lime'
                for x in (l + 0.159, r - 0.159):
                    w.tile(
                        color,
                        x,
                        0.128,
                        (base + 2 * step + roof) * 0.5,
                        0.343,
                        0.285,
                        roof - base - 2 * step + 0.725,
                    )
            if style == 'arch' and label in ('65/13А', '65/13Б') and i % 8 == 6:
                for o in (-1, 1):
                    w.tile(
                        'orange2',
                        mid + o * cell * 0.591,
                        0.104,
                        (base + roof) * 0.5,
                        0.41,
                        0.226,
                        roof - base + 0.632,
                    )
                arch_profile(a, w.pt, mid, roof - 1.42, cell * 0.605, 0.246)
            if style == 'gold' and label == '65/01' and not i % 9:
                w.tile('buff', mid, -0.211, roof + 1.052, cell + 0.04, 1.34, 2.1)
                w.panel(pane('@retail', 1), mid, 0.572, roof + 1.21, 0.86, 1.351)
            if not bay and deep and i % 9 == 2 and all(abs(x - l) > 0.63 for x, _ in w.entries):
                w.tile('rail', l + 0.107, 0.11, (base + roof) / 2, 0.11, 0.14, roof - base)
                for j in range(0, floors, 3):
                    w.tile('slate', l + 0.107, 0.106, base + j * step + 0.47, 0.151, 0.185, 0.067)
            if old and i % 4 == 0 and cell > 2.11:
                w.patch('slate', mid - 0.317, mid + 0.317, H + 0.134, H + 0.386, 0.05)
        for x, key in w.stores:
            storefront(w, x, key, step)
            record['shopfronts'].append(dict(skin=key, point=[round(v, 2) for v in w.pt(x)]))
        for x, node in w.entries:
            if all(abs(x - q) > 3.01 for q, _ in w.stores):
                entry(w, x, label, old, step)
                if style == 'polybrick':
                    w.tile('white', x, 2.104, H + 2.754, 3.349, 0.122, 0.252, True)
                record['entry_nodes'].append(dict(node=node, point=[round(v, 2) for v in w.pt(x)]))
        w.cornice(roof, shell, 0.894 if style in ('mosaic', 'curtain') else 0.66)
        if L > 18 and numbered(label) and (len(exterior) < 6 or L > 40):
            x = min(5.0, L * 0.18)
            if k in vp.MAPPED:
                px = cell * 0.5
                w.panel(
                    plate(label),
                    px,
                    0.143,
                    roof - step + 0.316,
                    min(1.788, cell - 0.25),
                    0.581,
                    'alum',
                    0.18,
                )
            elif style in ('curtain', 'mosaic', 'loft'):
                w.panel(plate(label), x, 0.29, roof + 0.413, 1.95, 0.824, 'alum', 0.119)
            elif all(abs(x - y) > 1.65 for y, _ in w.entries + w.stores):
                w.panel(plate(label), x, 0.148, base + 0.355, 1.384, 0.63, 'alum', 0.193)
    cap = []
    for w in exterior:
        for x, _ in w.entries:
            u = w.pt(x, -4.58)
            if not p.contains(Point(u)) or any(dist(u, v) < 10 for v in cap):
                continue
            cap.append(u)
            h = 2.86 if floors >= 9 else 1.024
            w.tile('parapet', x, -4.58, roof + h / 2, 4.583, 3.456, h)
            w.tile('slate', x, -4.58, roof + h + 0.103, 4.82, 3.755, 0.212)
            w.tile('shingle', x + 2.71, -4.573, roof + 0.734, 1.377, 1.27, 1.682)
            if deep:
                w.tile('steel', x + 0.27, -4.15, roof + h + 1.896, 0.064, 0.064, 3.84)
                for z in (0.6, 0.82, 1.14, 1.48):
                    w.tile('rail', x + 0.27, -4.15, roof + h + z, 1.64, 0.049, 0.043)
                if h > 2:
                    for j in range(6):
                        w.patch(
                            'storm',
                            x - 0.757,
                            x + 0.757,
                            roof + 1 + 0.129 * j,
                            roof + 1.07 + 0.129 * j,
                            -2.841,
                        )
    if floors >= 9 and not cap:
        u = p.representative_point()
        if u.distance(p.boundary) > 2.049:
            a.box('parapet', u.x, u.y, roof + 1.405, 4.3, 3.292, 2.82, exterior[0].ang)
            a.box('slate', u.x, u.y, roof + 2.896, 4.451, 3.45, 0.186, exterior[0].ang)
    return roof - H + 0.894, record
