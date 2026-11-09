"""Crop window tests (numpy only; run under .venv-lbm). Would have caught: a window that is off by a cell between the base grid and the fluid-domain build (the solver then maps the dump onto the wrong cells), a cropped base that keeps the old shape or origin,
a profile file that is not on the full run's lattice."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *
import tempfile, shutil, subprocess, json
import numpy as np
from geom import crop as CR
class TestCrop(unittest.TestCase):
    def test_window_indices_and_origin(self):
        org = CR.NOZ - np.array([10.0, 10.0, 10.0]); i0, i1 = CR.window(org, (100, 100, 100), 0.5, "-5,5,-5,5,-5,5")
        self.assertEqual(i0.tolist(), [10, 10, 10]); self.assertEqual((i1 - i0).tolist(), [21, 21, 21], "nodes at both edges of the window are inside: 21 nodes for 10 mm at 0.5 mm"); self.assertEqual(i1.tolist(), [31, 31, 31], "i1 is the exclusive upper index")
        j0, j1 = CR.window(org, (100, 100, 100), 0.25, "-5,5,-5,5,-5,5"); self.assertEqual(j0.tolist(), [20, 20, 20]); self.assertEqual((j1 - j0).tolist(), [41, 41, 41])
    def test_window_is_clipped_and_bad_specs_raise(self):
        org = CR.NOZ - np.array([10.0, 10.0, 10.0]); i0, i1 = CR.window(org, (30, 30, 30), 0.5, "-50,50,-50,50,-50,50"); self.assertEqual(i0.tolist(), [0, 0, 0]); self.assertEqual(i1.tolist(), [30, 30, 30])
        for bad in ("1,2,3", "5,1,0,1,0,1", "100,200,0,1,0,1"):
            with self.assertRaises(ValueError): CR.window(org, (30, 30, 30), 0.5, bad)
    def test_crop_base_slices_the_arrays_and_moves_the_origin(self):
        d = tempfile.mkdtemp()
        try:
            org = CR.NOZ - np.array([10.0, 10.0, 10.0]); solid = np.zeros((40, 40, 40), bool); solid[12, 13, 14] = True; inlet = np.zeros_like(solid)
            np.savez_compressed(d + "/b.npz", solid=solid, inlet=inlet, origin=org, dx=0.5); json.dump({"origin": org.tolist(), "shape": [40, 40, 40], "dx": 0.5, "note": "x"}, open(d + "/b.json", "w"))
            r = subprocess.run([LBM, "-I", os.path.join(ROOT, "duct/crop_base.py"), d + "/b", "-5,5,-5,5,-5,5", d + "/c"], capture_output=True, text=True); self.assertEqual(r.returncode, 0, r.stderr[-300:])
            M = json.load(open(d + "/c.json")); C = np.load(d + "/c.npz"); self.assertEqual(M["shape"], [21, 21, 21]); self.assertEqual(C["solid"].shape, (21, 21, 21))
            self.assertAlmostEqual(M["origin"][0], org[0] + 10 * 0.5, places=6); self.assertTrue(C["solid"][2, 3, 4], "the cell (12, 13, 14) of the base is (2, 3, 4) of the window"); self.assertEqual(int(C["solid"].sum()), 1)
        finally: shutil.rmtree(d, ignore_errors=True)
    def test_profile_is_on_the_full_runs_lattice_and_carries_pressure(self):
        run = os.path.join(ROOT, "duct/out/d/3166ef49c42f/sim/cone12_t060"); 
        if not os.path.exists(run + "/res_res.npz"): self.skipTest("needs the full 0.5 mm run of v2_fs_t35 (cone, 0.06 s)")
        out = os.path.join(tempfile.mkdtemp(), "p.txt"); env = dict(os.environ, INLET_SHIFT="-1.3", CROP="-44,20,-39,46,-14,26")
        r = subprocess.run([LBM, "-I", os.path.join(ROOT, "duct/crop_profile.py"), run + "/res", run + "/solver/fan_state.txt", out], capture_output=True, text=True, env=env, cwd=ROOT); self.assertEqual(r.returncode, 0, r.stderr[-300:])
        lines = open(out).read().split("\n"); n = int(lines[0].split()[2]); h2 = [float(x) for x in lines[1].split()]; self.assertEqual(h2[0], 0.5); rows = np.array([[float(x) for x in l.split()] for l in lines[2:2 + n]])
        self.assertEqual(rows.shape, (n, 7), "x y z ux uy uz p per line"); idx = (rows[:, :3] - np.array(h2[1:4])) / 0.5e-3; self.assertLess(float(np.abs(idx - np.rint(idx)).max()), 1e-3, "samples sit on the full run's lattice")
        self.assertGreater(n, 5000, "the whole cut plane inside the window, not only the 3888-cell outlet rectangle"); self.assertGreater(float(rows[:, 6].max()), 30.0, "downstream of the slab the full run has about 60 Pa")
if __name__ == "__main__": unittest.main()
