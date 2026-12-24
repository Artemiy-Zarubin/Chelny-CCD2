"""Summer clouds for clear weather.

The sky of the game changes with time and weather by itself. In clear weather it shows one small cloud from a grey
mask. This module replaces that mask, everything else in the sky stays original. The mask is shared by the whole
location, so the clouds are also seen over the original city.
"""

from pathlib import Path

from PIL import Image

import vtex
from resources import get
from level import Package

MASK = 'CityCarDriving2/Content/Common/LevelSettings/SkyMeshMaterials/T_ClearSkyClouds_M'
PICTURE = Path('assets/cc0/summer_clouds.png')


def assets():
    head, body, bulk = (get(MASK + ext) for ext in ('.uasset', '.uexp', '.ubulk'))
    package = Package(head, body)
    first = package.exp[1][9] - len(head)
    size = package.exp[1][7]
    data, pixels = vtex.paint(body[first : first + size], bulk, Image.open(PICTURE))
    fresh = body[:first] + data + body[first + size :]
    assert len(fresh) == len(body) and len(pixels) == len(bulk)
    return {MASK + '.uasset': head, MASK + '.uexp': fresh, MASK + '.ubulk': pixels}


def check(files):
    """The new mask must decode to the picture, its header and size must match the original."""
    import numpy as np

    assert files[MASK + '.uasset'] == get(MASK + '.uasset')
    seen = np.asarray(vtex.read(files[MASK + '.uexp'], files[MASK + '.ubulk']))[..., 0]
    assert (seen == np.asarray(Image.open(PICTURE).convert('L'))).all()
