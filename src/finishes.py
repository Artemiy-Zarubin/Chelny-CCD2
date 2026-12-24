"""Compile the district surface materials and UE mip chains."""

from pathlib import Path
from math import cos, dist, floor, hypot, sin
from PIL import Image
from io import BytesIO
import json
import hashlib

SOURCE = Path('assets/cc0')
GROUND = 'MI_GfxBaseAsphalt'
# role: name, picture, shader of the game, texture it replaces, metres per repeat
SURFACE = {
    '@asphalt': ('Blacktop', 'avenue_asphalt', GROUND, 'T_Base_asphalt_D', 6.0),
    '@repair': ('Patch', 'asphalt_02', GROUND, 'T_Base_asphalt_D', 3.04),
    '@path': ('Pavers', 'concrete_pavement', 'MI_Pavement', 'T_Pavement_02_D', 10.43),
    '@turf': ('Lawn', 'city_lawn', 'MI_Terrain_Grass', 'T_Grass_01_D', 8.2),
    '@brick': ('BuffBrick', 'yellow_brick', None, None, 2.45),
    '@kiln': ('RedBrick', 'red_bricks_04', None, None, 2.58),
    '@cast': ('CastPanel', 'rough_concrete', None, None, 1.45),
    '@stucco': ('GreyRender', 'plastered_wall_04', None, None, 3.2),
    '@windows': ('Rooms', 'ApartmentWindows', None, None, 1.0),
    '@blues': ('Loggias', 'Loggia', None, None, 1.0),
    '@retail': ('Showcases', 'Glass', None, None, 1.0),
    '@flats': ('Flats', 'Flats', None, None, 1.0),
    '@bays': ('Bays', 'Bays', None, None, 1.0),
    '@storeboards': ('Addresses', 'Boards', None, None, 1.0),
    '@mir': ('Peace', 'Peace', None, None, 1.0),
    '@quarter': ('Quarter', 'Quarter', None, None, 1.0),
    '@panel48': ('GreyPanel', 'grey_panel', None, None, 1.7),
    '@number48': ('Number48', 'Number48', None, None, 1.0),
    '@kerb': ('Concrete', 'kerb_stone', None, None, 1.8),
    '@ivory': ('IvoryPaint', 'facade_paint', None, None, 6.0),
    '@pale': ('PalePaint', 'facade_paint', None, None, 6.0),
    '@greypaint': ('GreyPaint', 'facade_paint', None, None, 6.0),
    '@beige': ('BeigePaint', 'facade_paint', None, None, 6.0),
    '@white': ('WhitePaint', 'facade_paint', None, None, 6.0),
    '@plinth': ('Plinth', 'rough_concrete', None, None, 2.4),
    '@rawconcrete': ('RawConcrete', 'rough_concrete', None, None, 2.2),
    '@slabs': ('Facing', 'granite_tile', None, None, 2.4),
    '@roof': ('Roofing', 'roofing_felt', None, None, 8.6),
    '@forest': ('Forest', 'Forest', None, None, 26.0),
    '@river': ('River', 'River', None, None, 42.0),
    '@decor': ('Decor', 'Decor', None, None, 1.0),
    '@sheet': ('Sheet', 'metal_sheet', None, None, 2.2),
}
TINTS = {
    '@ivory': '#d7d4c7',
    '@pale': '#c6c8c4',
    '@greypaint': '#adb1b1',
    '@beige': '#c0b6a1',
    '@white': '#e2e3dd',
    '@plinth': '#55565a',
    '@rawconcrete': '#a09e96',
}
# Large faces painted with a plain colour are dressed in a real surface. Small parts stay in the colour atlas.
UPRIGHT = {
    'ivory': '@ivory',
    'cream': '@ivory',
    'cream3': '@ivory',
    'pearl': '@ivory',
    'panel': '@pale',
    'faded': '@pale',
    'parapet': '@greypaint',
    'silver': '@greypaint',
    'cream2': '@beige',
    'sandstone': '@beige',
    'white': '@white',
    'snow': '@white',
    'plaster': '@white',
    'plinth': '@plinth',
    'dust': '@plinth',
    'concrete': '@rawconcrete',
    'warmgrey': '@slabs',
    'granite': '@slabs',
    'steel': '@sheet',
    'storm': '@sheet',
}
LEVEL = {
    'storm': '@roof',
    'slate': '@roof',
    'shingle': '@roof',
    'concrete': '@rawconcrete',
    'parapet': '@rawconcrete',
    'granite': '@slabs',
}
DRAWN = (
    '@forest',
    '@river',
    '@decor',
    '@windows',
    '@blues',
    '@retail',
    '@flats',
    '@bays',
    '@mir',
    '@storeboards',
    '@quarter',
    '@number48',
)
SCREENS = ('@forest', '@river', '@decor', '@windows', '@blues', '@retail', '@flats', '@bays')
# Drawn during the build into work/textures.
FRESH = ('Boards', 'Quarter', 'Number48', 'Flats', 'Bays', 'Decor', 'Forest', 'River')
SOURCES = {
    'city_lawn': 'https://ambientcg.com/view?id=Grass004',
    'grey_panel': 'https://polyhaven.com/a/rough_concrete',
    'kerb_stone': 'https://polyhaven.com/a/concrete_floor_01',
    'facade_paint': 'https://polyhaven.com/a/painted_plaster_wall',
    'roofing_felt': 'https://polyhaven.com/a/bitumen',
    'metal_sheet': 'https://polyhaven.com/a/corrugated_iron_02',
    'granite_tile': 'https://polyhaven.com/a/granite_tile_04',
    'avenue_asphalt': 'tools/make_textures.py',
}


def dressed(tag, a, b, c):
    """The surface for a face and its corners in metres, or None when the plain colour is fine."""
    if tag[-1].isdigit():
        kind = tag.rstrip('0123456789')
        number = int(tag[len(kind) :] or 0)
        if kind == 'apt':
            return '@flats', number, 8
        if kind == 'mod':
            return '@bays', number, 8
        if kind == 'bal':
            return '@bays', 48 + number, 8
        if kind == 'glass':
            return (
                ('@blues', (4, 5, 8, 9, 10, 6, 11, 7)[number], 4)
                if number < 8
                else ('@retail', number % 8, 4)
            )
        return None
    wide, tall = dist(a, b), dist(a, c)
    if min(wide, tall) < 0.42 or wide * tall < 0.9:
        return None
    u = [q - p for p, q in zip(a, b)]
    v = [q - p for p, q in zip(a, c)]
    n = u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]
    size = hypot(*n)
    if size < 0.8:
        return None
    slope = abs(n[2]) / size
    role = (LEVEL if slope > 0.7 else UPRIGHT).get(tag)
    if role == '@sheet' and (tall < 1.7 or wide < 1.2):
        return None
    return (role, None, slope > 0.7) if role else None


def corners(role, cell, shape, points):
    """Texture corners: a drawn cell, metres along the wall, or metres on the ground."""
    if cell is not None:
        n = shape
        x, y, trim = cell % n, cell // n, 0.0022
        l, t, r, b = x / n + trim, y / n + trim, (x + 1) / n - trim, (y + 1) / n - trim
        return (l, b), (r, b), (l, t), (r, t)
    step = SURFACE[role][-1]
    if shape:
        uv = [(p[0] / step, p[1] / step) for p in points]
    else:
        a, b = points[:2]
        d = hypot(b[0] - a[0], b[1] - a[1]) or 1.0
        s, t = (b[0] - a[0]) / d, (b[1] - a[1]) / d
        uv = [((p[0] * s + p[1] * t) / step, -p[2] / step) for p in points]
    u, v = (floor(min(q[k] for q in uv)) for k in (0, 1))
    return tuple((x - u, y - v) for x, y in uv)


def compile_mips(path):
    img = Image.open(path)
    assert img.mode == 'RGB' and img.size == (2048, 2048), path
    for level in range(12):
        n = max(4, 2048 >> level)
        block = BytesIO()
        pixels = img if img.size == (n, n) else img.resize((n, n), Image.Resampling.LANCZOS)
        pixels.save(block, format='DDS', pixel_format='DXT1')
        mip = block.getvalue()[128:]
        assert len(mip) == n * n // 2
        yield mip


def tint(path, code, name):
    """Colour a grey surface for one paint and keep its grain and streaks."""
    import numpy as np

    grey = np.asarray(Image.open(path).convert('L')).astype(np.float32)
    shade = np.clip(1 + (grey / grey.mean() - 1) * 1.15, 0.45, 1.35)
    clr = [int(code[k : k + 2], 16) for k in (1, 3, 5)]
    out = Path('work/textures') / (name + '.png')
    out.parent.mkdir(parents=True, exist_ok=True)
    pixels = np.stack([np.clip(np.rint(shade * v), 0, 255) for v in clr], -1).astype(np.uint8)
    Image.fromarray(pixels).save(out, compress_level=1)
    return out


def flat_maps():
    """Even relief and gloss for signs, black night for everything without lamps."""
    folder = Path('work/textures')
    folder.mkdir(parents=True, exist_ok=True)
    for name, colour in (('EvenNormal', (128, 128, 255)), ('EvenMask', (0, 150, 255)), ('Dark', (0, 0, 0))):
        Image.new('RGB', (1024, 1024), colour).save(folder / (name + '.png'))


def build(model, used, preview=None):
    from artmesh import bake_cladding, bake_finish
    from concurrent.futures import ThreadPoolExecutor
    import flats

    model['finishes'] = []
    if '@storeboards' in used:
        from frontsigns import design

        design()
    if '@quarter' in used:
        import street_atlas

        street_atlas.design()
    if '@number48' in used:
        import complex48

        complex48.design()
    flats.design(used)
    if '@forest' in used or '@river' in used:
        import horizon

        horizon.design(used)
    if '@decor' in used:
        import decor

        decor.design()
    flat_maps()
    work, stock = Path('work/textures'), Path('assets/textures')
    jobs = []
    for role, (name, file, material, tex, step) in SURFACE.items():
        if role not in used:
            continue
        custom = role in DRAWN
        fresh = file in FRESH
        path = (work if fresh else stock) / (file + '.png') if custom else SOURCE / (file + '.jpg')
        origin = path
        slug = 'Chelny' + name
        mt, asset = 'MI_' + slug, 'T_' + slug
        relief = work / 'EvenNormal.png', work / 'EvenMask.png'
        night = work / 'Dark.png'
        if role in SCREENS:
            relief = work / (file + 'Normal.png'), work / (file + 'Mask.png')
            night = work / (file + 'Night.png')
        elif not custom and material is None:
            base = 'rough_concrete' if file == 'grey_panel' else file
            relief = SOURCE / (base + '_normal.jpg'), SOURCE / (base + '_mask.jpg')
        elif role == '@storeboards':
            night = work / (file + 'Night.png')
            lit = Image.open(path).convert('RGB').resize((1024, 1024), Image.Resampling.BOX)
            lit.point(lambda v: v * 5 // 8).save(night)
        jobs.append((role, mt, asset, material, tex, path, relief, night))
        model['finishes'].append(
            dict(
                role=role,
                material=mt,
                texture=asset,
                shader=material or 'M_Buildings',
                source=origin.as_posix()
                if custom
                else SOURCES.get(file, 'https://polyhaven.com/a/' + file),
                sha256=hashlib.sha256(origin.read_bytes()).hexdigest(),
                uv_m=step,
                license='original artwork' if custom else 'CC0',
            )
        )

    def one(job):
        role, mt, asset, material, tex, path, relief, night = job
        if role in TINTS:
            path = tint(path, TINTS[role], asset)
        if preview is not None:
            return mt, path, relief, night
        if material:
            return mt, path, None, list(compile_mips(path))
        return mt, path, relief, night

    with ThreadPoolExecutor(4) as pool:
        ready = list(pool.map(one, jobs))
    for (role, mt, asset, material, tex, *_), (_, path, relief, extra) in zip(jobs, ready):
        if preview is not None:
            model.setdefault('images', {})[mt] = path.as_posix()
            if material is None:
                model.setdefault('reliefs', {})[mt] = [q.as_posix() for q in (*relief, extra)]
        elif material:
            bake_cladding(model, extra, asset, mt, material, tex)
        else:
            bake_finish(model, mt, asset, path, *relief, extra)
    return {f['role']: f['material'] for f in model['finishes']}


def planar(tag, a, b, c, d):
    step = SURFACE[tag][-1]
    co, si = cos(0.5235987755982988) / step, sin(0.5235987755982988) / step

    def coords(p):
        return p[0] * co - p[1] * si, p[0] * si + p[1] * co

    uv = [coords(q) for q in (a, b, c, d)]
    u, v = map(round, uv[0])
    return tuple((x - u, y - v) for x, y in uv)


if __name__ == '__main__':
    from artmesh import DEST

    DEST.mkdir(exist_ok=True)
    model = {'custom': []}
    print(build(model, SURFACE))
