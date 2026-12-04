"""The doc picture machinery (figures/core.py; run under scripts/py). Would have caught: tags lost on save or on freeze, a freeze that changes pixels, and a figure check that misses an unlinked picture, an untagged linked one, a registered figure no doc links, or one whose PNG does not exist.
Picture code itself (figures/builder.py ...) has no tests: `mise run figure --check` and a look at each picture stand in."""

import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path

from helpers import *


@need("matplotlib", "PIL")
class TestFigureCore(unittest.TestCase):
    def setUp(self):
        from figures import core

        self.core = core
        self.root = Path(shared_tmpdir())
        (self.root / "docs" / "images").mkdir(parents=True)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def make_png(self, relative, tagged):
        from matplotlib.figure import Figure

        fig = Figure(figsize=(2, 1))
        fig.subplots().plot([0, 1], [0, 1])
        path = self.root / relative
        if tagged:
            return self.core.save(fig, path, name="t.x", description="a line", inputs=self.core.Inputs(), source="m:f")
        path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path)
        return path

    def write_md(self, relative, text):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def check(self, md_files, registry=None):
        return self.core.check_figures(self.root, md_files, registry or {})

    def entry(self, out):
        return self.core.Entry("t.x", out, lambda: None, "a line", "m:f")

    def test_save_and_read_tags_round_trip(self):
        tags = self.core.read_tags(self.make_png("docs/images/a.png", tagged=True))
        for key in self.core.REQUIRED_TAGS:
            self.assertIn(key, tags)
        self.assertEqual((tags["figure"], tags["description"], tags["frozen"]), ("t.x", "a line", "no"))

    def test_freeze_keeps_pixels_and_marks_frozen(self):
        png = self.make_png("docs/images/b.png", tagged=False)
        before = self.core.pixel_digest(png)
        self.core.freeze(png, description="old", source="script", commit="abc1234")
        tags = self.core.read_tags(png)
        self.assertEqual((tags["frozen"], tags["commit"], tags["description"]), ("yes", "abc1234", "old"))
        self.assertEqual(self.core.pixel_digest(png), before)

    def test_clean_tree_passes(self):
        self.make_png("docs/images/a.png", tagged=True)
        md = self.write_md("docs/P.md", "![a](images/a.png)")
        self.assertEqual(self.check([md], {"t.x": self.entry("a.png")}), [])

    def test_unlinked_png_is_reported(self):
        self.make_png("docs/images/a.png", tagged=True)
        md = self.write_md("docs/P.md", "no pictures")
        self.assertIn("no .md links this picture", "\n".join(self.check([md])))

    def test_untagged_linked_png_is_reported_unless_in_archive(self):
        self.make_png("docs/images/a.png", tagged=False)
        self.make_png("designs/r/images/z.png", tagged=False)
        md = self.write_md("docs/P.md", "![a](images/a.png)")
        archived = self.write_md("archive/A.md", "![z](../designs/r/images/z.png)")
        problems = "\n".join(self.check([md, archived]))
        self.assertIn("docs/images/a.png: no tags", problems)
        self.assertNotIn("z.png", problems)

    def test_registered_figure_without_link_is_reported(self):
        self.make_png("docs/images/a.png", tagged=True)
        md = self.write_md("docs/P.md", "no pictures")
        self.assertIn(
            "delete figures.t.x: no doc links its picture", "\n".join(self.check([md], {"t.x": self.entry("a.png")}))
        )

    def test_registered_figure_without_png_is_reported(self):
        md = self.write_md("docs/P.md", "![a](images/a.png)")
        self.assertIn("does not exist", "\n".join(self.check([md], {"t.x": self.entry("a.png")})))


if __name__ == "__main__":
    unittest.main()


@need("PIL")
class TestFigureAnimation(unittest.TestCase):
    """Would have caught: a GIF figure losing its tags, looping once, or being rejected by the figure check"""

    def setUp(self):
        from figures import core

        self.core = core
        self.root = Path(shared_tmpdir())
        (self.root / "docs" / "images").mkdir(parents=True)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def make_gif(self):
        from PIL import Image

        animation = self.core.Animation([Image.new("RGB", (8, 8), c) for c in ("red", "blue")], [100, 300])
        out = self.root / "docs" / "images" / "a.gif"
        self.core.save_animation(animation, out, name="t.a", description="two frames", inputs=self.core.Inputs())
        return out

    def test_gif_keeps_tags_frames_and_loop(self):
        from PIL import Image

        out = self.make_gif()
        tags = self.core.read_tags(out)
        self.assertEqual((tags["figure"], tags["description"], tags["frozen"]), ("t.a", "two frames", "no"))
        with Image.open(out) as image:
            self.assertEqual((image.n_frames, image.info["loop"]), (2, 0))

    def test_check_accepts_linked_gif_and_reports_unlinked(self):
        out = self.make_gif()
        md = self.root / "docs" / "P.md"
        md.write_text("![a](images/a.gif)")
        entry = self.core.Entry("t.a", "a.gif", lambda: None, "two frames", "m:f")
        self.assertEqual(self.core.check_figures(self.root, [md], {"t.a": entry}), [])
        md.write_text("no picture here")
        self.assertIn("a.gif: no .md links", "\n".join(self.core.check_figures(self.root, [md], {})))
        self.assertTrue(out.exists())
