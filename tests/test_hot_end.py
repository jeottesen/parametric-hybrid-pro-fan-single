"""The V6 hot end (the GrabCAD model, sim/v6_grabcad.py) is turned to HOT_END_DEGREES (owner decision 2026-11-16) in the assemblies the duct is built and simulated on. Needs: scripts/py (trimesh, CadQuery) and data/e3d_v6_grabcad.step."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from helpers import *  # noqa: F403  (it sets the paths: before the imports below)
from designs import DESIGNS, HOT_END_DEGREES, NOZZLE_TIP, load_parts

HEATER_BLOCK = 1  # position in load_parts(...)["v6"]: heat break, heater block, heat sink, nozzle


def _heater_block(design: str):
    return load_parts(dict(DESIGNS[design]))["v6"][HEATER_BLOCK]


class TestHotEndSetting(unittest.TestCase):
    def test_the_constant_is_270_degrees(self):
        self.assertEqual(HOT_END_DEGREES, 270.0)

    def test_the_duct_assembly_has_the_hot_end_turned(self):
        self.assertEqual(DESIGNS["stock_owner7_s0"]["hot_end_degrees"], HOT_END_DEGREES)

    def test_the_long_part_of_the_block_points_away_from_the_blower_in_the_assembly(self):
        """the stock files have the block's long part along x; the assembly turns it by the design's `hot_end_degrees` (270), so in the nozzle frame (the blower on the +y side) it reaches 15 mm toward -y and 8 mm toward +y: a turn the wrong way round or by another angle fails here without the real model"""
        low, high = turned_stand_in_hot_end()[1].bounds - NOZZLE_TIP
        self.assertAlmostEqual(low[1], -15.05, delta=0.1)
        self.assertAlmostEqual(high[1], 7.95, delta=0.1)


@need("cadquery")
@local_input("data/e3d_v6_grabcad.step")  # the real model's pose is what these check
class TestHotEnd(unittest.TestCase):
    def test_the_long_part_of_the_block_points_away_from_the_blower(self):
        """in the nozzle frame the blower is on the +y side: the block reaches 15.5 mm toward -y and only 4.5 mm toward +y"""
        low, high = _heater_block("stock_owner7_s0").bounds - NOZZLE_TIP
        self.assertAlmostEqual(low[1], -15.5, delta=0.1)
        self.assertAlmostEqual(high[1], 4.5, delta=0.1)

    def test_the_bb_dual_assembly_has_the_same_hot_end_pose(self):
        np.testing.assert_allclose(
            _heater_block("stock_owner7_s0").bounds, _heater_block("bbdual_owner7_s0").bounds, atol=1e-6
        )

    def test_a_design_without_a_turn_has_the_long_part_toward_plus_x(self):
        """the stock files the project started with had it there (0 degrees)"""
        low, high = _heater_block("hybrid_1v6_right").bounds - NOZZLE_TIP
        self.assertAlmostEqual(high[0], 15.5, delta=0.1)
        self.assertAlmostEqual(low[0], -4.5, delta=0.1)

    def test_the_pro_assembly_puts_the_hot_end_on_its_own_tip(self):
        nozzle = load_parts(dict(DESIGNS["pro_stock"]))["v6"][3]
        np.testing.assert_allclose(nozzle.bounds[0][2], 463.35, atol=0.01)  # the tip height of the Pro V6 file
        np.testing.assert_allclose(nozzle.bounds.mean(axis=0)[:2], (296.63, -258.36), atol=0.1)  # its axis


if __name__ == "__main__":
    unittest.main()
