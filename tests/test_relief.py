"""Relief maths and the Unreal rotation convention, without the game or a full scene."""

from math import cos, dist, pi, radians, sin
from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

import numpy as np
import relief


class Relief(unittest.TestCase):
    def setUp(self):
        self.random = random.Random(262)

    def test_vector_and_scalar_heights_match(self):
        pts = np.array(
            [[self.random.uniform(-2200, 3500), self.random.uniform(-2300, 4600)] for _ in range(4000)]
        )
        scalar = np.array([relief.lift(*p) for p in pts.tolist()])
        self.assertEqual(abs(scalar - relief.lifts(pts[:, 0], pts[:, 1])).max(), 0.0)

    def test_reference_and_range(self):
        self.assertAlmostEqual(relief.lift(0, 0), 0, delta=0.01)
        self.assertLess(relief.lift(894, 3835), -20)
        u, v = np.meshgrid(np.arange(-1480, 1481, 40.0), np.arange(-3180, 3181, 40.0))
        x = relief.CA * u + relief.SA * (v + relief.REDUCE)
        y = -relief.SA * u + relief.CA * (v + relief.REDUCE)
        heights = relief.lifts(x.ravel(), y.ravel())
        self.assertTrue(-40 < heights.min() < -25 and heights.max() < 5)

    def test_unreal_rotation(self):
        def world(v):
            x, y = cos(pi / 6) * v[0] - sin(pi / 6) * v[1], sin(pi / 6) * v[0] + cos(pi / 6) * v[1]
            return y, x, v[2]

        for _ in range(500):
            angles = (
                self.random.uniform(-3, 3),
                self.random.uniform(-0.2, 0.2),
                self.random.uniform(-0.2, 0.2),
            )
            forward, side, up = relief.basis(*angles)
            restored = relief.attitude([3 * v for v in forward], [2 * v for v in side])
            self.assertLess(dist(angles, restored), 1e-9)
            p, y, r = map(radians, relief.rotator(*angles))
            axis_x = cos(p) * cos(y), cos(p) * sin(y), sin(p)
            axis_y = (
                sin(r) * sin(p) * cos(y) - cos(r) * sin(y),
                sin(r) * sin(p) * sin(y) + cos(r) * cos(y),
                -sin(r) * cos(p),
            )
            self.assertLess(dist(axis_x, world(forward)), 1e-9)
            self.assertLess(dist(axis_y, [-v for v in world(side)]), 1e-9)

    def test_road_box_follows_the_slope(self):
        box = ['asphalt', 800.0, 3300.0, 7.0, 60.0, 21.0, 0.4, 0.7, 0.0]
        placed = relief.place([box])
        self.assertTrue(placed)
        for role, x, y, z, lx, ly, lz, *angles in placed:
            forward, side, up = relief.basis(*angles)
            for i in (-0.5, 0, 0.5):
                for j in (-0.5, 0, 0.5):
                    p = [
                        c + i * lx * f + j * ly * s + lz * u / 2
                        for c, f, s, u in zip((x, y, z), forward, side, up)
                    ]
                    self.assertLess(abs(p[2] - relief.lift(p[0], p[1]) - 7.2), 0.02)


if __name__ == '__main__':
    unittest.main()
