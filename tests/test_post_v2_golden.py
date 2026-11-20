"""Characterization (golden master) test of sim/post_v2.py: the metrics JSON and the printed summary must stay exactly what the code produced before it was split into functions (issue #2). Would have caught: a refactoring step
that changes a number in the metrics.

The run is made up, not simulated, but it sits where the real fl05 run does (same grid origin, size and spacing, nozzle, bed and cone): air flows through the generated duct's passage at the flow the fan gives, leaves the exit as a jet that
spreads over the bed and the cone under the nozzle, and meets the nozzle, heat break and heater block, which are boxes here. The code only turns numbers into other numbers, so any fixed field pins it; nothing needs a solver run, the real hot end
model (a third-party file) or a stored result. The field is built to pass the mass balance, so the golden holds a valid result. Golden files: tests/golden/post_v2_fl05_cone12.*; regenerate them with UPDATE_GOLDEN=1 only when a metric is changed on purpose (and say why in the commit)."""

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
PASSAGE_FLOW_L_S = 0.45  # of the fan's 0.55 in the fixture's fan_state.txt: above the share of the fan flow the duct must carry (invariants.MIN_DUCT_SHARE)
PATH_SAMPLES = 300
JET_DECAY_MM, JET_WIDTH_MM, JET_SPREAD = (
    30.0,
    2.0,
    0.1,
)  # the jet fades over 30 mm and is 2 mm wide at the exit, widening by 0.1 mm per mm
DRAW_DECAY_MM = 3.0
LATTICE_TO_M_S = 75.0  # the project's scale (sim/post_v2.py)
CALIBRATION_ROUNDS = 10
JET_LATTICE, DRAW_LATTICE = (
    0.04,
    0.05,
)  # lattice units (75 m/s each): the jet leaving the exit, the draw toward the nozzle axis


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


def passage_path(design, passage, grid_low):
    """the passage cells, the path sample each is nearest to, the sample parameters, the flow directions, the first guess of the speed (lattice units) at each sample and the path centres: the speed carries PASSAGE_FLOW_L_S through each cross-section if the section is where its sample says (speed = flow / area there)"""
    import base_v2_cq as b
    import numpy as np
    from scipy.spatial import cKDTree

    placed = b.resolve_placement(design, cache=False)
    ts = np.linspace(0.0, 1.0, PATH_SAMPLES)
    frames = [b.frame_at(placed, t) for t in ts]
    centres = np.array([np.asarray(f[0], float) + b.NOZ for f in frames])
    normals = np.array([np.asarray(f[1], float) / np.linalg.norm(f[1]) for f in frames])
    step_mm = np.gradient(np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(centres, axis=0), axis=1))]))
    cells = np.argwhere(passage)
    points = grid_low + (cells + 0.5) * DX_MM
    nearest = cKDTree(centres).query(points)[1]
    area_mm2 = np.bincount(nearest, minlength=PATH_SAMPLES) * DX_MM**3 / step_mm
    speed_m_s = PASSAGE_FLOW_L_S * 1e3 / np.maximum(area_mm2, 1.0)
    return cells, nearest, ts, normals, speed_m_s / LATTICE_TO_M_S, centres


def write_grid(folder, design, outer, air, hot_end):
    """res.json and res_res.npz of the made-up run, on the grid of the real fl05 run (same origin, size and spacing, so the same place in space): air enters the passage at the blower, follows the path, leaves the exit as a jet
    that spreads over the bed and the cone under the nozzle; the bed, the cone, the duct's walls and the hot end boxes are solid"""
    import numpy as np
    from designs import NOZZLE_TIP
    from geom import invariants as INV

    with open(os.path.join(FIXTURE, "res.json")) as f:
        meta = json.load(f)
    low, shape, tip, cone = np.array(meta["origin"]), tuple(meta["shape"]), np.array(NOZZLE_TIP), meta["scenario"]
    axes = [low[i] + (np.arange(shape[i]) + 0.5) * DX_MM for i in range(3)]
    x, y, z = np.meshgrid(*axes, indexing="ij")
    rho = np.hypot(x - tip[0], y - tip[1])
    cone_z = np.clip(
        cone["top_z"] - (rho - cone["top_r_mm"]) * math.tan(math.radians(cone["slope_deg"])),
        meta["bed_z"],
        cone["top_z"],
    )

    def occupied(mesh):
        return INV.raster_occupied(*mesh, DX_MM, low, shape)[0]

    boxes = np.any([occupied(m) for m in hot_end], axis=0)
    in_air = occupied(air)
    walls = occupied(outer) & ~in_air
    solid = (z < cone_z) | walls | boxes
    passage = in_air & ~solid
    cells, nearest, ts, normals, speed, centres = passage_path(design, passage, low)
    exit_centre, exit_normal = centres[-1], normals[-1]
    # outside the duct: a jet from the exit along its normal, widening and fading with distance, and the air that is drawn in toward the nozzle axis near the bed
    offset = [axis - centre for axis, centre in zip((x, y, z), exit_centre, strict=True)]
    ahead = sum(o * n for o, n in zip(offset, exit_normal, strict=True))
    lateral2 = sum(o * o for o in offset) - ahead**2
    jet = np.where(
        ahead > 0,
        JET_LATTICE * np.exp(-ahead / JET_DECAY_MM) * np.exp(-lateral2 / (JET_WIDTH_MM + JET_SPREAD * ahead) ** 2),
        0.0,
    )
    draw = (
        DRAW_LATTICE * np.exp(-np.maximum(z - meta["bed_z_flat"], 0.0) / DRAW_DECAY_MM) / (rho + 1.0)
    )  # drawn in along the print-top level, where the first layer is
    ux = (jet * exit_normal[0] - draw * (x - tip[0])).astype(np.float32)
    uy = (jet * exit_normal[1] - draw * (y - tip[1])).astype(np.float32)
    uz = (jet * exit_normal[2]).astype(np.float32)
    # (This uses the same measure as post_v2, on purpose: the field is what the golden pins, so a measure that went wrong would change the field and the golden would fail.)
    # diagonal cross-sections make the first guess a few tens of percent off: scale the speed along the path until the measuring stations of the mass balance (sim/duct_flow.py) agree
    import base_v2_cq as b
    import duct_flow as DF

    placed = b.resolve_placement(design, cache=False)
    stations = [(t, np.asarray(b.frame_at(placed, t)[0], float) + b.NOZ, b.frame_at(placed, t)[1]) for t in DF.STATIONS]
    for _ in range(CALIBRATION_ROUNDS):
        ux[tuple(cells.T)], uy[tuple(cells.T)], uz[tuple(cells.T)] = (normals[nearest] * speed[nearest][:, None]).T
        flows = DF.duct_flow(ux, uy, uz, solid, low, DX_MM, in_air, stations)["stations"]
        scale = PASSAGE_FLOW_L_S / np.array([f["Q_L_s"] for f in flows])
        speed = speed * np.interp(ts, [f["t"] for f in flows], scale)
    ux[tuple(cells.T)], uy[tuple(cells.T)], uz[tuple(cells.T)] = (normals[nearest] * speed[nearest][:, None]).T
    for field in (ux, uy, uz):
        field[solid] = 0.0
    np.savez(os.path.join(folder, "res_res.npz"), solid=solid, ux=ux, uy=uy, uz=uz)
    with open(os.path.join(folder, "res.json"), "w") as f:
        json.dump(meta, f)


@need("numpy", "scipy", "trimesh", "manifold3d")
class TestPostV2Golden(unittest.TestCase):
    def test_metrics_and_summary_are_unchanged(self):
        work = shared_tmpdir()
        try:
            design = params(NAME)
            outer, air = duct_meshes(design)
            os.mkdir(os.path.join(work, "hot_end"))
            hot_end = turned_stand_in_hot_end()
            for index, mesh in enumerate(hot_end):  # file names sort in the order post_v2 expects
                mesh.export(os.path.join(work, "hot_end", "V6_%d.stl" % index))
            write_grid(work, design, outer, air, [(m.vertices, m.faces) for m in hot_end])
            write_duct_alone(os.path.join(work, "duct_mesh.npz"), outer, air)
            import numpy as np

            np.savez(os.path.join(work, "air_mesh.npz"), v=air[0], f=air[1])
            with open(os.path.join(work, "spec.json"), "w") as f:
                json.dump(design, f)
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
