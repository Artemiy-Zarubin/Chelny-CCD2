"""Procedural 2k facade, sign and street-detail atlas. No third-party photos embedded."""

from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import math, io, random
from fonts import BOLD as FONT, NARROW

COLORS = {
    'ivory': '#d7d4c7',
    'panel': '#c5c7c3',
    'cream': '#ddd6ba',
    'white': '#e4e6df',
    'slate': '#364654',
    'silver': '#939ea2',
    'parapet': '#aaafb0',
    'wet': '#8295a1',
    'turquoise': '#457982',
    'teal': '#397c87',
    'yellow': '#e5ad31',
    'azure': '#2c6190',
    'cedar': '#af6637',
    'orange': '#ec5d1b',
    'shadow': '#353b42',
    'black': '#202b34',
    'storm': '#525e63',
    'steel': '#697681',
    'grass': '#76844a',
    'lawn': '#839b58',
    'soil': '#714d3f',
    'hedge': '#456238',
    'tile': '#b59d89',
    'pink': '#ba806f',
    'rust': '#993e2e',
    'plinth': '#47484b',
    'pavement': '#a7a69e',
    'line': '#f3f4ea',
    'gold': '#e7bd53',
    'bus': '#4782a4',
    'reflect': '#e3f83a',
    'water': '#5f9da9',
    'glaze': '#314c60',
    'shadowblue': '#273445',
    'green': '#39823e',
    'red': '#b52e28',
    'flower': '#a34052',
    'cream2': '#bdb39d',
    'terracotta': '#b07455',
    'bronze': '#826755',
    'paint': '#dbdbd8',
    'rail': '#657586',
    'light': '#eee9d9',
    'tan': '#d7bf9c',
    'zebra': '#edede4',
    'moss': '#65753a',
    'road': '#525456',
    'wood': '#b78658',
    'blue': '#175086',
    'marble': '#c4bcb0',
    'concrete': '#9e9c94',
    'redbrick': '#965747',
    'bluegrey': '#80919b',
}
COLORS.update(
    {
        'cobalt': '#194a9b',
        'indigo': '#173e84',
        'brightblue': '#145bb2',
        'snow': '#f1f1ef',
        'cranberry': '#b51c27',
        'cinnabar': '#ca3020',
        'sun': '#ee9915',
        'wheat': '#d6a669',
        'buff': '#e2bc82',
        'sand': '#e3ceac',
        'brick': '#c88955',
        'mint': '#60a752',
        'lime': '#a4cb4d',
        'meadow': '#0a8846',
        'aqua': '#b0d7e3',
        'pacific': '#3c697a',
        'warmgrey': '#807776',
        'shingle': '#5f6969',
        'coal': '#272c31',
        'wine': '#78323a',
        'navy': '#243850',
        'dust': '#6d7172',
        'tarp': '#414843',
        'rubber': '#1f2021',
        'tire': '#2d3034',
        'alum': '#cacdd0',
        'rim': '#8c959b',
        'brake': '#961715',
        'daylight': '#eeeede',
        'granite': '#8d8a85',
        'crushed': '#72716a',
        'asphalt': '#58595a',
        'pylon': '#414c50',
        'cream3': '#e5e2d4',
        'lemon': '#ffce17',
        'fir': '#274c33',
        'redorange': '#e95128',
        'orange2': '#eb7122',
        'brick2': '#b8774b',
        'plaster': '#d8dcdd',
        'shutter': '#273540',
        'rosy': '#c79785',
        'mint2': '#94ad8c',
        'butter': '#d5c87d',
        'brick3': '#b7654d',
        'ochre': '#cf8535',
        'lilac': '#abb3c6',
        'frost': '#cededb',
        'pinktile': '#cfad9c',
        'ocean': '#3c6382',
        'basalt': '#494f50',
        'clay': '#a54b37',
        'faded': '#d4d7d4',
        'sandstone': '#cbb193',
        'seam': '#939691',
        'stopblue': '#1b5286',
        'tramslab': '#818683',
        'orangeglass': '#aa4730',
        'cedar2': '#7a4521',
        'pearl': '#ede7d6',
        'sandglass': '#6f685c',
        'warm': '#ecd699',
        'grass52': '#59c92c',
        'tangerine': '#ff751a',
        'apple': '#46ad32',
        'scarlet': '#bb3336',
        'peachstone': '#cfa383',
        'charcoal': '#363332',
        'tobacco': '#66514a',
        'bronze': '#553e33',
        'pearlpaint': '#f1e5d6',
        'sandpaint': '#ccb395',
    }
)
PLATES = [
    '65/01',
    '65/02',
    '65/03',
    '65/04',
    '65/05',
    '65/06',
    '65/07',
    '65/10',
    '65/13А',
    '65/13Б',
    '65/14',
    '65/15',
    '65/15А',
    '65/17',
    '65/18',
    '65/19',
    '65/20',
    '65/21',
    '64/01',
    '64/02',
    '64/08',
    '64/10',
    '26/08',
    '26/10',
    '25/08',
    '25/09',
    '28/01',
    '28/02',
    '28/05',
    '27/01',
    '26/12',
    '25/15Н',
]


def draw():
    sheet = Image.new('RGB', (2048, 2048), '#aaaaaa')
    slots = {}
    rng = random.Random(1650)

    def place(key, x, y, w=1, h=1, bg='#cccccc', scale=1):
        assert key not in slots, key
        x, y, w, h = [int(v * 128) for v in (x, y, w, h)]
        assert x + w <= 2048 and y + h <= 2048, (key, x + w, y + h)
        slots[key] = [(x + 3) / 2048, (x + w - 3) / 2048, (y + 3) / 2048, (y + h - 3) / 2048]
        img = Image.new('RGB', (w * scale, h * scale), bg)
        d = ImageDraw.Draw(img)

        def done():
            sheet.paste(img.resize((w, h), Image.Resampling.LANCZOS) if scale != 1 else img, (x, y))

        return d, done

    def box(d, rect, color):
        d.rectangle(rect, fill=color)

    def words(d, text, xy, w, h, ink, font=NARROW):
        pt = int(h)
        while pt > 6:
            face = ImageFont.truetype(font, pt)
            if d.textlength(text, font=face) < w:
                break
            pt -= 1
        d.text(xy, text, font=face, fill=ink, anchor='mm')

    for j, (tag, clr) in enumerate(COLORS.items()):
        d, done = place(tag, (j % 64) * 0.25, (j // 64) * 0.25, 0.25, 0.25, bg=clr, scale=4)
        rgb = tuple(bytes.fromhex(clr[1:]))
        for _ in range(620):
            off = rng.randrange(-13, 10)
            x = rng.randrange(128)
            y = rng.randrange(128)
            col = tuple(max(0, min(255, p + off)) for p in rgb)
            d.line([x, y, x + rng.choice([0, 1, 3]), y], fill=col, width=1)
        if tag in ['tile', 'pink', 'pavement', 'marble']:
            for y in range(0, 128, 16):
                d.line([0, y, 128, y], fill=tuple(p - 15 for p in rgb))
                for x in range((y // 16 % 2) * 16, 128, 32):
                    d.line([x, y, x, y + 16], fill=tuple(p - 20 for p in rgb))
        done()
    from extra_atlas import modern, posters

    modern(place, words, PLATES)
    for j in range(64):
        group = j // 16
        bg = rng.choice(
            [
                ('#c8c9c4', '#d4d3cc', '#cfcfc6'),
                ('#ded9ca', '#d8d1bd', '#e7e3cf'),
                ('#b5bdbe', '#c2c8ce', '#bfc1bf'),
                ('#a8a299', '#b7a89d', '#cebea9'),
            ][group]
        )
        d, done = place('apt' + str(j), j % 16, 4 + group, bg=bg)
        for k in range(200):
            x, y = rng.randint(0, 127), rng.randint(0, 127)
            d.line([x, y, x, y + rng.randint(0, 3)], fill=rng.choice([bg, '#c7c6bb', '#c6c6bf', '#bdbbb2']))
        d.line([(3, 3), (3, 124), (124, 124)], fill='#8b8d89', width=2)
        d.line([(5, 4), (5, 122), (124, 122)], fill='#dfdfd7', width=1)
        width = 82 if j % 3 == 0 else 69 if j % 5 else 57
        a = (128 - width) // 2
        b = a + width
        box(d, (a - 4, 17, b + 3, 88), '#8f8e87')
        box(d, (a - 1, 18, b, 85), '#6b6a65')
        frame = rng.choice(['#f3f1e7', '#ced2d3', '#fbfcf6', '#b6bac0'])
        box(d, (a, 20, b, 84), frame)
        parts = 3 if width > 75 else 2
        for k in range(parts):
            u = a + round(width * k / parts) + 3
            v = a + round(width * (k + 1) / parts) - 3
            col = rng.choice(
                ['#435568', '#394552', '#344658', '#657079', '#546574', '#828987', '#42484e', '#34485c']
            )
            box(d, (u, 23, v, 80), col)
            box(d, (u, 23, v, 27), '#344451')
            if rng.random() < 0.54:
                shade = rng.choice(['#aeb4b9', '#81888f', '#9a9c92', '#7a7c7b', '#bbad9a'])
                x = u + rng.randint(5, 12)
                d.polygon([(u, 26), (x, 26), (u + 3, 56), (x + 2, 79), (u, 79)], fill=shade)
                d.line([u + 2, 27, u + 2, 77], fill='#81878b')
            if rng.random() < 0.33:
                box(d, (u, 37, v, 39), frame)
            d.line([u, 79, v, 79], fill='#a1abb2')
        box(d, (a - 3, 85, b + 4, 87), '#edeadd')
        d.line([a - 2, 88, b + 4, 88], fill='#676e6c', width=2)
        if j % 7 == 3:
            box(d, (b - 24, 92, b + 3, 108), '#878881')
            box(d, (b - 22, 92, b + 5, 106), '#e1e3dc')
            d.ellipse((b - 19, 93, b - 7, 105), fill='#747571', outline='#aeafb0')
        done()
    for j in range(16):
        d, done = place(
            'bal' + str(j), j, 8, bg=rng.choice(['#e3e1d7', '#c2cacd', '#d5d4ce', '#b0bfc5', '#d5cab3'])
        )
        frame = rng.choice(['#ecefe6', '#dfdedb', '#b2aea1'])
        box(d, (0, 0, 127, 7), '#919ca1')
        box(d, (2, 7, 125, 81), frame)
        for k in range(4):
            x = 5 + 30 * k
            glass = rng.choice(
                ['#55626d', '#394553', '#2c4054', '#77828e', '#949892', '#76736a', '#829299', '#5e6876']
            )
            box(d, (x, 10, x + 26, 77), glass)
            d.line([x, 12, x + 26, 12], fill='#394146', width=4)
            if (k + j) % 3 == 0:
                d.line([x, 28, x + 26, 28], fill=frame, width=2)
            if rng.random() < 0.24:
                box(d, (x + 6, 15, x + 25, 68), '#919894')
        box(d, (0, 82, 127, 85), '#666e70')
        for k in range(5, 126, 6):
            d.line([k, 86, k, 120], fill='#adb2b4')
        box(d, (0, 121, 127, 125), '#858580')
        done()
    for i in range(16):
        d, done = place('glass' + str(i), i, 9, bg='#354d60')
        for j in range(2):
            for k in range(2):
                base = (
                    rng.choice([(37, 70, 91), (37, 59, 80), (58, 81, 104), (69, 93, 119), (42, 92, 115)])
                    if i < 8
                    else rng.choice([(25, 44, 58), (43, 58, 66), (74, 77, 76), (52, 65, 72)])
                )
                for y in range(64):
                    rgb = tuple(int(c * (1.15 - y * 0.005)) for c in base)
                    d.line([k * 62, 2 + j * 62 + y, k * 62 + 62, 2 + j * 62 + y], fill=rgb)
        for k in [3, 65, 125]:
            d.line([k, 0, k, 128], fill='#9eabb0', width=2)
            d.line([0, k, 128, k], fill='#a0a8a9', width=2)
        done()
    labels = [
        ('palitra', 'ПАЛИТРА', '#e4dfcd', '#194f91'),
        ('tower', '2.18', '#17364e', '#eff6f5'),
        ('hall', 'МЭРИЯ', '#514f47', '#f7da8a'),
        ('chul', 'просп. ЧУЛМАН', '#20497d', 'white'),
        ('market', 'ПРОДУКТЫ', '#975140', '#fff9da'),
        ('drug', 'АПТЕКА', '#1c764d', '#fffdf4'),
        ('bakery', 'ПЕКАРНЯ', '#f5e3bb', '#854421'),
        ('cafe', 'КАФЕ', '#603f30', '#efe4cf'),
        ('mira', 'просп. МИРА', '#20497d', 'white'),
        ('tufana', 'просп. ХАСАНА ТУФАНА', '#20497d', 'white'),
        ('syu', 'просп. СЮЮМБИКЕ', '#20497d', 'white'),
        ('bel', 'просп. РАИСА БЕЛЯЕВА', '#20497d', 'white'),
        ('kamaz', 'ул. КОМАНДЫ КАМАЗ-МАСТЕР', '#20497d', 'white'),
        ('mos', 'МОСКОВСКИЙ просп.', '#20497d', 'white'),
        ('vah', 'просп. ВАХИТОВА', '#20497d', 'white'),
        ('azat', 'ПЛОЩАДЬ АЗАТЛЫК', '#20497d', 'white'),
        ('stopline', 'СТОП', '#efefe9', '#292728'),
        ('a601', '6 / 01', '#1b446b', '#f2f2ef'),
        ('a1703', '17 / 03', '#1b446b', '#f2f2ef'),
        ('a301', '3 / 01', '#1b446b', '#f2f2ef'),
        ('letter', 'НАБЕРЕЖНЫЕ ЧЕЛНЫ', '#1f5795', '#f8f8f0'),
        ('garage', 'ПАРКОВКА', '#11357c', 'white'),
        ('monday', 'КОФЕ', '#202a2d', '#ffecda'),
        ('store', 'МАГАЗИН', '#625395', '#ffffff'),
    ]
    for i, (tag, title, bg, ink) in enumerate(labels):
        d, done = place(tag, i % 8 * 2, 10 + (i // 8) * 0.5, 2, 0.5, bg, 2)
        if 8 <= i <= 19 or tag == 'chul':
            d.rounded_rectangle((7, 7, 504, 120), 7, outline=ink, width=4)
        words(d, title, (255, 62), 464, 94, ink, FONT if i < 8 or 16 <= i <= 19 else NARROW)
        done()
    posters(place, words)
    assert len(COLORS) <= 128
    sheet.save('work/cladding.png')
    finish(sheet, slots)
    return slots


METAL = ('steel', 'silver', 'alum', 'rim', 'rail', 'reflect', 'storm', 'slate')
GLASS = ('glaze', 'shadowblue', 'sandglass', 'orangeglass')
LETTERS = ('palitra', 'tower', 'market', 'drug', 'bakery', 'cafe', 'monday', 'store', 'garage')

SHINING = set(
    'kari mv dns coffee dodo burger temp dub vostok magnit pyat pharma clever akibank clinic mil '
    'essen crossroads kids center bread dk organ'.split()
)


def finish(sheet, slots):
    """Gloss of metal and glass, and shop signs that glow in the dark."""
    mask = Image.new('RGB', sheet.size, (0, 190, 255))
    night = Image.new('RGB', sheet.size)
    for key, (l, r, t, b) in slots.items():
        spot = [round(v * 2048) for v in (l, t, r, b)]
        cell = (spot[0] - 3, spot[1] - 3, spot[2] + 3, spot[3] + 3)
        if key in METAL:
            mask.paste((92, 128, 255), cell)
        elif key in GLASS:
            mask.paste((120, 40, 255), cell)
        elif key in LETTERS or key in SHINING:
            mask.paste((0, 110, 255), cell)
            night.paste(sheet.crop(cell).point(lambda v: v * 5 // 8), cell)
    folder = Path('work/textures')
    folder.mkdir(parents=True, exist_ok=True)
    mask.save(folder / 'CladdingMask.png')
    night.save(folder / 'CladdingNight.png')


if __name__ == '__main__':
    print(len(draw()))
