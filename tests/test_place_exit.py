"""duct/place_exit.py: the exit distance is solved once, into the spec (run under scripts/py). Would have caught: the exit placement silently re-solving with every wall change (the mouth moved 0.135 mm when the wall got thicker), and a design id
that did not include the exit distance."""

import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib.util

from helpers import *


@need("cadquery", "shapely", "numpy")
class TestPlaceExit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("place_exit_under_test", os.path.join(ROOT, "duct/place_exit.py"))
        cls.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.module)
        pin_stand_in_hot_end(cls.module.base_v2_cq)

    def spec_with_place(self):
        """fl05 with its exit distance replaced by the request for the clearance it has now (so the answer must be its own distance back)"""
        reference = params("v2_fs_t35_fl05")
        P = copy.deepcopy(reference)
        P["exit"].pop("y")
        P["exit"]["place"] = {"clearance_mm": self.module.base_v2_cq.clearance_to_block(reference)}
        return P

    def test_the_solved_distance_replaces_the_request(self):
        placed = self.module.place(self.spec_with_place())
        self.assertNotIn("place", placed["exit"])
        self.assertAlmostEqual(placed["exit"]["y"], params("v2_fs_t35_fl05")["exit"]["y"], delta=0.01)

    def test_a_spec_with_a_distance_is_left_alone(self):
        P = params("v2_fs_t35_fl05")
        self.assertIs(self.module.place(P), P)

    def test_the_id_follows_the_distance_not_the_request(self):
        from geom import spec as S

        placed = self.module.place(self.spec_with_place())
        self.assertEqual(
            S.design_id(placed), S.design_id(self.module.place(copy.deepcopy(placed))), "placing twice changes nothing"
        )
        moved = copy.deepcopy(placed)
        moved["exit"]["y"] += 0.1
        self.assertNotEqual(S.design_id(placed), S.design_id(moved), "a different exit distance is a different design")


if __name__ == "__main__":
    unittest.main()
