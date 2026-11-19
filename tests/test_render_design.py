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


@need("numpy", "matplotlib", "scipy", "triangle", "trimesh")
class TestRenderGlossary(unittest.TestCase):
    """the glossary pictures (duct/render_glossary.py) can be drawn for the reference design. The hot end, the fan and the mount base are boxes: the pictures are checked for being drawn, and the real models are third-party files that are not in the repository"""

    @staticmethod
    def use_stand_in_printhead(module, folder):
        import trimesh
        from designs import NOZZLE_TIP

        def box(size, centre):
            return trimesh.creation.box(extents=size).apply_translation(centre)

        write_stand_in_hot_end(folder)
        hot_end = [trimesh.load(os.path.join(folder, name)) for name in sorted(os.listdir(folder))]
        x, y, z = NOZZLE_TIP
        stand_in = {"v6": hot_end, "fan": box((40, 20, 40), (x, y + 30, z + 20))}
        module.load_parts = lambda _design: stand_in
        mount = os.path.join(folder, "mount_base.stl")  # after the hot end was read
        box((50, 48, 21), (x, y + 12, z - 14)).export(mount)
        module.BASE_STL = mount

    def test_pictures_are_written(self):
        spec = importlib.util.spec_from_file_location(
            "render_glossary_under_test", os.path.join(ROOT, "duct/render_glossary.py")
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        out = shared_tmpdir()
        try:
            stand_in_folder = os.path.join(out, "stand_in")
            os.mkdir(stand_in_folder)
            self.use_stand_in_printhead(module, stand_in_folder)
            design = module.builder.resolve_placement(params("v2_fs_t35_fl05"), cache=False)
            names = [p.name for p in module.render_all(design, module.Path(out))]
            self.assertEqual(names, ["g1_assembly.png", "g2_duct_parts.png", "g3_section.png", "g4_loft.png"])
            for name in names:
                self.assertGreater(os.path.getsize(os.path.join(out, name)), 10_000, name)
        finally:
            shutil.rmtree(out, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
