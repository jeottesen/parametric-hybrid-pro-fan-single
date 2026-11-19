"""Characterization (golden master) test of sim/post_v2.py on the stored fl05 cone run: the metrics JSON and the printed summary must stay exactly what the
code produced before it was split into functions (issue #2). Would have caught: a refactoring step that changes a number in the metrics.

Input: the stored run `cone12_f2_gpu_t060` of v2_fs_t35_fl05 (fan model 2, GPU, double precision, 0.5 mm, 0.06 s: the run of the fixture tests/fixtures/fl05_cone12_f2_gpu_t060) in the artifact root, with its design files; the field grid (`res_res.npz`,
39 MB) is not in git, so the test skips when that run is not there (about 15 minutes to make: `python3 -I duct/pipeline.py run v2_fs_t35_fl05 --platform gpu --phys-t 0.06`).
Golden files: tests/golden/post_v2_fl05_cone12.*; regenerate them with UPDATE_GOLDEN=1 only when a metric is changed on purpose (and say why in the commit)."""

import json
import os
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *

from geom import artroot
from geom import paths as PA

NAME = "v2_fs_t35_fl05"
GOLDEN = os.path.join(ROOT, "tests/golden/post_v2_fl05_cone12")


def stored_run_dir():
    """the real (not the tests') run directory of the stored fl05 run, or None when it is not in the artifact root"""
    design_id = os.path.basename(design_dir(NAME))
    real = os.path.join(artroot.default_root(ROOT), "d", design_id)
    run = os.path.join(real, "sim/cone12_f2_gpu_t060")
    needed = [
        run + "/res_res.npz",
        run + "/res.json",
        real + "/duct_mesh.npz",
        real + "/parts/air_mesh.npz",
        real + "/spec.json",
    ]
    return (real, run) if all(os.path.exists(p) for p in needed) else None


@local_input("data/e3d_v6_grabcad.step")
class TestPostV2Golden(unittest.TestCase):
    def test_metrics_and_summary_are_unchanged(self):
        found = stored_run_dir()
        if found is None:
            self.skipTest(
                "the stored fl05 cone run (res_res.npz) is not in the artifact root; see this file's docstring"
            )
        real, run = found
        work = os.path.join(PA.OUT, "post_v2_golden")
        shutil.rmtree(work, ignore_errors=True)
        os.makedirs(work)
        shutil.copy(run + "/res.json", work + "/res.json")
        os.symlink(run + "/res_res.npz", work + "/res_res.npz")
        result = subprocess.run(
            [
                LBM, "-I", "sim/post_v2.py", work + "/res",
                "--fan", os.path.join(FIXTURES, "fl05_cone12_f2_gpu_t060/fan_state.txt"),
                "--design-id", os.path.basename(real),
                "--duct-mesh", real + "/duct_mesh.npz",
                "--air-mesh", real + "/parts/air_mesh.npz",
                "--spec", real + "/spec.json",
                "--nu", "3e-4", "--fan-model", "2", "--platform", "gpu", "--precision", "double", "--shift", "0,0.00000,0.00000",
            ],
            capture_output=True,
            text=True,
            cwd=ROOT,
            env=dict(os.environ, PY_MEM="3000m", PY_TIME="600"),
        )  # fmt: skip
        self.assertEqual(result.returncode, 0, result.stderr[-400:])
        with open(work + "/res.metrics_v2.json") as f:
            metrics = json.load(f)
        metrics.pop("base")  # the absolute path of the work folder
        if os.environ.get("UPDATE_GOLDEN"):
            with open(GOLDEN + ".metrics_v2.json", "w") as f:
                json.dump(metrics, f, indent=1, sort_keys=True)
            with open(GOLDEN + ".stdout.txt", "w") as f:
                f.write(result.stdout)
        with open(GOLDEN + ".metrics_v2.json") as f:
            self.assertEqual(metrics, json.load(f))
        with open(GOLDEN + ".stdout.txt") as f:
            self.assertEqual(result.stdout, f.read())


if __name__ == "__main__":
    unittest.main()
