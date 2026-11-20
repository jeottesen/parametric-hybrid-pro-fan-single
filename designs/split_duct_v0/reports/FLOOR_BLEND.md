---
status: current
date: 2026-11-09
scope: why the underside of trial 35 bows down, the path.floor_blend fix, and the 0.06 s test of a straightened floor
designs: v2_fs_t35, v2_fs_t35_fl10, v2_fs_t35_fl05
data: evidence/rerun_t006, images/fs_t35_vs_fl10_silhouettes.png
supersedes: 
superseded_by: 
---
# The bowed floor of trial 35 and the straight-floor test (2026-11-09)

## Why the floor bows
The duct leaves the flange 65 degrees below horizontal (perpendicular to the flange face) and must arrive at the mouth 20 degrees below horizontal; the single cubic path between them sags below the chord (about 3 mm halfway). The passage then narrows from 16.8 mm to 3.7 mm about that path, so the floor (centre + u h/2, u points down) stays low until the section has narrowed: it is 6.1 mm off the straight line from the flange's lower edge to the mouth. The tip-clearance lift then raises the WHOLE path (ends included) by 1.5 mm to keep the lowest point 0.6 mm above the tip. Consequences found on the way: (1) trial 35's real mouth is 1.5 mm higher than `exit.z_center` says; (2) the lift hid a 0.13 mm overrun of the flange's lower back edge past the base plate (BELOW_PLATE); (3) trial 35 sits on the fold boundary (a 0.7 mm higher exit folds it). None of this is a design-space limit: the floor shape had no parameter.

## The change
`path.floor_blend` (bezier3d, 0 to 1, default 0 = every earlier design unchanged, tested): the floor is raised, never lowered, toward the straight line from the flange's lower edge to the mouth; the roof is not touched; the cut is smoothed and zero at both ends (`base_v2_cq.cut_at`, `size_at`, `frame_at`). The tip-clearance limit is unchanged. The variants also need the flange's floor-side extent trimmed (`flange.u_hi` 10.6 to 10.35) because the lift no longer hides the BELOW_PLATE overrun, and their mouth sits about 1.5 mm lower than trial 35's real one: trial 35 cannot be built with a higher exit (fold), and its lift cannot be removed without the change, so the mouth height is confounded with the floor in this test.

## Result at 0.06 s (flat / cone)
| design | net | uniformity8 | hot-end ratio | Q L/s | passage30 mm2 | duct mm3 | air low in the band (cone) | weakest 3 front sectors / mean (cone) |
|---|---|---|---|---|---|---|---|---|
| trial 35 | 1.086 / 1.199 | 0.131 / 0.142 | 0.121 / 0.095 | 0.62 / 0.61 | 294 | 4,314 | 0.48 | 0.63 |
| blend 0.5 (`v2_fs_t35_fl05`) | 1.056 / 1.252 | 0.086 / 0.084 | 0.121 / 0.062 | 0.63 / 0.63 | 297 | 4,040 | 0.78 | 0.56 |
| blend 1.0 (`v2_fs_t35_fl10`) | 0.995 / 1.163 | 0.070 / 0.045 | 0.115 / 0.051 | 0.59 / 0.59 | 303 | 3,802 | 0.87 | 0.44 |

Outside overhang at 45 degrees (direct mesher): 496 (trial 35), 420 (0.5), 389 mm2 (1.0). Blend 1.0 is infeasible (flow 0.59 L/s, under the 0.6 limit).

## What it says
A straighter floor does what the aerodynamic argument predicts for the hot end and the near-bed air: hot-end air falls (cone ratio 0.095 to 0.051) and a larger share of the jet stays within 2.5 mm of the bed (0.48 to 0.87). It also weakens the front sectors (weakest three over mean 0.63 to 0.44) and so uniformity, and the net score only gains on the cone at blend 0.5 (+4 %), while it loses on the flat bed (-3 %) and at blend 1.0 on both. Material and print: less plastic (-6 % at 0.5, -12 % at 1.0) and much less outside overhang. So: not a clear win on cooling, a clear win on plastic and print, and the right place to look is the front coverage, not the floor. The confound (mouth 1.5 mm lower) may explain part of the front weakening; a clean test needs the mouth at the same height, which means moving trial 35 away from its fold boundary.

## Next
Add `floor_blend` to the search space (it removes the coupling between the floor and the lift, so exit height and floor shape can be searched independently), widen `exit_z_bottom` upward, and fix the flange overrun properly (a `flange.u_hi` trim is a workaround). Renders: `images/fs_t35_vs_fl10_parts.png` and `_silhouettes.png`.
