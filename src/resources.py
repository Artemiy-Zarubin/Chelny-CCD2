"""Only cached game data local to the build machine."""

from inspectpak import index, pak, chunks
from level import Package
from pathlib import Path
from functools import lru_cache

CACHE = Path('work/reference/resources')


@lru_cache(maxsize=1)
def files():
    return index(pak)


def get(key):
    path = CACHE / key
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(chunks(pak, files()[key]))
    return path.read_bytes()


@lru_cache(maxsize=48)
def raw(name):
    key = name if '/' in name else next(k[:-7] for k in files() if k.endswith('/' + name + '.uasset'))
    return Package(get(key + '.uasset'), get(key + '.uexp'))


def named(m, i):
    a = m.imp[i] if i < 0 else m.exp[i]
    n = a[6] if i < 0 else a[5]
    return m.name(i) + (('_' + str(n - 1)) if n else '')


def uepath(name):
    return name.replace('CityCarDriving2/Content/', '/Game/').replace('Engine/Content/', '/Engine/')


def full(name):
    return name.replace('/Game/', 'CityCarDriving2/Content/').replace('/Engine/', 'Engine/Content/')
