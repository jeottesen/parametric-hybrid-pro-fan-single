"""End-to-end geometry pipeline (stdlib only; runs the real scripts under their own venvs; about 1.5 minutes, no sims). Would have caught: the duct silently missing from the CFD geometry (twice), a builder that wrote nothing,
invariant violations not stopping a run, outputs that disagree with the golden numbers."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import re

from helpers import *

OLD_TIP = {
    "TIP_MIN_MM": "0.5"
}  # the frozen designs (d0, c20x) were built to 0.6 mm above the tip; the limit is 0.9 since 2026-11-10 (duct/geom/limits.py), so their pipeline tests state the old limit


def run_geometry(name, scenario="cone", **env):
    r = subprocess.run(
        [os.path.join(ROOT, "duct/quick_v2.sh"), name, "0,1", "2"],
        env=dict(os.environ, NO_SIM="1", SCENARIO=scenario, **env),
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    return r


def jload(p):
    with open(os.path.join(ROOT, p) if not os.path.isabs(p) else p) as f:
        return json.load(f)


def D(name):
    return design_dir(name)


@unittest.skipUnless(os.path.exists(LBM) and os.path.exists(HERO), "needs scripts/py")
class TestPipeline(unittest.TestCase):
    def test_d0_geometry_pipeline_golden(self):
        r = run_geometry("v2_d0_flat", **OLD_TIP)
        self.assertEqual(r.returncode, 0, r.stdout[-400:] + r.stderr[-400:])
        d = D("v2_d0_flat")
        inv = jload(d + "/invariants.json")
        self.assertEqual(inv["violations"], [])
        self.assertTrue(inv["design_id"])
        self.assertEqual(inv["design_id"], os.path.basename(d))
        self.assertGreater(inv["metrics"]["overlap_mm3"], 5.0, "bond to the base")
        self.assertAlmostEqual(inv["metrics"]["print_mm3"], 10526.0, delta=0.005 * 10526)
        oh = jload(d + "/overhang.json")["overhang"]
        self.assertAlmostEqual(oh["45"]["passage_mm2"], 345.3, delta=0.01 * 345.3)
        self.assertAlmostEqual(
            oh["45"]["outside_mm2"],
            397.0,
            delta=0.02 * 397.0,
            msg="golden for the direct mesher (the CadQuery tessellation gave 375.7: overhang area depends on how curved faces are triangulated, the passage areas do not)",
        )
        for st in ("check", "mesh", "bool", "fit", "overhang"):
            self.assertEqual(jload(d + "/stage_%s.json" % st)["status"], "ok", "stage %s" % st)
        fit = jload(d + "/fit.json")
        self.assertAlmostEqual(fit["clearance_heater_block_mm"], 3.6, delta=0.15)
        self.assertAlmostEqual(fit["lowest_above_tip_mm"], 0.6, delta=0.05)

    def test_manifest_collects_the_stage_results(self):
        r = subprocess.run(
            [LBM, "-I", os.path.join(ROOT, "duct/manifest.py"), "v2_d0_flat", "cone"],
            capture_output=True,
            text=True,
            cwd=ROOT,
        )
        self.assertEqual(r.returncode, 0, r.stderr[-300:])
        M = jload(D("v2_d0_flat") + "/manifest_cone.json")
        self.assertTrue(M["design_id"])
        self.assertEqual(M["stage_status"]["bool"], "ok")
        self.assertTrue(M["geometry_matches_spec"], "the geometry on disk must be the one built from the current spec")
        self.assertFalse(M["stale"])
        for k in ("check", "invariants", "fit", "overhang"):
            self.assertEqual(M["stages"][k]["status"], "present", k)

    def test_folded_design_is_stopped_before_the_boolean_step(self):
        r = run_geometry("v2_cmb_c30")
        self.assertNotEqual(r.returncode, 0, "a folded design must stop the run")
        text = r.stdout + r.stderr
        self.assertTrue("FOLD" in text or "FAILED at check" in text, text[-400:])

    def test_fold_free_bezier3d_design_passes_all_invariants(self):
        r = run_geometry("v2_fs_t35_fl05")
        self.assertEqual(r.returncode, 0, r.stdout[-400:] + r.stderr[-400:])
        inv = jload(D("v2_fs_t35_fl05") + "/invariants.json")
        fit = jload(D("v2_fs_t35_fl05") + "/fit.json")
        self.assertEqual(fit["violations"], [])
        self.assertLess(
            fit["overlaps_mm3"]["fan_housing"], 0.5, "built as specified the duct starts where the blower's spout ends"
        )
        self.assertEqual(fit["limits"]["tip_min_mm"], 0.9)
        self.assertGreaterEqual(
            fit["lowest_above_tip_mm"], 0.9, "nothing is lifted to clear the tip: the reference clears it as specified"
        )
        self.assertEqual(inv["violations"], [])
        self.assertGreater(inv["metrics"]["overlap_mm3"], 5.0, "the fold used to give a negative overlap here")
        self.assertLess(inv["metrics"]["duct_mm3"], 5000)

    def test_duct_pushed_into_the_blower_is_a_clash(self):
        # the reference design with its entry plane 1.3 mm inside the blower's spout (what the frozen whole-path lift of the old builder did to c20x by accident): the fan housing overlaps (132 mm3 here). The fan housing was missing from the clash list, so this passed until 2026-11-10
        spec = params("v2_fs_t35_fl05")
        spec["name"] = "zz_clash"
        spec["entry"]["y"] += 1.3
        path = os.path.join(ROOT, "duct/params/zz_clash.json")
        with open(path, "w") as f:
            json.dump(spec, f)
        try:
            r = run_geometry("zz_clash")
            self.assertNotEqual(r.returncode, 0, "a duct that overlaps the blower housing must stop the run")
            self.assertIn("clash", r.stdout)
            fit = jload(D("zz_clash") + "/fit.json")
            self.assertIn("CLASH:fan_housing", fit["violations"])
            self.assertGreater(fit["overlaps_mm3"]["fan_housing"], 50.0)
            self.assertEqual(
                jload(D("zz_clash") + "/stage_fit.json")["status"],
                "reject",
                "the stage record carries the verdict (it used to say ok whatever the limits said)",
            )
        finally:
            os.remove(path)

    def test_design_under_the_tip_limit_is_stopped(self):
        r = run_geometry("v2_d0_flat")
        self.assertNotEqual(r.returncode, 0, "d0 sits 0.6 mm above the tip: under the 0.9 mm limit")
        self.assertIn("tip-clearance limit", r.stdout)
        self.assertIn("LOW", jload(D("v2_d0_flat") + "/fit.json")["violations"])
        r = run_geometry("v2_d0_flat", **OLD_TIP)
        self.assertEqual(r.returncode, 0, "leave the design directory as the other tests expect it")

    def test_loop_runs_through_the_fluid_build_up_to_the_solver(self):
        # everything except the solver, through the real script (covers the second half of quick_v2.sh that the geometry runs never reach: fluid STL, duct-volume guard, paths)
        r = subprocess.run(
            [os.path.join(ROOT, "duct/quick_v2.sh"), "v2_d0_flat", "0,1", "2"],
            env=dict(os.environ, SCENARIO="cone", STOP_BEFORE_SOLVER="1", **OLD_TIP),
            capture_output=True,
            text=True,
            cwd=ROOT,
        )
        self.assertEqual(r.returncode, 0, r.stdout[-500:] + r.stderr[-300:])
        self.assertIn("solver: skipped", r.stdout)
        self.assertNotIn("FAILED", r.stdout)
        d = D("v2_d0_flat")
        R = d + "/sim/cone12_t036"
        self.assertTrue(os.path.exists(R + "/fluid.log"))
        self.assertTrue(
            os.path.exists(R + "/fluid/fluid.stl"), "the fluid domain is in the run directory, not in openlb_case"
        )

    def test_a_base_grid_that_cannot_be_built_stops_the_run(self):
        # the cone base used to be built with its failure swallowed (stdout to /dev/null, no exit), and the run went on without it
        r = subprocess.run(
            [os.path.join(ROOT, "duct/quick_v2.sh"), "v2_d0_flat", "0,1", "2"],
            env=dict(
                os.environ,
                SCENARIO="cone",
                CONE_TAG="nosuchbase",
                BED_DROP="not-a-number",
                STOP_BEFORE_SOLVER="1",
                **OLD_TIP,
            ),
            capture_output=True,
            text=True,
            cwd=ROOT,
        )
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("FAILED at inputs", r.stdout)

    def test_fan_model_2_slab_covers_the_whole_spout_section(self):
        # the cells that carry the fan force are the fluid cells inside the box of inlet.txt: for model 2 they must be the whole spout section (about 510 mm2) and nothing outside the spout; model 1 left a 30 mm2 margin for backflow
        d = D("v2_d0_flat")
        if not os.path.exists(d + "/print.stl"):
            self.skipTest("run test_d0_geometry_pipeline_golden first")
        code = (
            "import sys, numpy as np, trimesh\nsys.path.insert(0, 'duct'); sys.path.insert(0, 'sim')\nfrom geom import invariants as I\n"
            "f = trimesh.load(sys.argv[1] + '/fluid.stl'); L = [l.split() for l in open(sys.argv[1] + '/inlet.txt')]; R = np.array(L[0], float).reshape(3, 3); t = np.array(L[1], float) * 1e3; inY, th, x0, x1, z0, z1 = [float(v) * 1e3 for v in L[2]]\n"
            "V = (np.asarray(f.vertices, float) - t) @ R; dx = 0.1; org = np.array([x0 - 2, inY - 1.0, z0 - 2]); shape = (int((x1 - x0 + 4) / dx), 10, int((z1 - z0 + 4) / dx)); m, _, _ = I.raster_occupied(V, np.asarray(f.faces), dx, org, shape)\n"
            "X = org[0] + (np.arange(shape[0]) + .5) * dx; Z = org[2] + (np.arange(shape[2]) + .5) * dx; box = ((X >= x0) & (X <= x1))[:, None] & ((Z >= z0) & (Z <= z1))[None, :]; a = m[:, 5, :]\n"
            "print('BOX %.1f FLUID_IN_BOX %.1f FLUID_NEAR %.1f' % (box.sum() * dx * dx, (a & box).sum() * dx * dx, a.sum() * dx * dx))\n"
        )
        res = {}
        for fm in ("1", "2"):
            out = os.path.join(os.environ.get("TMPDIR", "/tmp"), "t_fluid_fan%s" % fm)
            r = subprocess.run(
                [
                    LBM,
                    "-I",
                    os.path.join(ROOT, "openlb_case/stock_stl/build_fluid_stl.py"),
                    out,
                    "housing",
                    "stock_owner7_s0",
                ],
                env=dict(os.environ, SCENARIO="cone", DUCT_STL=d + "/print.stl", FAN_MODEL=fm),
                capture_output=True,
                text=True,
                cwd=ROOT,
            )
            self.assertEqual(r.returncode, 0, r.stderr[-300:])
            self.assertIn("fan model %s" % fm, r.stdout)
            r2 = subprocess.run([LBM, "-I", "-c", code, out], capture_output=True, text=True, cwd=ROOT)
            m = re.search(r"BOX ([\d.]+) FLUID_IN_BOX ([\d.]+) FLUID_NEAR ([\d.]+)", r2.stdout)
            self.assertTrue(m, r2.stdout[-200:] + r2.stderr[-400:])
            res[fm] = [float(v) for v in m.groups()]
        self.assertAlmostEqual(
            res["1"][1],
            27 * 17.6,
            delta=8,
            msg="model 1 drives 27 mm of the spout's width (the box is 18 mm high, the spout 17.6)",
        )
        self.assertAlmostEqual(
            res["2"][1],
            (18.8 + 10.1) * 17.6,
            delta=12,
            msg="model 2 drives the whole section: -18.8 to about 10.1 by 17.6 mm",
        )
        self.assertGreater(res["2"][1], res["1"][1] + 25, "model 1 left this margin undriven: the bypass")
        self.assertLess(res["2"][1], 530, "no fluid outside the spout may be driven")

    def test_fluid_domain_contains_the_whole_duct(self):
        # build the fluid-domain STL for c20x and require the duct volume in it to equal the fused part (the lost-duct incidents showed 101 / 731 / 4,826 mm3 of about 10,000)
        d = D("v2_cmb_c20x_ll")
        if not os.path.exists(d + "/print_mesh.npz"):
            self.skipTest("run test_fold_free_bezier3d_design_passes_all_invariants first")
        out = os.path.join(os.environ.get("TMPDIR", "/tmp"), "t_fluid_c20x")
        env = dict(os.environ, SCENARIO="cone", DUCT_STL=d + "/print.stl")
        r = subprocess.run(
            [
                LBM,
                "-I",
                os.path.join(ROOT, "openlb_case/stock_stl/build_fluid_stl.py"),
                out,
                "housing",
                "stock_owner7_s0",
            ],
            env=env,
            capture_output=True,
            text=True,
            cwd=ROOT,
        )
        self.assertEqual(r.returncode, 0, r.stderr[-300:])
        m = re.search(r"param_duct\s+.*volume (\d+) mm3", r.stdout)
        self.assertTrue(m, r.stdout[-300:])
        fused = jload(d + "/invariants.json")["metrics"]["print_mm3"]
        self.assertAlmostEqual(
            float(m.group(1)),
            fused,
            delta=0.01 * fused,
            msg="the duct in the fluid-domain build must be the whole fused part",
        )
        # independent check on the FINAL fluid geometry (not on the loader's own number): the fluid domain and the duct must not overlap. Run in the lbm venv, which has manifold3d.
        code = (
            "import sys, numpy as np, trimesh, manifold3d as m3\n"
            "f = trimesh.load(sys.argv[1]); z = np.load(sys.argv[2]); F = m3.Manifold(m3.Mesh(vert_properties=np.asarray(f.vertices, np.float32), tri_verts=np.asarray(f.faces, np.uint32)))\n"
            "D = m3.Manifold(m3.Mesh(vert_properties=z['v'].astype(np.float32), tri_verts=z['f'].astype(np.uint32)))\n"
            "print('FLUIDSTATUS', F.status().name, 'FLUIDVOL %.0f' % F.volume(), 'DUCTVOL %.0f' % D.volume(), 'OVERLAP %.0f' % (F ^ D).volume())\n"
        )
        r2 = subprocess.run(
            [LBM, "-I", "-c", code, os.path.join(out, "fluid.stl"), d + "/print_mesh.npz"],
            capture_output=True,
            text=True,
            cwd=ROOT,
        )
        m2 = re.search(r"FLUIDSTATUS (\w+) FLUIDVOL (\d+) DUCTVOL (\d+) OVERLAP (-?\d+)", r2.stdout)
        self.assertTrue(m2, r2.stdout[-300:] + r2.stderr[-300:])
        self.assertEqual(m2.group(1), "NoError")
        self.assertLess(
            abs(int(m2.group(4))),
            0.01 * int(m2.group(3)),
            "the fluid domain still contains %s mm3 of the duct: the duct is not solid in the geometry the solver would see"
            % m2.group(4),
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
