"""Derive the avenue asphalt and lawn textures. Deterministic, seamless, no photos added."""

from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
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


if __name__ == '__main__':
    for name, make in (
        ('avenue_asphalt', asphalt),
        ('city_lawn', lawn),
        ('kerb_stone', kerb),
        ('grey_panel', panel),
    ):
        path = ROOT / 'assets/cc0' / (name + '.jpg')
        make().save(path, quality=92, subsampling=0, optimize=True)
        print(path.relative_to(ROOT), path.stat().st_size // 1024, 'KB')
