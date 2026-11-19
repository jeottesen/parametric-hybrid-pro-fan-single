"""sim/v6_roles.py: the seven solids of the GrabCAD V6 model are told apart by their bounding boxes (the boxes below are the real file's, so this runs without the owner's local STEP file)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *  # noqa: F403  (it sets the paths)

import v6_roles

# (dx, dy, dz, xmin, xmax, ymin) in mm, as read from data/e3d_v6_grabcad.step
BOXES = {
    "nozzle": (8.08, 12.5, 7.0, -4.04, 4.04, -6.25),
    "heater_block": (20.0, 11.5, 16.0, -15.5, 4.5, -1.25),
    "heat_break": (7.0, 21.9, 7.0, -3.5, 3.5, 5.25),
    "heat_sink": (22.3, 42.7, 22.3, -11.15, 11.15, 12.35),
    "duct": (22.0, 30.0, 30.0, -7.0, 15.0, 12.35),
    "fan": (10.0, 30.0, 30.0, 15.0, 25.0, 12.35),
    "fan_rotor": (8.5, 27.97, 27.69, 15.0, 23.5, 13.35),
}


class TestV6Roles(unittest.TestCase):
    def test_every_role_is_found_whatever_the_order_of_the_solids(self):
        names = list(BOXES)
        for order in (names, names[::-1], names[3:] + names[:3]):
            found = v6_roles.classify([BOXES[name] for name in order])
            self.assertEqual({role: order[index] for role, index in found.items()}, {n: n for n in names})

    def test_a_missing_role_is_refused(self):
        boxes = [box for name, box in BOXES.items() if name != "fan"]
        with self.assertRaises(ValueError):
            v6_roles.classify(boxes)

    def test_a_second_solid_of_one_role_is_refused(self):
        with self.assertRaises(ValueError):
            v6_roles.classify([*BOXES.values(), BOXES["heater_block"]])

    def test_a_solid_that_is_none_of_them_is_refused(self):
        with self.assertRaises(ValueError):
            v6_roles.classify([*BOXES.values(), (50.0, 50.0, 50.0, 0.0, 50.0, 0.0)])

    def test_the_heat_sink_duct_roles_are_the_shroud_the_fan_and_its_rotor(self):
        self.assertEqual(set(v6_roles.DUCT_ROLES), {"duct", "fan", "fan_rotor"})


if __name__ == "__main__":
    unittest.main()
