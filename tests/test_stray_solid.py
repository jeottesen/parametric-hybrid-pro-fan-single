"""duct/check_stray_solid.py: boxes of exactly zero velocity beside the nozzle tip are flagged, a clean field and the cone's slope are not. Needs numpy (run under scripts/py)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from helpers import *  # noqa: F403  (it sets the paths)

import check_stray_solid as C  # noqa: E402

DX = 0.3
ORIGIN = np.array(C.NOZZLE_TIP) - np.array([15.0, 18.0, 6.0])  # a small grid around the tip
SHAPE = (100, 130, 60)


def _field_index(point_nozzle_frame):
    return np.floor((np.array(point_nozzle_frame) + np.array(C.NOZZLE_TIP) - ORIGIN) / DX).astype(int)


class TestStraySolid(unittest.TestCase):
    def test_a_clean_field_passes(self):
        self.assertLess(max(C.stray_solid_shares(np.zeros(SHAPE, bool), ORIGIN, DX)), C.MAX_SOLID_SHARE)

    def test_the_two_blocks_of_the_defect_are_flagged(self):
        solid = np.zeros(SHAPE, bool)
        for low, high in (((-4.5, 5.3, -1.7), (4.8, 12.2, 2.8)), ((-4.5, -11.5, -1.7), (4.8, -7.0, 2.8))):
            a, b = _field_index(low), _field_index(high)
            solid[a[0] : b[0], a[1] : b[1], a[2] : b[2]] = True
        self.assertTrue(all(share > C.MAX_SOLID_SHARE for share in C.stray_solid_shares(solid, ORIGIN, DX)))

    def test_the_nozzle_and_the_cone_do_not_count(self):
        solid = np.zeros(SHAPE, bool)
        a, b = (
            _field_index((-3.6, -3.6, -0.5)),
            _field_index((3.6, 3.6, 6.0)),
        )  # the nozzle hex and the heater block's lower part
        solid[a[0] : b[0], a[1] : b[1], a[2] : b[2]] = True
        self.assertLess(max(C.stray_solid_shares(solid, ORIGIN, DX)), C.MAX_SOLID_SHARE)

    def test_the_exit_code_follows_the_verdict(self):
        import tempfile

        solid = np.zeros(SHAPE, bool)
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "g.npz")
            np.savez(path, solid=solid, origin=ORIGIN, dx=DX)
            self.assertEqual(C.main([path]), 0)
            a, b = _field_index((-4.5, 5.3, -1.7)), _field_index((4.8, 12.2, 2.8))
            solid[a[0] : b[0], a[1] : b[1], a[2] : b[2]] = True
            np.savez(path, solid=solid, origin=ORIGIN, dx=DX)
            self.assertEqual(C.main([path]), 1)


if __name__ == "__main__":
    unittest.main()
