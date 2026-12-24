"""Hand-drawn window modules, address plates and lettering for the eastern corridor."""

from random import Random
from math import cos, sin, pi


def modern(place, words, plates):
    from cladding import FONT, NARROW

    rng = Random(6501)
    for n, id in enumerate(plates):
        d, done = place('num' + id, n * 0.5, 0.5, 0.5, 0.5, '#193864', 4)
        d.rounded_rectangle((7, 7, 248, 248), 12, outline='white', width=7)
        a, b = id.split('/')
        words(d, a + ' / ' + b, (126, 120), 232, 95, 'white', NARROW)
        done()
    for i in range(48):
        zone = i // 4
        c = [
            '#e3ba80',
            '#d09b64',
            '#ba7357',
            '#dddede',
            '#a8cfdd',
            '#ff7631',
            '#f5eef0',
            '#b9cac8',
            '#c0bdb7',
            '#3a649a',
            '#667f89',
            '#505861',
        ][zone]
        d, done = place('mod' + str(i), i % 16, 1 + i // 16, 1, 1, c)
        if zone < 3:
            rgb = tuple(bytes.fromhex(c[1:]))
            for y in range(0, 128, 4):
                line = tuple(int(a * 0.88) for a in rgb)
                d.line([0, y, 128, y], fill=line)
                for x in range(y % 8, 128, 10):
                    d.line([x, y, x, y + 4], fill=line)
                    if rng.random() < 0.5:
                        d.line([x + 1, y + 1, x + 9, y + 1], fill=tuple(int(a * 1.04) for a in rgb))
        elif zone < 8:
            d.line([3, 5, 3, 121, 126, 121], fill='#a2a19d', width=2)
            d.line([5, 4, 125, 4], fill='#eeece5', width=1)
        full = zone >= 8
        top = 5 if full else 15
        bot = (121 if zone >= 10 else 87) if full else 84
        frame = '#c4cbce' if zone == 11 else '#f7f5ea'
        width = 121 if full else [64, 70, 75, 63][i % 4]
        parts = 4 if full else 3 if width > 74 else 2
        l = (128 - width) // 2
        d.rectangle([l - 3, top - 5, l + width + 4, bot + 4], fill='#666a6a')
        d.rectangle([l, top, l + width, bot], fill=frame)
        for j in range(parts):
            a = round(l + width * j / parts + 2)
            b = round(l + width * (j + 1) / parts - 2)
            base = rng.choice(
                [(44, 64, 76), (52, 68, 81), (60, 84, 95), (94, 113, 124), (85, 104, 121), (71, 84, 88)]
            )
            if zone == 11:
                base = rng.choice([(31, 44, 55), (42, 66, 79), (84, 102, 110)])
            if zone == 9:
                base = rng.choice([(30, 58, 139), (37, 68, 139), (51, 82, 147)])
            for y in range(top + 2, bot - 2):
                v = (y - top) / (bot - top)
                gain = 1.15 - 0.58 * v + 0.22 * (v > 0.71)
                d.line([a, y, b, y], fill=tuple(round(x * gain) for x in base))
            if zone != 11 and rng.randrange(3) == 0:
                x = rng.randint(a + 3, b - 3)
                d.polygon(
                    [(a, top + 3), (x, top + 2), (a + 2, bot - 20), (x, bot - 4), (a, bot - 4)],
                    fill=rng.choice(['#a7abad', '#c3c0b7', '#919a9f', '#94867a']),
                )
            if zone >= 10:
                d.line([a, 86, b, 86], fill=frame, width=3)
            if zone == 11:
                d.line([a, 35, b, 35], fill='#7c8e96', width=2)
        d.rectangle([l - 3, bot, l + width + 3, bot + 3], fill='#ebeae0')
        if zone < 8 and i % 4 == 1:
            d.rectangle([80, 94, 111, 113], fill='#777e82')
            d.rectangle([80, 91, 110, 110], fill='#d4d4cb')
            d.ellipse((82, 93, 97, 108), fill='#71797d', outline='#a0a4a8', width=2)
            for x in range(83, 98, 3):
                d.line([x, 94, x, 107], fill='#a0a4a2')
        if 8 <= zone <= 9:
            d.rectangle([3, 90, 125, 121], fill='#dedbd4' if zone == 8 else '#304a9d')
            for n in range(8, 125, 11):
                d.line([n, 90, n, 121], fill='#abadad' if zone == 8 else '#4766bb')
        done()


def posters(place, words):
    from cladding import FONT, NARROW
    from fonts import BLACK

    street = [
        ('tat', 'ул. ТАТАРСТАН'),
        ('yash', 'просп. ЯШЬЛЕК'),
        ('avto', 'АВТОЗАВОДСКИЙ просп.'),
        ('pob', 'ул. 40 ЛЕТ ПОБЕДЫ'),
        ('alish', 'ул. АБДУЛЛЫ АЛИША'),
        ('usman', 'ул. ШАМИЛЯ УСМАНОВА'),
        ('kutuy', 'ул. АДЕЛЯ КУТУЯ'),
        ('poly', 'ул. ВИКТОРА ПОЛЯКОВА'),
        ('absal', 'просп. А. АБСАЛЯМОВА'),
        ('push', 'ул. ПУШКИНСКАЯ'),
        ('essenpointer', 'ТЦ   ЭССЕН   →'),
        ('complex65', '65-й КОМПЛЕКС    ↑'),
        ('stop65', '65-й комплекс'),
        ('stoppoly', 'Полякова'),
        ('stopuyut', 'Кафе «Уют»'),
        ('stopyash', 'просп. Яшьлек'),
        ('stopkid', 'Детская поликлиника'),
        ('stopmos', 'Московский проспект'),
        ('stopbot', 'Ботаническая'),
        ('stoptat', 'Татарстан'),
        ('stopconc', 'Органный зал'),
        ('stopsyu', 'просп. Сююмбике'),
        ('stopdom', 'Домостроителей'),
        ('stoptim', 'Тимирязевский проезд'),
    ]
    for j, (tag, name) in enumerate(street):
        d, done = place(
            tag, (j % 8) * 2, 11.5 + j // 8 * 0.5, 2, 0.5, '#235799' if j < 12 else '#f4f4f2', 2
        )
        ink = '#fffcf2' if j < 12 else '#15477e'
        d.rounded_rectangle((9, 9, 502, 118), 8, width=4, outline=ink)
        words(d, name, (256, 62), 461, 83, ink)
        done()
    labels = [
        ('kari', 'kari', '#dd1965', '#ffffff'),
        ('mv', 'М.Видео', '#d51732', '#ffffff'),
        ('dns', 'DNS', '#ea701e', '#ffffff'),
        ('coffee', 'COFFEE LIKE', '#24232c', '#ffffff'),
        ('dodo', 'ДОДО ПИЦЦА', '#f17628', '#ffffff'),
        ('burger', 'BURGER KING', '#faf2d0', '#b9221a'),
        ('temp', 'ТЦ   ТЕМП', '#294f94', '#ffffff'),
        ('dub', 'ДУБРАВА', '#ffffff', '#27824e'),
        ('vostok', 'ВОСТОК', '#493a38', '#f5f0d7'),
        ('magnit', 'МАГНИТ', '#c3272c', '#ffffff'),
        ('pyat', 'Пятёрочка', '#c52726', '#fffbdc'),
        ('pharma', 'АПТЕКА', '#297851', '#ffffff'),
        ('clever', 'CLEVERSPORT', '#2b1f26', '#95be52'),
        ('akibank', 'АКИБАНК', '#efeeed', '#2a4779'),
        ('clinic', 'ПОЛИКЛИНИКА № 4', '#f4f4f4', '#1d5b8d'),
        ('mil', 'МИЛЕШ', '#524536', '#f6e2b9'),
    ]
    for i, (tag, title, bg, ink) in enumerate(labels):
        d, done = place(tag, i % 8 * 2, 13 + i // 8 * 0.5, 2, 0.5, bg, 2)
        words(d, title, (255, 62), 467, 102, ink, FONT)
        done()
    for n, tag in enumerate(['essen', 'crossroads', 'kids', 'center', 'bread', 'dk', 'organ']):
        bg = ['#b51c25', '#f1f2eb', '#f5f6ef', '#eeeeea', '#188640', '#3d515a', '#e3ded2', '#194999'][n]
        d, done = place(tag, n % 4 * 4, 14 + n // 4, 4, 1, bg)
        if n == 0:
            d.rounded_rectangle((7, 7, 504, 120), 16, outline='white', width=7)
            words(d, 'ЭССЕН', (256, 61), 471, 113, 'white', BLACK)
        elif n == 1:
            for i, c in enumerate(['#008242', '#0a7f37', '#35a041', '#58a943']):
                t = i * pi / 2
                d.ellipse(
                    (
                        64 + 24 * cos(t) - 22,
                        63 + 24 * sin(t) - 22,
                        64 + 24 * cos(t) + 22,
                        63 + 24 * sin(t) + 22,
                    ),
                    fill=c,
                )
            words(d, 'Перекрёсток', (310, 62), 390, 91, '#126431', FONT)
        elif n == 2:
            for j, c in enumerate(['#f8aa1c', '#0299df', '#e73b42', '#79a935']):
                x = 46 + j % 2 * 52
                y = 35 + j // 2 * 54
                d.ellipse([x - 24, y - 24, x + 24, y + 24], fill=c)
            words(d, 'ДЕТСКИЙ МИР', (313, 60), 356, 85, '#114b89', FONT)
        elif n == 3:
            words(d, 'Торговый центр', (256, 61), 479, 90, '#b52425', FONT)
        elif n == 4:
            d.ellipse((18, 10, 128, 119), outline='#ffffff', width=5)
            for j in range(3):
                d.line([74, 105, 72 + (j - 1) * 35, 33 + abs(j - 1) * 19], fill='#ffffff', width=7)
            words(d, 'ЧЕЛНЫ', (300, 34), 333, 59, '#ffffff', FONT)
            words(d, 'ХЛЕБ', (294, 89), 333, 59, '#ffffff', FONT)
        elif n == 5:
            words(d, 'ДК  КАМАЗ', (256, 61), 472, 93, 'white', FONT)
        elif n == 6:
            words(d, 'ОРГАННЫЙ  ЗАЛ', (256, 61), 481, 96, '#574d40', FONT)
        done()
    d, done = place('druz', 12, 15, 2, 0.5, '#20497d', 2)
    d.rounded_rectangle((7, 7, 504, 120), 7, outline='white', width=4)
    words(d, 'просп. ДРУЖБЫ НАРОДОВ', (255, 62), 464, 94, 'white', NARROW)
    done()
    d, done = place('exam', 14, 15, 2, 0.5, '#f0c419', 2)
    d.rounded_rectangle((7, 7, 504, 120), 7, outline='#1d1d1b', width=5)
    words(d, 'УЧЕБНЫЙ МАРШРУТ', (255, 62), 464, 94, '#1d1d1b', FONT)
    done()
    d, done = place('uturn', 12, 15.5, 0.5, 0.5, '#1d58a8', 4)
    d.rounded_rectangle((5, 5, 250, 250), 20, outline='white', width=8)
    d.arc((72, 44, 176, 148), 180, 360, fill='white', width=26)
    d.rectangle((150, 94, 176, 208), fill='white')
    d.rectangle((72, 94, 98, 158), fill='white')
    d.polygon([(46, 150), (124, 150), (85, 212)], fill='white')
    done()
    d, done = place('mash', 12.5, 15.5, 2, 0.5, '#20497d', 2)
    d.rounded_rectangle((7, 7, 504, 120), 7, outline='white', width=4)
    words(d, 'ул. МАШИНОСТРОИТЕЛЬНАЯ', (255, 62), 464, 94, 'white', NARROW)
    done()
    d, done = place('complex48', 14.5, 15.5, 1.5, 0.5, '#235799', 2)
    d.rounded_rectangle((7, 7, 376, 120), 8, outline='#fffcf2', width=4)
    words(d, '48-й КОМПЛЕКС', (191, 62), 340, 83, '#fffcf2', FONT)
    done()
