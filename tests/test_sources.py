from pathlib import Path
import copy
import json
import math
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

import bmap
import geodata
import starts


class SourceData(unittest.TestCase):
    def test_osm_integrity_and_attribution(self):
        data = json.loads(geodata.CITY.read_text('utf-8'))
        self.assertEqual(data['source'], geodata.ATTRIBUTION)
        nodes = data['nodes']
        ids = set()
        markings = {}
        for ident, refs, tags in data['ways']:
            if ident in ids:
                self.fail(f'Duplicate way {ident}')
            ids.add(ident)
            if not all(ref in nodes for ref in refs):
                self.fail(f'Missing node on way {ident}')
            if tags.keys() - geodata.KEEP:
                self.fail(f'Unknown way tags in {ident}')
            if tags.get('lane_markings'):
                markings[ident] = tags['lane_markings']
        self.assertIn('lane_markings', geodata.KEEP)
        self.assertEqual(markings['29431036'], 'no')
        self.assertLessEqual({'52106038', '54224564', '50715162'}, ids)
        for ident, (lon, lat, tags) in nodes.items():
            if not (math.isfinite(lon) and math.isfinite(lat) and not tags.keys() - geodata.KEEP):
                self.fail(f'Invalid point {ident}')

    def test_cameras(self):
        views = json.loads(Path('data/views.json').read_text('utf-8'))
        for name, camera in views.items():
            self.assertRegex(name, r'^[A-Za-z0-9_-]+$')
            self.assertEqual(len(camera), 7)
            self.assertTrue(all(math.isfinite(x) for x in camera))
            self.assertGreater(math.dist(camera[:2], camera[3:5]), 0)
            self.assertTrue(0 < camera[6] < 180)

    def test_bad_starts(self):
        for key, value in [
            ('id', '../other'),
            ('id', starts.STARTS[1]['id'].lower()),
            ('road', ''),
            ('title', None),
            ('xy', [0]),
            ('offset', True),
            ('offset', float('nan')),
        ]:
            rows = copy.deepcopy(starts.STARTS)
            rows[0][key] = value
            with self.assertRaises(ValueError):
                starts.validate(rows)

    def test_synthetic_round_trip_and_bad_header(self):
        empty = dict(sections=[], junctions=[], groups=[], streets=[], reserved=0, signals=[])
        blob = bmap.dumps(empty)
        self.assertEqual(bmap.loads(blob), empty)
        with self.assertRaises(bmap.FormatError):
            bmap.loads(b'bad')
        with self.assertRaises(bmap.FormatError):
            bmap.loads(blob + b'x')

    def test_complex_48_is_complete(self):
        """Every apartment house of the complex in OSM is on the map and has its number plate."""
        import complex48
        from scene import Polygon, local, project, ways, world_clip

        area = world_clip(7)
        found = {}
        for ident, nodes, tags in ways:
            number = tags.get('addr:housenumber', '')
            if number.startswith('48/') and tags.get('building') == 'apartments':
                shape = Polygon([local(n) for n in nodes])
                self.assertTrue(area.contains(shape), number)
                found[number] = project(*shape.centroid.coords[0])
        self.assertEqual(len(found), 18)
        self.assertLessEqual(set(found), set(complex48.HOUSES))
        self.assertEqual(len({complex48.plate(n) for n in complex48.HOUSES}), len(complex48.HOUSES))
        for ids in (*complex48.DRIVES.values(), *complex48.SIDE.values()):
            self.assertLessEqual({str(k) for k in ids}, {w[0] for w in ways})

    def test_texture_sources(self):
        from finishes import SURFACE
        from PIL import Image

        for role, (_, name, *_) in SURFACE.items():
            if name in ('Boards', 'Quarter', 'Number48'):
                # Drawn during the build into work/textures.
                continue
            path = Path(f'assets/cc0/{name}.jpg')
            if not path.exists():
                path = Path(f'assets/textures/{name}.png')
            with Image.open(path) as im:
                self.assertEqual(im.mode, 'RGB', role)
                self.assertGreaterEqual(min(im.size), 500, role)
                im.verify()
