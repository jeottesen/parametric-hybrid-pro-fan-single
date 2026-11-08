"""Builder tests (needs cadquery, shapely: run under the herome venv). Would have caught: stale caches (id(P) keys), the folded bezier3d lofts, a builder that exits 0 without writing its parts (a swallowed line), wrong exit areas,
search-space designs that build into invalid outlines."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *
import copy, math, shutil
@need("cadquery", "shapely", "numpy")
class TestBuilder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import base_v2_cq as b, pro_like_cq as pl; from geom import invariants as I, spec as S; import search_space as SS
        cls.b, cls.pl, cls.I, cls.S, cls.SS = b, pl, I, S, SS
    def vol(self, P): parts = self.b.build(P); return parts["outer"].val().Volume(), parts["air"].val().Volume()
    def test_flat_legacy_reproduces_d0_exactly(self):
        o, a = self.vol(params("v2_d0_flat")); R = self.pl.build(params("d0"))
        self.assertAlmostEqual(o, R["outer"].val().Volume(), delta=0.005 * o); self.assertAlmostEqual(a, R["air"].val().Volume(), delta=0.005 * a)
        self.assertAlmostEqual(o, 12197, delta=0.005 * 12197); self.assertAlmostEqual(a, 7939, delta=0.005 * 7939)         # golden
    def test_cache_isolation(self):
        P = params("v2_cmb_c20x"); v0 = self.vol(P)[1]; Q = copy.deepcopy(P); self.assertAlmostEqual(self.vol(Q)[1], v0, delta=1e-6, msg="identical content must give identical geometry")
        Q["exit"]["h"] += 0.8; Q["exit"]["z_center"] += 0.4; self.assertNotAlmostEqual(self.vol(Q)[1], v0, delta=20, msg="changing a parameter in a copy must change the geometry")
        P["exit"]["h"] += 0.8; P["exit"]["z_center"] += 0.4; self.assertAlmostEqual(self.vol(P)[1], self.vol(Q)[1], delta=1e-6, msg="mutating the same dict in place must also invalidate cached frames")
    def test_fold_free_designs(self):
        for n in ("v2_d0_flat", "v2_d0_b3d", "v2_cmb_c20x", "v2_cmb_c15", "v2_aim_a10t"):
            fv, fw, wo = self.I.fold_report(params(n)); self.assertEqual(fv, [], "%s folds: %s" % (n, fv[:1]))
    def test_known_folded_designs_are_flagged(self):
        for n in ("v2_cmb_c30", "v2_geo_w55"):
            fv, fw, wo = self.I.fold_report(params(n)); self.assertTrue(fv, "%s is a known fold and must be flagged" % n)
    def test_fold_predictor_is_sensitive_to_the_yaw_limit(self):
        P = params("v2_cmb_c20x"); P["path"]["yaw_rate_k"] = 1.0                                       # no effective limit: the original bezier3d behaviour that folded the flange
        self.assertTrue(self.I.fold_report(P)[0], "removing the yaw-rate limit must bring the fold back (regression guard for the path layer)")
    def test_direct_mesher_matches_cadquery(self):
        from geom import mesher as M
        for n in ("v2_d0_flat", "v2_cmb_c20x", "v2_d0_ears", "v2_cmb_c15", "v2_d0_gable"):
            P = params(n); sh = M.shells(P); cq = self.b.build(P)
            for k in ("outer", "air"): self.assertAlmostEqual(M.signed_volume(*sh[k]), cq[k].val().Volume(), delta=0.003 * cq[k].val().Volume(), msg="%s %s: direct mesher vs CadQuery volume" % (n, k))
    def test_design_directory_follows_the_spec(self):
        from geom import paths as PA
        P = params("v2_cmb_c20x"); a = PA.design_dir("v2_cmb_c20x", create=False, P=P); Q = copy.deepcopy(P); Q["wall"] += 0.1; b = PA.design_dir("v2_cmb_c20x", create=False, P=Q)
        self.assertNotEqual(a, b, "a changed spec must get a new directory (so old results cannot mix with new geometry)"); R = copy.deepcopy(P); R["name"] = "renamed"; self.assertEqual(a, PA.design_dir("renamed", create=False, P=R), "the directory is keyed by geometry, not by label")
    def test_3d_wall_report(self):
        w = self.b.wall_report(params("v2_cmb_c20x")); self.assertGreaterEqual(w["p1"], 0.8); self.assertGreaterEqual(w["min"], 0.5)
        w = self.b.wall_report(params("v2_geo_w55")); self.assertLess(w["min"], 0.5, "the folded w55 outer surface must show a very thin wall in 3D (the 2D check said 1.38 mm)")
        w = self.b.wall_report(params("v2_d0_flat")); self.assertLess(w["min"], 1.2, "the legacy shear makes the true wall thinner than the 2D 1.2 mm")
        # the 2D check cannot see it: nominal wall 2.0 / floor lip 1.2 -> 3D minimum 0.38 mm (d0), recorded here as the reason this check exists
    def test_stations_arc_length_and_deduped_for_bezier3d(self):
        import numpy as np
        for n in ("v2_d0_b3d", "v2_cmb_c20x"):
            P = params(n); ts = self.b.station_ts(P); ts_, H, *_ = self.b._frames3d(P); L = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1))]); s = np.interp(ts, ts_, L)
            self.assertEqual(ts[0], 0.0); self.assertEqual(ts[-1], 1.0); self.assertGreaterEqual(np.diff(s).min(), 0.55, "%s has near-duplicate stations (min gap %.2f mm)" % (n, np.diff(s).min()))
        P = params("v2_d0_flat"); self.assertEqual(self.b.station_ts(P), sorted(set(np.linspace(0, 1, P["n_stations"]).tolist()) | set(np.linspace(P["flange"]["hold"], P["flange"]["end"], 2).tolist())), "legacy stations are frozen")
    def test_builder_main_writes_its_parts(self):
        name = "zz_test_tmp"; P = params("v2_d0_flat"); P["name"] = name; P["wall"] = 2.013; pj = os.path.join(ROOT, "duct/params/%s.json" % name); from geom import paths as PA; ddir = PA.design_dir(name, create=False, P=P); out = os.path.join(ddir, "parts")
        json.dump(P, open(pj, "w"))
        try:
            r = subprocess.run([HERO, "-I", os.path.join(ROOT, "duct/base_v2_cq.py"), pj], capture_output=True, text=True); self.assertEqual(r.returncode, 0, r.stderr[-300:])
            for f in ("outer.stl", "air.stl", "assembly_frame"): self.assertTrue(os.path.exists(os.path.join(out, f)), "builder exited 0 but did not write %s" % f)
            self.assertGreater(os.path.getsize(os.path.join(out, "outer.stl")), 10000)
        finally:
            os.path.exists(pj) and os.remove(pj); shutil.rmtree(ddir, ignore_errors=True)
    def test_builder_rejects_stale_name(self):
        name = "zz_test_stale"; P = params("v2_d0_flat"); P["name"] = "not_" + name; pj = os.path.join(ROOT, "duct/params/%s.json" % name); json.dump(P, open(pj, "w"))
        try: r = subprocess.run([HERO, "-I", os.path.join(ROOT, "duct/base_v2_cq.py"), pj], capture_output=True, text=True); self.assertNotEqual(r.returncode, 0); self.assertIn("NAME_MISMATCH", r.stderr)
        finally: os.remove(pj)
    def test_outline_areas(self):
        from shapely.geometry import Polygon
        def area(P, t, grow=False):
            c, n, side, u, _ = self.b.frame_at(P, t); pts = self.b.section_pts(P, t, grow); return Polygon([((p - c) @ side, (p - c) @ u) for p in pts]).area
        P = params("v2_d0_flat"); w, h = P["exit"]["w"], P["exit"]["h"]; self.assertAlmostEqual(area(P, 1.0), w * h, delta=0.005 * w * h, msg="a rectangular exit is w x h")
        Q = copy.deepcopy(P); Q["section"] = {"n": 2.0, "roof": {"style": "flat"}}; self.assertAlmostEqual(area(Q, 1.0), math.pi * w * h / 4, delta=0.01 * w * h, msg="n = 2 is an ellipse of area pi a b")
        Q["section"]["n"] = 4.0; self.assertLess(area(Q, 1.0), w * h); self.assertGreater(area(Q, 1.0), math.pi * w * h / 4)
    def test_sampled_designs_build_or_are_rejected_with_a_reason(self):
        from shapely.geometry import Polygon
        built = rejected = 0
        for i in range(36):
            P = self.SS.sample_spec("zt%d" % i, self.SS.RandomSampler(500 + i)); fv, fw, wo = self.I.fold_report(P)
            if fv: rejected += 1; continue
            for t in (0.0, 0.2, 0.5, 0.8, 1.0):
                c, n, side, u, _ = self.b.frame_at(P, t); A = Polygon([((p - c) @ side, (p - c) @ u) for p in self.b.section_pts(P, t)]); O = Polygon([((p - c) @ side, (p - c) @ u) for p in self.b.section_pts(P, t, True)])
                self.assertTrue(A.is_valid and O.is_valid, "invalid outline (design %d t %.1f)" % (i, t)); self.assertTrue(O.buffer(1e-6).contains(A), "air leaves the outer outline (design %d t %.1f)" % (i, t))
            built += 1
        self.assertGreater(built, 3, "the narrowed search space must yield fold-free designs (census: about 23 %%); got %d of 36" % built)
    def test_fold_free_samples_build_valid_solids(self):
        n = 0
        for i in range(60):
            P = self.SS.sample_spec("zb%d" % i, self.SS.RandomSampler(900 + i))
            if self.I.fold_report(P)[0]: continue
            parts = self.b.build(P)
            for k in ("outer", "air"): self.assertTrue(parts[k].val().isValid() and parts[k].val().Volume() > 0, "%s invalid for sample %d" % (k, i))
            n += 1
            if n >= 4: break
        self.assertGreaterEqual(n, 3)
if __name__ == "__main__": unittest.main(verbosity=2)
