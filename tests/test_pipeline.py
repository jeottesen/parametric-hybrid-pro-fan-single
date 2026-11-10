"""End-to-end geometry pipeline (stdlib only; runs the real scripts under their own venvs; about 1.5 minutes, no sims). Would have caught: the duct silently missing from the CFD geometry (twice), a builder that wrote nothing,
invariant violations not stopping a run, outputs that disagree with the golden numbers."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *
import re
def run_geometry(name, scenario="cone"):
    r = subprocess.run([os.path.join(ROOT, "duct/quick_v2.sh"), name, "0,1", "2"], env=dict(os.environ, NO_SIM="1", SCENARIO=scenario), capture_output=True, text=True, cwd=ROOT); return r
def jload(p):
    with open(os.path.join(ROOT, p) if not os.path.isabs(p) else p) as f: return json.load(f)
def D(name): return design_dir(name)
@unittest.skipUnless(os.path.exists(LBM) and os.path.exists(HERO), "needs the .venv-lbm and herome venvs")
class TestPipeline(unittest.TestCase):
    def test_d0_geometry_pipeline_golden(self):
        r = run_geometry("v2_d0_flat"); self.assertEqual(r.returncode, 0, r.stdout[-400:] + r.stderr[-400:])
        d = D("v2_d0_flat"); inv = jload(d + "/invariants.json"); self.assertEqual(inv["violations"], []); self.assertTrue(inv["design_id"]); self.assertEqual(inv["design_id"], os.path.basename(d)); self.assertGreater(inv["metrics"]["overlap_mm3"], 5.0, "bond to the base")
        self.assertAlmostEqual(inv["metrics"]["print_mm3"], 10526.0, delta=0.005 * 10526)
        oh = jload(d + "/overhang.json")["overhang"]; self.assertAlmostEqual(oh["45"]["passage_mm2"], 345.3, delta=0.01 * 345.3)
        self.assertAlmostEqual(oh["45"]["outside_mm2"], 397.0, delta=0.02 * 397.0, msg="golden for the direct mesher (the CadQuery tessellation gave 375.7: overhang area depends on how curved faces are triangulated, the passage areas do not)")
        for st in ("check", "mesh", "bool", "fit", "overhang"): self.assertEqual(jload(d + "/stage_%s.json" % st)["status"], "ok", "stage %s" % st)
        fit = jload(d + "/fit.json"); self.assertAlmostEqual(fit["clearance_heater_block_mm"], 3.6, delta=0.15); self.assertAlmostEqual(fit["lowest_above_tip_mm"], 0.6, delta=0.05)
    def test_manifest_collects_the_stage_results(self):
        r = subprocess.run([LBM, "-I", os.path.join(ROOT, "duct/manifest.py"), "v2_d0_flat", "cone"], capture_output=True, text=True, cwd=ROOT); self.assertEqual(r.returncode, 0, r.stderr[-300:])
        M = jload(D("v2_d0_flat") + "/manifest_cone.json"); self.assertTrue(M["design_id"]); self.assertEqual(M["stage_status"]["bool"], "ok"); self.assertTrue(M["geometry_matches_spec"], "the geometry on disk must be the one built from the current spec"); self.assertFalse(M["stale"])
        for k in ("check", "invariants", "fit", "overhang"): self.assertEqual(M["stages"][k]["status"], "present", k)
    def test_folded_design_is_stopped_before_the_boolean_step(self):
        r = run_geometry("v2_cmb_c30"); self.assertNotEqual(r.returncode, 0, "a folded design must stop the run"); text = r.stdout + r.stderr
        self.assertTrue("FOLD" in text or "FAILED at check" in text, text[-400:])
    def test_fold_free_bezier3d_design_passes_all_invariants(self):
        r = run_geometry("v2_cmb_c20x_ll"); self.assertEqual(r.returncode, 0, r.stdout[-400:] + r.stderr[-400:]); inv = jload(D("v2_cmb_c20x_ll") + "/invariants.json"); fit = jload(D("v2_cmb_c20x_ll") + "/fit.json")
        self.assertEqual(fit["violations"], []); self.assertLess(fit["overlaps_mm3"]["fan_housing"], 0.5, "built as specified the duct starts where the blower's spout ends")
        self.assertEqual(inv["violations"], []); self.assertGreater(inv["metrics"]["overlap_mm3"], 5.0, "the fold used to give a negative overlap here"); self.assertLess(inv["metrics"]["duct_mm3"], 5000)
    def test_duct_pushed_into_the_blower_is_a_clash(self):
        # c20x without path.lift: the frozen whole-path lift raises its entry 1.3 mm into the blower's spout (114 mm3). The fan housing was missing from the clash list, so this passed until 2026-11-10
        r = run_geometry("v2_cmb_c20x"); self.assertNotEqual(r.returncode, 0, "a duct that overlaps the blower housing must stop the run"); self.assertIn("clash", r.stdout); fit = jload(D("v2_cmb_c20x") + "/fit.json")
        self.assertIn("CLASH:fan_housing", fit["violations"]); self.assertGreater(fit["overlaps_mm3"]["fan_housing"], 50.0); self.assertEqual(jload(D("v2_cmb_c20x") + "/stage_fit.json")["status"], "reject", "the stage record carries the verdict (it used to say ok whatever the limits said)")
    def test_loop_runs_through_the_fluid_build_up_to_the_solver(self):
        # everything except the solver, through the real script (covers the second half of quick_v2.sh that the geometry runs never reach: fluid STL, duct-volume guard, paths)
        r = subprocess.run([os.path.join(ROOT, "duct/quick_v2.sh"), "v2_d0_flat", "0,1", "2"], env=dict(os.environ, SCENARIO="cone", STOP_BEFORE_SOLVER="1"), capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stdout[-500:] + r.stderr[-300:]); self.assertIn("solver: skipped", r.stdout); self.assertNotIn("FAILED", r.stdout)
        d = D("v2_d0_flat"); R = d + "/sim/cone12_t036"; self.assertTrue(os.path.exists(R + "/fluid.log")); self.assertTrue(os.path.exists(R + "/fluid/fluid.stl"), "the fluid domain is in the run directory, not in openlb_case")
    def test_fluid_domain_contains_the_whole_duct(self):
        # build the fluid-domain STL for c20x and require the duct volume in it to equal the fused part (the lost-duct incidents showed 101 / 731 / 4,826 mm3 of about 10,000)
        d = D("v2_cmb_c20x_ll")
        if not os.path.exists(d + "/print_mesh.npz"): self.skipTest("run test_fold_free_bezier3d_design_passes_all_invariants first")
        out = os.path.join(os.environ.get("TMPDIR", "/tmp"), "t_fluid_c20x"); env = dict(os.environ, SCENARIO="cone", DUCT_STL=d + "/print.stl")
        r = subprocess.run([LBM, "-I", os.path.join(ROOT, "openlb_case/stock_stl/build_fluid_stl.py"), out, "housing", "stock_owner7_s0"], env=env, capture_output=True, text=True, cwd=ROOT); self.assertEqual(r.returncode, 0, r.stderr[-300:])
        m = re.search(r"param_duct\s+.*volume (\d+) mm3", r.stdout); self.assertTrue(m, r.stdout[-300:]); fused = jload(d + "/invariants.json")["metrics"]["print_mm3"]
        self.assertAlmostEqual(float(m.group(1)), fused, delta=0.01 * fused, msg="the duct in the fluid-domain build must be the whole fused part")
        # independent check on the FINAL fluid geometry (not on the loader's own number): the fluid domain and the duct must not overlap. Run in the lbm venv, which has manifold3d.
        code = ("import sys, numpy as np, trimesh, manifold3d as m3\n"
                "f = trimesh.load(sys.argv[1]); z = np.load(sys.argv[2]); F = m3.Manifold(m3.Mesh(vert_properties=np.asarray(f.vertices, np.float32), tri_verts=np.asarray(f.faces, np.uint32)))\n"
                "D = m3.Manifold(m3.Mesh(vert_properties=z['v'].astype(np.float32), tri_verts=z['f'].astype(np.uint32)))\n"
                "print('FLUIDSTATUS', F.status().name, 'FLUIDVOL %.0f' % F.volume(), 'DUCTVOL %.0f' % D.volume(), 'OVERLAP %.0f' % (F ^ D).volume())\n")
        r2 = subprocess.run([LBM, "-I", "-c", code, os.path.join(out, "fluid.stl"), d + "/print_mesh.npz"], capture_output=True, text=True, cwd=ROOT); m2 = re.search(r"FLUIDSTATUS (\w+) FLUIDVOL (\d+) DUCTVOL (\d+) OVERLAP (-?\d+)", r2.stdout)
        self.assertTrue(m2, r2.stdout[-300:] + r2.stderr[-300:]); self.assertEqual(m2.group(1), "NoError"); self.assertLess(abs(int(m2.group(4))), 0.01 * int(m2.group(3)), "the fluid domain still contains %s mm3 of the duct: the duct is not solid in the geometry the solver would see" % m2.group(4))
if __name__ == "__main__": unittest.main(verbosity=2)
