"""Compile the district surface materials and UE mip chains."""

from pathlib import Path
from math import floor, cos, sin
from PIL import Image
from io import BytesIO
import json
import hashlib

SOURCE = Path('assets/cc0')
SURFACE = {
    '@asphalt': ('Blacktop', 'avenue_asphalt', 'MI_GfxBaseAsphalt', 'T_Base_asphalt_D', 6.0),
    '@repair': ('Patch', 'asphalt_02', 'MI_GfxBaseAsphalt', 'T_Base_asphalt_D', 3.04),
    '@path': ('Pavers', 'concrete_pavement', 'MI_Pavement', 'T_Pavement_02_D', 10.43),
    '@turf': ('Lawn', 'city_lawn', 'MI_Terrain_Grass', 'T_Grass_01_D', 8.2),
    '@brick': ('BuffBrick', 'yellow_brick', 'MI_BuildBanner_01', 'T_BuildBanner_01', 2.45),
    '@kiln': ('RedBrick', 'red_bricks_04', 'MI_BuildBanner_01', 'T_BuildBanner_01', 2.58),
    '@cast': ('CastPanel', 'rough_concrete', 'MI_BuildBanner_01', 'T_BuildBanner_01', 1.45),
    '@stucco': ('GreyRender', 'plastered_wall_04', 'MI_BuildBanner_01', 'T_BuildBanner_01', 3.2),
    '@windows': ('Rooms', 'ApartmentWindows', 'MI_BuildBanner_01', 'T_BuildBanner_01', 1.0),
    '@blues': ('Loggias', 'Loggia', 'MI_BuildBanner_01', 'T_BuildBanner_01', 1.0),
    '@retail': ('Showcases', 'Glass', 'MI_BuildBanner_01', 'T_BuildBanner_01', 1.0),
    '@storeboards': ('Addresses', 'Boards', 'MI_BuildBanner_01', 'T_BuildBanner_01', 1.0),
    '@mir': ('Peace', 'Peace', 'MI_BuildBanner_01', 'T_BuildBanner_01', 1.0),
    '@quarter': ('Quarter', 'Quarter', 'MI_BuildBanner_01', 'T_BuildBanner_01', 1.0),
    '@panel48': ('GreyPanel', 'grey_panel', 'MI_BuildBanner_01', 'T_BuildBanner_01', 1.7),
    '@number48': ('Number48', 'Number48', 'MI_BuildBanner_01', 'T_BuildBanner_01', 1.0),
    '@kerb': ('Concrete', 'kerb_stone', 'MI_BuildBanner_01', 'T_BuildBanner_01', 1.8),
}


def compile_mips(path):
    img = Image.open(path)
    assert img.mode == 'RGB' and min(img.size) >= 500
    if path.suffix == '.jpg':
        assert img.size == (2048, 2048)
    for level in range(12):
        n = max(4, 2048 >> level)
        block = BytesIO()
        pixels = img if img.size == (n, n) else img.resize((n, n), Image.Resampling.LANCZOS)
        pixels.save(block, format='DDS', pixel_format='DXT1')
        mip = block.getvalue()[128:]
        assert len(mip) == n * n // 2
        yield mip


def build(model, used, preview=None):
    from artmesh import bake_cladding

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
    for role, (name, file, material, tex, step) in SURFACE.items():
        if role not in used:
            continue
        custom = role in ('@windows', '@retail', '@blues', '@mir', '@storeboards', '@quarter', '@number48')
        folder = Path("work/textures" if file in ("Boards", "Quarter", "Number48") else "assets/textures")
        path = folder / (file + '.png') if custom else SOURCE / (file + '.jpg')
        slug = 'Chelny' + name
        mt = 'MI_' + slug
        asset = 'T_' + slug
        if preview is None:
            bake_cladding(model, list(compile_mips(path)), asset, mt, material, tex)
        else:
            model.setdefault("images", {})[mt] = path.as_posix()
        url = (
            'https://ambientcg.com/view?id=Grass004'
            if file == 'city_lawn'
            else 'https://polyhaven.com/a/rough_concrete'
            if file == 'grey_panel'
            else 'https://polyhaven.com/a/concrete_floor_01'
            if file == 'kerb_stone'
            else 'tools/make_textures.py'
            if file == 'avenue_asphalt'
            else 'https://polyhaven.com/a/' + file
        )
        if custom:
            url = path.as_posix()
        model['finishes'].append(
            dict(
                role=role,
                material=mt,
                texture=asset,
                shader=material,
                source=url,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                uv_m=step,
                license='original artwork' if custom else 'CC0',
            )
        )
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
