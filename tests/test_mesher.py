"""Direct ruled-loft mesher (needs numpy, trimesh, manifold3d: run under scripts/py; the CadQuery comparison lives in test_builder.py). Would have caught: cap triangulations that leave T-junctions, inverted shells, outlines with different vertex counts,
non-convex (ear) caps, disagreement with the geometry the design describes."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from helpers import *


@need("numpy", "trimesh", "manifold3d")
class TestMesher(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import manifold3d as m3
        from geom import invariants as I
        from geom import mesher as M

        cls.M, cls.I, cls.m3 = M, I, m3

    def accepted(self, V, F):
        x = self.m3.Manifold(self.m3.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32)))
        self.assertEqual(x.status(), self.m3.Error.NoError)
        return x

    def rect(self, z, w=10.0, h=6.0):
        return np.array([(-w / 2, -h / 2, z), (-w / 2, h / 2, z), (w / 2, h / 2, z), (w / 2, -h / 2, z)], float)

    def test_straight_box_has_exact_volume(self):
        V, F = self.M.ruled_loft([self.rect(0), self.rect(5), self.rect(20)])
        self.assertAlmostEqual(self.M.signed_volume(V, F), 10 * 6 * 20, delta=1e-6)
        self.accepted(V, F)

    def test_outward_orientation_whatever_the_winding(self):
        for flip in (False, True):
            O = [self.rect(0), self.rect(10)]
            O = [o[::-1] for o in O] if flip else O
            V, F = self.M.ruled_loft(O)
            self.assertGreater(self.M.signed_volume(V, F), 0)

    def test_twisted_loft_is_consistent_and_follows_the_ruled_surface(self):
        a = self.rect(0)
        th = np.radians(6)
        Rz = np.array([[np.cos(th), -np.sin(th), 0], [np.sin(th), np.cos(th), 0], [0, 0, 1]])
        b = a @ Rz.T + np.array([0, 0, 12.0])
        V, F = self.M.ruled_loft([a, b])
        vol = self.M.signed_volume(V, F)
        self.accepted(V, F)
        out, vs, vo = self.I.occupied_vs_signed(V, F, "twist")
        self.assertEqual(out, [])
        # exact volume of a twisted ruled prism via fine slicing of the bilinear surface: area(z) of the interpolated rectangle corners (linear interpolation of the vertices)
        zs = np.linspace(0, 1, 2001)
        ex = 0.0
        for s in zs:
            P = a + (b - a) * s
            x, y = P[:, 0], P[:, 1]
            ex += 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
        ex *= 12.0 / len(zs)
        self.assertAlmostEqual(
            vol,
            ex,
            delta=0.015 * ex,
            msg="6 degrees over one 12 mm strip, default subdivision: within 1.5 %% (real strips twist far less; real designs agree with CadQuery to 0.02-0.13 %%)",
        )
        V16, F16 = self.M.ruled_loft([a, b], sub=16)
        e16 = abs(self.M.signed_volume(V16, F16) - ex)
        self.assertLess(
            e16,
            abs(vol - ex) * 0.5,
            "finer subdivision must converge toward the ruled surface (error %.2f -> %.2f mm3)" % (abs(vol - ex), e16),
        )
        self.assertLess(e16, 0.004 * ex)
        V30, F30 = self.M.ruled_loft(
            [
                a,
                b
                @ np.array(
                    [
                        [np.cos(np.radians(24)), -np.sin(np.radians(24)), 0],
                        [np.sin(np.radians(24)), np.cos(np.radians(24)), 0],
                        [0, 0, 1],
                    ]
                ).T,
            ],
            sub=4,
        )
        self.accepted(V30, F30)  # a 30 degree strip is still a valid solid (just coarser)

    def test_nonconvex_cap_with_collinear_vertices(self):
        # an L-shaped outline with collinear points on its edges (the ear flange and the filleted outlines look like this)
        L = [(0, 0), (4, 0), (8, 0), (8, 3), (8, 6), (4, 6), (4, 10), (0, 10), (0, 5)]
        o = lambda z: np.array([(x, y, z) for x, y in L], float)
        V, F = self.M.ruled_loft([o(0), o(7)])
        area = 8 * 6 + 4 * 4
        self.assertAlmostEqual(self.M.signed_volume(V, F), area * 7, delta=1e-6)
        self.accepted(V, F)
        used = np.unique(F)
        self.assertEqual(len(used), len(V), "every outline vertex must be used (no T-junctions, no dropped vertices)")

    def test_vertex_count_mismatch_is_an_error(self):
        with self.assertRaises(ValueError):
            self.M.ruled_loft([self.rect(0), np.vstack([self.rect(5), self.rect(5)[:1]])])

    def test_shells_of_a_real_design(self):
        import time

        P = params("v2_cmb_c20x")
        t0 = time.time()
        sh = self.M.shells(P)
        self.assertLess(time.time() - t0, 3.0)
        for k in ("outer", "air"):
            V, F = sh[k]
            self.accepted(V, F)
            out, vs, vo = self.I.occupied_vs_signed(V, F, k)
            self.assertEqual(out, [], k)

    @need("mapbox_earcut", "triangle")
    def test_cap_triangulation_matches_an_independent_engine(self):
        import base_v2_cq as b
        import mapbox_earcut

        def area(P):
            return 0.5 * (np.dot(P[:, 0], np.roll(P[:, 1], -1)) - np.dot(P[:, 1], np.roll(P[:, 0], -1)))

        polys = [np.array([(0, 0), (4, 0), (8, 0), (8, 3), (8, 6), (4, 6), (4, 10), (0, 10), (0, 5)], float)]
        for n in ("v2_cmb_c20x", "v2_d0_ears", "v2_d0_gable", "v2_d0_n4"):
            P = params(n)
            so, sa = b.station_specs(P)
            for t, kw in (so[0], so[-1], sa[0]):
                pts = np.array(b.section_pts(P, t, **kw))
                c = pts.mean(0)
                _, _, vt = np.linalg.svd(pts - c, full_matrices=False)
                polys.append(np.stack([(pts - c) @ vt[0], (pts - c) @ vt[1]], 1))
        for P2 in polys:
            T = np.array(self.M.triangulate_cap(P2))
            A = abs(area(P2))
            self.assertEqual(len(set(T.ravel())), len(P2), "every vertex must be used")
            self.assertAlmostEqual(sum(abs(area(P2[t])) for t in T), A, delta=1e-9 * max(A, 1), msg="cap area")
            E = np.asarray(
                mapbox_earcut.triangulate_float64(P2.astype(np.float64), np.array([len(P2)], np.uint32))
            ).reshape(-1, 3)
            self.assertAlmostEqual(
                sum(abs(area(P2[t])) for t in E), A, delta=1e-9 * max(A, 1), msg="independent engine agrees on the area"
            )

    def test_duplicate_points_fail_loudly(self):
        P2 = np.array([(0, 0), (4, 0), (4, 0), (4, 3), (0, 3)], float)
        try:
            T = self.M.triangulate_cap(P2)
        except ValueError:
            return
        self.assertEqual(len(set(np.array(T).ravel())), 5, "if it does not raise it must still use every vertex")

    def test_sampled_designs_mesh_cleanly(self):
        import base_v2_cq as b
        import search_space as SS

        for seed in FOLD_FREE_SEEDS[:3]:
            P = b.resolve_placement(SS.sample_spec("m%d" % seed, SS.RandomSampler(seed)))
            for k, (V, F) in self.M.shells(P).items():
                self.accepted(V, F)
                self.assertEqual(self.I.occupied_vs_signed(V, F, k)[0], [], "seed %d %s" % (seed, k))

    def test_mesher_is_deterministic(self):
        P = params("v2_cmb_c20x")
        a = self.M.shells(P)["outer"]
        b = self.M.shells(P)["outer"]
        self.assertTrue(np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
