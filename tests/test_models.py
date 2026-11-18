"""sim/models.py: third-party parts fetched on demand: the lock is well formed, a cached file is used as it is, a missing or damaged one makes `ensure` fetch (and fail with a message that says what to do when there is no network), and the placed parts agree with the files the project used to track."""

import hashlib
import io
import os
import sys
import tempfile
import unittest.mock as mock
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from helpers import *  # noqa: F403  (it sets the paths)

TRACKED = {  # the placed parts the project tracked before they were fetched: name -> file (compared while those files exist)
    "fan_mount": "data/hybrid_v2/08_Hybrid_v1_1_0_Fan_Mount_v1.stl",
    "x_carriage": "data/hybrid_v2/04_Hybrid_v1_1_0_X_Carriage_v1.stl",
    "bearing_clamp_front": "data/hybrid_v2/05_Hybrid_v1_1_0_Bearing_Trap_Front_v1.stl",
    "bearing_clamp_rear": "data/hybrid_v2/06_Hybrid_v1_1_0_Bearing_Trap_Rear_v1.stl",
    "ir_sensor_bracket": "data/hybrid_v2/07_Hybrid_v1_1_0_Ir_Mount_v1.stl",
    "pro_x_carriage": "data/pro/00_X_Carriage_v1.stl",
    "pro_fan_outlet": "data/pro/01_Fan_Bracket_Outlet_v1.stl",
    "pro_fan_inlet": "data/pro/02_Fan_Bracket_Inlet_v1.stl",
}
MAX_SURFACE_ERROR_MM = 0.05  # the tracked meshes were tessellated coarser than the placed ones (the fan mount differs by 0.022 mm at the 99th percentile)


def _fake_lock(sha256: str) -> dict:
    return {
        "commit": "0" * 40,
        "source": "https://github.com/x/y",
        "folder": "f/",
        "files": {"p": {"path": "p.step", "sha256": sha256}},
    }


class TestModels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import models

        cls.models = models

    def test_the_lock_is_well_formed(self):
        data = self.models.lock()
        self.assertTrue(data["source"].startswith("https://github.com/"))
        self.assertEqual(len(data["commit"]), 40)
        self.assertTrue(data["folder"].endswith("/"))
        self.assertTrue(data["files"])
        for name, entry in data["files"].items():
            self.assertEqual(len(entry["sha256"]), 64, name)
            self.assertEqual(len(entry["translate"]), 3, name)
            self.assertIn(entry["rotate_z_deg"], (0, 90, 180, 270), name)
            self.assertLess(entry["max_surface_error_mm"], MAX_SURFACE_ERROR_MM, name)

    def test_a_cached_file_with_the_right_checksum_is_used_without_the_network(self):
        with tempfile.TemporaryDirectory() as folder:
            payload = b"a part"
            fake = _fake_lock(hashlib.sha256(payload).hexdigest())
            (Path(folder) / "p.step").write_bytes(payload)
            with (
                mock.patch.object(self.models, "lock", return_value=fake),
                mock.patch.object(self.models, "cache_dir", return_value=Path(folder)),
                mock.patch.object(self.models.urllib.request, "urlopen", side_effect=AssertionError("no download")),
            ):
                self.assertEqual(self.models.ensure("p"), Path(folder) / "p.step")

    def test_a_missing_or_damaged_file_is_fetched_and_a_failed_fetch_says_what_to_do(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "p.step").write_bytes(b"damaged")
            with (
                mock.patch.object(self.models, "lock", return_value=_fake_lock("1" * 64)),
                mock.patch.object(self.models, "cache_dir", return_value=Path(folder)),
                mock.patch.object(self.models.urllib.request, "urlopen", side_effect=OSError("no network")) as opened,
                self.assertRaises(self.models.ModelError) as caught,
            ):
                self.models.ensure("p")
            opened.assert_called_once()
            self.assertIn("sim/models.py fetch p", str(caught.exception))

    def test_a_download_with_the_wrong_checksum_is_refused_and_removed(self):
        with tempfile.TemporaryDirectory() as folder:
            response = mock.MagicMock()
            response.__enter__.return_value = io.BytesIO(b"something else")
            with (
                mock.patch.object(self.models, "lock", return_value=_fake_lock("2" * 64)),
                mock.patch.object(self.models, "cache_dir", return_value=Path(folder)),
                mock.patch.object(self.models.urllib.request, "urlopen", return_value=response),
                self.assertRaises(self.models.ModelError),
            ):
                self.models.fetch("p")
            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_the_placed_parts_agree_with_the_tracked_files_while_those_exist(self):
        import trimesh

        compared = 0
        for name, tracked in TRACKED.items():
            reference = Path(tracked)
            if not reference.exists() or not self.models.status().get(name):
                continue
            placed, old = self.models.placed_mesh(name), trimesh.load(reference)
            distance = trimesh.proximity.closest_point(old, placed.sample(3000))[1]
            self.assertLess(float(np.percentile(distance, 99)), MAX_SURFACE_ERROR_MM, name)
            self.assertAlmostEqual(abs(placed.volume) / abs(old.volume), 1.0, delta=0.003, msg=name)
            compared += 1
        if not compared:
            self.skipTest(
                "the tests use their own artifact root, where the parts are not cached, or the tracked copies are gone "
                "(checked once by hand: 99th percentile distance 0.000 to 0.022 mm, volume within 0.04 %)"
            )


if __name__ == "__main__":
    unittest.main()
