"""Tests of the GPU helper scripts in openlb_case/gpu (venv: lbm). The solver runs themselves need the GPU and are checked by hand (openlb_case/gpu/README.md)."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from helpers import *  # noqa: E402,F403  (must come before the repo imports below)

sys.path.insert(0, os.path.join(HERE, "..", "openlb_case", "gpu"))
import contextlib
import io
import json
import math
import tempfile

import compare_metrics as CM


def write_json(directory: str, name: str, tree: dict) -> str:
    path = os.path.join(directory, name)
    with open(path, "w") as handle:
        json.dump(tree, handle)
    return path


def run_main(*argv: str) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = CM.main(list(argv))
    return code, out.getvalue()


class TestFlatten(unittest.TestCase):
    def test_numbers_lists_and_nested_dicts_get_dotted_names(self):
        tree = {"a": 1, "b": {"c": 2.5, "d": [1, 2]}, "e": [0.5]}
        self.assertEqual(dict(CM.flatten(tree)), {"a": 1.0, "b.c": 2.5, "b.d[0]": 1.0, "b.d[1]": 2.0, "e[0]": 0.5})

    def test_booleans_strings_and_non_numeric_lists_are_skipped(self):
        tree = {"flag": True, "name": "x", "mixed": [1, "a"], "empty": [], "none": None, "ok": 3}
        self.assertEqual(dict(CM.flatten(tree)), {"ok": 3.0}, "a bool is not a metric even though it is an int")


class TestRelativeDifference(unittest.TestCase):
    def test_sign_follows_the_candidate_and_scale_the_reference(self):
        self.assertAlmostEqual(CM.relative_difference(2.0, 1.0), -0.5)
        self.assertAlmostEqual(CM.relative_difference(-2.0, -1.0), 0.5, msg="the reference magnitude is the scale")

    def test_zero_reference(self):
        self.assertEqual(CM.relative_difference(0.0, 0.0), 0.0)
        self.assertTrue(math.isinf(CM.relative_difference(0.0, 1e-9)))


class TestCompare(unittest.TestCase):
    def test_only_common_metrics_largest_difference_first(self):
        ref = {"a": 1.0, "b": 2.0, "c": 4.0, "only_ref": 1.0}
        cand = {"a": 1.01, "b": 3.0, "c": 4.0, "only_cand": 1.0}
        self.assertEqual([r.name for r in CM.compare(ref, cand, floor=0.0)], ["b", "a", "c"])

    def test_small_references_are_not_ranked(self):
        rows = CM.compare({"tiny": 0.001, "big": 1.0}, {"tiny": 0.002, "big": 1.01}, floor=0.05)
        self.assertEqual([r.name for r in rows], ["big", "tiny"])
        self.assertEqual(rows[1].ranked, 0.0, "a 100 % change of a value under the floor is noise, not a mismatch")
        self.assertAlmostEqual(rows[1].rel, 1.0, msg="but it is still printed with its real ratio")

    def test_order_is_stable_for_equal_differences(self):
        rows = CM.compare({"y": 1.0, "x": 1.0}, {"y": 1.1, "x": 1.1}, floor=0.0)
        self.assertEqual([r.name for r in rows], ["x", "y"])


class TestMain(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.ref = write_json(self.d, "ref.json", {"speed": 2.0, "sector": [1.0, 3.0], "note": "x"})

    def test_exit_0_within_tolerance_and_1_beyond(self):
        close = write_json(self.d, "close.json", {"speed": 2.02, "sector": [1.0, 3.0]})
        far = write_json(self.d, "far.json", {"speed": 2.0, "sector": [1.0, 2.0]})
        code, text = run_main(self.ref, close)
        self.assertEqual(code, 0)
        self.assertIn("3 common metrics, 0 beyond 5%", text)
        code, text = run_main(self.ref, far)
        self.assertEqual(code, 1)
        self.assertIn("sector[1]", text.splitlines()[2], "the mismatch is the first row")
        self.assertIn("-33.3%", text)

    def test_tolerance_and_floor_options(self):
        cand = write_json(self.d, "cand.json", {"speed": 2.2, "sector": [1.0, 3.0]})
        self.assertEqual(run_main(self.ref, cand)[0], 1)
        self.assertEqual(run_main(self.ref, cand, "--tol", "0.2")[0], 0)
        self.assertEqual(run_main(self.ref, cand, "--floor", "5")[0], 0, "every reference value is under the floor")

    def test_names_only_on_one_side_are_counted(self):
        cand = write_json(self.d, "cand.json", {"speed": 2.0, "extra": 1.0})
        _, text = run_main(self.ref, cand)
        self.assertIn("1 common metrics", text)
        self.assertIn("only in reference: 2, only in candidate: 1", text)


if __name__ == "__main__":
    unittest.main()
