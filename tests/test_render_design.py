"""Stage pictures of the builder (duct/render_design.py; run under scripts/py). Would have caught: a builder change that makes the picture code fail on a path mode (legacy or bezier3d), a stage that writes nothing,
a renderer that needs CadQuery. Looks at the files only (they are PNGs of the right size), not at the pictures: the walkthrough in docs/ is where a person looks at them."""

import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib.util

from helpers import *

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
STAGE_FILES = ("01_path.png", "02_frames.png", "03_sizes.png", "04_sections.png", "05_stations.png", "06_solid.png")


def load_renderer():
    spec = importlib.util.spec_from_file_location(
        "render_design_under_test", os.path.join(ROOT, "duct/render_design.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@need("numpy", "matplotlib", "scipy", "triangle")
class TestRenderDesign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.render = load_renderer()
        cls.out = shared_tmpdir()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.out, ignore_errors=True)

    def check_design(self, name):
        spec = self.render.builder.resolve_placement(params(name), cache=False)
        folder = self.render.Path(self.out) / name
        written = self.render.render_all(spec, folder)
        self.assertEqual([p.name for p in written], list(STAGE_FILES))
        for path in written:
            data = path.read_bytes()
            self.assertTrue(data.startswith(PNG_MAGIC), path.name)
            self.assertGreater(len(data), 10_000, path.name)

    def test_bezier3d_design(self):
        self.check_design("v2_fs_t35_fl05")

    def test_legacy_design(self):
        self.check_design("v2_d0_flat")


if __name__ == "__main__":
    unittest.main()
