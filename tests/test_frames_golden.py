"""Characterization test of the path layer of `base_v2_cq`: the lofted frames (`_frames3d` with its lift and floor-cut side results), `frame_at`, `station_ts` and the solved exit placement (needs cadquery: run under scripts/py).
Would have caught: a refactor of the frame code that moves a centre, normal or floor cut of an existing design by accident. The golden file is what the code made on 2026-11-14, before the refactor: a record of behavior, not of
correctness. Covers the layered builder of 2026-11-16 (the frames, floor cut, stations and mouth of designs with the floor blend, the floor ramp, a waypoint, the legacy path and placed designs. A change that is meant to move frames regenerates it:
`UPDATE_GOLDEN=1 scripts/py -I tests/test_frames_golden.py`, and the commit says why."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from helpers import *

GOLDEN = os.path.join(ROOT, "tests/golden/frames.npz")
DESIGNS = (
    "v2_d0_flat",  # legacy path
    "v2_cmb_c20x",  # no correction of any kind (the old builder lifted this one)
    "v2_cmb_c20x+waypoint",  # the same through a waypoint
    "v2_cmb_c20x_r10",  # floor ramp
    "v2_cmb_c20x+roll",  # section rolled about the path
    "v2_d0_flat+ramp",  # legacy path with the floor ramp (its per-station lift)
    "v2_cmb_c20x_ll",  # path.floor_blend
    "v2_cmb_c20x_placed",  # exit placement solved, frozen lift
    "v2_an_2016",  # floor blend, exit distance from a former placement
    "v2_fs_t35_fl05",  # the reference design
)
SAMPLE_STEP = 8  # every 8th of the 800 frames: any change to the algorithm moves all of them
FRAME_STATIONS = (0.0, 0.05, 0.3, 0.55, 0.8, 0.97, 1.0)


def records(builder, name):
    """{key: array} for one design"""
    spec_name, _, option = name.partition("+")
    spec = params(spec_name)
    if option == "roll":
        spec.setdefault("section", {})["roll_deg"] = 7.0
    if option == "ramp":
        spec["floor_ramp"] = {"deg": 10, "hold": 0.0}
    if option == "waypoint":
        c0 = builder._entry(spec)[0]
        c3 = np.array([spec["exit"]["x_center"], spec["exit"]["y"], spec["exit"]["z_center"]])
        spec["path"]["waypoint"] = {"on": True, "pos": ((c0 + c3) / 2 + np.array([2.0, 0.0, 3.0])).tolist()}
    P = builder.resolve_placement(spec, cache=False)  # solved in memory, no placement.json
    out = {f"{name}|exit_y": np.array([P["exit"]["y"]]), f"{name}|stations": np.asarray(builder.station_ts(P), float)}
    if builder.prm(P)["mode"] != "legacy":
        _, H, Nf, Sd, Us = builder._frames3d(P)
        for label, arr in (("H", H), ("N", Nf), ("S", Sd), ("U", Us)):
            out[f"{name}|frames|{label}"] = arr[::SAMPLE_STEP]
        out[f"{name}|cut"] = np.asarray(builder._cache[builder._key(P, "cut")], float)[::SAMPLE_STEP]
    for t in FRAME_STATIONS:
        c, n, side, u, (w0, h0) = builder.frame_at(P, t)
        out[f"{name}|frame_at|{t}"] = np.concatenate([c, n, side, u, [w0, h0]])
    return out


@need("cadquery", "shapely", "numpy")
class TestFramesGolden(unittest.TestCase):
    def test_path_layer_unchanged(self):
        import base_v2_cq as b

        golden = np.load(GOLDEN)
        for name in DESIGNS:
            for key, arr in records(b, name).items():
                self.assertIn(key, golden.files)
                self.assertEqual(arr.shape, golden[key].shape, key)
                np.testing.assert_allclose(arr, golden[key], atol=1e-9, err_msg=key)


if __name__ == "__main__":
    if os.environ.get("UPDATE_GOLDEN"):
        import base_v2_cq as b

        data = {}
        for design in DESIGNS:
            data.update(records(b, design))
        np.savez_compressed(GOLDEN, **data)
        print(f"wrote {len(data)} arrays to {GOLDEN}")
    else:
        unittest.main()
