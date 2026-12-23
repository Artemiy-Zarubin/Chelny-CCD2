"""Small painted signs and plates. Each letter can be read on a parked vehicle at street level."""

from frontsigns import Image, ImageDraw, Path, font, uvtag, blue, snow, ink, extensions
from random import Random
from math import *

SIGN = [
    ('milesh', 'МИЛЕШ', '#297146', snow),
    ('bayram', 'БАЙРАМ', '#b21c28', snow),
    ('tire', 'ШИНОМОНТАЖ', '#263039', '#efc72b'),
    ('service', 'АВТОСЕРВИС', '#294477', snow),
    ('deli', 'ПРОДУКТЫ', '#943333', snow),
    ('bread28', 'ЧЕЛНЫ-ХЛЕБ   № 28', '#18733b', snow),
    ('kutuy', 'ул. АДЕЛЯ КУТУЯ', blue, snow),
    ('poly', 'ул. ВИКТОРА ПОЛЯКОВА', blue, snow),
    ('yash', 'просп. ЯШЬЛЕК', blue, snow),
    ('mira', 'просп. МИРА', blue, snow),
    ('stop65', '65-й КОМПЛЕКС', '#203450', snow),
    ('stop26', '26-й КОМПЛЕКС', '#203450', snow),
    ('sunrise', 'РАССВЕТ', '#dcd9c9', '#ad412d'),
    ('dairy', 'МОЛОКО', '#f4f3ea', '#2871ad'),
    ('food', 'КУЛИНАРИЯ', '#783328', '#f8eabf'),
    ('atm', 'СБЕР', '#e4ede7', '#006b38'),
]


def region(x, y, w, h, margin=5):
    return uvtag(
        '@quarter',
        (x + margin) / 2048,
        (y + margin) / 2048,
        (x + w - margin) / 2048,
        (y + h - margin) / 2048,
    )


labels = {tag: region(i % 2 * 1024, i // 2 * 128, 1024, 128) for i, (tag, *_) in enumerate(SIGN)}


def plate(i):
    return region(i % 8 * 256, 1024 + (i // 8) % 8 * 64, 256, 64, 3)


def part(i):
    return region(i % 4 * 512 if i < 4 else 0, 1536 + (i // 4) * 128, 512, 128, 4)


def address_cells():
    assert len(extensions) <= 24 and len(extensions) == len(set(extensions))
    for i, tag in enumerate(extensions):
        yield tag, 512 + i % 8 * 192, 1664 + i // 8 * 128


addresses = {tag: region(x, y, 192, 128) for tag, x, y in address_cells()}


def design():
    img = Image.new('RGB', (2048, 2048), snow)
    d = ImageDraw.Draw(img)

    def write(x, y, w, h, label, fg, bold, pad=14):
        for size in range(h, 9, -2):
            f = font(size, bold)
            l, t, r, b = f.getbbox(label)
            if r - l < w - pad and b - t < h - pad:
                break
        d.text((x + (w - r - l) / 2, y + (h - b - t) / 2), label, fill=fg, font=f)

    for i, (tag, label, bg, fg) in enumerate(SIGN):
        x = i % 2 * 1024
        y = i // 2 * 128
        d.rectangle((x, y, x + 1023, y + 127), bg)
        if bg == blue or tag.startswith('stop'):
            d.rounded_rectangle((x + 10, y + 10, x + 1013, y + 117), radius=11, outline=snow, width=3)
        write(x, y, 1024, 128, label, fg, tag not in ('poly', 'kutuy', 'yash', 'mira'), 32)
    rng = Random(162526)
    for i in range(64):
        x = i % 8 * 256
        y = 1024 + i // 8 * 64
        d.rounded_rectangle((x + 5, y + 5, x + 250, y + 58), radius=5, outline='#222326', width=3)
        letters = 'АВЕКМНОРСТУХ'
        car = (
            rng.choice(letters)
            + str(rng.randint(1, 999)).zfill(3)
            + rng.choice(letters)
            + rng.choice(letters)
        )
        d.line((x + 184, y + 5, x + 184, y + 58), ink, 2)
        write(x + 7, y + 6, 172, 49, car, '#131617', True, 6)
        write(x + 186, y + 6, 60, 31, rng.choice(('116', '16', '716', '116', '16')), '#131617', True, 2)
        write(x + 186, y + 35, 33, 19, 'RUS', ink, False, 2)
        for k, r in enumerate((snow, '#215db4', '#da2f2c')):
            d.rectangle((x + 221, y + 37 + k * 5, x + 243, y + 41 + k * 5), r)
    for i in range(16):
        x = i % 4 * 512
        y = 1536 + i // 4 * 128
        if i < 4:
            for j in range(128):
                h = j / 127
                col = ((100, 137, 156), (83, 126, 150), (67, 98, 118), (62, 74, 86))[i]
                shade = (1.0 - h * 0.57) + 0.095 * cos(10 * h + i)
                d.line((x, y + j, x + 511, y + j), tuple(int(a * shade) for a in col))
            roof = 0
            for j in range(40):
                w = rng.randint(16, 54)
                u = rng.randrange(460)
                low = rng.randint(35, 90) + i * 4
                d.rectangle((x + u, y + low, x + u + w, y + 127), '#283944' if j % 3 else '#334856')
                for level in range(low + 3, 119, 8):
                    for step in range(u + 3, u + w - 3, 7):
                        if rng.random() < 0.54:
                            d.rectangle((x + step, y + level, x + step + 3, y + level + 4), '#43545c')
            for j in range(20):
                u = rng.randrange(470)
                v = rng.randrange(82, 121)
                d.ellipse((x + u, y + v, x + u + 35, y + 127), '#23313a')
            for j in range(8):
                d.line((x, y + 110 + j * 2, x + 511, y + 110 + j * 2), '#222b31', 2)
        elif i < 8:
            d.rectangle((x, y, x + 511, y + 127), '#17202a')
            for j in range(4 + i % 4 * 2, 128, 14 + i % 4):
                d.line((x + 4, y + j, x + 507, y + j), '#5f6b76', 5)
                d.line((x + 6, y + j - 2, x + 505, y + j - 2), '#a2acaf', 2)
            for k in range(6, 503, 9):
                d.line((x + k, y + 3, x + k, y + 125), '#29333b', 1)
        elif i < 12:
            d.rectangle((x, y, x + 511, y + 127), '#7a1620')
            for j in range(8, 121, 7):
                d.line((x + 7, y + j, x + 505, y + j), '#a32022', 4)
                d.line((x + 7, y + j, x + 505, y + j), '#bd302e', 1)
            d.rounded_rectangle((x + 16, y + 17, x + 494, y + 101), 25, outline='#e33b2f', width=10)
            d.rectangle((x + 64, y + 69, x + 446, y + 91), '#ebe4d9')
        else:
            d.rectangle((x, y, x + 511, y + 127), '#495761')
            for j in range(4):
                u = x + 69 + 125 * j
                for r, fill in [(52, '#d1d6d7'), (45, '#9babb0'), (33, '#f8f5e1'), (20, '#dfecf0')]:
                    d.ellipse((u - r, y + 59 - r, u + r, y + 59 + r), fill)
            d.rounded_rectangle((x + 10, y + 10, x + 500, y + 116), 31, outline='#f4f3e5', width=6)
    for tag, x, y in address_cells():
        d.rectangle((x, y, x + 191, y + 127), blue)
        d.rounded_rectangle((x + 8, y + 9, x + 183, y + 118), radius=9, outline=snow, width=3)
        write(x, y, 192, 128, tag, snow, True, 22)
    dest = Path('work/textures/Quarter.png')
    img.save(dest)
    return dest


if __name__ == '__main__':
    print(design())
