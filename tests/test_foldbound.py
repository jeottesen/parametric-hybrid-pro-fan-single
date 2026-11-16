"""The cheap fold bound (duct/geom/foldbound.py) and the repair that uses it (duct/repair_spec.py): run under scripts/py. Would have caught: a bound that rejects designs the exact test accepts (it must be a necessary condition), a radius computed in the wrong
units, and a repair that returns a design that still folds."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json

from helpers import *


@need("numpy", "cadquery")
class TestFoldBound(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import numpy as np
        import repair_spec as RP
        import search_space as SS
        from geom import foldbound as FB

        cls.np, cls.RP, cls.SS, cls.FB = np, RP, SS, FB

    def test_the_radius_of_a_circle_is_its_radius(self):
        radius = 12.0

        def arc(t):
            angle = t * 1.2
            return (
                self.np.array([radius * math.cos(angle), radius * math.sin(angle), 0.0]),
                self.np.array([-math.sin(angle), math.cos(angle), 0.0]),
            )

        self.assertAlmostEqual(self.FB.min_bend_radius(arc, t_max=1.0), radius, delta=0.05)

    def test_a_straight_path_has_no_bend(self):
        line = lambda t: (self.np.array([t * 10.0, 0.0, 0.0]), self.np.array([1.0, 0.0, 0.0]))
        self.assertEqual(self.FB.min_bend_radius(line), float("inf"))

    def test_the_bound_is_a_necessary_condition(self):
        """no design that is fold-free by the exact test may be refused: the pinned fold-free seeds of the census and the reference design"""
        for seed in FOLD_FREE_SEEDS:
            spec = self.SS.sample_spec("zb%d" % seed, self.SS.RandomSampler(seed))
            self.assertFalse(self.FB.bends_too_tightly(spec), "seed %d is fold-free but the bound refuses it" % seed)
        self.assertFalse(self.FB.bends_too_tightly(params("v2_fs_t35_fl05")))

    def test_the_bound_refuses_some_folded_designs(self):
        refused = [
            seed
            for seed in range(1000, 1030)
            if self.FB.bends_too_tightly(self.SS.sample_spec("zb%d" % seed, self.SS.RandomSampler(seed)))
        ]
        self.assertGreater(len(refused), 10, "about 60 % of the draws bend too tightly")

    def test_a_repaired_design_is_fold_free(self):
        anchors = json.load(open(os.path.join(ROOT, "duct/fold_anchors.json")))
        self.assertGreater(len(anchors), 20)
        free = 0
        for seed in range(9000, 9006):
            v, c = self.SS.suggest(self.SS.RandomSampler(seed))
            result = self.RP.repair(v, c, anchors)
            if result["free"]:
                free += 1
                self.assertTrue(self.RP.is_free(result["v"], c), "a design reported free must be fold-free")
        self.assertGreaterEqual(free, 3, "the repair rescues most draws (82 % in the census of 2026-11-16)")


if __name__ == "__main__":
    unittest.main()
