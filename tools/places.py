"""Find source geometry by OSM identifier, local address or road code."""

from pathlib import Path
import math
import re
import sys

from tools.pipeline import ROOT


def normalize(value):
    return ' '.join(str(value).casefold().replace('ё', 'е').replace('—', ' ').replace(',', ' ').split())


def scan(query, limit=12):
    sys.path.insert(0, str(ROOT / 'src'))
    import avenues, junctions
    from scene import local, ways, roads
    from polyakova import MOSCOW, PETERS
    from starts import STARTS

    query = normalize(query)
    if not query:
        raise ValueError('Укажите номер дома, OSM ID, код дороги или название места.')
    hits = []

    def add(labels, summary, keys):
        terms = [normalize(v) for v in labels if v]
        text = ' '.join(terms)
        if query in terms:
            rank = 0
        elif all(token in text for token in query.split()):
            rank = 1
        else:
            return
        hits.append((rank, summary, keys))

    for item in STARTS:
        add(
            [item['title'], item['road'], item['id']],
            f"Старт {item['title']}  •  {item['road']}  •  xy {item['xy']}  •  data/starts.json",
            [],
        )
    for label, (xy, t0, t1) in junctions.STOP.items():
        add([label], f"Перекрёсток {label}  •  xy {xy}  •  фазы {t0}/{t1} с  •  src/junctions.py", [label])
    houses = PETERS | MOSCOW
    for ident, ns, t in ways:
        if not ns:
            continue
        if not t.get('building') and ident != query:
            continue
        addr = [t.get(k) for k in ('addr:street', 'addr:housenumber', 'addr2:street', 'addr2:housenumber')]
        if ident in PETERS:
            addr = [value for value in addr if not re.fullmatch(r'10[А-Яа-я](?:/\d+)?', value or '')]
        title = ' · '.join(
            dict.fromkeys(value for value in [houses.get(ident), t.get('name'), *addr] if value)
        )
        if ident != query and not all(s in normalize(title) for s in query.split()):
            continue
        coords = [local(n) for n in (ns[:-1] if len(ns) > 1 and ns[0] == ns[-1] else ns)]
        x, y = (sum(axis) / len(coords) for axis in zip(*coords))
        url = 'relation/' + ident[3:].split('_')[0] if ident.startswith('rel') else 'way/' + ident
        link = 'https://www.openstreetmap.org/' + url
        add(
            [ident, houses.get(ident), t.get('name'), *addr],
            f"{title or t.get('highway', ident)}  •  OSM {ident}  •  этажи {t.get('building:levels', '?')}  •  xy ≈ [{x:.1f}, {y:.1f}]\n  {link}",
            [ident],
        )
    avenues.construct()
    for road in roads:
        ids = [str(x) for x in road.get('osm', []) or []]
        k = road['id']
        length = sum(math.dist(a, b) for a, b in zip(road['p'], road['p'][1:]))
        add(
            [k, road.get('name'), *ids],
            f"Дорога {k}  •  полосы {road['n']}  •  {road['limit']} км/ч  •  {length:.0f} м  •  OSM {', '.join(ids) or 'ручная траектория'}",
            [k, *ids],
        )
    if not hits:
        print('Нет совпадений. Попробуйте код дороги, номер дома или ID контура OSM.')
        return 1
    sources = {
        f: f.read_text('utf-8').splitlines()
        for f in sorted(Path('src').glob('*.py'))
        if 'test' not in f.stem
    }
    for _, summary, ids in sorted(hits, key=lambda x: x[0])[:limit]:
        print(summary)
        if not ids:
            continue
        pattern = re.compile(r'(?<![\w+])(?:' + '|'.join(re.escape(x) for x in ids) + r')(?![\w+])')
        refs = []
        for f, lines in sources.items():
            n = next((i for i, line in enumerate(lines, 1) if pattern.search(line)), None)
            if n:
                refs.append(f'{f.as_posix()}:{n}')
        print('  ', ', '.join(refs[:8]) or 'src/architecture.py → build_footprints')
    if len(hits) > limit:
        print(f'Показано {limit} из {len(hits)}. Уточните адрес.')
    return 0
