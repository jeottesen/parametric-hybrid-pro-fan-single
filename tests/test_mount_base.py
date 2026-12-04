"""sim/mount_base.py: the base of the fetched fan mount (the part behind the split plane). Would have caught: a base that keeps the wrong side of the plane or a slab of the mount, a cache that is rebuilt on every call or not renamed when the source or the plane changes, and a failed build that leaves a half-written file under the cached name or does not say what to do."""

import os
import sys
import tempfile
import unittest.mock as mock
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *  # noqa: F403  (it sets the paths)


@need("numpy", "trimesh", "cadquery")
class TestMountBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import blower
        import models
        import mount_base

        cls.blower, cls.models, cls.mount_base = blower, models, mount_base

    def _cache(self, folder: str):
        return mock.patch.object(self.models, "cache_dir", return_value=Path(folder))

    def test_a_cached_base_is_used_without_building_or_the_network(self):
        with tempfile.TemporaryDirectory() as folder, self._cache(folder):
            cached = self.mount_base.path()
            cached.write_bytes(b"solid x\nendsolid x\n")
            with (
                mock.patch.object(self.mount_base, "build", side_effect=AssertionError("no build")),
                mock.patch.object(self.models.urllib.request, "urlopen", side_effect=AssertionError("no download")),
            ):
                self.assertEqual(self.mount_base.ensure(), cached)

    def test_the_cached_name_follows_the_source_and_the_cut_plane(self):
        with tempfile.TemporaryDirectory() as folder, self._cache(folder):
            first = self.mount_base.path()
            lock = self.models.lock()
            changed = {
                **lock,
                "files": {**lock["files"], "fan_mount": {**lock["files"]["fan_mount"], "sha256": "0" * 64}},
            }
            with mock.patch.object(self.models, "lock", return_value=changed):
                self.assertNotEqual(self.mount_base.path(), first)
            with mock.patch.object(self.blower, "BASE_CUT_Y", self.blower.BASE_CUT_Y + 1.0):
                self.assertNotEqual(self.mount_base.path(), first)

    def _stand_in_mount(self):
        """a 20 x 40 x 10 mm block in the fan frame that straddles the cut plane (fan-local y from -40 to 0, the plane at -20.5), as a CadQuery shape in the assembly frame"""
        import cadquery as cq
        from designs import DESIGNS, fan_frame

        rotation, translation = fan_frame(DESIGNS["stock_owner7_s0"])
        plane = cq.Plane(origin=tuple(translation), xDir=tuple(rotation[:, 0]), normal=tuple(rotation[:, 2]))
        block = cq.Workplane(plane).transformed(offset=(-10, -40, 0)).box(20, 40, 10, centered=False)
        return block.val(), rotation, translation

    def test_the_base_keeps_only_the_side_behind_the_split_plane(self):
        import trimesh

        shape, rotation, translation = self._stand_in_mount()
        with (
            tempfile.TemporaryDirectory() as folder,
            self._cache(folder),
            mock.patch.object(self.models, "placed_step", return_value=shape),
        ):
            built = self.mount_base.build()
            mesh = trimesh.load(built)
            local_y = ((mesh.vertices - translation) @ rotation)[:, 1]
            cut = self.blower.BASE_CUT_Y
            self.assertGreaterEqual(float(local_y.min()), cut - 1e-4)
            self.assertAlmostEqual(float(local_y.max()), 0.0, delta=1e-4)
            self.assertAlmostEqual(abs(float(mesh.volume)), 20 * (0 - cut) * 10, delta=0.5)
            self.assertEqual([p.name for p in Path(folder).iterdir()], [built.name])  # no .part left behind

    def test_a_base_that_cannot_be_built_here_says_what_to_run(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            self._cache(folder),
            mock.patch.object(self.mount_base, "build", side_effect=ImportError("no cadquery")),
            self.assertRaises(self.models.ModelError) as caught,
        ):
            self.mount_base.ensure()
        self.assertIn("mise run models:fetch", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
