"""The city on the shared navigator picture. It rises out of the clouds of the original map, without a frame."""

from io import BytesIO
from pathlib import Path
import json
import math

from PIL import Image, ImageDraw, ImageFilter
import numpy as np

HEAD, STRIDE = 113, 16384
# Blocks of 4 x 4 pixels, eight bytes each.
UNIT = 8


def decode(blocks):
    """BC1 blocks as rows x columns x 8 bytes to pixels."""
    rows, columns = blocks.shape[:2]
    words = np.ascontiguousarray(blocks).view('<u2').reshape(-1, 4).astype(np.uint32)
    first, second = words[:, 0], words[:, 1]
    bits = words[:, 2] | words[:, 3] << 16

    def expand(v):
        return np.stack([(v >> 11) * 255 / 31, (v >> 5 & 63) * 255 / 63, (v & 31) * 255 / 31], -1)

    a, b = expand(first), expand(second)
    three = (first <= second)[:, None]
    palette = np.stack(
        [a, b, np.where(three, (a + b) / 2, (2 * a + b) / 3), np.where(three, 0, (a + 2 * b) / 3)], 1
    ).astype(np.float32)
    index = bits[:, None] >> 2 * np.arange(16, dtype=np.uint32) & 3
    pixels = palette[np.arange(len(index))[:, None], index]
    return pixels.reshape(rows, columns, 4, 4, 3).transpose(0, 2, 1, 3, 4).reshape(rows * 4, columns * 4, 3)


def encode(pixels):
    high, wide = pixels.shape[:2]
    buffer = BytesIO()
    Image.fromarray(pixels).save(buffer, format='DDS', pixel_format='DXT1')
    return np.frombuffer(buffer.getvalue()[-high * wide // 2 :], np.uint8).reshape(
        high // 4, wide // 4, UNIT
    )


def noise(size, cells, seed):
    """Soft noise around zero. Every octave halves the cell and the strength."""
    wide, high = size
    dice = np.random.default_rng(seed)
    total = np.zeros((high, wide), np.float32)
    weight = 1.0
    for cell in cells:
        grid = dice.random((high // cell + 3, wide // cell + 3), dtype=np.float32)
        soft = Image.fromarray(grid).resize(
            ((wide // cell + 3) * cell, (high // cell + 3) * cell), Image.Resampling.BICUBIC
        )
        total += (np.asarray(soft)[cell : cell + high, cell : cell + wide] - 0.5) * weight
        weight *= 0.55
    return total


def streets(scene, meta, part):
    """Streets where people drive stay clear of the clouds, however near the edge they run."""
    turn = math.pi / 6
    c, s = math.cos(turn), math.sin(turn)
    sheet = Image.new('L', (meta['W'] // part, meta['H'] // part))
    pen = ImageDraw.Draw(sheet)
    left, top = meta['center'][0] - meta['x0'], meta['center'][1] - meta['y0']
    for road in scene['roads']:
        line = [
            (
                (left + (x * c - y * s - scene['reduce'][0]) * meta['scale']) / part,
                (top - (x * s + y * c - scene['reduce'][1]) * meta['scale']) / part,
            )
            for x, y, *_ in road['p']
        ]
        pen.line(line, 255, max(3, round(70 / part)))
    return np.asarray(sheet.filter(ImageFilter.GaussianBlur(26 / part)), np.float32) / 255


def cover(scene, meta):
    """How much of the city shows through, from nothing at the edge to everything inside."""
    part = 4
    wide, high = meta['W'] // part, meta['H'] // part
    x, y = np.arange(wide) * part, np.arange(high)[:, None] * part
    near = np.minimum(np.minimum(x, x[::-1]), np.minimum(y, y[::-1])).astype(np.float32)
    puffs = noise((wide, high), (110, 55, 27, 13, 6), 5)
    seen = np.clip((near + 330 * puffs - 70) / 170, 0, 1)
    rim = np.clip((near + 90 * puffs - 26) / 60, 0, 1) * np.clip(near / 12, 0, 1)
    seen = np.maximum(seen, np.clip(streets(scene, meta, part) * 1.7, 0, 1)) * rim
    seen = seen * seen * (3 - 2 * seen)
    big = Image.fromarray(seen.astype(np.float32)).resize((meta['W'], meta['H']), Image.Resampling.BICUBIC)
    return np.clip(np.asarray(big), 0, 1)[..., None]


def compose(source):
    """Blocks of our part of the picture: the drawn plan over the clouds of the original."""
    meta = json.loads(Path('work/carto.json').read_text('utf8'))
    scene = json.loads(Path('work/scene.json').read_text('utf8'))
    wide, high = meta['W'], meta['H']
    plan = np.fromfile('work/carto.rgb', np.uint8).reshape(high, wide, 3)
    plan = np.asarray(Image.fromarray(plan).filter(ImageFilter.GaussianBlur(0.6)), np.float32)
    # Grass and woods get the grain of an aerial view, streets and roofs stay even.
    green = np.clip((plan[..., 1] - np.maximum(plan[..., 0], plan[..., 2])) / 14, 0, 1)
    grain = 1 + green * (
        0.5 * noise((wide, high), (420, 160, 60), 11) + 0.34 * noise((wide, high), (10, 5, 3), 12)
    )
    plan = plan * grain[..., None]
    rows = np.frombuffer(source, np.uint8, offset=HEAD, count=STRIDE * 2048).reshape(
        2048, STRIDE // UNIT, UNIT
    )
    left, top = meta['x0'] // 4, meta['y0'] // 4
    clouds = decode(rows[top : top + high // 4, left : left + wide // 4])
    seen = cover(scene, meta)
    tile = encode(np.clip(clouds + (plan - clouds) * seen, 0, 255).round().astype(np.uint8)).tobytes()
    Path('work/carto.bin').write_bytes(tile)
    return meta, tile
