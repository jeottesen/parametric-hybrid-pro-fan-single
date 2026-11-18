"""duct/pipeline.py, the Python driver that replaces the stages of quick_v2.sh (run under scripts/py). Would have caught: a failed stage that the loop carries on past, a fit verdict that
is not honoured, a batch solver script that drops the fan environment. The end-to-end equivalence with quick_v2.sh was checked on fl05 (metrics identical to six digits)."""

import importlib.util
import json
import os
import stat
import sys
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *


def load_driver(py_launcher=None):
    """duct/pipeline.py loaded fresh; PIPELINE_PY (the launcher every stage goes through) is read at import, so the tests point it at a stub."""
    if py_launcher:
        os.environ["PIPELINE_PY"] = py_launcher
    else:
        os.environ.pop("PIPELINE_PY", None)
    spec = importlib.util.spec_from_file_location("pipeline_under_test", os.path.join(ROOT, "duct/pipeline.py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look their module up by name
    spec.loader.exec_module(module)
    return module


class TestPipelineDriver(unittest.TestCase):
    def setUp(self):
        self.dir = Path(shared_tmpdir())
        (self.dir / "design").mkdir()

    def stub_launcher(self, exit_code):
        path = self.dir / "stub.sh"
        path.write_text(f"#!/bin/sh\necho 'stage output'\necho 'the last line'\nexit {exit_code}\n")
        path.chmod(path.stat().st_mode | stat.S_IEXEC)
        return str(path)

    def make_run(self, driver, **options):
        return driver.Run("d", driver.Options(**options), self.dir / "design", self.dir / "run", self.dir / "base")

    def test_options_become_the_environment_the_stage_scripts_read(self):
        env = load_driver().Options(platform="gpu", phys_t=0.06, fan_model=1).environment()
        self.assertEqual(
            (env["SOLVER_PLATFORM"], env["PHYS_T"], env["FAN_MODEL"], env["GPU"]), ("gpu", "0.06", "1", "1")
        )
        self.assertEqual(load_driver().Options(platform="cpu").environment()["GPU"], "")

    def test_the_hot_end_choice_picks_the_assembly_and_marks_the_run(self):
        driver = load_driver()
        stock, grabcad = driver.Options(), driver.Options(hot_end="grabcad")
        self.assertEqual((stock.stock_design, grabcad.stock_design), ("stock_owner7_s0", "stock_owner7_s0_v6g"))
        self.assertEqual((stock.environment()["HOT_END"], grabcad.environment()["HOT_END"]), ("", "grabcad"))

    def test_a_stage_command_carries_its_limits(self):
        driver = load_driver()
        command, env = driver.stage_command(
            ["x.py"], driver.StageLimits(mem_mb=2500, time_s=300, cpus="2,3", threads=2), {"A": "1"}
        )
        self.assertEqual(command[1:], ["-I", "x.py"])
        self.assertEqual(
            (env["PY_MEM"], env["PY_TIME"], env["PY_CPUS"], env["PY_THREADS"], env["A"]),
            ("2500m", "300", "2,3", "2", "1"),
        )

    def test_a_failing_stage_is_logged_and_raises(self):
        driver = load_driver(self.stub_launcher(3))
        run = self.make_run(driver)
        with self.assertRaises(driver.StageFailedError) as caught:
            driver.run_stage(run, "bool", ["whatever.py"])
        self.assertIn("FAILED at bool", str(caught.exception))
        self.assertIn("the last line", run.summary.read_text())

    def test_the_solver_step_without_podman_says_what_to_do(self):
        """run through scripts/py (a container without podman) the solver step used to fail with 'podman: command not found' deep in a task; now it names the cause"""
        driver = load_driver(self.stub_launcher(0))
        run = self.make_run(driver)
        (self.dir / "design").mkdir(exist_ok=True)
        saved = os.environ["PATH"]
        os.environ["PATH"] = str(self.dir)  # an empty folder: no podman
        try:
            with self.assertRaises(driver.StageFailedError) as caught:
                driver.solve_one(run)
        finally:
            os.environ["PATH"] = saved
        self.assertIn("host's python3", str(caught.exception))

    def test_a_passing_stage_returns_its_log(self):
        driver = load_driver(self.stub_launcher(0))
        run = self.make_run(driver)
        log = driver.run_stage(run, "check", ["whatever.py"])
        self.assertIn("stage output", log.read_text())

    def test_the_fit_verdicts_stop_the_run(self):
        driver = load_driver()
        run = self.make_run(driver)
        for violations, text in (
            (["LOW"], "tip-clearance"),
            (["CLASH base"], "clash"),
            (["CLEARANCE"], "heater block"),
        ):
            (self.dir / "fit.json").write_text(json.dumps({"violations": violations}))
            with self.assertRaises(driver.StageFailedError) as caught:
                driver.check_fit(run, self.dir / "fit.json")
            self.assertIn(text, str(caught.exception))
        (self.dir / "fit.json").write_text(json.dumps({"violations": []}))
        driver.check_fit(run, self.dir / "fit.json")

    def test_the_duct_volume_is_read_from_the_logs(self):
        driver = load_driver()
        log = self.dir / "fluid.log"
        log.write_text("other line\nparam_duct   exact mesh from print_mesh.npz manifold True volume 9948 mm3\n")
        self.assertEqual(driver.volume_after(log, "param_duct"), 9948)
        self.assertEqual(driver.volume_after(log, "missing marker"), 0)

    def test_a_finer_grid_is_accepted_and_scales_the_time_of_the_stages(self):
        driver = load_driver()
        driver.reject_unsupported(driver.Options(dx="0.25"))
        self.assertEqual(driver.Options().time_scale, 1.0)
        self.assertAlmostEqual(driver.Options(dx="0.25").time_scale, 8.0)

    def test_unsupported_options_are_refused_not_half_done(self):
        driver = load_driver()
        os.environ["CROP"] = "1,2,3,4,5,6"
        try:
            with self.assertRaises(NotImplementedError):
                driver.reject_unsupported(driver.Options())
        finally:
            os.environ.pop("CROP")

    def test_the_batch_script_runs_every_entry_with_the_fan_environment(self):
        driver = load_driver()
        options = driver.Options(phys_t=0.036, fan_model=2)
        entries = [
            driver.SolveEntry(Path("/s/a"), Path("/f/a"), Path("/bin/float"), 0.036),
            driver.SolveEntry(Path("/s/b"), Path("/f/b"), Path("/bin/double"), 0.036),
        ]
        script = driver.solver_loop_script(entries, options)
        for expected in (
            "export FAN_QMAX_LS=1.65",
            "export FAN_MODEL=2",
            "cd '/s/a'",
            "cd '/s/b'",
            "cp '/bin/double/stock_fan'",
            "--MAX_PHYS_T 0.036",
            "status.txt",
        ):
            self.assertIn(expected, script)
        self.assertEqual(script.count("timeout 3600"), 2)


if __name__ == "__main__":
    unittest.main()
