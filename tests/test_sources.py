from pathlib import Path
import copy
import json
import math
import sys
import unittest

import numpy as np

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

    def test_start_menu_is_short(self):
        """The menu holds at most eight places, and every training route begins at one of them."""
        rows = starts.STARTS
        self.assertTrue(3 <= len(rows) <= 8)
        places = {row['id'] for row in rows}
        routes = json.loads(Path('data/exam.json').read_text('utf-8'))['routes']
        self.assertEqual([r['id'] for r in routes[:10]], [f'Exam{n}' for n in range(1, 11)])
        self.assertLessEqual({r['start'] for r in routes}, places)

    def test_surroundings(self):
        """Outer houses, woods and water stay beyond the edge and carry the OSM notice."""
        from scene import Point, Polygon, world_clip

        data = json.loads(Path('data/surroundings.json').read_text('utf-8'))
        self.assertIn('OpenStreetMap', data['source'])
        city = world_clip(12)
        for kind, floors, ring in data['blocks']:
            self.assertIn(kind, ('flats', 'plant', 'plain'))
            self.assertTrue(1 <= floors <= 40 and len(ring) >= 3)
            self.assertFalse(city.contains(Point(Polygon(ring).centroid)))
        self.assertTrue(data['woods'] and data['water'])

    def test_virtual_texture_tiles(self):
        """Tiles keep the pixels in place and their borders continue on the opposite side."""
        import numpy as np
        import vtex
        from PIL import Image

        pixels = np.random.default_rng(3).integers(0, 256, (256, 512), dtype=np.uint8)
        data = vtex.level(Image.fromarray(pixels), 'PF_G8')
        tiles = np.frombuffer(data, np.uint8).reshape(-1, vtex.CELL, vtex.CELL)
        self.assertEqual(vtex.order(4, 2)[:4], ((0, 0), (1, 0), (0, 1), (1, 1)))
        for tile, (x, y) in zip(tiles, vtex.order(4, 2), strict=True):
            rows = np.arange(y * 128 - 4, y * 128 + 132) % 256
            columns = np.arange(x * 128 - 4, x * 128 + 132) % 512
            self.assertTrue((tile == pixels[rows][:, columns]).all())

    def test_plain_faces_get_surfaces(self):
        """Large walls and roofs receive a material, small parts keep the colour atlas."""
        from finishes import corners, dressed

        wall = (0, 0, 0), (6, 0, 0), (0, 0, 3)
        roof = (0, 0, 9), (6, 0, 9), (0, 5, 9)
        self.assertEqual(dressed('ivory', *wall)[0], '@ivory')
        self.assertEqual(dressed('storm', *roof)[0], '@roof')
        self.assertIsNone(dressed('ivory', (0, 0, 0), (0.2, 0, 0), (0, 0, 3)))
        self.assertIsNone(dressed('stopmos', *wall))
        self.assertEqual(dressed('apt17', *wall), ('@flats', 17, 8))
        (l, b), (r, _), (_, t), _ = corners('@flats', 17, 8, wall)
        self.assertTrue(1 / 8 < l < r < 2 / 8 and 2 / 8 < t < b < 3 / 8)

    def test_open_roads_have_density(self):
        # The driver AI stands still before a road whose density is zero.
        from flow import CLOSED, OPEN, profile

        def rate(**spec):
            return profile(dict(dict(id='X', kind='avenue', p=[(0, 0, 0), (90, 0, 0)]), **spec))[1]

        for kind in ('ring', 'link', 'turn', 'return', 'service', 'access', 'avenue', 'belt'):
            self.assertGreaterEqual(rate(kind=kind), OPEN, kind)
            self.assertGreaterEqual(rate(kind=kind, p=[(0, 0, 0), (9, 0, 0)]), OPEN, kind)
        self.assertGreater(rate(kind='pedestrian', ends_at_crossing=['1', None]), 0)
        self.assertTrue(all(rate(id=code, kind='access') == 0 for code in CLOSED))

    def test_navigator_picture(self):
        import atlas

        plan = np.zeros((64, 96, 3), np.uint8)
        plan[:, 48:] = (240, 240, 240)
        blocks = atlas.encode(plan)
        self.assertEqual(blocks.shape, (16, 24, 8))
        self.assertLess(abs(atlas.decode(blocks) - plan).max(), 9)
        meta = dict(x0=0, y0=0, W=1600, H=2000, center=[800, 1000], scale=0.91)
        road = dict(p=[(-300, 0, 0), (300, 0, 0)])
        seen = atlas.cover(dict(roads=[road], reduce=[0, 0]), meta)
        rim = np.concatenate([seen[0].ravel(), seen[-1].ravel(), seen[:, 0].ravel(), seen[:, -1].ravel()])
        self.assertLess(rim.max(), 0.02)
        self.assertGreater(seen[1000, 800], 0.98)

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
        from finishes import DRAWN, FRESH, SURFACE
        from PIL import Image

        for role, (_, name, shader, *_) in SURFACE.items():
            if name in FRESH:
                continue
            path = Path(f'assets/cc0/{name}.jpg')
            if not path.exists():
                path = Path(f'assets/textures/{name}.png')
            with Image.open(path) as im:
                self.assertEqual(im.mode, 'RGB', role)
                self.assertGreaterEqual(min(im.size), 500, role)
                im.verify()
            if shader is None and role not in DRAWN:
                base = 'rough_concrete' if name == 'grey_panel' else name
                for kind in ('normal', 'mask'):
                    with Image.open(f'assets/cc0/{base}_{kind}.jpg') as im:
                        self.assertEqual((im.mode, im.size), ('RGB', (1024, 1024)), role)
