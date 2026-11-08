"""Scoring and constraint tests (stdlib + json; run under .venv-lbm). Would have caught: mixed results from different builds, constraint units that cannot be compared, an infeasible design counted as feasible, a wrong exit area."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *
import copy, tempfile, shutil
class TestScore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import score_v2 as SC; cls.SC = SC
    def test_constraints_signs_and_scales(self):
        c = self.SC.geometry_constraints(o30=100.0, o45=200.0, clearance=4.0, lowest=0.6, exit_area=60.0); self.assertTrue(all(v <= 0 for v in c.values()), c)
        self.assertEqual(self.SC.PASSAGE30_CAP, 350.0, "option B: cap 350 mm2 on the 30 degree passage overhang"); self.assertLessEqual(self.SC.geometry_constraints(306.1, 434.6, 4.5, 0.6, 58.2)["passage_overhang30_mm2"], 0, "c20x (306 mm2) is admitted"); self.assertGreater(self.SC.geometry_constraints(381.0, 500.0, 4.5, 0.6, 58.2)["passage_overhang30_mm2"], 0, "the worst built design of the geometry search (381 mm2) is not")
        c = self.SC.geometry_constraints(o30=400.0, o45=434.0, clearance=2.9, lowest=0.4, exit_area=35.0)
        for k in ("passage_overhang30_mm2", "clearance_mm", "lowest_above_tip_mm", "exit_area_mm2"): self.assertGreater(c[k], 0, k)
        n = self.SC.normalise(c); self.assertAlmostEqual(n["clearance_mm"], 0.1 / 3.0, places=6); self.assertAlmostEqual(n["passage_overhang30_mm2"], (400 - self.SC.PASSAGE30_CAP) / 150.0, places=6)
        self.assertTrue(all(abs(v) < 5 for v in n.values()), "normalised violations must be of order one: %s" % n)
    def test_clearance_is_judged_at_full_precision(self):
        c = self.SC.geometry_constraints(0, 0, clearance=2.96, lowest=0.6, exit_area=60); self.assertGreater(c["clearance_mm"], 0, "2.96 mm is under the 3.0 limit (it used to print as 3.0 and pass)")
    def test_search_objectives_directions(self):
        self.assertEqual(list(self.SC.SEARCH_OBJECTIVES), ["net_score", "uniformity8", "passage30_mm2"]); self.assertEqual(list(self.SC.SEARCH_OBJECTIVES.values()), ["max", "max", "min"])
        ev = {"net_score": 1.1, "objectives": {"uniformity8": 0.2, "support_outside_mm2": 700.0}, "info": {"passage30_mm2": 300.0}}; self.assertEqual(self.SC.search_values(ev), (1.1, 0.2, 300.0), "the third search objective is the passage overhang, not the outside overhang")
    @artifact("runs/duct_d0flatB_0.5_g0.3.metrics_v2.json")
    def test_stale_result_is_refused(self):
        # the geometry files of 'd0' have one design id; metrics claiming another id must not be scored with them
        name = "d0"; inv = os.path.join(ROOT, "duct/out/%s_invariants.json" % name)
        if not os.path.exists(inv): self.skipTest("d0 invariants not built")
        with open(inv) as f: gid = json.load(f).get("design_id")
        if not gid: self.skipTest("no design id in the d0 invariants (built before ids)")
        src = os.path.join(ROOT, "runs/duct_d0_0.5_g0.3.metrics_v2.json"); 
        if not os.path.exists(src): self.skipTest("metrics for d0 not found")
        with open(src) as f: m = json.load(f)
        bak = open(src).read(); m["design_id"] = "ffffffffffff"
        try:
            with open(src, "w") as f: json.dump(m, f)
            with self.assertRaises(ValueError) as c: self.SC.evaluate(name, "flat")
            self.assertIn("STALE_RESULT", str(c.exception))
        finally:
            with open(src, "w") as f: f.write(bak)
    @artifact("runs/duct_d0_0.5_g0.3.metrics_v2.json")
    def test_d0_flat_golden_score(self):
        if not os.path.exists(os.path.join(ROOT, "duct/out/d0_overhang.json")): self.skipTest("d0 overhang not built")
        ev = self.SC.evaluate("d0", "flat"); self.assertAlmostEqual(ev["objectives"]["cooling_power"], 1.148, delta=0.01); self.assertAlmostEqual(ev["net_score"], 0.968, delta=0.01)
        self.assertTrue(ev["feasible"], "d0 (245 mm2 of passage overhang under 30 degrees) is under the 350 mm2 cap"); self.assertAlmostEqual(ev["info"]["passage30_mm2"], 244.5, delta=1.0)
if __name__ == "__main__": unittest.main(verbosity=2)
