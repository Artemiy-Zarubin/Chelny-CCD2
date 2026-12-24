"""Facade cells for the streets behind the avenues: real plaster, brick and window frames instead of flat paint.

Every cell is one room wide and one floor tall. The same drawing gives the colour, the relief, the gloss of the
glass and the lights that are on at night.
"""

from pathlib import Path
from random import Random

from PIL import Image, ImageDraw, ImageFilter
import numpy as np

SIZE, SIDE, GRID = 2048, 256, 8
OUT = Path('work/textures')
METRE = SIDE / 3.05
WALLS = {
    'apt': (
        ('#c9cac5', '#d4d3cc', '#c4c5bf'),
        ('#ded8c6', '#d8d0ba', '#e2dcc8'),
        ('#b9c1c3', '#c2c8cc', '#bfc2c0'),
        ('#b3aca1', '#bfb0a2', '#cbbca6'),
    ),
    # Four cells per finish, in the order housing.side() asks for them.
    'mod': (
        ('yellow_brick', None),
        ('yellow_brick', '#c9935c'),
        ('red_bricks_04', '#a9644c'),
        ('facade_paint', '#dcdddb'),
        ('facade_paint', '#abcad6'),
        ('facade_paint', '#e07a45'),
        ('facade_paint', '#eee6e6'),
        ('facade_paint', '#b7c6c2'),
        ('facade_paint', '#c6c2bb'),
        ('facade_paint', '#3f649a'),
        ('facade_paint', '#6d828b'),
        ('facade_paint', '#565f66'),
    ),
}


def rgb(code):
    return np.array([int(code[k : k + 2], 16) for k in (1, 3, 5)], dtype=np.float32)


def tinted(image, code, depth=1.0):
    """Give a grey or coloured texture the wanted mean colour and keep its grain."""
    grey = np.asarray(image.convert('L')).astype(np.float32)
    gain = 1 + (grey / grey.mean() - 1) * depth
    return Image.fromarray(np.clip(np.rint(gain[..., None] * rgb(code)), 0, 255).astype(np.uint8))


def source(name, metres):
    """A CC0 texture brought to the scale of the cells."""
    image = Image.open(Path('assets/cc0') / (name + '.jpg')).convert('RGB')
    size = round(metres * METRE)
    return image.resize((size, size), Image.Resampling.LANCZOS)


def crop(image, rng):
    w, h = image.size
    x, y = rng.randrange(w), rng.randrange(h)
    out = Image.new('RGB', (SIDE, SIDE))
    for i in range(-x, SIDE, w):
        for j in range(-y, SIDE, h):
            out.paste(image, (i, j))
    return out


def panes(name='ApartmentWindows'):
    """Sixteen window drawings of the project, cut out of the sheet used by the close houses."""
    sheet = Image.open(Path('assets/textures') / (name + '.png')).convert('RGB')
    step = sheet.size[0] / 4
    return [
        sheet.crop(
            (
                round(i % 4 * step) + 4,
                round(i // 4 * step) + 4,
                round((i % 4 + 1) * step) - 4,
                round((i // 4 + 1) * step) - 4,
            )
        )
        for i in range(16)
    ]


def glazing(image):
    """Glass is everything inside the light frames."""
    p = np.asarray(image.convert('RGB')).astype(np.int16)
    frame = (p.min(2) > 176) & (p.max(2) - p.min(2) < 24)
    mask = Image.fromarray(np.where(frame, 0, 255).astype(np.uint8))
    return mask.filter(ImageFilter.MedianFilter(5))


class Sheet:
    def __init__(self):
        self.color = Image.new('RGB', (SIZE, SIZE))
        self.height = Image.new('L', (SIZE, SIZE), 128)
        self.glass = Image.new('L', (SIZE, SIZE), 0)
        self.night = Image.new('RGB', (SIZE, SIZE))
        self.rough = Image.new('L', (SIZE, SIZE), 214)

    def save(self, name):
        OUT.mkdir(parents=True, exist_ok=True)
        self.color.save(OUT / (name + '.png'), compress_level=1)
        self.night.save(OUT / (name + 'Night.png'), compress_level=1)
        normals(self.height, 2.4).save(OUT / (name + 'Normal.png'), compress_level=1)
        glass = np.asarray(self.glass).astype(np.float32) / 255
        rough = np.asarray(self.rough) * (1 - glass) + 34 * glass
        shade = np.asarray(self.height.filter(ImageFilter.GaussianBlur(5))).astype(np.float32)
        level = np.asarray(self.height).astype(np.float32)
        shade = np.clip(255 - np.maximum(0, shade - level) * 1.5, 120, 255)
        mask = np.stack([glass * 118, rough, shade], -1)
        Image.fromarray(np.clip(np.rint(mask), 0, 255).astype(np.uint8)).save(
            OUT / (name + 'Mask.png'), compress_level=1
        )


def normals(height, gain):
    """DirectX normals from a height drawing. The green channel looks down the picture."""
    h = np.asarray(height.filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32) / 255 * gain
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 2
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 2
    n = np.stack([-dx, -dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return Image.fromarray(np.clip(np.rint(n * 127.5 + 127.5), 0, 255).astype(np.uint8))


class Cell:
    def __init__(self, sheet, index, wall, rng, sheets):
        self.sheet, self.at, self.rng, self.panes = (
            sheet,
            (index % GRID * SIDE, index // GRID * SIDE),
            rng,
            sheets,
        )
        self.color = wall
        self.height = Image.new('L', wall.size, 150)
        self.glass = Image.new('L', wall.size, 0)
        self.night = Image.new('RGB', wall.size)
        self.rough = Image.new('L', wall.size, 214)

    def rect(self, box, color, height=None, rough=None):
        ImageDraw.Draw(self.color).rectangle(box, fill=color)
        if height is not None:
            ImageDraw.Draw(self.height).rectangle(box, fill=height)
        if rough is not None:
            ImageDraw.Draw(self.rough).rectangle(box, fill=rough)

    def shade(self, box, amount, blur=3):
        """Darken a soft spot: shadows, dirt under the sills, water marks."""
        spot = Image.new('L', self.color.size, 0)
        ImageDraw.Draw(spot).rectangle(box, fill=amount)
        spot = spot.filter(ImageFilter.GaussianBlur(blur))
        self.color = Image.composite(Image.new('RGB', self.color.size, '#3b3934'), self.color, spot)

    def window(self, box, choice, lit=None, level=96):
        """Fit one drawing into the opening. The lit rooms keep their curtains visible."""
        w, h = box[2] - box[0], box[3] - box[1]
        image = self.panes[choice].resize((w, h), Image.Resampling.LANCZOS)
        glass = glazing(self.panes[choice]).resize((w, h), Image.Resampling.LANCZOS)
        self.color.paste(image, box[:2])
        self.glass.paste(glass, box[:2])
        self.height.paste(glass.point(lambda v: level - v * 22 // 255), box[:2])
        if lit is not None:
            glow = np.asarray(image).astype(np.float32)
            glow = (0.35 * glow + 0.65 * glow.mean(2, keepdims=True) + 42) * np.array(lit)
            glow *= np.asarray(glass)[..., None] / 255
            glow *= np.linspace(1.12, 0.72, h)[:, None, None]
            self.night.paste(Image.fromarray(np.clip(glow, 0, 255).astype(np.uint8)), box[:2])

    def lamp(self):
        roll = self.rng.random()
        if roll > 0.42:
            return None
        return self.rng.choice([(1.0, 0.74, 0.42), (1.0, 0.8, 0.52), (0.92, 0.86, 0.72), (1.0, 0.66, 0.33)])

    def seams(self, strip):
        """Joints between the panels with the wide sealant bands typical for the city."""
        self.shade((0, SIDE - 13, SIDE, SIDE), 42, 4)
        self.rect((0, SIDE - 9, SIDE, SIDE), strip, 158)
        self.rect((0, 0, 8, SIDE), strip, 158)
        self.rect((0, SIDE - 2, SIDE, SIDE), '#7c7b76', 104)
        self.rect((0, 0, 1, SIDE), '#7c7b76', 104)

    def opening(self, width, top, height, choice, sill=True):
        left = (SIDE - width) // 2
        box = (left, top, left + width, top + height)
        self.shade((left - 3, top + height, left + width + 3, top + height + 34), 34, 7)
        for x in (left + 2, left + width - 3):
            self.shade((x, top + height + 5, x + 3, min(SIDE - 12, top + height + 78)), 58, 3)
        self.rect((left - 4, top - 4, left + width + 3, top + height + 3), '#8e8d87', 112)
        self.window(box, choice, self.lamp())
        self.shade((left, top, left + width, top + 8), 120, 4)
        if sill:
            self.rect((left - 6, top + height, left + width + 6, top + height + 4), '#d9dbd8', 206, 110)
            self.rect((left - 6, top + height + 5, left + width + 6, top + height + 6), '#605f5b', 128)
        return box

    def conditioner(self, x, y):
        self.shade((x + 3, y + 5, x + 60, y + 50), 92, 5)
        self.rect((x, y, x + 56, y + 40), '#d8d9d4', 232, 120)
        self.rect((x + 5, y + 4, x + 38, y + 36), '#8b8f8f', 214)
        draw = ImageDraw.Draw(self.color)
        for k in range(5):
            draw.ellipse((x + 6 + 3 * k, y + 5 + 3 * k, x + 37 - 3 * k, y + 35 - 3 * k), outline='#5f6465')
        self.rect((x + 43, y + 7, x + 52, y + 9), '#9ea3a2')

    def ribs(self, box, step, color):
        draw, relief = ImageDraw.Draw(self.color), ImageDraw.Draw(self.height)
        for x in range(box[0], box[2], step):
            draw.line([x, box[1], x, box[3]], fill=color)
            relief.rectangle([x, box[1], x + step // 2 - 1, box[3]], fill=202)

    def loggia(self, frame, apron, ribbed, top=14, sill=164, columns=4):
        """Glazed balcony: rows of sashes over a railing screen."""
        self.rect((0, 0, SIDE, SIDE), frame, 176, 130)
        self.rect((0, 0, SIDE, top - 5), '#a5a9a8', 214)
        self.shade((0, top - 4, SIDE, top + 7), 105, 4)
        first = self.rng.randrange(16)
        lit = self.lamp()
        gap = 3
        for k in range(columns // 2):
            a, b = 5 + (SIDE - 10) * 2 * k // columns, 5 + (SIDE - 10) * 2 * (k + 1) // columns
            self.window((a + gap, top, b - gap, sill), (first + k * 5) % 16, lit, 122)
        self.rect((0, sill, SIDE, sill + 7), '#c9ccca', 224, 120)
        screen = (0, sill + 8, SIDE, SIDE - 12)
        tone = Image.new('RGB', (SIDE, SIDE), apron)
        noise = np.asarray(tone).astype(np.float32)
        grain = np.random.default_rng(self.rng.randrange(1 << 30)).normal(0, 2.2, (SIDE, SIDE, 1))
        fade = np.linspace(1.03, 0.92, SIDE)[:, None, None]
        tone = Image.fromarray(np.clip(noise * fade + grain, 0, 255).astype(np.uint8))
        self.color.paste(tone.crop(screen), screen[:2])
        ImageDraw.Draw(self.height).rectangle(screen, fill=184)
        if ribbed:
            dark = tuple(int(v * 0.8) for v in rgb(apron))
            self.ribs((2, screen[1], SIDE, screen[3]), ribbed, dark)
        self.shade((0, SIDE - 20, SIDE, SIDE - 13), 70, 4)
        self.rect((0, SIDE - 12, SIDE, SIDE), '#8f908b', 216)

    def curtainwall(self, dark, tall):
        """Floor-high glazing of the newer blocks."""
        self.rect((0, 0, SIDE, SIDE), '#4a525a' if dark else '#e2e3df', 190, 110)
        first = self.rng.randrange(8)
        lit = self.lamp()
        for k in range(3):
            a, b = 4 + (SIDE - 8) * k // 3, 4 + (SIDE - 8) * (k + 1) // 3
            pane = tall[4 + (first + 5 * k) % 12]
            if k == 1 and first % 3 == 0:
                pane = self.panes[13].crop((60, 40, 200, 260))
            for part, (top, end) in enumerate(((8, 62), (68, 172), (180, 246))):
                box = (a + 3, top, b - 3, end)
                w, h = pane.size
                view = pane.crop((w // 10, h * part // 4 + 8, w - w // 10, h * (part + 2) // 4 - 8))
                image = view.resize((box[2] - box[0], box[3] - box[1]), Image.Resampling.LANCZOS)
                if dark or part == 2:
                    image = Image.blend(image, Image.new('RGB', image.size, '#1f2b35'), 0.45)
                self.color.paste(image, box[:2])
                ImageDraw.Draw(self.glass).rectangle(box, fill=255)
                ImageDraw.Draw(self.height).rectangle(box, fill=120)
                if lit is not None and part < 2:
                    glow = np.asarray(image).astype(np.float32).mean(2, keepdims=True) * 0.8 + 62
                    self.night.paste(
                        Image.fromarray(np.clip(glow * np.array(lit), 0, 255).astype(np.uint8)), box[:2]
                    )
        self.rect((0, 173, SIDE, 178), '#5d666c' if dark else '#cfd2cf', 204)

    def done(self):
        for name in ('color', 'height', 'glass', 'night', 'rough'):
            getattr(self.sheet, name).paste(getattr(self, name), self.at)


def flats(views):
    """Sheet one: plain rooms of the panel blocks, four palettes of sixteen."""
    rng = Random(4801)
    sheet = Sheet()
    plain = source('facade_paint', 6.0)
    rough = source('grey_panel', 2.6)
    for i in range(64):
        group, tone = i // 16, rng.choice(WALLS['apt'][i // 16])
        wall = tinted(
            crop(rough if group in (0, 2) else plain, rng), tone, 0.75 if group in (0, 2) else 1.2
        )
        cell = Cell(sheet, i, wall, rng, views)
        light = tuple(int(min(255, v * 1.07)) for v in rgb(tone))
        cell.seams(light)
        width = round((1.98 if i % 3 == 0 else 1.62 if i % 5 else 1.4) * METRE)
        box = cell.opening(width, round(0.42 * METRE), round(1.47 * METRE), rng.randrange(16))
        if i % 7 == 3:
            cell.conditioner(min(box[2] - 40, SIDE - 70), box[3] + 14)
        cell.done()
    return sheet


def bays(views):
    """Sheet two: rooms and loggias of the newer houses, then sixteen glazed balconies."""
    rng = Random(6502)
    sheet = Sheet()
    tall = panes('Loggia')
    scale = {'yellow_brick': 2.45, 'red_bricks_04': 2.58, 'facade_paint': 6.0}
    ready = {name: source(name, metres) for name, metres in scale.items()}
    for i in range(48):
        zone = i // 4
        name, tone = WALLS['mod'][zone]
        wall = crop(ready[name], rng)
        if tone:
            wall = tinted(wall, tone, 1.0)
        cell = Cell(sheet, i, wall, rng, views)
        if zone < 8:
            if zone >= 3:
                cell.seams(tuple(int(min(255, v * 1.05)) for v in rgb(tone)))
            width = round((1.5, 1.66, 1.8, 1.48)[i % 4] * METRE)
            box = cell.opening(width, round(0.36 * METRE), round(1.62 * METRE), rng.randrange(16))
            if i % 4 == 1:
                cell.conditioner(min(box[2] - 40, SIDE - 70), box[3] + 10)
        elif zone == 8:
            cell.loggia('#eceee9', '#dedcd4', 22)
        elif zone == 9:
            cell.loggia('#e7e9e6', '#33539b', 22)
        else:
            cell.curtainwall(zone == 11, tall)
        cell.done()
    screens = ['#d9d7cd', '#bcc5c8', '#cfcfc9', '#a9b8be', '#cfc5ae', '#b9b4a8', '#8fa3ae', '#c9b9a4']
    for i in range(16):
        cell = Cell(sheet, 48 + i, Image.new('RGB', (SIDE, SIDE)), rng, views)
        frame = rng.choice(['#eceee9', '#dcdcd8', '#c2bdb0', '#e6e6e0'])
        cell.loggia(frame, screens[i * 5 % 8], (0, 14, 22, 30)[i % 4], columns=4 if i % 5 else 2)
        cell.done()
    return sheet


def fold(name, night, gloss):
    """Relief, gloss and lights for the sheets that existed before: windows, shops and signs."""
    image = Image.open(Path('assets/textures') / (name + '.png')).convert('RGB')
    image = image.resize((SIZE, SIZE), Image.Resampling.LANCZOS)
    glass = glazing(image) if gloss == 'frames' else Image.new('L', image.size, 255 if gloss else 0)
    sheet = Sheet()
    sheet.color, sheet.glass = image, glass
    sheet.height = glass.point(lambda v: 170 - v * 60 // 255)
    glow = np.zeros((SIZE, SIZE, 3), np.float32)
    p = np.asarray(image).astype(np.float32)
    step = SIZE // 4
    for cell, tint in night.items():
        x, y = cell % 4 * step, cell // 4 * step
        part = p[y : y + step, x : x + step]
        lamp = 0.35 * part + 0.65 * part.mean(2, keepdims=True) + 40 if gloss == 'frames' else part
        lamp = lamp * np.array(tint) * np.asarray(glass)[y : y + step, x : x + step, None] / 255
        glow[y : y + step, x : x + step] = lamp if gloss else part * np.array(tint)
    sheet.night = Image.fromarray(np.clip(np.rint(glow), 0, 255).astype(np.uint8))
    sheet.save(name)


def design(used):
    """Draw only what the scene asks for."""
    warm, soft, cold = (1.0, 0.74, 0.42), (1.0, 0.82, 0.55), (0.88, 0.9, 0.86)
    if '@flats' in used or '@bays' in used:
        views = panes()
        if '@flats' in used:
            flats(views).save('Flats')
        if '@bays' in used:
            bays(views).save('Bays')
    if '@windows' in used:
        fold(
            'ApartmentWindows', {0: soft, 3: warm, 5: warm, 9: soft, 10: cold, 12: warm, 14: soft}, 'frames'
        )
    if '@blues' in used:
        fold('Loggia', {5: soft, 9: warm, 7: soft, 11: warm}, True)
    if '@retail' in used:
        lit = {k: (1.1, 1.06, 1.0) for k in range(8, 12)} | {k: (1.2, 1.0, 0.8) for k in range(12, 16)}
        fold('Glass', lit | {4: (0.4, 0.45, 0.45), 6: (0.4, 0.45, 0.45)}, True)


if __name__ == '__main__':
    design({'@flats', '@bays', '@windows', '@blues', '@retail'})
