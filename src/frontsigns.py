"""Cyrillic lettering made for the district. Material coordinates are shared by all LODs."""

from PIL import Image, ImageFont, ImageDraw
from pathlib import Path
from functools import lru_cache

SIZE = 2048
ink = '#142837'
snow = '#f4f4ef'
blue = '#19437c'
names = [
    ('ess', 'ЭССЕН', '#b21422', snow),
    ('crossroads', 'Перекрёсток', snow, '#128546'),
    ('bread', 'ЧЕЛНЫ-ХЛЕБ', '#14733b', snow),
    ('udacha', 'ГОСПОЖА УДАЧА', '#362826', '#f6df92'),
    ('pharma', 'ФАРМЛЕНД', snow, '#088340'),
    ('vprok', 'ВПРОК', '#f6d641', '#b82225'),
    ('klin4', 'ДЕТСКАЯ  ПОЛИКЛИНИКА  № 4', '#f0f3f4', '#1d5681'),
    ('klin7', 'ПОЛИКЛИНИКА  № 7', snow, '#12677d'),
    ('school', 'ШКОЛА  № 42', '#2a4159', snow),
    ('liceum', 'ЛИЦЕЙ  № 42', '#23384f', snow),
    ('med', 'МРТ  ЭКСПРЕСС', snow, '#137b8f'),
    ('kama', 'КАМА', '#206c91', snow),
    ('esstc', 'ТОРГОВЫЙ  ЦЕНТР', '#f3f1e8', '#2e4a86'),
    ('essgreen', 'СУПЕРМАРКЕТ', '#1a8552', snow),
    ('opt', 'КОНКОР-ОПТИКА', '#00797b', snow),
    ('esspark', 'P    ПАРКОВКА     →', blue, snow),
]
stores = [
    ('oz', 'OZON', '#1254de', snow),
    ('wb', 'WB', '#9b217d', snow),
    ('kb', 'Красное & Белое', '#ae141a', snow),
    ('kas', 'КАШАЛОТИК', '#40aabc', snow),
    ('magnit', 'МАГНИТ', '#b51926', snow),
    ('five', 'Пятёрочка', snow, '#ba2724'),
    ('medis', 'МЕДИС', snow, '#198982'),
    ('greenmarket', 'Green  маркет', '#2f713d', snow),
    ('style', 'STILMAN', '#30343c', snow),
    ('access', 'ВХОД', blue, snow),
    ('auto', 'ВЫЕЗД', blue, snow),
    ('in', 'ВЪЕЗД', blue, snow),
    ('park', 'P', blue, snow),
    ('hall', 'ВХОД   1', blue, snow),
    ('hall2', 'ВХОД   2', blue, snow),
    ('invitro', 'ИНВИТРО', '#0e8a94', snow),
]
numbers = [
    '25/06',
    '25/07А',
    '25/07Б',
    '25/08',
    '25/09',
    '25/16',
    '26/06',
    '26/08',
    '26/12',
    '26/15',
    '26/18А',
    '26/18Б',
    '26/21',
    '26/26',
    '26/01',
    '26/23',
    '64/1',
    '64/2',
    '64/3',
    '64/04',
    '64/05',
    '64/06',
    '64/07',
    '64/09',
    '64/08',
    '64/10',
    '65/20',
    '65/21',
    '65/13А',
    '65/13Б',
    '65/01',
    '65/02',
]
extensions = [
    '63/1',
    '63/2',
    '63/3',
    '63/07',
    '63/08',
    '63/09',
    '63/10',
    '63/13',
    '63/15',
    '63/1А',
    '63/1Б',
    '2А',
    '2В',
    '10А',
    '10Б',
    '10Г',
    '10Г/1',
    '10Г/2',
    '10В',
    '27/14',
    '27/15',
    '27/16',
    '52/34',
]


def spec():
    for i, rec in enumerate(names):
        yield (*rec, i % 2 * 1024, i // 2 * 128, 1024, 128)
    for i, rec in enumerate(stores):
        yield (*rec, i % 4 * 512, 1024 + i // 4 * 128, 512, 128)
    for i, key in enumerate(numbers):
        yield 'n' + key, key, blue, snow, i % 8 * 256, 1536 + i // 8 * 128, 256, 128


def uvtag(key, l, t, r, b):
    return key, ((l, b), (r, b), (l, t), (r, t))


coords = {
    key: uvtag('@storeboards', (x + 5) / SIZE, (y + 5) / SIZE, (x + w - 5) / SIZE, (y + h - 5) / SIZE)
    for key, _, _, _, x, y, w, h in spec()
}


def sign(key):
    return coords[key]


def plate(key):
    if key.startswith('48/'):
        from complex48 import plate as local

        return local(key)
    if key in extensions:
        from street_atlas import addresses

        return addresses[key]
    return coords['n' + key] if key in numbers else 'num' + key


@lru_cache(None)
def font(size, bold):
    from fonts import BOLD, NARROW

    return ImageFont.truetype(BOLD if bold else NARROW, size)


def design():
    img = Image.new('RGB', (SIZE, SIZE), blue)
    d = ImageDraw.Draw(img)
    for key, text, bg, fg, x, y, w, h in spec():
        d.rectangle((x, y, x + w - 1, y + h - 1), bg)
        if key.startswith('n') or key in ('auto', 'in', 'park', 'hall', 'hall2'):
            d.rounded_rectangle((x + 10, y + 10, x + w - 11, y + h - 11), 9, outline=snow, width=3)
        bold = key not in ('klin4', 'klin7', 'esstc', 'essgreen', 'udacha')
        tracking = {
            'ess': 11,
            'school': 3,
            'liceum': 3,
            'udacha': 4,
            'bread': 3,
            'access': 4,
            'kama': 12,
        }.get(key, 0)
        for size in range(132, 12, -2):
            f = font(size, bold)
            wid = sum(f.getlength(ch) for ch in text) + tracking * (len(text) - 1)
            _, top, _, bot = f.getbbox(text)
            if wid < w - 35 and bot - top < h - 31:
                break
        sx = x + (w - wid) / 2
        sy = y + (h - bot - top) / 2
        for ch in text:
            d.text((sx, sy), ch, font=f, fill=fg)
            sx += f.getlength(ch) + tracking
    dest = Path('work/textures/Boards.png')
    dest.parent.mkdir(exist_ok=True, parents=True)
    img.save(dest)
    return dest


if __name__ == '__main__':
    print(design(), len(coords))
