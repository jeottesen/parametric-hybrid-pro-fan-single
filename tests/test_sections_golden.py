"""Characterization test of `base_v2_cq.section_pts`, the outline of every loft section (needs cadquery: run under scripts/py). Would have caught: a refactor of the section code (or a new outline for #4) that moves any
vertex of an existing design by accident. The golden file holds the outlines of reference designs covering every branch (hexagon, superellipse, ears, gusset, flange blend, plate clip) as the code made them on 2026-11-14,
before the refactor; it is a record of behavior, not of correctness. A change that is meant to move outlines regenerates it: `UPDATE_GOLDEN=1 scripts/py -I tests/test_sections_golden.py`, and the commit says why."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from helpers import *

GOLDEN = os.path.join(ROOT, "tests/golden/section_pts.npz")
DESIGNS = (
    "v2_d0_flat",  # legacy path, hexagon
    "v2_d0_n4",  # superellipse section
    "v2_d0_ears",  # flange ears
    "v2_c20x_g50",  # gusset
    "v2_c20x_ears_g50",  # ears and gusset
    "v2_fs_t35",  # flange with plate clip, floor blend
    "v2_fs_t35_fl05",  # the reference design
    "v2_fs_t35_fl05+plate_clip",  # the same with flange.plate_clip on (a branch no stored design takes)
)
STATIONS = (0.0, 0.15, 0.4, 0.7, 0.9, 1.0)
VARIANTS = {
    "air": {},
    "outer": {"grow": True},
    "outer_noflange": {"grow": True, "flange": False},
    "grown_air": {"air_grow": 0.2},
    "ext": {"grow": True, "ext": 0.5},
}


def outlines(builder, name):
    """{key: points} for one design: every station and variant"""
    spec_name, _, option = name.partition("+")
    spec = params(spec_name)
    if option:
        spec["flange"][option] = True
    P = builder.resolve_placement(spec)  # the exit placement solved, as every stage that builds geometry has it
    return {
        f"{name}|{variant}|{t}": np.asarray(builder.section_pts(P, t, **kw), float)
        for variant, kw in VARIANTS.items()
        for t in STATIONS
    }


@need("cadquery", "shapely", "numpy")
class TestSectionsGolden(unittest.TestCase):
    def test_outlines_unchanged(self):
        import base_v2_cq as b

        golden = np.load(GOLDEN)
        for name in DESIGNS:
            for key, pts in outlines(b, name).items():
                self.assertIn(key, golden.files)
                self.assertEqual(pts.shape, golden[key].shape, key)
                np.testing.assert_allclose(pts, golden[key], atol=1e-9, err_msg=key)


if __name__ == "__main__":
    if os.environ.get("UPDATE_GOLDEN"):
        import base_v2_cq as b

        data = {}
        for design in DESIGNS:
            data.update(outlines(b, design))
        np.savez_compressed(GOLDEN, **data)
        print(f"wrote {len(data)} outlines to {GOLDEN}")
    else:
        unittest.main()
