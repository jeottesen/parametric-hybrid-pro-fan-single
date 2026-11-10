"""Mesh invariants (needs numpy, trimesh, manifold3d, scipy: run under .venv-lbm). Synthetic meshes with known answers, plus the real d0 hand-off mesh. Would have caught: folded lofts hiding in a plausible signed volume,
silent data loss in boolean results, a duct missing from the solver grid, an unloaded-fan result accepted as valid."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *
import numpy as np
def jload(p):
    with open(p) as f: return json.load(f)
@need("numpy", "trimesh", "manifold3d", "scipy")
class TestInvariants(unittest.TestCase):
    def setUp(self):
        import trimesh; from geom import invariants as I; self.I = I; self.tm = trimesh
    def box(self, lo, hi):
        b = self.tm.creation.box(extents=np.array(hi) - np.array(lo)); b.apply_translation((np.array(hi) + np.array(lo)) / 2); return np.asarray(b.vertices, float), np.asarray(b.faces, int)
    def test_signed_and_occupied_agree_on_clean_solids(self):
        V, F = self.box((0, 0, 0), (10, 8, 6)); out, vs, vo = self.I.occupied_vs_signed(V, F, "box"); self.assertAlmostEqual(vs, 480.0, delta=0.5); self.assertEqual(out, []); self.assertLess(abs(vo - vs) / vs, 0.02)
        s = self.tm.creation.icosphere(subdivisions=3, radius=5.0); out, vs, vo = self.I.occupied_vs_signed(np.asarray(s.vertices, float), np.asarray(s.faces, int), "sphere"); self.assertEqual(out, [])
    def test_fold_hides_in_signed_volume_but_not_in_occupied_volume(self):
        # a big box plus an INVERTED box overlapping it: the signed volume subtracts the inverted part, the even-odd occupancy counts it: the pattern of a folded loft
        V1, F1 = self.box((0, 0, 0), (10, 10, 10)); V2, F2 = self.box((6, 2, 2), (14, 8, 8)); F2 = F2[:, ::-1]
        V = np.vstack([V1, V2]); F = np.vstack([F1, F2 + len(V1)]); out, vs, vo = self.I.occupied_vs_signed(V, F, "folded")
        self.assertTrue(any(v.code == "OCC_VS_SIGNED" for v in out), "a mesh with an inverted overlapping region must be flagged (signed %.0f occupied %.0f)" % (vs, vo))
    def test_dropped_component_rule(self):
        self.assertEqual(self.I.dropped_component(0.001, "x"), []); self.assertEqual(self.I.dropped_component(-0.05, "x"), [])
        self.assertEqual(self.I.dropped_component(-12.0, "inverted body")[0].code, "SLIVER"); self.assertEqual(self.I.dropped_component(300.0, "arm")[0].code, "SLIVER")
    def test_volume_balance_and_bond(self):
        ok = self.I.balance(v_outer=12000, v_air_in_outer=7500, v_duct=4500, v_base=5900, v_overlap=11.0, v_print=10389.0); self.assertEqual(ok, [])
        self.assertTrue(any(v.code == "VOLUME_BALANCE" for v in self.I.balance(12000, 7500, 4000, 5900, 11.0, 10389.0)), "duct != outer - air")
        self.assertTrue(any(v.code == "VOLUME_BALANCE" for v in self.I.balance(12000, 7500, 4500, 5900, 11.0, 9000.0)), "print != base + duct - overlap")
        self.assertTrue(any(v.code == "BOND" for v in self.I.balance(12000, 7500, 4500, 5900, -3.5, 10403.5)), "negative or tiny overlap is not a bond")
    def test_duct_below_the_plate_is_a_violation(self):
        up = np.array([0.0, 0.0, 1.0]); base = np.array([[0, 0, 0.0], [10, 10, 5.0]]); ok = np.array([[1, 1, 0.0], [2, 2, 3.0]]); low = np.array([[1, 1, -0.087], [2, 2, 3.0]])
        self.assertEqual(self.I.below_plate(ok, base, up), []); self.assertEqual(self.I.below_plate(low, base, up)[0].code, "BELOW_PLATE"); self.assertEqual(self.I.below_plate(np.array([[0, 0, -0.05]]), base, up), [], "the legacy d0 slab protrudes 0.050 mm: inside the tolerance"); self.assertEqual(self.I.below_plate(np.array([[0, 0, -0.07]]), base, up)[0].code, "BELOW_PLATE")
    def test_sim_validity_flag(self):
        self.assertEqual(self.I.sim_valid(0.87, 59.3), []); self.assertEqual(self.I.sim_valid(0.79, 55.0), [])
        self.assertEqual(self.I.sim_valid(1.42, 21.3)[0].code, "SIM_UNLOADED", "the signature of every lost-duct run")
    def test_duct_cells_in_grid(self):
        V, F = self.box((10, 10, 10), (20, 14, 18)); dx = 0.5; shape = (80, 60, 60); origin = np.array([0.0, 0.0, 0.0]); solid = np.zeros(shape, bool); solid[20:40, 20:28, 20:36] = True
        out, frac, n, ws = self.I.duct_cells_in_grid(V, F, solid, origin, dx); self.assertEqual(out, []); self.assertGreater(frac, 0.95); self.assertGreater(ws, 0.95)
        out, frac, n, ws = self.I.duct_cells_in_grid(V, F, np.zeros(shape, bool), origin, dx); self.assertEqual(out[0].code, "DUCT_NOT_IN_GRID"); self.assertLess(frac, 0.05)
    def test_partly_missing_duct_is_caught_by_the_slice_rule(self):
        # a 40 mm bar with 6 mm of its length missing from the grid: 85 % of its cells are there (over the whole-duct limit), but one 5 mm slice is at most half there
        V, F = self.box((10, 10, 10), (50, 14, 18)); dx = 0.5; shape = (130, 60, 60); origin = np.zeros(3); solid = np.zeros(shape, bool); solid[20:100, 20:28, 20:36] = True; solid[47:59] = False
        out, frac, n, ws = self.I.duct_cells_in_grid(V, F, solid, origin, dx); self.assertGreater(frac, self.I.MIN_GRID_FRACTION, "the whole-duct fraction alone would pass this"); self.assertLess(ws, self.I.MIN_SLICE_FRACTION)
        self.assertEqual([v.code for v in out], ["DUCT_NOT_IN_GRID"]); self.assertIn("slice", out[0].message)
    def test_limit_sits_just_under_the_known_good_value(self):
        self.assertGreaterEqual(self.I.MIN_GRID_FRACTION, 0.75, "stored good runs read 0.84 at 0.5 mm; the old limit of 0.60 let the whole mouth end go missing"); self.assertLess(self.I.MIN_GRID_FRACTION, 0.837)
    def test_mouth_end_missing_from_a_real_run_is_caught(self):
        # the reviewer's experiment on the stored t33 run: clear the lowest 8 mm of the duct from the solver grid (with the fused mesh and the 0.60 limit this passed at 0.608)
        from geom import paths as PA
        d = PA.design_dir("v2_s1_t33", create=False); r = d + "/sim/cone12_t060"
        if not (os.path.exists(r + "/res_res.npz") and os.path.exists(d + "/duct_mesh.npz")): self.skipTest("stored t33 run not present")
        M = jload(r + "/res.json"); solid = np.load(r + "/res_res.npz")["solid"].copy(); z = np.load(d + "/duct_mesh.npz"); V = z["v"].astype(float); F = z["f"].astype(int); O = np.array(M["origin"]); dx = M["dx"]
        out, frac, n, ws = self.I.duct_cells_in_grid(V, F, solid, O, dx); self.assertEqual(out, [], "the intact run must pass"); self.assertAlmostEqual(frac, 0.840, delta=0.01)
        for cut_mm in (4.0, 8.0):
            s2 = solid.copy(); k = int((V[:, 2].min() + cut_mm - O[2]) / dx); s2[:, :, :k] = False; out, frac, n, ws = self.I.duct_cells_in_grid(V, F, s2, O, dx)
            self.assertTrue(out and all(v.code == "DUCT_NOT_IN_GRID" for v in out), "lowest %.0f mm of the duct missing must be caught (fraction %.3f, weakest slice %.2f)" % (cut_mm, frac, ws))
    def test_mass_balance(self):
        self.assertEqual(self.I.mass_balance(0.43, 0.65, 0.008), [], "fan model 1: two thirds of the slab flow, stations within 1 %")
        self.assertEqual(self.I.mass_balance(0.43, 0.65, 0.008, self.I.MIN_DUCT_SHARE[2])[0].code, "MASS_BALANCE", "fan model 2 drives the whole spout: two thirds would be a leak"); self.assertEqual(self.I.mass_balance(0.62, 0.65, 0.008, self.I.MIN_DUCT_SHARE[2]), [])
        self.assertEqual(self.I.mass_balance(0.20, 0.65, 0.01)[0].code, "MASS_BALANCE"); self.assertEqual(self.I.mass_balance(0.43, 0.65, 0.20)[0].code, "MASS_BALANCE", "stations that disagree: a leak between them")
        self.assertEqual(self.I.mass_balance(float("nan"), 0.65, 0.0)[0].code, "MASS_BALANCE"); self.assertEqual(self.I.mass_balance(0.43, 0.65, float("nan"))[0].code, "MASS_BALANCE")
    def test_one_body_rule(self):
        self.assertEqual(self.I.one_body(1, "duct"), []); self.assertEqual(self.I.one_body(2, "duct")[0].code, "COMPONENTS"); self.assertEqual(self.I.one_body(0, "duct")[0].code, "COMPONENTS")
    def test_fan_numbers_that_are_not_numbers_are_named(self):
        self.assertEqual(self.I.sim_valid(float("nan"), 60.0)[0].code, "SIM_NO_FAN"); self.assertEqual(self.I.sim_valid(0.7, None)[0].code, "SIM_NO_FAN")
    def test_thick_material_separates_blocks_from_walls(self):
        Vb, Fb = self.box((-30, -30, -30), (-20, -20, -20))                                                   # a base far away
        Vk, Fk = self.box((0, 0, 0), (12, 12, 12)); r = self.I.thick_material(Vk, Fk, Vb, Fb, r=1.5); self.assertGreater(r["thick_mm3"], 0.5 * r["duct_mm3"], "a solid 12 mm block is thick material")
        # a hollow shell with 2 mm walls: bounding box minus inner box (built with manifold)
        import manifold3d as m3
        outer = m3.Manifold.cube([12, 12, 12]); inner = m3.Manifold.cube([8, 8, 8]).translate([2, 2, 2]); shell = (outer - inner).to_mesh(); r = self.I.thick_material(shell.vert_properties[:, :3], shell.tri_verts, Vb, Fb, r=1.5)
        self.assertLess(r["thick_mm3"], 0.15 * r["duct_mm3"], "2 mm walls are not thick material (got %.0f of %.0f)" % (r["thick_mm3"], r["duct_mm3"]))
    @artifact("duct/out/d0_print_mesh.npz")
    def test_d0_handoff_mesh_golden(self):
        import manifold3d as m3
        z = np.load(os.path.join(ROOT, "duct/out/d0_print_mesh.npz")); V = z["v"].astype(float); F = z["f"].astype(int)
        self.assertAlmostEqual(self.I.signed_volume(V, F), 10526.0, delta=0.005 * 10526)                       # golden: d0 fused with the base
        out, vs, vo = self.I.occupied_vs_signed(V, F, "d0 print"); self.assertEqual(out, [], "d0 must be a clean solid")
        man = m3.Manifold(m3.Mesh(vert_properties=z["v"].astype(np.float32), tri_verts=z["f"].astype(np.uint32)))
        self.assertEqual(man.status(), m3.Error.NoError); self.assertAlmostEqual(man.volume(), vs, delta=0.002 * vs, msg="round trip through manifold3d must preserve the volume")
        me = man.to_mesh(); self.assertAlmostEqual(self.I.signed_volume(me.vert_properties[:, :3], me.tri_verts), vs, delta=0.002 * vs)
if __name__ == "__main__": unittest.main(verbosity=2)
