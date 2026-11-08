"""Search driver tests (needs optuna: run under .venv-opt). Would have caught: restarting a chunk replaying the same random start-up trials (fixed seed), rejects counted as feasible, reasons lost."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *
@need("optuna")
class TestSearch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.argv = ["search_v2.py", "geometry", "1"]; import importlib; cls.SV = importlib.import_module("search_v2"); import optuna; cls.optuna = optuna; optuna.logging.set_verbosity(optuna.logging.WARNING)
    def first_params(self, seed_offset):
        study = self.optuna.create_study(directions=["minimize"], sampler=self.SV.make_sampler(seed_offset, constraints=False)); study.optimize(lambda t: t.suggest_float("x", 0, 1), n_trials=3); return [round(t.params["x"], 9) for t in study.trials]
    def test_sampler_seed_changes_per_chunk(self):
        self.assertNotEqual(self.first_params(0), self.first_params(25), "a restarted chunk must not replay the random start-up trials of the previous chunk")
        self.assertEqual(self.first_params(7), self.first_params(7), "same chunk position, same seed: reproducible")
    def test_constraints_func_reads_normalised_violations(self):
        s = self.SV.make_sampler(0, constraints=True); f = s._constraints_func; T = type("T", (), {"user_attrs": {"constraints": [0.2, -0.1]}})(); self.assertEqual(f(T), [0.2, -0.1])
        T2 = type("T2", (), {"user_attrs": {}})(); self.assertEqual(f(T2), [0.0])
    def test_reason_codes(self):
        R = self.SV.reason_code
        self.assertEqual(R("FAIL: FOLD: outer loft between stations 3 and 4 ... folds back"), "FOLD"); self.assertEqual(R("STOPPED: clearance to the heater block is below the 3.0 mm limit"), "CLEARANCE")
        self.assertEqual(R("FAILED at bool: x INVARIANT VIOLATION BOND"), "BOOLEAN"); self.assertEqual(R("something unexpected"), "PIPELINE")
    def test_worst_values_follow_directions(self):
        w = self.SV.worst_full(); self.assertEqual(w[0], 0.0); self.assertEqual(w[1], 0.0); self.assertGreater(w[2], 1000.0)             # max objectives get 0, the min objective a large value
        self.assertEqual(self.SV.WORST_GEOM[2], 0.0)                                                                                        # clearance is maximised in the geometry stage
    def test_rejects_do_not_prune(self):
        import inspect; src = inspect.getsource(self.SV.objective_geometry) + inspect.getsource(self.SV.objective_full)
        self.assertNotIn("TrialPruned", src, "rejected designs must complete as infeasible (the sampler learns from them), not be pruned or dropped")
if __name__ == "__main__": unittest.main(verbosity=2)
