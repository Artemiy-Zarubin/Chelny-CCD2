"""Merge the public map responses. Retain geometry and descriptive tags only."""

from pathlib import Path
import json
from xml.etree import ElementTree as ET
from geodata import write_city

ROOT = Path("work/osm")
src = [
    'wider',
    'east',
    'west',
    'south',
    'north',
    'avtozavod',
    'yashlek',
    'zales',
    'moscow',
    'north65',
    'alisha',
    'northnew',
]


def parse():
    nodes = {}
    ways = {}
    relations = {}
    for title in src:
        p = ROOT / (title + '.osm')
        for el in ET.parse(p).getroot():
            k = el.get('id')
            tags = {
                j.get('k'): j.get('v')
                for j in el.findall('tag')
                if j.get('k') not in ('phone', 'contact:phone', 'email', 'contact:email', 'operator:phone')
            }
            if el.tag == 'node':
                nodes[k] = (float(el.get('lon')), float(el.get('lat')), tags)
            if el.tag == 'way':
                ways[k] = ([x.get('ref') for x in el.findall('nd')], tags)
            if el.tag == 'relation' and 'building' in tags:
                relations[k] = (
                    [(x.get('ref'), x.get('role')) for x in el.findall('member') if x.get('type') == 'way'],
                    tags,
                )
    count = 0
    for ident, (members, t) in relations.items():
        chains = [(k, ways[k][0][:]) for k, r in members if k in ways and r == 'outer']
        while chains:
            k, ns = chains.pop(0)
            while ns[-1] != ns[0]:
                item = next(((j, x) for j, (_, x) in enumerate(chains) if ns[-1] in (x[0], x[-1])), None)
                if not item:
                    break
                j, x = item
                chains.pop(j)
                if x[-1] == ns[-1]:
                    x = x[::-1]
                ns += x[1:]
            if ns[0] == ns[-1]:
                ident2 = k if ways[k][0] == ns else 'rel' + ident + '_' + k
                ways[ident2] = (ns, {**ways[k][1], **t, 'rel': ident})
                count += 1
    assert all(v in nodes for ns, t in ways.values() for v in ns)
    print(len(nodes), len(ways), len(relations), count)
    db = {
        'nodes': nodes,
        'ways': [[k, ns, t] for k, (ns, t) in ways.items()],
        'source': '© OpenStreetMap contributors, ODbL 1.0',
        'bounds': [52.379, 55.724, 52.477, 55.774],
        'tiles': src,
    }
    write_city(db, ROOT / "city.json")


if __name__ == '__main__':
    parse()
