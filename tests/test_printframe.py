"""The print frame (duct/geom/printframe.py, issue #4) against everything measured on the real mount and STEP model. Would have caught: an offset that puts the opening, the screw holes or the split plane in the wrong place, which every
outer-rectangle relation of the inlet redesign is computed from. Needs trimesh and the mount mesh (run under scripts/py)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *


@need("numpy", "trimesh")
class TestPrintFrame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import numpy as np
        from geom import printframe as PF

        cls.np, cls.PF = np, PF

    def test_the_opening_is_where_the_step_model_says(self):
        PF = self.PF
        for got, want in zip(PF.OPENING_ACROSS + PF.OPENING_HEIGHT, (4.21, 31.48, 1.95, 19.55), strict=True):
            self.assertAlmostEqual(got, want, delta=0.01)

    def test_the_split_plane_is_47_8_behind_the_back(self):
        self.assertAlmostEqual(self.PF.SPLIT_ALONG, 47.8, delta=0.01)

    def test_round_trip(self):
        pts = self.np.array([[1.0, 2.0, 3.0], [-20.0, 5.5, 18.0]])
        self.np.testing.assert_allclose(self.PF.to_fan(self.PF.from_fan(pts)), pts, atol=1e-12)

    def test_assembly_to_print_is_rigid_and_matches_from_fan(self):
        """the STEP export's --print-frame map: a proper rotation that sends assembly points to what from_fan gives for the same points in the fan frame"""
        import base_v2_cq as b

        np = self.np
        rotation, translation = b.fan_pose()
        matrix, offset = self.PF.assembly_to_print(rotation, translation)
        np.testing.assert_allclose(matrix @ matrix.T, np.eye(3), atol=1e-9)
        self.assertAlmostEqual(float(np.linalg.det(matrix)), 1.0, places=9)
        fan_points = np.array([[0.0, 0.0, 0.0], [-23.01, 27.3, 20.75], [10.0, -5.0, 3.0], [1.5, 40.0, -7.0]])
        assembly = fan_points @ np.asarray(rotation).T + translation
        np.testing.assert_allclose(
            assembly @ matrix.T + offset, self.PF.from_fan(fan_points), atol=1e-3
        )  # the stored pose is orthonormal to 5e-6 only
        a, c = assembly[:3], assembly[1:]
        np.testing.assert_allclose(
            np.linalg.norm((a @ matrix.T) - (c @ matrix.T), axis=1), np.linalg.norm(a - c, axis=1), atol=1e-9
        )

    def test_the_mount_mesh_spans_the_print_frame_box(self):
        """the mount piece starts at across 0 (Face1), along 0 (its back) and height 0 (Face8, the bed) and ends at the split plane"""
        import base_v2_cq as b
        import trimesh

        rotation, translation = b.fan_pose()
        import mount_base

        if not mount_base.path().exists():
            self.skipTest(
                "the base of the fan mount is not cached in the tests' artifact root (`mise run models:fetch` builds it)"
            )
        mesh = trimesh.load(mount_base.path())
        p = self.PF.from_fan((mesh.vertices - translation) @ rotation)
        self.assertAlmostEqual(p[:, 0].min(), 0.0, delta=0.02)
        self.assertAlmostEqual(p[:, 1].min(), 0.0, delta=0.05)
        self.assertAlmostEqual(p[:, 1].max(), self.PF.SPLIT_ALONG, delta=0.05)
        self.assertAlmostEqual(p[:, 2].min(), 0.0, delta=0.02)
        self.assertAlmostEqual(p[:, 0].max(), 49.5, delta=0.2)

    def test_the_screw_holes_are_where_the_mount_holes_are(self):
        """the mount holes of data/NOTES.md (assembly frame; least squares, residuals up to 0.5 mm) land on the issue's hole positions"""
        import base_v2_cq as b

        rotation, translation = b.fan_pose()
        holes = self.np.array([(284.4, -203.3, 504.7), (319.1, -203.3, 504.7), (284.4, -217.9, 473.2)])
        found = self.PF.from_fan((holes - translation) @ rotation)
        wanted = {(h[0], h[1]) for h in self.PF.SCREW_HOLES}
        for across, along, _ in found:
            self.assertTrue(any(abs(across - a) < 0.2 and abs(along - l) < 0.2 for a, l in wanted), (across, along))

    def test_fl05s_flange_is_the_rectangle_the_issue_describes(self):
        """issue #4 'now': the straight side reaches across -7.0, the curved side 36.1, the top is at 21.3 and the bottom a little above the bed (faces at 0.12 to 0.26)"""
        P = params("v2_fs_t35_fl05")
        e = P["entry"]
        centre = (sum(e["x"]) / 2, e["y"], sum(e["z"]) / 2)
        across, height = self.PF.flange_rectangle(P["flange"], centre)
        self.assertAlmostEqual(across[0], -7.0, delta=0.05)
        self.assertAlmostEqual(across[1], 36.1, delta=0.05)
        self.assertAlmostEqual(height[1], 21.3, delta=0.06)  # the issue rounds 21.25
        self.assertAlmostEqual(height[0], 0.2, delta=0.1)

    def test_the_wanted_outer_rectangle(self):
        """issue #4 'wanted': straight side at across 0.0, curved side 4.21 beyond the opening (35.69), bottom 0.000, top 21.50"""
        across_lo, across_hi, height_lo, height_hi = self.PF.outer_rectangle()
        for got, want in zip((across_lo, across_hi, height_lo, height_hi), (0.0, 35.69, 0.0, 21.50), strict=True):
            self.assertAlmostEqual(got, want, delta=0.01)

    def test_section_coordinates_round_trip(self):
        centre = (-4.85, -20.5, 10.2)
        rect = self.PF.outer_rectangle()
        flange = self.PF.to_section_coordinates(rect[:2], rect[2:], centre)
        across, height = self.PF.flange_rectangle(flange, centre)
        self.np.testing.assert_allclose([*across, *height], [rect[0], rect[1], rect[2], rect[3]], atol=1e-9)


if __name__ == "__main__":
    unittest.main()
