"""Write-up index and link-check tests (stdlib only). Would have caught: a report that cites a design, data file or image that no longer exists, a current report that was superseded, a supersedes link that is not mirrored. Mutations run on a copy of the reports."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *  # noqa: E402  (must come before the repo imports below)
import shutil
import tempfile

import docs_index as DI


class TestDocs(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp()
        self.rep = DI.REP
        shutil.copytree(DI.REP, os.path.join(self.t, "reports"))
        DI.REP = os.path.join(self.t, "reports")

    def tearDown(self):
        DI.REP = self.rep
        shutil.rmtree(self.t, ignore_errors=True)

    def edit(self, name, a, b):
        p = os.path.join(DI.REP, name + ".md")
        s = open(p).read()
        self.assertIn(a, s)
        open(p, "w").write(s.replace(a, b, 1))

    def test_real_reports_pass(self):
        self.assertEqual(DI.verify(), [])

    def test_unknown_design_is_caught(self):
        self.edit("REFOLD_BATCH", "v2_aim_a10t", "v2_no_such_design")
        self.assertTrue(any("unknown design" in x for x in DI.verify()))

    def test_missing_data_path_is_caught(self):
        self.edit("FIDELITY_CHECK", "data: evidence/refold_t006", "data: evidence/gone")
        self.assertTrue(any("does not exist" in x for x in DI.verify()))

    def test_bad_status_and_missing_front_matter(self):
        self.edit("FLANGE_AUDIT", "status: current", "status: maybe")
        self.assertTrue(any("status must be" in x for x in DI.verify()))
        p = os.path.join(DI.REP, "CONE_VS_FLAT.md")
        s = open(p).read()
        open(p, "w").write(s[s.index("\n---\n", 4) + 5 :])
        self.assertTrue(any("no front-matter" in x for x in DI.verify()))

    def test_supersedes_must_be_mirrored_and_current_cannot_be_superseded(self):
        self.edit("AIM_BATCH", "superseded_by: REFOLD_BATCH", "superseded_by: ")
        self.assertTrue(any("does not say superseded_by" in x for x in DI.verify()))
        self.edit("OVERHANG_CHECK", "superseded_by: \n", "superseded_by: REFOLD_BATCH\n")
        self.assertTrue(any("current but superseded" in x for x in DI.verify()))

    def test_missing_image_is_caught(self):
        p = os.path.join(DI.REP, "CONE_VS_FLAT.md")
        open(p, "a").write("\nsee images/not_there.png\n")
        self.assertTrue(any("image not_there.png" in x for x in DI.verify()))

    def test_index_lists_every_report(self):
        DI.REP = self.rep
        DI.write()
        idx = open(os.path.join(ROOT, "designs/INDEX.md")).read()
        for f in DI.reports():
            self.assertIn(os.path.basename(f)[:-3], idx)


if __name__ == "__main__":
    unittest.main()
