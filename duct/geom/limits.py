"""Fit limits of a duct against the fixed assembly: the ONE place that states them (duct/check_duct.py judges with them, duct/score_v2.py turns them into constraints, duct/search_space.py builds to them).
TIP_MIN_MM   lowest point of the duct above the nozzle tip. 0.9 since 2026-11-10 (owner, after the external review: the level of the reference v2_fs_t35_fl05; the searched designs sat at 0.62 to 0.70 and a curled overhang
             or a blob taller than that reaches the duct). It was 0.5; the frozen designs built to 0.6 are checked with TIP_MIN_MM=0.5 in the environment, which is what the tests of d0 do.
BUILD_TIP_MM z_min_above_tip the search gives a new design: the limit plus the builder's tolerance and the mesh's chord error.
CLEAR_MIN_MM clearance to the heater block (owner's rule: never closer than the Pro stock bracket's 0.9 mm; the build enforces 3.0).   CLASH_MAX_MM3 overlap with any part but the base."""

import os

TIP_MIN_MM = float(os.environ.get("TIP_MIN_MM") or 0.9)
BUILD_TIP_MM = 0.95
CLEAR_MIN_MM = 3.0
CLASH_MAX_MM3 = 0.5
