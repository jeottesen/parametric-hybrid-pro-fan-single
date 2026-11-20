"""section.entry_rect (issue #4): the sections start as a true rectangle, the blower opening, and round to section.n over blend_mm of path. Absent = today's geometry. Needs cadquery (run under scripts/py)."""

import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from helpers import *  # noqa: F403  (it sets the paths)

ENTRY_N, BLEND_MM = 100.0, 10.0
RECTANGLE_TOLERANCE_MM = 0.15  # the corner of a section at the entry may stay this far from the sharp rectangle


def _with_entry_rect(P):
    out = copy.deepcopy(P)
    out["section"]["entry_rect"] = {"n": ENTRY_N, "blend_mm": BLEND_MM}
    return out


class TestEntryRect(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import base_v2_cq as b

        cls.b = b
        cls.P = params("v2_fs_t35_fl05")
        cls.PR = _with_entry_rect(cls.P)

    def test_absent_means_the_plain_exponent_everywhere(self):
        for t in (0.0, 0.3, 1.0):
            self.assertEqual(self.b.exponent_at(self.P, t), self.P["section"]["n"])

    def test_the_exponent_starts_at_the_rectangle_and_ends_at_section_n(self):
        ts = np.linspace(0.0, 1.0, 60)
        n = np.array([self.b.exponent_at(self.PR, t) for t in ts])
        self.assertAlmostEqual(n[0], ENTRY_N, places=6)
        self.assertAlmostEqual(n[-1], self.P["section"]["n"], places=6)
        self.assertTrue((np.diff(n) <= 1e-9).all(), "the corners only ever round further along the path")

    def test_the_exponent_has_reached_section_n_after_the_blend_length(self):
        ts_, H, *_ = self.b._frames3d(self.PR)
        arc = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1))])
        t_blend = float(np.interp(BLEND_MM, arc, ts_))
        self.assertAlmostEqual(self.b.exponent_at(self.PR, t_blend), self.P["section"]["n"], places=6)

    def test_the_first_section_is_the_blower_rectangle(self):
        """every vertex of the entry outline lies on the entry rectangle's boundary within the tolerance, and the corners are there"""
        c, _, side, u, (w0, h0) = self.b.frame_at(self.PR, 0.0)
        pts = np.array(self.b.section_pts(self.PR, 0.0))
        local = np.stack([(pts - c) @ side, (pts - c) @ u], axis=1)
        a, b = w0 / 2, h0 / 2
        on_boundary = np.minimum(np.abs(np.abs(local[:, 0]) - a), np.abs(np.abs(local[:, 1]) - b))
        self.assertLess(on_boundary.max(), RECTANGLE_TOLERANCE_MM)
        corners = [(sx * a, sy * b) for sx in (-1, 1) for sy in (-1, 1)]
        for corner in corners:
            self.assertLess(np.linalg.norm(local - np.array(corner), axis=1).min(), RECTANGLE_TOLERANCE_MM)

    def test_the_variant_of_fl05_is_fold_free_in_both_lofts(self):
        from path_study import fold_margins

        margins = fold_margins(self.PR)
        self.assertGreater(margins["air"]["margin"], 0.0)
        self.assertGreater(margins["outer"]["margin"], 0.0)

    def test_the_spec_checks_its_keys(self):
        from geom import spec as SPEC

        SPEC.validate(self.PR)
        for bad in ({"n": 100.0}, {"n": 2.0, "blend_mm": 10.0}, {"n": 100.0, "blend_mm": 0.5}):
            broken = copy.deepcopy(self.P)
            broken["section"]["entry_rect"] = bad
            with self.assertRaises(SPEC.SpecError):
                SPEC.validate(broken)
        without_n = copy.deepcopy(self.PR)
        del without_n["section"]["n"]
        with self.assertRaises(SPEC.SpecError):
            SPEC.validate(without_n)

    def test_it_changes_the_design_id_and_its_absence_does_not(self):
        from geom import spec as SPEC

        self.assertNotEqual(SPEC.design_id(self.PR), SPEC.design_id(self.P))
        self.assertEqual(SPEC.design_id(self.P), SPEC.design_id(copy.deepcopy(self.P)))


if __name__ == "__main__":
    unittest.main()
