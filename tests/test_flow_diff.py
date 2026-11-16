"""sim/flow_diff.py: the pieces that decide what a flow difference means (run under scripts/py). Would have caught: cells counted as 'outer wall only' that lie in the passage, shares of the difference that do not add up, runs on different
grids compared cell by cell."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib.util

from helpers import *


@need("numpy", "matplotlib", "scipy")
class TestFlowDiff(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import numpy as np

        spec = importlib.util.spec_from_file_location("flow_diff_under_test", os.path.join(ROOT, "sim/flow_diff.py"))
        cls.fd = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.fd)
        cls.np = np

    def cube(self):
        """a closed unit cube from 0 to 2 on every side, as vertices and triangles"""
        np = self.np
        v = np.array([[x, y, z] for x in (0, 2) for y in (0, 2) for z in (0, 2)], float)
        quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        f = np.array([t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))])
        return v, f

    def test_inside_mesh_tells_inside_from_outside(self):
        v, f = self.cube()
        pts = self.np.array([[1.0, 1.0, 1.0], [0.5, 1.5, 0.5], [3.0, 1.0, 1.0], [1.0, -1.0, 1.0], [1.0, 1.0, 2.5]])
        self.assertEqual(self.fd.inside_mesh(v, f, pts).tolist(), [True, True, False, False, False])

    def make_run(self, name, speed, solid):
        np = self.np
        return self.fd.FlowRun(name, np.asarray(speed, float), np.asarray(solid, bool), np.zeros(3), 0.5)

    def test_difference_is_only_where_both_are_fluid(self):
        np = self.np
        solid_a = np.zeros((2, 2, 2), bool)
        solid_b = solid_a.copy()
        solid_b[0, 0, 0] = True
        a = self.make_run("a", np.ones((2, 2, 2)), solid_a)
        b = self.make_run("b", np.full((2, 2, 2), 3.0), solid_b)
        d = self.fd.speed_difference(a, b)
        self.assertTrue(np.isnan(d[0, 0, 0]))
        self.assertEqual(float(d[1, 1, 1]), 2.0)

    def test_runs_on_different_grids_are_refused(self):
        a = self.make_run("a", self.np.ones((2, 2, 2)), self.np.zeros((2, 2, 2)))
        b = self.make_run("b", self.np.ones((2, 2, 3)), self.np.zeros((2, 2, 3)))
        with self.assertRaises(ValueError):
            self.fd.speed_difference(a, b)

    def test_shares_of_the_difference_add_up(self):
        np = self.np
        d = np.random.default_rng(0).random((4, 4, 4))
        centres = np.indices((4, 4, 4)).reshape(3, -1).T * 10.0
        shares = self.fd.energy_by_distance(d, centres, np.zeros(3), ((0, 20), (20, 40), (40, 1000)))
        self.assertAlmostEqual(sum(s for _, s in shares), 1.0, places=9)

    def test_identical_shells_have_no_distance(self):
        v, _ = self.cube()
        self.assertEqual(self.fd.shell_distance(v, v), (0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
