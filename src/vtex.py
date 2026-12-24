"""Rewrite the pixels of cooked streaming virtual textures. The layout of the original file stays as it is."""

from functools import lru_cache
from io import BytesIO
import hashlib
import struct

from PIL import Image
import numpy as np

TILE, BORDER = 128, 4
CELL = TILE + 2 * BORDER
# Bytes per block of 4 x 4 pixels. The grey format is not compressed.
FORMATS = {'PF_DXT1': ('DXT1', 8), 'PF_BC5': ('BC5', 16), 'PF_G8': ('L', 16)}


@lru_cache(None)
def order(wide, high):
    """Tiles of one level sit in the file along the Morton curve."""

    def code(x, y):
        return sum((x >> b & 1) << 2 * b | (y >> b & 1) << 2 * b + 1 for b in range(12))

    return tuple(sorted(((x, y) for y in range(high) for x in range(wide)), key=lambda q: code(*q)))


def grid(size):
    return tuple(max(1, -(-n // TILE)) for n in size)


def level(image, form):
    """Cut one level into tiles whose borders repeat the opposite edge, then compress every tile."""
    pixels = np.asarray(image)
    wide, high = grid(image.size)

    def reach(tiles, size):
        steps = [np.arange(k * TILE - BORDER, (k + 1) * TILE + BORDER) for k in range(tiles)]
        return np.concatenate(steps) % size

    sheet = pixels[reach(high, image.size[1])][:, reach(wide, image.size[0])]
    if form == 'PF_G8':
        n = CELL
        return b''.join(
            sheet[y * n : (y + 1) * n, x * n : (x + 1) * n].tobytes() for x, y in order(wide, high)
        )
    buffer = BytesIO()
    name, unit = FORMATS[form]
    Image.fromarray(sheet).save(buffer, format='DDS', pixel_format=name)
    n = CELL // 4
    rows, columns = high * n, wide * n
    blocks = np.frombuffer(buffer.getvalue()[-rows * columns * unit :], np.uint8)
    blocks = blocks.reshape(rows, columns, unit)
    return b''.join(
        blocks[y * n : (y + 1) * n, x * n : (x + 1) * n].tobytes() for x, y in order(wide, high)
    )


def shrink(image, size, vectors):
    small = image if image.size == size else image.resize(size, Image.Resampling.BOX)
    if vectors and small is not image:
        v = np.asarray(small).astype(np.float32) / 127.5 - 1
        v /= np.maximum(np.linalg.norm(v, axis=2, keepdims=True), 1e-3)
        small = Image.fromarray(np.clip(np.rint(v * 127.5 + 127.5), 0, 255).astype(np.uint8))
    return small


def layout(body):
    """Read the parts of the header that describe where the pixels live."""
    first = body.index(b'PF_')
    form = body[first : body.index(b'\0', first)].decode()
    width, height = struct.unpack_from('<2i', body, first - 16)
    at = first + len(form) + 1
    assert body[at + 28 : at + 36] == struct.pack('<2I', TILE, BORDER), form
    unit = FORMATS[form][1]
    table = body.index(struct.pack('<I', CELL * CELL // 16 * unit), at) + 4
    levels = struct.unpack_from('<I', body, table)[0]
    offsets = table + 16 + 4 * levels
    assert struct.unpack_from('<I', body, offsets) == (levels,)
    # Long textures keep no data for the last levels, their offset is minus one.
    levels = sum(v >= 0 for v in struct.unpack_from(f'<{levels}i', body, offsets + 4))
    second = body.index(form.encode() + b'\0', at) + len(form) + 1
    return form, (width, height), levels, second


def spans(body, bulk):
    """Locate the chunk records by their checksums, so that nothing depends on guessed padding."""
    form, size, levels, second = layout(body)
    count = struct.unpack_from('<I', body, second + 16)[0]
    found, start, where = [], 0, second + 20
    for _ in range(count):
        while True:
            assert where + 28 < len(body), 'chunk record is missing'
            length, codec = struct.unpack_from('<2I', body, where + 20)
            if (
                codec == 4
                and 4 < length <= len(bulk) - start
                and hashlib.sha1(bulk[start : start + length]).digest() == body[where : where + 20]
            ):
                break
            where += 1
        found.append((where, start, length))
        start += length
        where += 28
    assert start == len(bulk)
    return form, size, levels, second, found


def paint(body, bulk, image):
    """Return the texture body and its bulk data with new pixels. Sizes never change."""
    form, size, levels, second, records = spans(body, bulk)
    image = image.convert('L' if form == 'PF_G8' else 'RGB')
    assert image.size[0] * size[1] == image.size[1] * size[0], (image.size, size)
    if image.size[0] < size[0]:
        image = image.resize(size, Image.Resampling.LANCZOS)
    vectors = form == 'PF_BC5'
    current, stream = shrink(image, size, vectors), []
    for k in range(levels):
        if k:
            current = shrink(current, tuple(max(1, n >> k) for n in size), vectors)
        stream.append(level(current, form))
    data = b''.join(stream)
    out, fresh, start = bytearray(body), bytearray(), 0
    for where, _, length in records:
        piece = bytes(4) + data[start : start + length - 4]
        assert len(piece) == length, (len(piece), length)
        start += length - 4
        fresh += piece
        out[where : where + 20] = hashlib.sha1(piece).digest()
    assert start == len(data) and len(fresh) == len(bulk)
    mean = np.asarray(current.convert('RGB')).reshape(-1, 3).mean(0) / 255
    if form == 'PF_DXT1':
        struct.pack_into('<4f', out, second, *mean.tolist(), 1.0)
    return bytes(out), bytes(fresh)


def read(body, bulk, k=0):
    """Decode one level back. The checks use it to prove that the pixels landed where the game looks."""
    form, size, _, _, _ = spans(body, bulk)
    name, unit = FORMATS[form]
    weight = CELL * CELL // 16 * unit
    raw = b''.join(bulk[start + 4 : start + length] for _, start, length in spans(body, bulk)[4])
    sides = [grid([max(1, n >> j) for n in size]) for j in range(k + 1)]
    skip = sum(w * h for w, h in sides[:k]) * weight
    wide, high = sides[k]
    sheet = Image.new('RGB', (wide * TILE, high * TILE))
    head = bytearray(128)
    head[:4] = b'DDS '
    struct.pack_into('<7I', head, 4, 124, 0x81007, CELL, CELL, weight, 0, 0)
    struct.pack_into('<2I4s', head, 76, 32, 4, b'DXT1' if name == 'DXT1' else b'ATI2')
    for i, (x, y) in enumerate(order(wide, high)):
        part = raw[skip + i * weight : skip + (i + 1) * weight]
        if name == 'L':
            tile = Image.frombytes('L', (CELL, CELL), part)
        else:
            tile = Image.open(BytesIO(bytes(head) + part))
        tile = tile.convert('RGB').crop((BORDER, BORDER, BORDER + TILE, BORDER + TILE))
        sheet.paste(tile, (x * TILE, y * TILE))
    return sheet
