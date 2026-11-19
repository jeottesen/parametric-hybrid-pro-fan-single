"""The V6 hot end is turned to HOT_END_DEGREES (owner decision 2026-11-16) in the assemblies the duct is built and simulated on. Needs: scripts/py (trimesh)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from helpers import *  # noqa: F403  (it sets the paths: before the imports below)
from designs import DESIGNS, HOT_END_DEGREES, NOZZLE_TIP, load_parts, turn_hot_end

HEATER_BLOCK_VOLUME_MM3 = (3000, 3300)


def _heater_block(design: str):
    parts = load_parts(dict(DESIGNS[design]))["v6"]
    return next(m for m in parts if HEATER_BLOCK_VOLUME_MM3[0] < abs(m.volume) < HEATER_BLOCK_VOLUME_MM3[1])


class TestHotEnd(unittest.TestCase):
    def test_the_constant_is_270_degrees(self):
        self.assertEqual(HOT_END_DEGREES, 270.0)

    def test_the_duct_assembly_has_the_hot_end_turned(self):
        self.assertEqual(DESIGNS["stock_owner7_s0"]["hot_end_degrees"], HOT_END_DEGREES)

    def test_the_long_part_of_the_block_points_away_from_the_blower_in_the_assembly(self):
        """the stock files have the block's long part along x; the assembly turns it by the design's `hot_end_degrees` (270), so in the nozzle frame (the blower on the +y side) it reaches 15 mm toward -y and 8 mm toward +y: a turn the wrong way round or by another angle fails here without the real model"""
        low, high = turned_stand_in_hot_end()[1].bounds - NOZZLE_TIP
        self.assertAlmostEqual(low[1], -15.05, delta=0.1)
        self.assertAlmostEqual(high[1], 7.95, delta=0.1)

    def test_turning_by_360_degrees_gives_the_same_mesh(self):
        mesh = turned_stand_in_hot_end()[1]
        np.testing.assert_allclose(turn_hot_end(mesh, 360.0).bounds, mesh.bounds, atol=1e-6)

    def test_turning_moves_the_block_sideways_but_never_up_or_down(self):
        mesh = turned_stand_in_hot_end()[1]
        moved = turn_hot_end(mesh, 90.0)
        self.assertGreater(np.abs(moved.bounds[:, :2] - mesh.bounds[:, :2]).max(), 1.0)
        np.testing.assert_allclose(moved.bounds[:, 2], mesh.bounds[:, 2], atol=1e-6)


@local_input("data/hybrid_v2/*V6*.stl")  # the real model's shape is what these check
class TestHotEndModel(unittest.TestCase):
    def test_the_long_part_of_the_block_points_away_from_the_blower(self):
        """in the nozzle frame the blower is on the +y side: the block reaches 15 mm toward -y and only 8 mm toward +y"""
        low, high = _heater_block("stock_owner7_s0").bounds - NOZZLE_TIP
        self.assertAlmostEqual(low[1], -15.1, delta=0.2)
        self.assertAlmostEqual(high[1], 7.9, delta=0.2)

    def test_it_matches_the_bb_dual_files_whose_hot_end_is_stored_turned(self):
        """the BB Dual assembly keeps its V6 in files already turned by 270 degrees: the same pose as turning the stock files"""
        turned, stored = _heater_block("stock_owner7_s0"), _heater_block("bbdual_owner7_s0")
        np.testing.assert_allclose(turned.bounds, stored.bounds, atol=0.05)


if __name__ == "__main__":
    unittest.main()
