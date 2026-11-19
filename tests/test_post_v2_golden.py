"""Characterization (golden master) test of sim/post_v2.py: the metrics JSON and the printed summary must stay exactly what the code produced before it was split into functions (issue #2). Would have caught: a refactoring step
that changes a number in the metrics.

The run is made up, not simulated: a smooth analytic flow field on a small grid around the generated fl05 duct (its air passage open, its walls and a cone-shaped bed solid), four boxes where the hot end would be, and the fan numbers of
tests/fixtures. The field has almost no flow inside the passage, so the mass balance flags the run: the golden holds that verdict too. The code only turns numbers into other numbers, so any fixed input pins it; nothing here needs a solver run, the real hot end model (a third-party file) or a stored result.
Golden files: tests/golden/post_v2_fl05_cone12.*; regenerate them with UPDATE_GOLDEN=1 only when a metric is changed on purpose (and say why in the commit)."""

import json
import math
import os
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *

NAME = "v2_fs_t35_fl05"
GOLDEN = os.path.join(ROOT, "tests/golden/post_v2_fl05_cone12")
FIXTURE = os.path.join(FIXTURES, "fl05_cone12_f2_gpu_t060")
DX_MM = 0.5
GAP_MM, BED_DROP_MM, CONE_SLOPE_DEG, CONE_TOP_R_MM = 0.3, 12.0, 45.0, 2.5
MARGIN_MM = 6.0  # grid beyond the duct and the 16 mm window around the nozzle axis that post_v2 reads


def duct_meshes(design):
    """(outer, air) shells of the design as (vertices, faces), straight from the direct mesher (no CadQuery)"""
    import base_v2_cq as b
    from geom import mesher

    shells = mesher.shells(b.resolve_placement(design, cache=False))
    return shells["outer"], shells["air"]


def write_duct_alone(path, outer, air):
    """the duct's walls as one mesh: the outer shell with the air passage as a cavity (its faces turned inside out)"""
    import numpy as np

    (outer_v, outer_f), (air_v, air_f) = outer, air
    np.savez(path, v=np.vstack([outer_v, air_v]), f=np.vstack([outer_f, air_f[:, ::-1] + len(outer_v)]))


def write_grid(folder, outer, air):
    """res.json and res_res.npz of the made-up run; returns the solid mask's shape"""
    import numpy as np
    from designs import NOZZLE_TIP
    from geom import invariants as INV

    tip = np.array(NOZZLE_TIP)
    all_v = np.vstack([outer[0], air[0]])
    window = np.array([16.0, 16.0, 0.0])
    low = np.minimum(all_v.min(0) - MARGIN_MM, tip - window - MARGIN_MM)
    high = np.maximum(all_v.max(0) + MARGIN_MM, tip + window + MARGIN_MM)
    bed_z = tip[2] - GAP_MM - BED_DROP_MM
    low[2] = bed_z - 2.0
    shape = tuple(np.ceil((high - low) / DX_MM).astype(int))
    axes = [low[i] + (np.arange(shape[i]) + 0.5) * DX_MM for i in range(3)]
    x, y, z = np.meshgrid(*axes, indexing="ij")
    rho = np.hypot(x - tip[0], y - tip[1])
    top_z = tip[2] - GAP_MM
    cone_z = np.clip(top_z - (rho - CONE_TOP_R_MM) * math.tan(math.radians(CONE_SLOPE_DEG)), bed_z, top_z)
    walls = INV.raster_occupied(*outer, DX_MM, low, shape)[0] & ~INV.raster_occupied(*air, DX_MM, low, shape)[0]
    solid = (z < cone_z) | walls
    swirl = 0.012 * np.exp(-((z - bed_z) / 6.0)) * (1 + 0.4 * np.sin(2 * np.arctan2(y - tip[1], x - tip[0])))
    flow = {  # lattice units: a swirl about the nozzle axis, an inward flow near the bed and a downward jet beside the nozzle
        "ux": -swirl * (y - tip[1]) / (rho + 1) - 0.02 * np.exp(-((z - bed_z) / 3.0)) * (x - tip[0]) / (rho + 1),
        "uy": swirl * (x - tip[0]) / (rho + 1) - 0.02 * np.exp(-((z - bed_z) / 3.0)) * (y - tip[1]) / (rho + 1),
        "uz": -0.01 * np.exp(-(((x - tip[0]) / 8.0) ** 2 + ((y - tip[1]) / 8.0) ** 2)),
    }
    np.savez(os.path.join(folder, "res_res.npz"), solid=solid, **{k: v.astype(np.float32) for k, v in flow.items()})
    with open(os.path.join(FIXTURE, "res.json")) as f:
        meta = json.load(f)
    meta.update(
        dx=DX_MM,
        origin=[float(v) for v in low],
        shape=[int(n) for n in shape],
        nozzles=[[float(tip[0]), float(tip[1])]],
        tip=float(tip[2]),
        bed_z=float(bed_z),
        bed_z_flat=float(tip[2] - GAP_MM),
    )
    meta["scenario"].update(top_z=float(top_z), top_r_mm=CONE_TOP_R_MM, slope_deg=CONE_SLOPE_DEG)
    with open(os.path.join(folder, "res.json"), "w") as f:
        json.dump(meta, f)


@need("numpy", "scipy", "trimesh", "manifold3d")
class TestPostV2Golden(unittest.TestCase):
    def test_metrics_and_summary_are_unchanged(self):
        work = shared_tmpdir()
        try:
            design = params(NAME)
            outer, air = duct_meshes(design)
            write_grid(work, outer, air)
            write_duct_alone(os.path.join(work, "duct_mesh.npz"), outer, air)
            import numpy as np

            np.savez(os.path.join(work, "air_mesh.npz"), v=air[0], f=air[1])
            with open(os.path.join(work, "spec.json"), "w") as f:
                json.dump(design, f)
            os.mkdir(os.path.join(work, "hot_end"))
            write_stand_in_hot_end(os.path.join(work, "hot_end"))
            result = subprocess.run(
                [
                    LBM, "-I", "sim/post_v2.py", work + "/res",
                    "--fan", os.path.join(FIXTURE, "fan_state.txt"),
                    "--design-id", "golden",
                    "--duct-mesh", work + "/duct_mesh.npz",
                    "--air-mesh", work + "/air_mesh.npz",
                    "--spec", work + "/spec.json",
                    "--hot-end-dir", work + "/hot_end",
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
            summary = result.stdout.replace(work, "<work>")
            if os.environ.get("UPDATE_GOLDEN"):
                with open(GOLDEN + ".metrics_v2.json", "w") as f:
                    json.dump(metrics, f, indent=1, sort_keys=True)
                with open(GOLDEN + ".stdout.txt", "w") as f:
                    f.write(summary)
            with open(GOLDEN + ".metrics_v2.json") as f:
                self.assertEqual(metrics, json.load(f))
            with open(GOLDEN + ".stdout.txt") as f:
                self.assertEqual(summary, f.read())
        finally:
            shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
