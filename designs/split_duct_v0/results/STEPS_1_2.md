# Steps 1 and 2 (2026-11-06): overhang checker, angle-convention test, d0 to d4

> **Superseded 2026-11-06:** the support volumes, times and the slicer-profile description in this file used the old profile (wrong vendor base presets) and a volume counter that included retraction pushes. Corrected numbers and the fixed profile: `SLICER_FIXES_AND_RESULTS.md`. The geometric overhang results (`overhang_check.py`, area tables) and the angle-convention test are still valid.


Tools: `duct/overhang_check.py <name>` (print-frame check, ~1 s, deterministic), `duct/overhang_tests.py` (slope test pieces), `orca/slice.py --support-angle N` (new option). JSON per design: `overhang_<name>.json`. Print frame = ring plate flat ("- ear axis"), same rotation as `orca/slice.py`.

## Step 1: angle convention confirmed (Orca, support_threshold_angle)
Lean-to pieces with the underside sloped 25/40/50 deg from horizontal, support volume mm3:

| slope | threshold 30 (profile) | threshold 45 |
|---|---|---|
| 25 | 980 | 980 |
| 40 | 0 | 1073 |
| 50 | 0 | 0 |

So a higher threshold is stricter, as DESIGN.md R5.2 assumed. The checker agrees with Orca on all six cases (overhang area > 0 exactly where Orca made support). Fixed mount base alone: 0 mm2 at 30 and 45.

## Step 2: where the supports of d0 to d4 (and s1) are, overhang area mm2 in the print frame
| design | 30 deg passage | 30 deg outside | 45 deg passage | 45 deg outside |
|---|---|---|---|---|
| d0 | 244.5 | 375.7 | 345.3 | 375.7 |
| d1 | 309.5 | 255.5 | 393.8 | 382.7 |
| d2 | 279.9 | 361.2 | 346.4 | 373.9 |
| d3 | 281.2 | 429.6 | 317.3 | 429.6 |
| d4 | 339.7 | 335.8 | 411.7 | 441.4 |
| s1 | 341.6 | 333.3 | 413.2 | 437.9 |

Every candidate has 245 to 340 mm2 of passage ceiling shallower than 30 deg, so the real slices (22 to 25 % support) put support inside the air passages, where it cannot be removed. None of the five passes the R5.2 hard rule; that is the main finding for base v2 (teardrop or diamond roofs, section roll chosen in the print frame). Outside overhang is 255 to 445 mm2.
Caveat: area is a proxy; Orca support volume also depends on height and on bridging, and passage classification uses a 0.3 mm distance to the air solid.

## Comparison with the stock parts (Orca, profile threshold 30, best orientation of the 12 swept)
| part | best orientation | support mm3 | % of part | time | filament | overhang mm2 at 30 / 45 deg (whole part, no passage split) |
|---|---|---|---|---|---|---|
| stock Hybrid fan mount (08_...Fan_Mount) | ring plate flat (- ear axis) | 8523 | 60 % | 1h22m | 18.5 g | 721 / 943 |
| Pro fan bracket outlet (data/pro/01_...Outlet) | up = +X of its file frame | 0 | 0 % | 40m 32s | 10.4 g | 0 / 0 |
| BB Dual shroud (ref) | ring plate flat | 10296 | 62 % | 1h38m | 21.0 g | not checked |
| our d0 to d4 (mount base + duct) | ring plate flat | about 2800 to 3500 | 22 to 25 % | about 1h05 | 14 g | 546 to 640 at 30 (passage + outside), 663 to 858 at 45 |

Caveats: the Pro outlet alone is only the outlet half of the Pro bracket (the inlet piece, 02, is not included), and its print orientation is free because it is not tied to our mount, so it is not a like-for-like part. The stock Hybrid mount has passages too, but no air solid was used, so its overhang is not split into passage and outside.
