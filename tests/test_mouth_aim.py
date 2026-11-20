"""The mouth plane must face the aim (#21, docs/analysis/04_turning_the_aim.md section 4 (tag single-duct-v0.1.0-beta-analysis-full)): the AIM gate (`duct3d.aim_failures`), and the search's aim azimuth toward the nozzle."""

import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *  # noqa: F403  (it sets the paths)


class TestMouthAim(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from geom import duct3d
        import search_space

        cls.duct3d = duct3d
        cls.space = search_space
        cls.P = params("v2_fs_t35_fl05")

    def _with(self, x_center, az):
        out = copy.deepcopy(self.P)
        out["exit"]["x_center"] = x_center
        out["path"]["aim"]["az"] = az
        return out

    def test_the_reference_faces_its_aim_when_the_aim_points_at_the_tip(self):
        x_center, y = self.P["exit"]["x_center"], self.P["exit"]["y"]
        P = self._with(x_center, self.space.toward_tip_azimuth(x_center, y))
        self.assertEqual(self.duct3d.aim_failures(P), [])
        self.assertLess(abs(self.duct3d.mouth_off_aim_deg(P)), self.duct3d.MOUTH_AIM_TOLERANCE_DEG)

    def test_a_mouth_on_the_far_side_aimed_at_the_tip_fails_the_gate(self):
        """x_center +4 needs about -15 degrees: the frames cannot turn that way (the mouth plane stays near +13)"""
        P = self._with(4.0, self.space.toward_tip_azimuth(4.0, self.P["exit"]["y"]))
        self.assertEqual(self.duct3d.aim_failures(P), ["AIM"])
        self.assertGreater(abs(self.duct3d.mouth_off_aim_deg(P)), 20.0)

    def test_the_azimuth_toward_the_tip(self):
        self.assertEqual(self.space.toward_tip_azimuth(0.0, 14.0), 0.0)
        self.assertAlmostEqual(self.space.toward_tip_azimuth(-3.67, 14.77), 13.95, places=1)
        self.assertLess(self.space.toward_tip_azimuth(4.0, 14.0), 0.0)


if __name__ == "__main__":
    unittest.main()
