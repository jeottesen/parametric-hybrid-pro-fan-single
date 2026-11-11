"""Search driver tests (needs optuna: run under .venv-opt). Would have caught: restarting a chunk replaying the same random start-up trials (fixed seed), rejects counted as feasible, reasons lost."""

import sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *
import tempfile


@need("optuna")
class TestSearch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.argv = ["search_v2.py", "geometry", "1"]
        import importlib

        cls.SV = importlib.import_module("search_v2")
        import optuna

        cls.optuna = optuna
        optuna.logging.set_verbosity(optuna.logging.WARNING)

    def first_params(self, seed_offset):
        study = self.optuna.create_study(
            directions=["minimize"], sampler=self.SV.make_sampler(seed_offset, constraints=False)
        )
        study.optimize(lambda t: t.suggest_float("x", 0, 1), n_trials=3)
        return [round(t.params["x"], 9) for t in study.trials]

    def test_sampler_seed_changes_per_chunk(self):
        self.assertNotEqual(
            self.first_params(0),
            self.first_params(25),
            "a restarted chunk must not replay the random start-up trials of the previous chunk",
        )
        self.assertEqual(self.first_params(7), self.first_params(7), "same chunk position, same seed: reproducible")

    def test_parallel_workers_draw_different_random_trials(self):
        a = self.first_params(0)
        self.SV.WORKER = 1
        try:
            b = self.first_params(0)
        finally:
            self.SV.WORKER = 0
        self.assertNotEqual(
            a, b, "two workers with the same chunk position must not draw the same random start-up trials"
        )

    def test_total_is_shared_between_workers(self):
        import inspect

        src = inspect.getsource(self.SV.stopper)
        self.assertIn("get_trials", src, "the stop rule counts every trial of the study, running ones included")
        self.assertIn("TOTAL", src)
        study = self.toy_study()
        T = type(
            "S",
            (),
            {
                "stopped": False,
                "get_trials": lambda self, deepcopy=False: [0] * 7,
                "stop": lambda self: setattr(self, "stopped", True),
            },
        )()
        old = self.SV.TOTAL
        self.SV.TOTAL = 7
        oldlog = self.SV.LOG
        self.SV.LOG = os.path.join(tempfile.mkdtemp(), "search_v2.log")  # never write into the real search log
        try:
            self.SV.stopper(T, None)
            self.assertTrue(T.stopped)
        finally:
            self.SV.TOTAL = old
            self.SV.LOG = oldlog

    def test_no_deprecated_constraints_func(self):
        import inspect

        self.assertNotIn(
            "constraints_func=",
            inspect.getsource(self.SV.make_sampler),
            "constraints go through trial.set_constraint (Optuna 5); constraints_func is deprecated",
        )
        self.assertTrue(hasattr(self.optuna.trial.Trial, "set_constraint"))

    def toy_study(self, n_done=0, storage=None, name="toy"):
        return self.optuna.create_study(
            study_name=name,
            directions=["maximize", "maximize", "minimize"],
            storage=storage,
            load_if_exists=True,
            sampler=self.SV.make_sampler(n_done),
        )

    def toy_objective(self, trial):
        import search_space as SS

        v, c = SS.suggest(trial)
        self.SV.set_cons(trial, {"overhang": (v["exit_h"] - 4.5) / 1.5, "clearance": (v["clearance_mm"] - 4.5) / 1.3})
        return v["exit_w"] / 20.0, v["aim_elev"] / 30.0, v["exit_h"]

    def test_study_honours_constraints(self):
        study = self.toy_study()
        study.optimize(self.toy_objective, n_trials=60)
        self.assertTrue(study.best_trials, "some trial must be feasible")
        feas = [t for t in study.trials if all(v <= 0 for v in t.user_attrs["constraints"])]
        self.assertTrue(feas)
        best = {t.number for t in study.best_trials}
        self.assertTrue(
            best <= {t.number for t in feas}, "a trial that violates a constraint must never be on the best front"
        )

    def test_baseline_trial_is_first_and_resume_does_not_replay(self):
        import search_space as SS, tempfile

        db = "sqlite:///%s/toy.db" % tempfile.mkdtemp()
        s1 = self.toy_study(0, db, "resume")
        s1.enqueue_trial(SS.baseline_trial())
        s1.optimize(self.toy_objective, n_trials=4)
        b = SS.baseline_trial()
        self.assertAlmostEqual(s1.trials[0].params["clearance_mm"], b["clearance_mm"], places=9)
        self.assertNotIn(
            "roof",
            s1.trials[0].params,
            "roof and flange are fixed since 2026-11-10 (flat, slab): not dimensions of the search",
        )
        self.assertIn("flange_smooth", s1.trials[0].params)
        first_chunk = [round(t.params["exit_w"], 6) for t in s1.trials[1:4]]
        s2 = self.toy_study(len(s1.trials), db, "resume")
        s2.optimize(self.toy_objective, n_trials=3)
        self.assertEqual(len(s2.trials), 7, "the second chunk continues the stored study")
        s3 = self.toy_study(0, tempfile.mkdtemp() and "sqlite:///%s/toy2.db" % tempfile.mkdtemp(), "fresh")
        s3.optimize(self.toy_objective, n_trials=4)
        replay = [round(t.params["exit_w"], 6) for t in s3.trials[1:4]]
        self.assertNotEqual(
            [round(t.params["exit_w"], 6) for t in s2.trials[4:7]],
            replay + [],
            "the resumed chunk must draw different random trials than a fresh start",
        )

    def test_rejected_trial_is_infeasible_not_dropped(self):
        study = self.toy_study()

        def obj(trial):
            trial.suggest_float("x", 0, 1)
            self.SV.set_cons(trial, {"rejected": 1.0})
            return self.SV.worst_full()

        study.optimize(obj, n_trials=3)
        self.assertEqual(len(study.trials), 3)
        self.assertFalse(study.best_trials, "all-infeasible study has no best trials")

    def test_reason_codes(self):
        R = self.SV.reason_code
        self.assertEqual(R("FAIL: FOLD: outer loft between stations 3 and 4 ... folds back"), "FOLD")
        self.assertEqual(R("STOPPED: clearance to the heater block is below the 3.0 mm limit"), "CLEARANCE")
        self.assertEqual(R("FAILED at bool: x INVARIANT VIOLATION BOND"), "BOOLEAN")
        self.assertEqual(R("FAIL: WALL_THIN: 3D wall thickness p1 0.4 mm"), "WALL")
        self.assertEqual(R("something unexpected"), "PIPELINE")

    def test_worst_values_follow_directions(self):
        w = self.SV.worst_full()
        self.assertEqual(w[0], 0.0)
        self.assertEqual(w[1], 0.0)
        self.assertGreater(w[2], 1000.0)  # max objectives get 0, the min objective a large value
        self.assertEqual(self.SV.WORST_GEOM[2], 0.0)  # clearance is maximised in the geometry stage

    def test_rejects_do_not_prune(self):
        import inspect

        src = inspect.getsource(self.SV.objective_geometry) + inspect.getsource(self.SV.objective_full)
        self.assertNotIn(
            "TrialPruned",
            src,
            "rejected designs must complete as infeasible (the sampler learns from them), not be pruned or dropped",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
