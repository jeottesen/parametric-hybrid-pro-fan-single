"""Duct-flow measure and mass balance (numpy, scipy: run under .venv-lbm). Synthetic pipes with a known flow, plus the stored t33 run. Would have caught: a flow guard built on the fan slab's figure while a third of it
never entered the duct, and a duct with a piece missing whose result still looked valid (external review 2026-11-10)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *
import math
import numpy as np
@need("numpy", "scipy")
class TestDuctFlow(unittest.TestCase):
    def setUp(self):
        import duct_flow as DF; from geom import invariants as I; self.DF = DF; self.I = I
    def pipe(self, n, r=4.0, dx=0.5, shape=(80, 80, 80), speed=0.04):
        """a round pipe of radius r through the grid centre along unit vector n, uniform lattice velocity `speed` along n inside it. Returns (ux, uy, uz, solid, origin, dx, passage mask, centre)"""
        n = np.asarray(n, float); n = n / np.linalg.norm(n); O = np.zeros(3); c = np.array(shape) * dx / 2; ax = [(np.arange(s) + .5) * dx - c[k] for k, s in enumerate(shape)]; X, Y, Z = np.meshgrid(*ax, indexing="ij")
        s = X * n[0] + Y * n[1] + Z * n[2]; rad = np.sqrt(np.maximum(X * X + Y * Y + Z * Z - s * s, 0.0)); inside = rad <= r
        return inside * speed * n[0], inside * speed * n[1], inside * speed * n[2], ~inside, O, dx, inside, c, n
    def test_flow_of_a_straight_pipe_whatever_its_direction(self):
        want = math.pi * 4.0 ** 2 * 0.04 * self.DF.SPEED * 1e-3                                         # area mm2 x m/s x 1e-3 = L/s
        for n in ((0, -1, 0), (1, 1, 0), (0.3, -0.8, -0.52), (1, 2, 3)):
            ux, uy, uz, solid, O, dx, air, c, nn = self.pipe(n); q, m = self.DF.passage_flow(ux, uy, uz, air & ~solid, O, dx, c, nn)
            self.assertAlmostEqual(q, want, delta=0.05 * want, msg="direction %s" % (n,)); self.assertGreater(m, 100)        # 5 %: the voxel pipe itself has up to 3.5 % more area than the circle
            q2, _ = self.DF.passage_flow(ux, uy, uz, air & ~solid, O, dx, c, -nn); self.assertAlmostEqual(q2, -q, delta=1e-9, msg="the sign follows the section normal")
    def test_stations_agree_in_a_sound_pipe_and_a_leak_shows_as_spread(self):
        ux, uy, uz, solid, O, dx, air, c, n = self.pipe((0, -1, 0)); fr = [(t, c + n * s, n) for t, s in zip(self.DF.STATIONS, (-9.0, -3.0, 3.0, 9.0))]
        r = self.DF.duct_flow(ux, uy, uz, solid, O, dx, air, fr); self.assertEqual(len(r["stations"]), 4); self.assertLess(r["spread"], 0.01); self.assertEqual(self.I.mass_balance(r["Q_L_s"], r["Q_L_s"] / 0.66, r["spread"]), [])
        Y = (np.arange(80) + .5) * dx - c[1]; down = (Y * n[1] > 0.0)[None, :, None]; uy2 = np.where(down, 0.6 * uy, uy)             # 40 % of the air is gone halfway down the pipe
        r = self.DF.duct_flow(ux, uy2, uz, solid, O, dx, air, fr); self.assertGreater(r["spread"], 0.3); self.assertEqual(self.I.mass_balance(r["Q_L_s"], r["Q_L_s"] / 0.66, r["spread"])[0].code, "MASS_BALANCE")
    def test_station_outside_the_grid_is_left_out(self):
        ux, uy, uz, solid, O, dx, air, c, n = self.pipe((0, -1, 0)); r = self.DF.duct_flow(ux, uy, uz, solid, O, dx, air, [(0.2, c, n), (0.5, c + np.array([0, 500.0, 0]), n)])
        self.assertEqual([s["t"] for s in r["stations"]], [0.2]); r0 = self.DF.duct_flow(ux, uy, uz, solid, O, dx, air, [(0.5, c + np.array([0, 500.0, 0]), n)]); self.assertTrue(r0["Q_L_s"] != r0["Q_L_s"], "no station: NaN, which the mass balance refuses")
    def test_stored_t33_run_golden(self):
        # the review's mass balance: fan slab 0.651 L/s, duct 0.43 L/s (66 %), constant along the passage
        from geom import paths as PA
        d = PA.design_dir("v2_s1_t33", create=False); r = d + "/sim/cone12_t060"
        if not (os.path.exists(r + "/res_res.npz") and os.path.exists(d + "/parts/air_mesh.npz")): self.skipTest("stored t33 run not present")
        import base_v2_cq as b
        with open(r + "/res.json") as f: M = json.load(f)
        R = np.load(r + "/res_res.npz"); O = np.array(M["origin"]); dx = M["dx"]; z = np.load(d + "/parts/air_mesh.npz"); am, _, _ = self.I.raster_occupied(z["v"].astype(float), z["f"].astype(int), dx, O, R["solid"].shape)
        P = b.resolve_placement(params("v2_s1_t33")); fr = [(t, np.asarray(b.frame_at(P, t)[0], float) + b.NOZ, b.frame_at(P, t)[1]) for t in self.DF.STATIONS]
        q = self.DF.duct_flow(R["ux"], R["uy"], R["uz"], R["solid"], O, dx, am, fr); self.assertAlmostEqual(q["Q_L_s"], 0.427, delta=0.008); self.assertLess(q["spread"], 0.02); self.assertEqual(self.I.mass_balance(q["Q_L_s"], 0.651, q["spread"]), [])
        self.assertLess(q["Q_L_s"] / 0.651, 0.9, "a third of the slab flow recirculates in the blower model: once the slab spans the spout this share rises and MIN_DUCT_SHARE should follow")
if __name__ == "__main__": unittest.main(verbosity=2)
