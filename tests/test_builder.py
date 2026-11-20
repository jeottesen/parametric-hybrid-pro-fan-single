"""Builder tests (needs cadquery, shapely: run under the herome venv). Would have caught: stale caches (id(P) keys), the folded bezier3d lofts, a builder that exits 0 without writing its parts (a swallowed line), wrong exit areas,
search-space designs that build into invalid outlines."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import copy
import math
import shutil

import numpy as np
from helpers import *


@need("cadquery", "shapely", "numpy")
class TestBuilder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import base_v2_cq as b
        import pro_like_cq as pl
        import search_space as SS
        from geom import invariants as I
        from geom import spec as S

        cls.b, cls.pl, cls.I, cls.S, cls.SS = b, pl, I, S, SS
        pin_stand_in_hot_end(
            b
        )  # the clearance numbers below are to the stand-in block, not to the real model (a third-party file)

    def vol(self, P):
        parts = self.b.build(P)
        return parts["outer"].val().Volume(), parts["air"].val().Volume()

    def test_flat_legacy_reproduces_d0_exactly(self):
        o, a = self.vol(params("v2_d0_flat"))
        R = self.pl.build(params("d0"))
        self.assertAlmostEqual(o, R["outer"].val().Volume(), delta=0.005 * o)
        self.assertAlmostEqual(a, R["air"].val().Volume(), delta=0.005 * a)
        self.assertAlmostEqual(o, 12197, delta=0.005 * 12197)
        self.assertAlmostEqual(a, 7939, delta=0.005 * 7939)  # golden

    def test_outer_wall_keys_do_not_move_the_air_passage(self):
        """Issue #5: a key of the spec's outer_wall object may change the outer shell but never the air shell, because the design id (and with it the stored airflow result) ignores it. Every key in the schema is tried with its
        sample value; the air shell vertices must be identical to the build without it. (No key exists yet: the test is the gate each one has to pass.)"""
        from geom.spec import OUTER_WALL_SAMPLES

        P = self.b.resolve_placement(params("v2_fs_t35_fl05"))
        reference = self.b.build(P)["air"].val().Volume()
        for key, sample in OUTER_WALL_SAMPLES.items():
            Q = copy.deepcopy(P)
            Q["outer_wall"] = {key: sample}
            self.assertEqual(self.b.build(Q)["air"].val().Volume(), reference, key)

    def test_reference_design_fl05_golden(self):
        """The reference design of the airflow work (v2_fs_t35_fl05), numbers taken from `mise run design` on 2026-11-16 with the layered builder (they moved from the 2026-11-14 values 9385 / 5626 / wall 1.176 / clearance 4.774 when the frames stopped reading the flange
        and the walls): a change to the builder that moves any of them has to say so (and the stored simulation of fl05 is then no longer of this geometry). Volumes from the CadQuery solids, exit area from the exit outline, the 3D wall from `wall_report`, the exit distance and block clearance from the placement solve."""
        from shapely.geometry import Polygon

        P = self.b.resolve_placement(params("v2_fs_t35_fl05"))
        o, a = self.vol(P)
        self.assertAlmostEqual(o, 9446.8, delta=0.002 * 9446.8)
        self.assertAlmostEqual(a, 5658.0, delta=0.002 * 5658.0)
        c, n, side, u, _ = self.b.frame_at(P, 1.0)
        exit_area = Polygon([((p - c) @ side, (p - c) @ u) for p in self.b.section_pts(P, 1.0)]).area
        self.assertAlmostEqual(exit_area, 54.58, delta=0.05)
        self.assertAlmostEqual(self.b.wall_report(P)["min"], 1.214, delta=0.01)
        self.assertAlmostEqual(P["exit"]["y"], 14.7695, delta=0.01)
        self.assertAlmostEqual(
            self.b.clearance_to_block(P), 4.589, delta=0.01
        )  # to the stand-in block at 270 degrees (8.030 to the GrabCAD block, whose long part sits further forward; 4.642 to the old stock block)

    def test_cache_isolation(self):
        P = params("v2_cmb_c20x")
        v0 = self.vol(P)[1]
        Q = copy.deepcopy(P)
        self.assertAlmostEqual(self.vol(Q)[1], v0, delta=1e-6, msg="identical content must give identical geometry")
        Q["exit"]["h"] += 0.8
        Q["exit"]["z_center"] += 0.4
        self.assertNotAlmostEqual(
            self.vol(Q)[1], v0, delta=20, msg="changing a parameter in a copy must change the geometry"
        )
        P["exit"]["h"] += 0.8
        P["exit"]["z_center"] += 0.4
        self.assertAlmostEqual(
            self.vol(P)[1],
            self.vol(Q)[1],
            delta=1e-6,
            msg="mutating the same dict in place must also invalidate cached frames",
        )

    def test_fold_free_designs(self):
        for n in ("v2_d0_flat", "v2_d0_b3d", "v2_cmb_c20x", "v2_cmb_c15", "v2_aim_a10t"):
            fv, fw, wo = self.I.fold_report(params(n))
            self.assertEqual(fv, [], "%s folds: %s" % (n, fv[:1]))

    def test_known_folded_designs_are_flagged(self):
        for n in ("v2_cmb_c30", "v2_geo_w55"):
            fv, fw, wo = self.I.fold_report(params(n))
            self.assertTrue(fv, "%s is a known fold and must be flagged" % n)

    def floor_and_roof(self, P):
        out = []
        for tt in np.linspace(0, 1, 21):
            c, n, side, u, (a, b) = self.b.frame_at(P, tt)
            w, h = self.b.size_at(P, tt, a, b)
            out.append((c + u * h / 2, c - u * h / 2, h))  # u points down: floor = centre + u h/2
        return out

    def test_floor_blend_zero_is_the_old_geometry_and_one_straightens_the_floor_without_touching_the_roof(self):
        P0 = self.b.resolve_placement(params("v2_cmb_c20x"))
        A = self.floor_and_roof(P0)
        Z = copy.deepcopy(P0)
        Z["path"]["floor_blend"] = 0.0
        self.assertEqual(
            max(float(np.abs(x[0] - y[0]).max()) for x, y in zip(A, self.floor_and_roof(Z))),
            0.0,
            "floor_blend 0 must reproduce every earlier design exactly",
        )
        F = copy.deepcopy(P0)
        F["path"]["floor_blend"] = 1.0
        B1 = self.floor_and_roof(F)

        def dev(R):
            fl = np.array([x[0][1:] for x in R])
            d = fl[-1] - fl[0]
            nr = np.array([-d[1], d[0]]) / np.linalg.norm(d)
            return float(np.abs((fl - fl[0]) @ nr).max())

        self.assertGreater(
            dev(A), 4.0, "the old floor bows down from the straight line between its end points (6 mm for c20x)"
        )
        self.assertLess(dev(B1), 2.0, "floor_blend 1 must bring the floor close to the straight line")
        self.assertAlmostEqual(
            B1[-1][2], P0["exit"]["h"], places=3, msg="the mouth height is exactly the specified one"
        )
        self.assertEqual(self.I.fold_report(F)[0], [], "a straight floor must not fold the loft")
        for x, y in zip(A[2:-2], B1[2:-2]):
            self.assertLessEqual(y[2], x[2] + 1e-9, "the cut only raises the floor: the passage never gets taller")

    def test_fold_predictor_is_sensitive_to_the_yaw_limit(self):
        P = params("v2_cmb_c20x")
        P["path"]["yaw_rate_k"] = 1.0  # no effective limit: the original bezier3d behaviour that folded the flange
        self.assertTrue(
            self.I.fold_report(P)[0],
            "removing the yaw-rate limit must bring the fold back (regression guard for the path layer)",
        )

    @unittest.skipUnless(
        os.path.exists(LBM), "needs the Python environment with the triangulation library (scripts/py)"
    )
    def test_direct_mesher_matches_cadquery(self):
        names = ["v2_d0_flat", "v2_cmb_c20x", "v2_d0_ears", "v2_cmb_c15", "v2_d0_gable"]
        code = "import sys, json, numpy as np; sys.path.insert(0, 'duct'); from geom import mesher as M\nout = {}\nfor n in sys.argv[1:]:\n    P = json.load(open('duct/params/%s.json' % n)); sh = M.shells(P); out[n] = {k: M.signed_volume(*sh[k]) for k in ('outer', 'air')}\nprint('MESHERJSON' + json.dumps(out))\n"
        r = subprocess.run([LBM, "-I", "-c", code] + names, capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stderr[-300:])
        mv = json.loads(r.stdout.split("MESHERJSON")[1])
        for n in names:
            cq = self.b.build(params(n))
            for k in ("outer", "air"):
                self.assertAlmostEqual(
                    mv[n][k],
                    cq[k].val().Volume(),
                    delta=0.003 * cq[k].val().Volume(),
                    msg="%s %s: direct mesher vs CadQuery volume" % (n, k),
                )

    def test_design_directory_follows_the_spec(self):
        from geom import paths as PA

        P = params("v2_cmb_c20x")
        a = PA.design_dir("v2_cmb_c20x", create=False, P=P)
        Q = copy.deepcopy(P)
        Q["wall"] += 0.1
        b = PA.design_dir("v2_cmb_c20x", create=False, P=Q)
        self.assertNotEqual(
            a, b, "a changed spec must get a new directory (so old results cannot mix with new geometry)"
        )
        R = copy.deepcopy(P)
        R["name"] = "renamed"
        self.assertEqual(
            a, PA.design_dir("renamed", create=False, P=R), "the directory is keyed by geometry, not by label"
        )

    def test_exit_placement_solver(self):
        P = params("v2_cmb_c20x")
        clearance_now = self.b.clearance_to_block(P)
        y0 = P["exit"].pop("y")
        P["name"] = "zz_place_test"
        P["exit"]["place"] = {"clearance_mm": clearance_now}
        Q = self.b.resolve_placement(P, cache=False)
        self.assertAlmostEqual(
            Q["exit"]["y"],
            y0,
            delta=0.05,
            msg="the clearance a design has at its exit distance gives that distance back",
        )
        self.assertAlmostEqual(self.b.clearance_to_block(Q), clearance_now, delta=0.02)
        ys = []
        for tg in (3.5, 4.5, 5.5):
            P["exit"]["place"]["clearance_mm"] = tg
            Q = self.b.resolve_placement(P, cache=False)
            ys.append(Q["exit"]["y"])
            self.assertAlmostEqual(self.b.clearance_to_block(Q), tg, delta=0.02)
        self.assertEqual(ys, sorted(ys), "a larger clearance target needs a larger exit distance")
        P["exit"]["place"] = {"clearance_mm": 9.9, "y_lo": 10.0, "y_hi": 12.0}
        with self.assertRaises(ValueError) as c:
            self.b.resolve_placement(P, cache=False)
        self.assertIn("PLACE_INFEASIBLE", str(c.exception))

    def test_placement_cache_is_used_and_keyed_by_the_spec(self):
        import shutil

        from geom import paths as PA

        P = params("v2_cmb_c20x")
        P.pop("exit")
        P = params("v2_cmb_c20x")
        P["exit"].pop("y")
        P["exit"]["place"] = {"clearance_mm": 4.2}
        P["name"] = "zz_cache_test"
        D = PA.design_dir("zz_cache_test", create=False, P=P)
        try:
            Q1 = self.b.resolve_placement(P)
            self.assertTrue(os.path.exists(os.path.join(D, "placement.json")))
            import time

            t0 = time.time()
            Q2 = self.b.resolve_placement(P)
            self.assertLess(time.time() - t0, 0.5, "second call must come from the cache")
            self.assertEqual(Q1["exit"]["y"], Q2["exit"]["y"])
            R = copy.deepcopy(P)
            R["exit"]["place"]["clearance_mm"] = 5.0
            self.assertNotEqual(
                PA.design_dir("zz_cache_test", create=False, P=R),
                D,
                "a different target is a different design directory (its own cache)",
            )
        finally:
            shutil.rmtree(D, ignore_errors=True)

    @local_input("data/e3d_v6_grabcad.step")  # compares the builder with the mesh check, both on the real block
    def test_clearance_estimate_matches_the_mesh_measurement(self):
        from geom import paths as PA

        self.b._cache.pop("block_points")
        self.addCleanup(pin_stand_in_hot_end, self.b)
        n = 0
        for name in ("v2_cmb_c20x", "v2_d0_flat", "v2_cmb_c15"):
            fj = os.path.join(PA.design_dir(name, create=False), "fit.json")
            if not os.path.exists(fj):
                continue
            with open(fj) as f:
                ref = json.load(f)["clearance_heater_block_mm"]
            self.assertAlmostEqual(
                self.b.clearance_to_block(params(name)),
                ref,
                delta=0.05,
                msg="%s: builder clearance vs check_duct on the mesh" % name,
            )
            n += 1
        if n == 0:
            self.skipTest("no design has been through the fit stage yet (run tests/test_pipeline.py first)")

    def test_gusset_profile_is_a_support_free_ramp(self):
        pin_mount_bed(self.b)

        P = params("v2_c20x_g50")
        ts, low, uh = self.b.gusset_profile(P)
        finite = low < 1e8
        self.assertTrue(finite.any(), "the gusset applies somewhere on this design")
        self.assertTrue(finite[0] and not finite[-1], "it covers the bend near the entry only")
        self.assertGreaterEqual(low[finite].min(), 0.0)
        self.assertAlmostEqual(low[finite].min(), 0.0, places=6)
        self.assertEqual(self.b.gusset_at(params("v2_cmb_c20x"), 0.1)[0], None, "no gusset parameter, no gusset")

    def test_3d_wall_report(self):
        w = self.b.wall_report(params("v2_cmb_c20x"))
        self.assertGreaterEqual(w["p1"], 0.8)
        self.assertGreaterEqual(w["min"], 0.5)
        w = self.b.wall_report(params("v2_geo_w55"))
        self.assertLess(
            w["min"], 0.5, "the folded w55 outer surface must show a very thin wall in 3D (the 2D check said 1.38 mm)"
        )
        w = self.b.wall_report(params("v2_d0_flat"))
        self.assertLess(w["min"], 1.2, "the legacy shear makes the true wall thinner than the 2D 1.2 mm")
        # the 2D check cannot see it: nominal wall 2.0 / floor lip 1.2 -> 3D minimum 0.38 mm (d0), recorded here as the reason this check exists

    def test_stations_arc_length_and_deduped_for_bezier3d(self):
        import numpy as np

        for n in ("v2_d0_b3d", "v2_cmb_c20x"):
            P = params(n)
            ts = self.b.station_ts(P)
            ts_, H, *_ = self.b._frames3d(P)
            L = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1))])
            s = np.interp(ts, ts_, L)
            self.assertEqual(ts[0], 0.0)
            self.assertEqual(ts[-1], 1.0)
            self.assertGreaterEqual(
                np.diff(s).min(), 0.55, "%s has near-duplicate stations (min gap %.2f mm)" % (n, np.diff(s).min())
            )
        P = params("v2_d0_flat")
        self.assertEqual(
            self.b.station_ts(P),
            sorted(
                set(np.linspace(0, 1, P["n_stations"]).tolist())
                | set(np.linspace(P["flange"]["hold"], P["flange"]["end"], 2).tolist())
            ),
            "legacy stations are frozen",
        )

    def test_builder_main_writes_its_parts(self):
        name = "zz_test_tmp"
        P = params("v2_d0_flat")
        P["name"] = name
        P["wall"] = 2.013
        pj = os.path.join(ROOT, "duct/params/%s.json" % name)
        from geom import paths as PA

        ddir = PA.design_dir(name, create=False, P=P)
        out = os.path.join(ddir, "parts")
        json.dump(P, open(pj, "w"))
        try:
            r = subprocess.run(
                [HERO, "-I", os.path.join(ROOT, "duct/base_v2_cq.py"), pj], capture_output=True, text=True
            )
            self.assertEqual(r.returncode, 0, r.stderr[-300:])
            for f in ("outer.stl", "air.stl", "assembly_frame"):
                self.assertTrue(os.path.exists(os.path.join(out, f)), "builder exited 0 but did not write %s" % f)
            self.assertGreater(os.path.getsize(os.path.join(out, "outer.stl")), 10000)
        finally:
            os.path.exists(pj) and os.remove(pj)
            shutil.rmtree(ddir, ignore_errors=True)

    def test_builder_rejects_stale_name(self):
        name = "zz_test_stale"
        P = params("v2_d0_flat")
        P["name"] = "not_" + name
        pj = os.path.join(ROOT, "duct/params/%s.json" % name)
        json.dump(P, open(pj, "w"))
        try:
            r = subprocess.run(
                [HERO, "-I", os.path.join(ROOT, "duct/base_v2_cq.py"), pj], capture_output=True, text=True
            )
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("NAME_MISMATCH", r.stderr)
        finally:
            os.remove(pj)

    def test_outline_areas(self):
        from shapely.geometry import Polygon

        def area(P, t, grow=False):
            c, n, side, u, _ = self.b.frame_at(P, t)
            pts = self.b.section_pts(P, t, grow)
            return Polygon([((p - c) @ side, (p - c) @ u) for p in pts]).area

        P = params("v2_d0_flat")
        w, h = P["exit"]["w"], P["exit"]["h"]
        self.assertAlmostEqual(area(P, 1.0), w * h, delta=0.005 * w * h, msg="a rectangular exit is w x h")
        Q = copy.deepcopy(P)
        Q["section"] = {"n": 2.0, "roof": {"style": "flat"}}
        self.assertAlmostEqual(
            area(Q, 1.0), math.pi * w * h / 4, delta=0.01 * w * h, msg="n = 2 is an ellipse of area pi a b"
        )
        Q["section"]["n"] = 4.0
        self.assertLess(area(Q, 1.0), w * h)
        self.assertGreater(area(Q, 1.0), math.pi * w * h / 4)

    def test_sampled_designs_build_or_are_rejected_with_a_reason(self):
        from shapely.geometry import Polygon

        for seed in FOLDED_SEEDS:
            P = self.b.resolve_placement(self.SS.sample_spec("zt%d" % seed, self.SS.RandomSampler(seed)))
            self.assertTrue(self.I.fold_report(P)[0], "seed %d is a known fold and must be flagged" % seed)
        for seed in FOLD_FREE_SEEDS:
            P = self.b.resolve_placement(self.SS.sample_spec("zt%d" % seed, self.SS.RandomSampler(seed)))
            fv, fw, wo = self.I.fold_report(P)
            self.assertEqual(
                fv, [], "seed %d was fold-free in the census (re-run it if the path layer or the space changed)" % seed
            )
            for t in (0.0, 0.2, 0.5, 0.8, 1.0):
                c, n, side, u, _ = self.b.frame_at(P, t)
                A = Polygon([((p - c) @ side, (p - c) @ u) for p in self.b.section_pts(P, t)])
                O = Polygon([((p - c) @ side, (p - c) @ u) for p in self.b.section_pts(P, t, True)])
                self.assertTrue(A.is_valid and O.is_valid, "invalid outline (seed %d t %.1f)" % (seed, t))
                self.assertTrue(O.buffer(1e-6).contains(A), "air leaves the outer outline (seed %d t %.1f)" % (seed, t))

    def test_fold_free_samples_build_valid_solids(self):
        for seed in FOLD_FREE_SEEDS[:2]:
            parts = self.b.build(
                self.b.resolve_placement(self.SS.sample_spec("zb%d" % seed, self.SS.RandomSampler(seed)))
            )
            for k in ("outer", "air"):
                self.assertTrue(
                    parts[k].val().isValid() and parts[k].val().Volume() > 0, "%s invalid for seed %d" % (k, seed)
                )


@need("numpy", "scipy")
class TestNothingMovesThePath(unittest.TestCase):
    """external review 2026-11-10: the tip-clearance lift moved the whole duct (entry and mouth included) by up to 1.5 mm in three of five designs. Since the layered builder (2026-11-16) nothing corrects a clearance: the entry and the mouth are where the spec puts them, and a design
    that comes too close to the tip is rejected by the fit stage instead of being moved"""

    @classmethod
    def setUpClass(cls):
        import base_v2_cq as b

        cls.b = b

    def lowest(self, P):
        out = 1e9
        for t in np.linspace(0, 1, 60):
            out = min(out, float(np.array(self.b.section_pts(P, t, grow=True))[:, 2].min()))
        return out

    def test_the_entry_and_the_mouth_are_where_the_spec_puts_them(self):
        from geom import duct3d as D3

        for n in ("v2_fs_t35_fl05", "v2_cmb_c20x_ll", "v2_s1_t56", "v2_s1_t33"):
            P = self.b.resolve_placement(params(n))
            placed = D3.assert_built(P)
            self.assertLess(placed["entry_offset_mm"], 1e-6, "%s: the built entry section is the spec's entry" % n)
            self.assertLess(placed["mouth_offset_mm"], 1e-6, "%s: the built mouth centre is the spec's exit" % n)

    def test_a_design_too_close_to_the_tip_is_not_moved_to_clear_it(self):
        """t33's outer shell came 1.4 mm under its limit when the old builder lifted the whole path; now it is built as specified and the clearance is the fit stage's to judge"""
        P = self.b.resolve_placement(params("v2_s1_t33"))
        self.assertLess(self.lowest(P) - self.b.NOZ[2], P["z_min_above_tip"] - 0.2)


@need("numpy", "scipy")
class TestFeasible(unittest.TestCase):
    """duct3d.feasible: the check stage's rules without building solids (the search archive and the repair use it)"""

    @classmethod
    def setUpClass(cls):
        from geom import duct3d as D3

        cls.D3 = D3

    def test_new_candidates_pass_every_rule(self):
        for n in ("v2_h05", "v2_h13"):
            f, num = self.D3.feasible(params(n))
            self.assertEqual(f, [], n)
            self.assertEqual(self.D3.unsupported(params(n)), [])
            self.assertEqual(self.D3.entry_vs_blower(params(n)), 0.0)

    def test_each_rule_catches_its_case(self):
        # designs found fold-free in the first census that the check stage then rejected for the other rules (2026-11-10)
        self.assertEqual(self.D3.feasible(params("v2_an_2112"))[0], ["INNER"], "passage under 3 mm")
        self.assertIn("WALL", self.D3.feasible(params("v2_an_2016"))[0])
        import search_space as SS

        P = SS.sample_spec("zf", SS.RandomSampler(1000))
        f, num = self.D3.feasible(P)
        self.assertEqual(f, ["FOLD"])
        self.assertLess(num["fold_worst_mm"], 0)

    def test_feasible_agrees_with_the_check_stage(self):
        # the cheap proxies must not accept what the check stage rejects: an_2006 and an_2247 passed the whole stage, the other seven of the first nine did not
        for n in (
            "v2_an_2006",
            "v2_an_2247",
            "v2_an_2299",
        ):  # an_2299 needed a mouth lift of the old builder; nothing lifts now
            self.assertEqual(self.D3.feasible(params(n))[0], [], n)
        for n in ("v2_an_2016", "v2_an_2112"):
            self.assertNotEqual(self.D3.feasible(params(n))[0], [], n)

    def test_archive_entries_are_still_feasible(self):
        import json
        import random

        import search_space as SS

        A = json.load(open(os.path.join(ROOT, "duct/feasible_archive.json")))
        self.assertGreater(len(A), 1000)
        for a in random.Random(3).sample(A, 6):
            self.assertEqual(
                self.D3.feasible(SS.build_spec("fa", a["v"], a["c"]))[0],
                [],
                "the archive is stale: re-make it with duct/feasible_archive.py after a builder or space change",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
