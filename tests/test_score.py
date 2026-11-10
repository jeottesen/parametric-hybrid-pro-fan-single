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
    def stored(self, name="v2_fs_t35_fl05"):
        from geom import paths as PA
        d = PA.design_dir(name, create=False); m = d + "/sim/cone12_t060/res.metrics_v2.json"
        if not os.path.exists(m): self.skipTest("stored %s run not present" % name)
        return name, m
    def with_metrics(self, m, change, fn):
        """run fn with the stored metrics changed in place, then put them back (the same pattern as the stale-result test)"""
        bak = open(m).read(); J = json.loads(bak); change(J); old = os.environ.get("PHYS_T"); os.environ["PHYS_T"] = "0.06"
        try:
            with open(m, "w") as f: json.dump(J, f)
            return fn()
        finally:
            with open(m, "w") as f: f.write(bak)
            os.environ.pop("PHYS_T") if old is None else os.environ.__setitem__("PHYS_T", old)
    def test_result_without_a_design_id_is_refused(self):
        name, m = self.stored(); ev = self.with_metrics(m, lambda J: None, lambda: self.SC.evaluate(name, "cone")); self.assertTrue(ev["net_score"] > 0, "the untouched stored result scores")
        for bad in (None, "ffffffffffff"):
            with self.assertRaises(ValueError) as c: self.with_metrics(m, lambda J: J.__setitem__("design_id", bad), lambda: self.SC.evaluate(name, "cone"))
            self.assertIn("STALE_RESULT", str(c.exception), "metrics with design id %r must not be scored (a missing id used to skip the comparison)" % bad)
    def test_missing_fan_flow_is_a_named_violation(self):
        name, m = self.stored(); ev = self.with_metrics(m, lambda J: J.__setitem__("fan", {"Q_L_s": float("nan"), "dP_Pa": float("nan")}), lambda: self.SC.evaluate(name, "cone"))
        self.assertFalse(ev["feasible"]); self.assertIn("SIM_NO_FAN", ev["invalid"]); self.assertIn("flow_Q_L_s", ev["violated"]); self.assertIn("result_invalid", ev["violated"], "an infeasible result must say why")
    def test_invalid_codes_from_the_metrics_reach_the_score(self):
        name, m = self.stored(); ev = self.with_metrics(m, lambda J: J.__setitem__("invalid", [{"code": "MASS_BALANCE", "message": "x"}]), lambda: self.SC.evaluate(name, "cone")); self.assertFalse(ev["feasible"]); self.assertEqual(ev["invalid"], ["MASS_BALANCE"])
    def test_duct_flow_floor_is_optional_and_reads_the_duct_figure(self):
        name, m = self.stored(); old = self.SC.DUCT_Q_MIN
        try:
            self.SC.DUCT_Q_MIN = 0.40; ev = self.with_metrics(m, lambda J: J.__setitem__("duct_flow", {"Q_L_s": 0.374, "share_of_fan": 0.60}), lambda: self.SC.evaluate(name, "cone"))
            self.assertAlmostEqual(ev["constraints"]["duct_flow_L_s"], 0.026, places=6); self.assertIn("duct_flow_L_s", ev["violated"]); self.assertAlmostEqual(ev["info"]["duct_Q"], 0.374)
            ev = self.with_metrics(m, lambda J: J.pop("duct_flow", None), lambda: self.SC.evaluate(name, "cone")); self.assertIn("duct_flow_L_s", ev["violated"], "no duct flow in the metrics cannot satisfy a duct-flow floor")
            self.SC.DUCT_Q_MIN = None; ev = self.with_metrics(m, lambda J: None, lambda: self.SC.evaluate(name, "cone")); self.assertNotIn("duct_flow_L_s", ev["constraints"])
        finally: self.SC.DUCT_Q_MIN = old
if __name__ == "__main__": unittest.main(verbosity=2)
