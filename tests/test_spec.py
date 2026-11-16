"""Spec validation, identity and the search space (stdlib only). Would have caught: the stale `name` field (NAME_MISMATCH), typo'd / inert / mode-invalid keys, knife-edge exit lips, search specs that cannot be built."""

import copy
import glob
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *  # noqa: E402  (must come before the repo imports below)

import search_space as SS
from geom import spec as S


class TestSpec(unittest.TestCase):
    def test_every_shipped_param_file_is_valid(self):
        n = 0
        for f in sorted(glob.glob(os.path.join(ROOT, "duct/params/*.json"))):
            with open(f) as fh:
                b = json.load(fh).get("builder")
            if b in ("base_v2", "pro_like"):
                S.load_spec(f)
                n += 1
        self.assertGreater(n, 20)

    def test_name_must_match_file_name(self):
        P = params("v2_d0_flat")
        P["name"] = "stale_copy"
        with self.assertRaises(S.SpecError) as c:
            S.validate(P, expect_name="v2_d0_flat")
        self.assertEqual(c.exception.code, "NAME_MISMATCH")

    def test_unknown_key_rejected(self):
        P = params("v2_d0_flat")
        P["path"]["lead_inn"] = 3.0
        with self.assertRaises(S.SpecError) as c:
            S.validate(P)
        self.assertEqual(c.exception.code, "UNKNOWN_KEY")

    def test_mode_invalid_combinations(self):
        P = params("v2_d0_flat")
        P["path"]["aim"] = {"elev": 10, "az": 0}  # legacy path ignores aim
        with self.assertRaises(S.SpecError) as c:
            S.validate(P)
        self.assertEqual(c.exception.code, "MODE_INVALID")
        P = params("v2_cmb_c20x")
        P["section"]["n"] = 4
        P["flange"]["ears"] = {"height": 7.6, "side_lo": -25, "side_hi": 18}
        with self.assertRaises(S.SpecError) as c:
            S.validate(P)
        self.assertEqual(c.exception.code, "MODE_INVALID")
        P = params("v2_cmb_c20x")
        P["section"]["roof"] = {"style": "flat", "taper": 0.3}  # inert parameter
        with self.assertRaises(S.SpecError) as c:
            S.validate(P)
        self.assertEqual(c.exception.code, "MODE_INVALID")

    def test_floor_blend_rules(self):
        P = params("v2_cmb_c20x")
        P["path"]["floor_blend"] = 0.7
        S.validate(P)  # valid on the bezier3d path
        P = params("v2_cmb_c20x")
        P["path"]["floor_blend"] = 1.5
        with self.assertRaises(S.SpecError) as c:
            S.validate(P)
        self.assertEqual(c.exception.code, "RANGE")
        P = params("v2_d0_flat")
        P["path"]["floor_blend"] = 0.5  # the legacy path is frozen and ignores it
        with self.assertRaises(S.SpecError) as c:
            S.validate(P)
        self.assertEqual(c.exception.code, "MODE_INVALID")

    def test_knife_edge_lip_rejected(self):
        P = params("v2_cmb_c20x")
        P["exit"]["floor_wall"] = 1.2
        P["exit"]["lip_r"] = 0.8
        with self.assertRaises(S.SpecError) as c:
            S.validate(P)
        self.assertEqual(c.exception.code, "RANGE")

    def test_exit_placement_rules(self):
        P = params("v2_cmb_c20x")
        y = P["exit"].pop("y")
        P["exit"]["place"] = {"clearance_mm": 4.5}
        S.validate(P)
        Q = copy.deepcopy(P)
        Q["exit"]["y"] = y
        with self.assertRaises(S.SpecError) as c:
            S.validate(Q)
        self.assertEqual(c.exception.code, "MODE_INVALID", "exit.y and exit.place together are ambiguous")
        Q = copy.deepcopy(P)
        Q["exit"]["place"]["clearance_mm"] = 2.0
        with self.assertRaises(S.SpecError) as c:
            S.validate(Q)
        self.assertEqual(c.exception.code, "RANGE", "a clearance target under 3.2 mm (limit 3.0) is refused")
        Q = copy.deepcopy(P)
        del Q["exit"]["place"]
        with self.assertRaises(S.SpecError) as c:
            S.validate(Q)
        self.assertEqual(c.exception.code, "MISSING")
        Q = copy.deepcopy(P)
        Q["path"]["mode"] = "legacy"
        Q["path"].pop("aim", None)
        with self.assertRaises(S.SpecError) as c:
            S.validate(Q)
        self.assertEqual(c.exception.code, "MODE_INVALID", "placement needs the bezier3d path")

    def test_gusset_needs_bezier3d(self):
        P = params("v2_d0_flat")
        P["flange"]["gusset"] = {"slope_deg": 50}
        with self.assertRaises(S.SpecError) as c:
            S.validate(P)
        self.assertEqual(c.exception.code, "MODE_INVALID")
        P = params("v2_cmb_c20x")
        P["flange"]["gusset"] = {"slope_deg": 20}
        with self.assertRaises(S.SpecError) as c:
            S.validate(P)
        self.assertEqual(c.exception.code, "RANGE")

    def test_outer_wall_is_not_part_of_the_identity(self):
        """outer_wall keys (issue #5) never change the id; nothing is allowed inside it until the key has a sample value for the air-shell test; an unknown key inside it is refused"""
        P = params("v2_cmb_c20x")
        Q = copy.deepcopy(P)
        Q["outer_wall"] = {}
        S.validate(Q)
        self.assertEqual(S.design_id(P), S.design_id(Q))
        self.assertEqual(
            set(S.SCHEMA["outer_wall"]), set(S.OUTER_WALL_SAMPLES), "every outer_wall key needs a sample value"
        )
        Q["outer_wall"] = {"nonsense": 1}
        with self.assertRaises(S.SpecError) as c:
            S.validate(Q)
        self.assertEqual(c.exception.code, "UNKNOWN_KEY")

    def test_design_id_identity(self):
        P = params("v2_cmb_c20x")
        a = S.design_id(P)
        Q = copy.deepcopy(P)
        Q["name"] = "other"
        Q["note"] = "x"
        self.assertEqual(a, S.design_id(Q), "name and note must not change the identity")
        Q["wall"] += 1e-9
        self.assertEqual(a, S.design_id(Q), "float noise below 1e-6 must not change the identity")
        Q["wall"] += 0.1
        self.assertNotEqual(a, S.design_id(Q), "a geometry change must change the identity")


class TestSearchSpace(unittest.TestCase):
    def test_random_samples_validate_or_raise_a_known_code(self):
        for i in range(300):
            name = "t%d" % i
            try:
                S.validate(SS.build_spec(name, *SS.suggest(SS.RandomSampler(i))), expect_name=name)
            except S.SpecError as e:
                self.assertIn(e.code, S.SPEC_CODES)

    def test_conditional_parameters_only_when_they_act(self):
        for i in range(300):
            v, c = SS.suggest(SS.RandomSampler(i))
            P = SS.build_spec("t", v, c)
            if c["roof"] == "flat":
                self.assertEqual(P["section"]["roof"], {"style": "flat"})
            else:
                self.assertNotIn("n", P["section"], "superellipse with a roof")
            if "n" in P["section"]:
                self.assertEqual(c["flange"], "slab")
            if c["section"] == "super":
                self.assertIn(
                    "n", v, "a superellipse choice must carry an exponent: otherwise it is an inert dimension"
                )
                self.assertEqual((c["roof"], c["flange"]), ("flat", "slab"))

    def test_lip_never_a_knife_edge(self):
        for i in range(500):
            v, c = SS.suggest(SS.RandomSampler(i))
            P = SS.build_spec("t", v, c)
            e = P["exit"]
            self.assertGreaterEqual(e["floor_wall"] - e["lip_r"], 1.0 - 1e-9)

    def test_search_specs_carry_their_exit_distance(self):
        for i in range(50):
            v, c = SS.suggest(SS.RandomSampler(i))
            P = SS.build_spec("t", v, c)
            self.assertNotIn(
                "place", P["exit"], "the exit distance is a parameter of the design, not solved from a target"
            )
            self.assertEqual(P["exit"]["y"], round(v["exit_y"], 4))

    def test_warm_start_trials_are_inside_the_space_and_build(self):
        tr = SS.warm_start_trials()
        self.assertEqual(len(tr), len(SS.WARM))
        for t in tr:
            for k, (lo, hi) in SS.SPACE.items():
                self.assertTrue(lo - 1e-9 <= t[k] <= hi + 1e-9, "warm start %s outside the range of %s" % (t[k], k))

            class Fixed:  # the sampler interface answering with the warm-start values
                def suggest_float(self, name, lo, hi, t=t):
                    return t[name]

                def suggest_categorical(self, name, ch, t=t):
                    return t.get(name, ch[0])

            P = SS.build_spec("t", *SS.suggest(Fixed()))
            S.validate(P, expect_name="t")

    def test_baseline_trial_inside_the_space(self):
        b = SS.baseline_trial()
        for k, (lo, hi) in SS.SPACE.items():
            self.assertTrue(lo - 1e-9 <= b[k] <= hi + 1e-9, "baseline %s = %s outside %s" % (k, b[k], (lo, hi)))
        for k, ch in SS.CATEGORIES.items():
            self.assertIn(b[k], ch)


class TestLayeredBuilderIdentity(unittest.TestCase):
    """the layered builder of 2026-11-16: nothing moves the path or the mouth to keep a clearance (path.lift and flange.plate_clip are gone, the exit distance is part of the spec), and the identity says which builder made a result"""

    def test_the_correction_keys_are_gone(self):
        from geom import spec as SPEC

        for path in (("path", "lift"), ("flange", "plate_clip")):
            Q = params("v2_fs_t35_fl05")
            Q[path[0]][path[1]] = "floor_cut" if path[1] == "lift" else True
            with self.assertRaises(SPEC.SpecError) as c:
                SPEC.validate(Q)
            self.assertEqual(c.exception.code, "UNKNOWN_KEY", ".".join(path))

    def test_no_shipped_design_asks_the_builder_to_place_its_exit(self):
        """exit.place is a tool of the search sampler (it is resolved into exit.y before a design exists); a stored design has its exit distance"""
        import glob
        import json

        for f in glob.glob(os.path.join(ROOT, "duct/params/*.json")):
            self.assertNotIn("place", json.load(open(f)).get("exit", {}), os.path.basename(f))

    def test_search_designs_are_inside_the_builder_surface(self):
        import search_space as SS
        from geom import duct3d as D3
        from geom import limits as LIM

        self.assertTrue(D3.unsupported(params("v2_d0_flat")), "the legacy path is outside it")
        for seed in range(1, 40):
            P = SS.sample_spec("zs%d" % seed, SS.RandomSampler(seed))
            e = P["exit"]
            self.assertEqual(P["z_min_above_tip"], LIM.BUILD_TIP_MM)
            self.assertEqual(
                D3.unsupported(P), [], "seed %d: a searched design must lie inside the simulated builder surface" % seed
            )
            self.assertEqual(D3.entry_vs_blower(P), 0.0, "the entry is the blower's spout")
            self.assertGreaterEqual(
                e["z_center"] - e["h"] / 2 - e["floor_wall"],
                LIM.BUILD_TIP_MM,
                "seed %d: the mouth's underside as specified must clear the tip limit: nothing raises it any more"
                % seed,
            )

    def test_reference_designs_keep_their_ids(self):
        from geom import spec as SPEC

        # builder revision 3 (hot end turned to 270 degrees; revision 2 gave 11a68b507ca0, d7c6d6716fe9, 7fe31f6e18d6): stored results are filed under these
        for n, i in (("v2_s1_t33", "b5d06130ee29"), ("v2_fs_t35_fl05", "af420802f32c"), ("v2_fs_t35", "8a354c148ff7")):
            self.assertEqual(SPEC.design_id(params(n)), i, n)

    def test_the_identity_includes_the_builder_revision(self):
        from geom import spec as SPEC

        P = params("v2_fs_t35_fl05")
        before = SPEC.design_id(P)
        saved = SPEC.BUILDER_REV
        SPEC.BUILDER_REV = saved + 1
        try:
            self.assertNotEqual(before, SPEC.design_id(P), "a result of an older builder must not match the new id")
        finally:
            SPEC.BUILDER_REV = saved


if __name__ == "__main__":
    unittest.main(verbosity=2)
