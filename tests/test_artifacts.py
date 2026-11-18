"""Artifact layout and clean-up tests (stdlib only; run under scripts/py). Would have caught: a clean-up pattern that also matched the current designs' grids (2026-11-08), a trial that shares a design directory with a reference design deleting its grids, results read from the wrong fidelity.
Works on a temporary directory; the real duct/out is only read."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *  # noqa: E402  (must come before the repo imports below)
import json
import shutil
import tempfile
import time

import artifacts as AR
from geom import paths as PA


def touch(p, n=10):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(b"x" * n)


class TestPruneBin(unittest.TestCase):
    """prune-bin lists only store entries (16 hex characters) unused for the given days, and never anything else in bin/"""

    def test_only_old_store_entries(self):
        root = tempfile.mkdtemp()
        try:
            old, fresh, other = "0123456789abcdef", "fedcba9876543210", "notes"
            for name in (old, fresh, other):
                touch(os.path.join(root, "bin", name, "stock_fan"), 100)
            long_ago = time.time() - 40 * 86400
            for name in (old, other):
                os.utime(os.path.join(root, "bin", name), (long_ago, long_ago))
            stale = AR.stale_binaries(root, 30)
            self.assertEqual([os.path.basename(p) for p, _ in stale], [old])
            self.assertEqual(stale[0][1], 100)
            self.assertEqual(AR.stale_binaries(os.path.join(root, "nothing"), 30), [])
        finally:
            shutil.rmtree(root)


class TestArtifacts(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp()
        self.R = os.path.join(self.t, "sim/cone12_t036")
        for f in (
            "res.json",
            "res.metrics_v2.json",
            "res.png",
            "run.json",
            "fluid.log",
            "solver/status.txt",
            "solver/fan_state.txt",
            "res.npz",
            "res_res.npz",
            "fluid/fluid.stl",
            "solver/tmp/vtk0.vtk",
            "solver/stock_fan",
        ):
            touch(os.path.join(self.R, f))
        for f in ("spec.json", "invariants.json", "bool.log", "print.stl", "print_mesh.npz", "parts/air.stl"):
            touch(os.path.join(self.t, f))

    def tearDown(self):
        shutil.rmtree(self.t, ignore_errors=True)

    def test_classes(self):
        c = {
            r: AR.classify(r, AR.RUN_RULES)
            for r in (
                "res.metrics_v2.json",
                "res.json",
                "res.png",
                "run.json",
                "solver/fan_state.txt",
                "res_res.npz",
                "res.npz",
                "fluid/fluid.stl",
                "solver/tmp/vtk0.vtk",
                "solver/stock_fan",
                "unknown.bin",
            )
        }
        self.assertEqual(
            {k for k, v in c.items() if v == "keep"},
            {"res.metrics_v2.json", "res.json", "res.png", "run.json", "solver/fan_state.txt", "unknown.bin"},
            "results and the record are kept; an unknown file is kept",
        )
        self.assertEqual(
            {k for k, v in c.items() if v == "scratch"}, {"fluid/fluid.stl", "solver/tmp/vtk0.vtk", "solver/stock_fan"}
        )
        self.assertEqual({k for k, v in c.items() if v == "regenerable"}, {"res_res.npz", "res.npz"})
        for r, cls in (
            ("spec.json", "keep"),
            ("invariants.json", "keep"),
            ("bool.log", "keep"),
            ("print.stl", "regenerable"),
            ("print_mesh.npz", "regenerable"),
            ("parts/air.stl", "regenerable"),
        ):
            self.assertEqual(AR.classify(r, AR.DESIGN_RULES), cls, r)

    def test_scratch_only_delete_keeps_grids_and_results(self):
        AR._delete(self.t, ("scratch",), True)
        for f in ("res.metrics_v2.json", "res_res.npz", "res.npz", "solver/status.txt"):
            self.assertTrue(os.path.exists(os.path.join(self.R, f)), f)
        for f in ("fluid", "solver/tmp", "solver/stock_fan"):
            self.assertFalse(os.path.exists(os.path.join(self.R, f)), f)
        self.assertTrue(os.path.exists(os.path.join(self.t, "print.stl")), "a scratch-only prune must not touch meshes")

    def test_full_prune_never_removes_a_result(self):
        AR._delete(self.t, ("scratch", "regenerable"), True)
        for f in ("res.metrics_v2.json", "res.json", "res.png", "run.json", "solver/fan_state.txt"):
            self.assertTrue(os.path.exists(os.path.join(self.R, f)), f)
        for f in ("spec.json", "invariants.json", "bool.log"):
            self.assertTrue(os.path.exists(os.path.join(self.t, f)), f)
        for f in ("res_res.npz", "res.npz"):
            self.assertFalse(os.path.exists(os.path.join(self.R, f)), f)
        self.assertFalse(os.path.exists(os.path.join(self.t, "print_mesh.npz")))

    def test_dry_run_deletes_nothing_and_counts_the_bytes(self):
        n = AR._delete(self.t, ("scratch", "regenerable"), False)
        self.assertGreater(n, 0)
        self.assertTrue(
            os.path.exists(os.path.join(self.R, "res_res.npz"))
            and os.path.exists(os.path.join(self.R, "fluid/fluid.stl"))
        )

    def test_slice_results_are_kept_and_gcode_is_regenerable(self):
        S = os.path.join(self.t, "slice/ear_axis")
        for f in ("result.json", "orca.log", "process.json", "plate_1.gcode", "part.stl"):
            touch(os.path.join(S, f))
        self.assertEqual(
            {
                f: AR.classify(f, AR.SLICE_RULES)
                for f in ("result.json", "orca.log", "process.json", "plate_1.gcode", "part.stl")
            },
            {
                "result.json": "keep",
                "orca.log": "keep",
                "process.json": "keep",
                "plate_1.gcode": "regenerable",
                "part.stl": "regenerable",
            },
        )
        AR._delete(self.t, ("scratch", "regenerable"), True)
        self.assertTrue(os.path.exists(S + "/result.json") and os.path.exists(S + "/orca.log"))
        self.assertFalse(os.path.exists(S + "/plate_1.gcode"))
        self.assertFalse(os.path.exists(S + "/part.stl"))
        self.assertTrue(
            os.path.exists(os.path.join(self.R, "res.metrics_v2.json")),
            "a slice clean-up must not reach into the run directories' results",
        )

    def test_slice_directory_is_inside_the_design_directory(self):
        self.assertEqual(PA.slice_dir("v2_cmb_c20x"), os.path.join(PA.design_dir("v2_cmb_c20x", create=False), "slice"))

    def test_fidelity_and_run_directory_names(self):
        self.assertEqual(PA.fidelity(0.036), "t036")
        self.assertEqual(PA.fidelity(0.06), "t060")
        self.assertEqual(PA.scen_key("flat", "cone12"), "flat")
        self.assertEqual(PA.scen_key("cone", "spire12"), "spire12")
        a = PA.run_dir("v2_cmb_c20x", "cone", 0.036)
        b = PA.run_dir("v2_cmb_c20x", "cone", 0.06)
        self.assertNotEqual(
            a, b, "two fidelities of one design must not share a directory (the old layout overwrote the 0.06 s run)"
        )
        self.assertEqual(os.path.dirname(os.path.dirname(a)), PA.design_dir("v2_cmb_c20x", create=False))

    def test_the_grabcad_hot_end_has_its_own_run_directory(self):
        previous = os.environ.get("HOT_END")
        os.environ["HOT_END"] = "grabcad"
        try:
            self.assertEqual(PA.scen_key("cone", "cone12", fan=2, platform="cpu"), "cone12_f2_hg")
        finally:
            if previous is None:
                del os.environ["HOT_END"]
            else:
                os.environ["HOT_END"] = previous
        self.assertEqual(PA.scen_key("cone", "cone12", fan=2, platform="cpu"), "cone12_f2")

    def test_slot_travel_has_its_own_run_directory(self):
        base = PA.run_dir("v2_cmb_c20x", "cone", 0.036)
        self.assertTrue(base.endswith("cone12_t036"), "slot 0 keeps the old names")
        self.assertEqual(PA.scen_key("cone", "cone12", 4), "cone12_s4")
        self.assertEqual(PA.scen_key("flat", None, 2.5), "flat_s2.5")
        self.assertEqual(PA.scen_key("flat", None, 0), "flat")
        old = os.environ.get("SLOT_MM")
        os.environ["SLOT_MM"] = "4"
        try:
            self.assertTrue(
                PA.run_dir("v2_cmb_c20x", "cone", 0.036).endswith("cone12_s4_t036"),
                "a run at another mount height must never overwrite the slot 0 run",
            )
        finally:
            os.environ.pop("SLOT_MM") if old is None else os.environ.__setitem__("SLOT_MM", old)

    def test_grid_spacing_has_its_own_run_directory(self):
        self.assertEqual(PA.scen_key("cone", "cone12", 0, 0.5), "cone12", "0.5 mm keeps the old names")
        self.assertEqual(PA.scen_key("cone", "cone12", 0, 0.3), "cone12_d0.3")
        self.assertEqual(PA.scen_key("flat", None, 2, 0.3), "flat_s2_d0.3")
        old = os.environ.get("DX")
        os.environ["DX"] = "0.3"
        try:
            self.assertTrue(
                PA.run_dir("v2_cmb_c20x", "cone", 0.06).endswith("cone12_d0.3_t060"),
                "a fine-grid run must never overwrite the 0.5 mm run of the same design",
            )
        finally:
            os.environ.pop("DX") if old is None else os.environ.__setitem__("DX", old)

    def test_cropped_run_directory_carries_the_inlet_grid(self):
        env = {k: os.environ.get(k) for k in ("CROP_TAG", "FULL_DX", "DX")}
        try:
            os.environ.pop("CROP_TAG", None)
            os.environ["FULL_DX"] = "0.3"
            self.assertEqual(
                PA.scen_key("cone", "cone12", 0, 0.25), "cone12_d0.25", "FULL_DX means nothing for a full run"
            )
            os.environ["CROP_TAG"] = "wxyz"
            self.assertEqual(PA.scen_key("cone", "cone12", 0, 0.25), "cone12_d0.25_cwxyz_i0.3")
            a = PA.run_dir("v2_cmb_c20x", "cone", 0.06)
            os.environ["FULL_DX"] = "0.5"
            self.assertEqual(
                PA.scen_key("cone", "cone12", 0, 0.25), "cone12_d0.25_cwxyz", "a 0.5 mm inlet keeps the old names"
            )
            b = PA.run_dir("v2_cmb_c20x", "cone", 0.06)
            self.assertNotEqual(
                a,
                b,
                "two crops that differ only in the inlet's source grid must not share a directory (the planned fl05 re-run would have replaced the baseline)",
            )
            os.environ.pop("FULL_DX")
            self.assertEqual(PA.scen_key("cone", "cone12", 0, 0.25), "cone12_d0.25_cwxyz")
        finally:
            for k, v in env.items():
                os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)

    def test_run_directory_refuses_another_viscosity_or_inlet(self):
        d = tempfile.mkdtemp()
        self.assertIsNone(PA.same_run(d, 3e-4), "an empty directory takes any run")
        with open(os.path.join(d, "res.metrics_v2.json"), "w") as f:
            json.dump({"run": {"dx": 0.25, "nu": 1.5e-4, "inlet_dx": 0.3, "precision": "double"}}, f)
        self.assertIsNone(PA.same_run(d, "1.5e-4", "0.3"))
        self.assertIn("viscosity", PA.same_run(d, 3e-4, 0.3))
        self.assertIn("inlet", PA.same_run(d, 1.5e-4, 0.5))
        os.rename(os.path.join(d, "res.metrics_v2.json"), os.path.join(d, "prev.res.metrics_v2.json"))
        self.assertIn("viscosity", PA.same_run(d, 3e-4), "the result moved aside by a re-run still counts")
        with open(os.path.join(d, "res.metrics_v2.json"), "w") as f:
            json.dump({"design_id": "x"}, f)
        self.assertIn(
            "did not record its precision", PA.same_run(d, 3e-4), "a result from an older build is not let through"
        )

    def test_precision_is_part_of_what_a_run_may_overwrite(self):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "res.metrics_v2.json"), "w") as f:
            json.dump({"run": {"nu": 3e-4, "fan_model": 2, "precision": "float"}}, f)
        old = os.environ.get("SOLVER_PRECISION")
        try:
            os.environ.pop("SOLVER_PRECISION", None)
            self.assertEqual(PA.solver_precision(), "double", "double is the default")
            self.assertIn(
                "float precision",
                PA.same_run(d, 3e-4, fan_model=2),
                "a float result is not overwritten by a default (double) run",
            )
            os.environ["SOLVER_PRECISION"] = "float"
            self.assertIsNone(PA.same_run(d, 3e-4, fan_model=2), "the same precision may write")
            with self.assertRaises(ValueError):
                PA.solver_precision("half")
        finally:
            os.environ.pop("SOLVER_PRECISION", None) if old is None else os.environ.__setitem__("SOLVER_PRECISION", old)

    def test_fan_model_has_its_own_run_directory(self):
        self.assertEqual(
            PA.scen_key("cone", "cone12", 0, 0.5, fan=1), "cone12", "fan model 1 keeps the names of every stored result"
        )
        self.assertEqual(PA.scen_key("cone", "cone12", 0, 0.25, fan=2), "cone12_d0.25_f2")
        self.assertEqual(PA.scen_key("flat", None, 2, 0.5, fan=2), "flat_s2_f2")
        old = os.environ.get("FAN_MODEL")
        try:
            os.environ["FAN_MODEL"] = "2"
            a = PA.run_dir("v2_cmb_c20x", "cone", 0.06)
            os.environ["FAN_MODEL"] = "1"
            b = PA.run_dir("v2_cmb_c20x", "cone", 0.06)
            self.assertTrue(
                a.endswith("cone12_f2_t060") and b.endswith("cone12_t060"),
                "a run with the slab over the whole spout must never land on a result made with the 27 x 18 mm slab",
            )
            os.environ.pop("FAN_MODEL")
            self.assertTrue(
                PA.run_dir("v2_cmb_c20x", "cone", 0.06).endswith("cone12_f2_t060"), "the default is fan model 2"
            )
            d = tempfile.mkdtemp()
            with open(os.path.join(d, "res.metrics_v2.json"), "w") as f:
                json.dump({"run": {"nu": 3e-4, "precision": "double"}}, f)
            self.assertIn("fan model", PA.same_run(d, 3e-4), "a result without a recorded model is model 1")
            self.assertIsNone(PA.same_run(d, 3e-4, fan_model=1))
        finally:
            os.environ.pop("FAN_MODEL", None) if old is None else os.environ.__setitem__("FAN_MODEL", old)

    def test_gpu_run_has_its_own_run_directory_and_is_not_mixed_with_cpu_results(self):
        env = {k: os.environ.get(k) for k in ("SOLVER_PLATFORM", "GPU", "FAN_MODEL", "CROP_TAG")}
        try:
            for k in ("SOLVER_PLATFORM", "GPU", "CROP_TAG"):
                os.environ.pop(k, None)
            os.environ["FAN_MODEL"] = "1"
            self.assertEqual(PA.scen_key("cone", "cone12"), "cone12", "CPU keeps the names of every stored result")
            self.assertEqual(PA.scen_key("cone", "cone12", platform="gpu"), "cone12_gpu")
            self.assertEqual(PA.scen_key("cone", "cone12", 0, 0.25, fan=2, platform="gpu"), "cone12_d0.25_f2_gpu")
            os.environ["GPU"] = "1"
            self.assertEqual(PA.solver_platform(), "gpu", "GPU=1 is the switch of quick_v2.sh and run_crop.sh")
            self.assertTrue(PA.run_dir("v2_cmb_c20x", "cone", 0.06).endswith("cone12_gpu_t060"))
            os.environ["SOLVER_PLATFORM"] = "cpu"
            self.assertEqual(PA.solver_platform(), "cpu", "an explicit platform wins over GPU")
            os.environ["SOLVER_PLATFORM"] = "tpu"
            self.assertRaises(ValueError, PA.solver_platform)
            d = tempfile.mkdtemp()
            with open(os.path.join(d, "res.metrics_v2.json"), "w") as f:
                json.dump({"run": {"nu": 3e-4, "fan_model": 1, "precision": "double"}}, f)
            self.assertIn(
                "CPU", PA.same_run(d, 3e-4, fan_model=1, platform="gpu"), "a result without a platform is CPU"
            )
            self.assertIsNone(PA.same_run(d, 3e-4, fan_model=1, platform="cpu"))
            with open(os.path.join(d, "res.metrics_v2.json"), "w") as f:
                json.dump({"run": {"nu": 3e-4, "fan_model": 1, "platform": "gpu", "precision": "double"}}, f)
            self.assertIn("GPU", PA.same_run(d, 3e-4, fan_model=1, platform="cpu"))
            self.assertIsNone(PA.same_run(d, 3e-4, fan_model=1, platform="gpu"))
        finally:
            for k, v in env.items():
                os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)

    def test_gpu_solver_files_are_scratch(self):
        for f in ("solver/libolbcuda.so", "solver/stock_crop", "solver/stock_fan"):
            self.assertEqual(AR.classify(f, AR.RUN_RULES), "scratch", f)

    def test_fan_slab_boxes(self):
        import designs as DS

        (x0, x1), (z0, z1) = DS.fan_slab(1)
        self.assertEqual(((x0, x1), (z0, z1)), ((-18.5, 8.5), (1.0, 19.0)), "model 1 is frozen: the stored results")
        (x0, x1), (z0, z1) = DS.fan_slab(2)
        self.assertLess(x0, DS.SPOUT_X_LO)
        self.assertGreater(x0, DS.SPOUT_X_LO - DS.SPOUT_WALL, "the box ends inside the -x wall")
        self.assertLess(z0, DS.SPOUT_Z[0])
        self.assertGreater(z1, DS.SPOUT_Z[1])
        self.assertGreater(z0, 0.03)
        self.assertLess(z1, 19.98)
        for y in (-17.3, -18.3):
            self.assertTrue(
                DS.spout_x_hi(y) < x1 < DS.spout_x_hi(y) + 1.5,
                "at y %.1f the box must end inside the slanted +x wall (inside face %.2f, 1.5 mm thick)"
                % (y, DS.spout_x_hi(y)),
            )
        e = DS.duct_entry()
        self.assertEqual(e["y"], -20.5)
        self.assertEqual(e["z"], [1.2, 18.8])
        self.assertAlmostEqual(e["x"][1], 8.47, delta=0.03)


class TestArtifactRoot(unittest.TestCase):
    """Where results live: one folder shared by every worktree, outside the working tree. Would have caught: results copied between worktrees, tests overwriting real runs."""

    def setUp(self):
        self.t = tempfile.mkdtemp()
        from geom import artroot

        self.artroot = artroot

    def tearDown(self):
        shutil.rmtree(self.t, ignore_errors=True)

    def worktree(self, name):
        common = os.path.join(self.t, "repo", ".git")
        gitdir = os.path.join(common, "worktrees", name)
        os.makedirs(gitdir, exist_ok=True)
        with open(os.path.join(gitdir, "commondir"), "w") as f:
            f.write("../..\n")
        root = os.path.join(self.t, "worktrees", name)
        os.makedirs(root, exist_ok=True)
        with open(os.path.join(root, ".git"), "w") as f:
            f.write("gitdir: %s\n" % gitdir)
        return root, common

    def test_plain_repository_uses_its_git_folder(self):
        root = os.path.join(self.t, "plain")
        os.makedirs(os.path.join(root, ".git"))
        self.assertEqual(self.artroot.default_root(root), os.path.join(root, ".git", "artifacts"))

    def test_every_worktree_shares_one_root(self):
        a, common = self.worktree("a")
        b, _ = self.worktree("b")
        self.assertEqual(self.artroot.default_root(a), self.artroot.default_root(b))
        self.assertEqual(self.artroot.default_root(a), os.path.join(common, "artifacts"))

    def test_without_git_the_root_is_beside_the_code(self):
        root = os.path.join(self.t, "tarball")
        os.makedirs(root)
        self.assertEqual(self.artroot.default_root(root), os.path.join(root, ".artifacts"))

    def test_the_tests_run_in_their_own_root(self):
        self.assertTrue(PA.OUT.endswith(os.path.join("artifacts", "tests")), PA.OUT)


if __name__ == "__main__":
    unittest.main()
