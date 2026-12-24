"""Derive the avenue asphalt and lawn textures. Deterministic, seamless, no photos added."""

from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
# Untouched Poly Haven files, needed only to rebuild the derived textures. They are not stored in Git.
ORIGINALS = ROOT / 'work/originals'
SIZE = 2048


def noise(rng, cells, octaves=4, gain=0.5):
    """Seamless value noise around zero, one standard deviation tall."""
    total = np.zeros((SIZE, SIZE))
    for k in range(octaves):
        n = cells * 2**k
        grid = Image.fromarray(rng.standard_normal((n, n)).astype(np.float32))
        tiled = Image.new('F', (n * 3, n * 3))
        for i in range(3):
            for j in range(3):
                tiled.paste(grid, (i * n, j * n))
        big = tiled.resize((SIZE * 3, SIZE * 3), Image.Resampling.BICUBIC) if n < 256 else None
        layer = (
            np.asarray(big.crop((SIZE, SIZE, SIZE * 2, SIZE * 2)))
            if big
            else np.asarray(
                tiled.crop((n, n, 2 * n, 2 * n)).resize((SIZE, SIZE), Image.Resampling.BILINEAR)
            )
        )
        total += gain**k * layer
    return (total - total.mean()) / total.std()


def asphalt():
    """Six metres of worn avenue surface: aggregate, bitumen tone, old repairs and faint joints."""
    rng = np.random.default_rng(1611)
    tone = 99 + 2.6 * noise(rng, 3, 3) + 2.0 * noise(rng, 14, 3)
    stones = rng.standard_normal((SIZE, SIZE)).astype(np.float32)
    fine = stones
    blurred = (fine + np.roll(fine, 1, 0) + np.roll(fine, 1, 1) + np.roll(fine, (1, 1), (0, 1))) / 2
    tone += 7.5 * blurred + 4.0 * np.maximum(0, blurred - 1.2) * 3 - 5.0 * np.maximum(0, -blurred - 1.3) * 2
    tint = noise(rng, 5, 2)
    rgb = np.stack([tone + 2.2 + 0.3 * tint, tone + 0.6, tone - 3.0 - 0.3 * tint], -1)
    return Image.fromarray(np.clip(np.rint(rgb), 0, 255).astype(np.uint8))


def lawn():
    """Eight metres of a city lawn: the CC0 grass tiled three times, dry spots, clover, less neon."""
    rng = np.random.default_rng(423)
    side = 682
    blade = np.asarray(
        Image.open(ROOT / 'assets/cc0/grass004.jpg')
        .convert('RGB')
        .resize((side, side), Image.Resampling.LANCZOS)
    ).astype(np.float64)
    turns = [blade, blade[::-1], blade[:, ::-1]]
    sheet = np.concatenate([np.concatenate([turns[(i + j) % 3] for i in range(3)], 1) for j in range(3)], 0)
    sheet = np.asarray(
        Image.fromarray(sheet.astype(np.uint8)).resize((SIZE, SIZE), Image.Resampling.BICUBIC)
    ).astype(np.float64)
    grey = sheet @ np.array([0.3, 0.59, 0.11])
    sheet = grey[..., None] + (sheet - grey[..., None]) * 0.72
    dry = np.clip(0.5 + 0.42 * noise(rng, 4, 4), 0, 1)[..., None]
    lush = np.clip(0.35 + 0.4 * noise(rng, 7, 3), 0, 1)[..., None]
    sheet = sheet * (0.95 + 0.04 * lush)
    sheet = sheet * (1 - 0.16 * dry) + (grey[..., None] * np.array([1.14, 1.06, 0.72])) * 0.16 * dry
    return Image.fromarray(np.clip(np.rint(sheet * 0.93), 0, 255).astype(np.uint8))


def kerb():
    """Light grey precast kerbs from the CC0 concrete floor, evened out and nearly colourless."""
    source = Image.open(ROOT / 'assets/cc0/concrete_floor_01.jpg').convert('RGB')
    grey = np.asarray(source).astype(np.float64) @ np.array([0.3, 0.59, 0.11])
    tone = 161 + (grey - grey.mean()) * 0.85
    rgb = np.stack([tone + 1.5, tone + 0.5, tone - 3.5], -1)
    return Image.fromarray(np.clip(np.rint(rgb), 0, 255).astype(np.uint8))


def panel():
    """Bare grey wall panels of the 1980s from the CC0 rough concrete."""
    source = Image.open(ROOT / 'assets/cc0/rough_concrete.jpg').convert('RGB')
    grey = np.asarray(source).astype(np.float64) @ np.array([0.3, 0.59, 0.11])
    tone = 158 + (grey - grey.mean()) * 0.8
    rgb = np.stack([tone + 0.5, tone, tone - 2.5], -1)
    return Image.fromarray(np.clip(np.rint(rgb), 0, 255).astype(np.uint8))


def facade():
    """Six metres of an old painted facade: CC0 plaster, rain streaks and dust. Tinted during the build."""
    rng = np.random.default_rng(4814)
    source = Image.open(ORIGINALS / 'painted_plaster_wall_Diffuse_2k.jpg').convert('RGB')
    grey = np.asarray(source).astype(np.float64) @ np.array([0.3, 0.59, 0.11])
    tone = 0.75 * (grey - grey.mean())
    streaks = np.zeros((SIZE, SIZE))
    for _ in range(46):
        x, y = rng.integers(0, SIZE, 2)
        width, height = rng.uniform(5, 26), rng.uniform(180, 900)
        across = np.minimum(np.arange(SIZE), SIZE - np.arange(SIZE)) / width
        along = np.arange(SIZE) / height
        fade = np.minimum(1, along * 14) * np.clip(1 - along, 0, 1) ** 1.3
        drop = np.outer(fade, np.exp(-(across**2)))
        streaks += np.roll(drop, (y, x), (0, 1)) * rng.uniform(3, 9)
    tone += -streaks + 3.0 * noise(rng, 3, 4) + 1.1 * noise(rng, 40, 2)
    return Image.fromarray(np.clip(np.rint(196 + tone), 0, 255).astype(np.uint8)).convert('RGB')


def roofing():
    """Rolled roofing of a panel block: CC0 bitumen, bleached spots, dust and newer patches."""
    rng = np.random.default_rng(906)
    source = Image.open(ORIGINALS / 'bitumen_Diffuse_2k.jpg').convert('RGB')
    grey = np.asarray(source).astype(np.float64) @ np.array([0.3, 0.59, 0.11])
    tone = 104 + 1.15 * (grey - grey.mean()) + 5.5 * noise(rng, 4, 4) + 2.2 * noise(rng, 60, 2)
    for _ in range(9):
        w, h = rng.integers(140, 420), rng.integers(110, 300)
        x, y = rng.integers(0, SIZE - w), rng.integers(0, SIZE - h)
        tone[y : y + h, x : x + w] += rng.uniform(-13, 7)
        for k in range(5):
            edge = -11 + 2 * k
            tone[y + k, x : x + w] += edge
            tone[y + h - 1 - k, x : x + w] += edge
            tone[y : y + h, x + k] += edge
            tone[y : y + h, x + w - 1 - k] += edge
    rgb = np.stack([tone, tone + 0.5, tone + 0.8], -1)
    return Image.fromarray(np.clip(np.rint(rgb), 0, 255).astype(np.uint8))


def sheeting():
    """Grey painted corrugated sheet for garages and roof houses."""
    source = Image.open(ORIGINALS / 'corrugated_iron_02_Diffuse_2k.jpg').convert('RGB')
    grey = np.asarray(source).astype(np.float64) @ np.array([0.3, 0.59, 0.11])
    tone = 142 + 1.2 * (grey - grey.mean())
    rgb = np.stack([tone - 2, tone, tone + 2], -1)
    return Image.fromarray(np.clip(np.rint(rgb), 0, 255).astype(np.uint8))


def granite():
    """Facing slabs of plinths, a little lighter and greyer than the CC0 original."""
    source = np.asarray(Image.open(ORIGINALS / 'granite_tile_04_Diffuse_2k.jpg').convert('RGB'))
    grey = source.astype(np.float64) @ np.array([0.3, 0.59, 0.11])
    rgb = 118 + 1.05 * (grey - grey.mean())[..., None] + 0.45 * (source - grey[..., None])
    return Image.fromarray(np.clip(np.rint(rgb), 0, 255).astype(np.uint8))


def clouds():
    """Brightness of fair-weather cumulus for the upper half of the sky, from a CC0 panorama."""
    Image.MAX_IMAGE_PIXELS = None
    source = Image.open(ORIGINALS / 'kloofendal_48d_partly_cloudy_puresky.jpg').convert('RGB')
    w, h = source.size
    p = np.asarray(source.crop((0, 0, w, h // 2)).resize((2048, 512), Image.Resampling.LANCZOS))
    p = p.astype(np.float64) / 255
    ratio = p[..., 0] / np.maximum(p[..., 2], 0.01)
    x, y = np.meshgrid(np.arange(2048), np.arange(512))
    # The haze by the horizon and the glow around the sun are not clouds.
    haze = 0.17 * np.clip((y - 400) / 112, 0, 1) ** 1.5
    glow = 0.16 * np.exp(-(((x - 1215) / 330) ** 2 + ((y - 245) / 190) ** 2))
    veil = np.clip((ratio - 0.63 - haze - glow) / 0.2, 0, 1)
    veil = veil**2 * (3 - 2 * veil)
    light = p.mean(2)
    shade = 0.26 + 0.7 * np.clip((light - 0.52) / 0.42, 0, 1)
    rise = np.clip((y - 78) / 120, 0, 1)
    fall = 1 - 0.75 * np.clip((y - 455) / 50, 0, 1)
    mask = 255 * veil * shade * rise**2 * (3 - 2 * rise) * fall
    # The sun moves in the game, so the bright hole in the big cloud must not stay.
    hole = np.exp(-(((x - 1225) / 60) ** 2 + ((y - 245) / 45) ** 2))
    mask = mask * (1 - 0.45 * hole)
    return Image.fromarray(np.clip(np.rint(mask), 0, 244).astype(np.uint8))


# Surface name in the project and the Poly Haven set its relief and gloss come from.
RELIEFS = {
    'yellow_brick': 'yellow_brick',
    'red_bricks_04': 'red_bricks_04',
    'rough_concrete': 'rough_concrete',
    'plastered_wall_04': 'plastered_wall_04',
    'kerb_stone': 'concrete_floor_01',
    'facade_paint': 'painted_plaster_wall',
    'roofing_felt': 'bitumen',
    'metal_sheet': 'corrugated_iron_02',
    'granite_tile': 'granite_tile_04',
}


def relief(name):
    """DirectX normals, and a mask in the order of the game: metal, roughness, occlusion."""
    normal = Image.open(ORIGINALS / (name + '_nor_dx_1k.jpg')).convert('RGB')
    shade, rough, metal = Image.open(ORIGINALS / (name + '_arm_1k.jpg')).convert('RGB').split()
    if name == 'rough_concrete':
        # Panels are flatter than the scanned rubble-faced slab.
        normal = Image.blend(Image.new('RGB', normal.size, (128, 128, 255)), normal, 0.4)
    if name == 'corrugated_iron_02':
        metal = metal.point(lambda v: v // 3)
    return normal, Image.merge('RGB', (metal, rough, shade))


if __name__ == '__main__':
    for name, make in (
        ('avenue_asphalt', asphalt),
        ('city_lawn', lawn),
        ('kerb_stone', kerb),
        ('grey_panel', panel),
        ('facade_paint', facade),
        ('roofing_felt', roofing),
        ('metal_sheet', sheeting),
        ('granite_tile', granite),
    ):
        path = ROOT / 'assets/cc0' / (name + '.jpg')
        make().save(path, quality=92, subsampling=0, optimize=True)
        print(path.relative_to(ROOT), path.stat().st_size // 1024, 'KB')
    for name, source in RELIEFS.items():
        for suffix, image in zip(('_normal', '_mask'), relief(source)):
            path = ROOT / 'assets/cc0' / (name + suffix + '.jpg')
            image.save(path, quality=90, subsampling=0, optimize=True)
            print(path.relative_to(ROOT), path.stat().st_size // 1024, 'KB')
    path = ROOT / 'assets/cc0/summer_clouds.png'
    clouds().save(path, optimize=True)
    print(path.relative_to(ROOT), path.stat().st_size // 1024, 'KB')
