"""exterior.mode offset: the outer shell is the air shell grown by the wall, with no flange blend, so it cannot fold where the flange blend folds, and the passage is the same. Needs cadquery (run under scripts/py)."""

import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from helpers import *  # noqa: F403  (it sets the paths)


def _offset(P):
    out = copy.deepcopy(P)
    out["exterior"] = {"mode": "offset"}
    return out


class TestExteriorOffset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import base_v2_cq as b

        cls.b = b
        cls.P = params("v2_fs_t35_fl05")
        cls.PO = _offset(cls.P)

    def test_the_air_passage_is_the_same_to_the_vertex(self):
        for t in np.linspace(0.0, 1.0, 12):
            np.testing.assert_array_equal(self.b.section_pts(self.P, t), self.b.section_pts(self.PO, t))

    def test_the_outer_shell_is_the_air_grown_by_the_walls(self):
        """in the middle of the duct the outer outline is the air outline plus the wall on each side (the wall of fl05 is 2.04 mm, the floor 1.27 mm at the mouth)"""
        t = 0.5
        air = np.array(self.b.section_pts(self.PO, t))
        outer = np.array(self.b.section_pts(self.PO, t, grow=True))
        centre, _, side, up, _ = self.b.frame_at(self.PO, t)
        width = np.ptp((outer - centre) @ side) - np.ptp((air - centre) @ side)
        height = np.ptp((outer - centre) @ up) - np.ptp((air - centre) @ up)
        wall_side, wall_floor, wall_roof = (
            self.b.walls_at(self.PO, t)[2],
            self.b.walls_at(self.PO, t)[0],
            self.b.walls_at(self.PO, t)[1],
        )
        self.assertAlmostEqual(width, 2 * wall_side, delta=0.05)
        self.assertAlmostEqual(height, wall_floor + wall_roof, delta=0.05)

    def test_the_flange_stations_are_gone(self):
        outer, _ = self.b.station_specs(self.PO)
        flange_end = self.P["flange"]["end"]
        self.assertTrue(any(abs(t - flange_end) < 1e-9 for t, _ in self.b.station_specs(self.P)[0]))
        self.assertFalse(any(abs(t - flange_end) < 1e-9 for t, _ in outer))

    def test_it_is_fold_free_in_both_lofts_where_the_flange_blend_folds(self):
        from path_study import fold_margins

        folding = copy.deepcopy(self.P)
        folding["path"]["aim"]["elev"] = 30.0  # fl05 at 30 degrees folds the outer loft at the flange blend
        before = fold_margins(folding)
        after = fold_margins(_offset(folding))
        self.assertLess(before["outer"]["margin"], 0.0)
        self.assertGreater(after["outer"]["margin"], 0.0)
        self.assertGreater(after["air"]["margin"], 0.0)

    def test_the_spec_checks_the_mode_and_the_id_changes(self):
        from geom import spec as SPEC

        SPEC.validate(self.PO)
        broken = copy.deepcopy(self.P)
        broken["exterior"] = {"mode": "round"}
        with self.assertRaises(SPEC.SpecError):
            SPEC.validate(broken)
        self.assertNotEqual(SPEC.design_id(self.PO), SPEC.design_id(self.P))
        self.assertEqual(SPEC.design_id(self.P), SPEC.design_id(copy.deepcopy(self.P)))


if __name__ == "__main__":
    unittest.main()
