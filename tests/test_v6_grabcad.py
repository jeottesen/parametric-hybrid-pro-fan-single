"""sim/v6_grabcad.py: the GrabCAD V6 hot end is told apart by role, the nozzle tip is on NOZZLE_TIP, the heater block's long part points where asked, and the heat sink fan duct turns on its own (skipped while the owner's local STEP file is missing)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from helpers import *  # noqa: F403  (it sets the paths)

AXIS_TOLERANCE_MM = 0.05


def _toward_degrees(mesh, axis_xy):
    """the direction (degrees, counter-clockwise seen from above, 0 = +x) of the mesh's bounding-box centre from the nozzle axis"""
    dx, dy = mesh.bounds.mean(axis=0)[:2] - axis_xy
    return float(np.degrees(np.arctan2(dy, dx)))


def _same_direction(test, found, wanted):
    """assert two directions in degrees are within a degree of each other, across the 360 degree wrap"""
    test.assertAlmostEqual((found - wanted + 180.0) % 360.0 - 180.0, 0.0, delta=1.0)


@unittest.skipUnless(
    os.path.exists("data/e3d_v6_grabcad.step") and have("cadquery"), "the owner's STEP file or CadQuery is missing"
)
class TestV6Grabcad(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import v6_grabcad
        from blower import HOT_END_DEGREES, NOZZLE_TIP

        cls.module, cls.tip, cls.hot_end_degrees = v6_grabcad, np.array(NOZZLE_TIP), HOT_END_DEGREES
        cls.default = v6_grabcad.placed()

    def test_all_seven_solids_are_found_once(self):
        self.assertEqual(len(self.default["v6"]), 4)
        self.assertEqual(len(self.default["hot_end_fan"]), 3)

    def test_the_nozzle_tip_is_on_the_assembly_tip_and_the_stack_is_on_its_axis(self):
        nozzle = self.default["v6"][3]
        self.assertAlmostEqual(nozzle.bounds[0][2], self.tip[2], delta=AXIS_TOLERANCE_MM)
        heat_sink = self.default["v6"][2]
        np.testing.assert_allclose(heat_sink.bounds.mean(axis=0)[:2], self.tip[:2], atol=AXIS_TOLERANCE_MM)

    def test_the_heater_blocks_long_part_points_where_asked(self):
        for degrees in (self.hot_end_degrees, 0.0, 90.0):
            block = self.module.placed(block_long_toward=degrees)["v6"][1]
            _same_direction(self, _toward_degrees(block, self.tip[:2]), degrees)

    def test_the_fan_is_to_the_right_seen_from_the_front_and_turns_without_the_hot_end(self):
        for part in self.default["hot_end_fan"][1:]:
            _same_direction(self, _toward_degrees(part, self.tip[:2]), 0.0)
        turned = self.module.placed(fan_toward=90.0)
        _same_direction(self, _toward_degrees(turned["hot_end_fan"][1], self.tip[:2]), 90.0)
        for before, after in zip(self.default["v6"], turned["v6"], strict=True):
            np.testing.assert_allclose(before.bounds, after.bounds, atol=1e-6)

    def test_a_file_with_a_missing_part_is_refused(self):
        with self.assertRaises(ValueError):
            self.module._classify([])


if __name__ == "__main__":
    unittest.main()
