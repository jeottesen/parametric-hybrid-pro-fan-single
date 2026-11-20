"""path_study.fold_rate: the fold test that does not depend on the station spacing (#21, docs/analysis/04_turning_the_aim.md section 7 (tag single-duct-v0.1.0-beta-analysis-full))."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *  # noqa: F403  (it sets the paths)


class TestFoldRate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import path_study

        cls.fold_rate = staticmethod(path_study.fold_rate)

    def test_the_rate_has_converged_by_sixty_stations(self):
        """no lip on fl05 without walls: the rate at 60 and at 240 stations agree to 0.005 (the margin in mm would differ by a factor of four)"""
        P = params("v2_fs_t35_fl05_off")
        coarse, fine = self.fold_rate(P, 60), self.fold_rate(P, 240)
        for loft in ("air", "outer"):
            self.assertAlmostEqual(coarse[loft], fine[loft], delta=0.005)

    def test_a_design_that_passes_at_twelve_stations_can_fold_between_them(self):
        """mo_aim_30 (aim 30 degrees): the outer shell advances at 12 stations and folds back at 60"""
        P = params("mo_aim_30")
        self.assertGreater(self.fold_rate(P, 12)["outer"], 0.0)
        self.assertLess(self.fold_rate(P, 60)["outer"], 0.0)

    def test_the_reference_passage_keeps_up_with_the_centre_line(self):
        P = params("v2_fs_t35_fl05_off")
        self.assertGreater(self.fold_rate(P, 60)["air"], 0.1)


if __name__ == "__main__":
    unittest.main()
