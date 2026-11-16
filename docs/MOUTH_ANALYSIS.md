# Mouth analysis: air contact on the outlet faces, Coanda, parameter range, circle to rectangle, distance range, entry rectangle

Part of the parameter analysis in #20 (stage 2, issue #21). Written overnight 2026-11-16 for the owner's review; numbers are from the files named in each section and every picture is made by a script in `duct/` (all discovery tools: no coverage, kept readable). Coordinates are the nozzle frame (millimetres, origin at the nozzle tip, z up) unless said otherwise. All simulations: fl05 conditions (cone scenario, 0.5 mm grid, 0.06 s, fan model 2, GPU, double precision, hot end turned 270 degrees, builder revision 3).

| tool | what | pictures |
| --- | --- | --- |
| `duct/mouth_contact.py <design> <sim folder> <out>` | the faces around the mouth, tagged inside / outside / rim, with the speed of the air next to each | `c1_rings_*.png`, `c2_faces_*.png` |
| `duct/mouth_jet.py <out> <design>=<sim folder> ...` | where the jet goes against where the duct points (Coanda) | `j1_jet_*.png` |
| `duct/mouth_study.py scan` + `duct/render_mouth_study.py` | what the builder does with mouths from a tiny circle to a large rectangle, and where it folds | `m1_*`, `m2_shapes.png`, `m3_corner_curve.png` |
| `duct/mouth_variants.py` | the fl05 variants (distance of the mouth, aim, exponent, extreme mouths), one change each | |
| `duct/mouth_compare.py` | simulated metrics of several designs side by side | |

## 1. Where the air touches the faces around the mouth

Only the faces on the passage touch the air. Every face of the exterior sees less than 0.5 m/s next to it, so the outside of the mouth does no work for the jet.

The faces of the printed fl05 duct within 14 mm of the mouth centre are tagged: **inside** = on the passage surface (`air.stl`), **outside** = any other face of the duct (the exterior), **rim** = the end face of the mouth. Each is also sorted into floor, roof or side (the floor is the +u side, the one that faces down at the mouth) and into the last 3 mm before the exit plane or the part behind it. The contact is the speed 0.6, 1.0 and 1.6 mm from the face, on the fluid side, from the simulated field (area-weighted; m/s with the project's 75 m/s per lattice unit scale).

| tag | place | last 3 mm: area (mm2) | speed (m/s) | behind: area (mm2) | speed (m/s) | above 1 m/s |
| --- | --- | --- | --- | --- | --- | --- |
| inside | floor | 48.1 | 7.51 | 158.3 | 3.50 | 100 % |
| inside | roof | 48.0 | 8.41 | 159.2 | 3.88 | 100 % |
| inside | sides | 15.5 | 6.53 | 71.4 | 3.52 | 100 % |
| outside | floor (underside) | 61.3 | 0.41 | 170.0 | 0.14 | 0 % |
| outside | roof (top) | 61.0 | 0.16 | 166.7 | 0.04 | 0 % |
| outside | sides | 28.3 | 0.15 | 90.4 | 0.06 | 0 % |
| rim | end face | 75.0 | 0.67 | | | 7 % |

![sections of the mouth region: passage wall and exterior coloured by the speed next to them, the mouth outline of the parameters in red](images/mouth/c1_rings_fl05.png)

- **Inside:** every inside face is touched, the air runs along the wall (99 to 100 % of the speed is tangential, nothing impinges), and the last 3 mm carry about twice the speed of the part behind (7.5 floor, 8.4 roof, 6.5 sides against 3.5 to 3.9). The roof sees the most, then the floor, then the sides.
- **Outside:** no face of the exterior is touched: 0.04 to 0.41 m/s, none above 1 m/s. The underside is the highest (0.41) because the jet entrains air along it. The exterior therefore has no flow role at the mouth: it only has to hold the passage, which is what the plan to build it as an offset of the passage shell assumes.
- **Rim:** the end face sees 0.67 m/s on average and 7 % of its area is above 1 m/s (the air at the lip edge).
- **What the parameters make:** the red outline is the mouth of `exit.w`, `exit.h` and `section.n`; the inner ring lies on it at the exit plane. The inner ring's thickness against the outer one is the wall: `exit.floor_wall` (1.27 mm) at the floor and `wall` (2.04 mm) on the roof and sides. 3 and 6 mm behind the exit plane the passage has drifted away from the mouth's centre (the path is still curving): the faces there are shaped by the path, not by the mouth parameters.

![the faces around the mouth, inside and outside, coloured by the speed next to them](images/mouth/c2_faces_fl05.png)

## 2. The Coanda effect in the simulations

We do not see the Coanda lift in fl05: the jet leaves exactly where the walls point and stays within 0.2 degrees of the aim for 8 mm.

For each design planes perpendicular to the aim, 0.5 to 12 mm downstream of the mouth centre, are cut through the velocity field. The jet on a plane is the cells faster than half the plane's peak; its flux-weighted direction is compared with the aim (the flow direction of the last section), and its centre with the aim line (`duct/mouth_jet.py`).

| distance (mm) | fl05, aim 20.3: jet direction minus aim | centre toward the floor (mm) | sideways (mm) | aim 10 variant: jet minus aim | centre toward the floor (mm) | sideways (mm) |
| --- | --- | --- | --- | --- | --- | --- |
| 0.5 | -0.0 | -0.17 | -0.65 | +2.9 | -0.21 | -0.66 |
| 2.0 | -0.1 | -0.20 | -0.95 | +2.9 | -0.17 | -0.88 |
| 4.0 | +0.0 | -0.11 | -1.27 | +3.0 | +0.02 | -1.24 |
| 8.0 | +0.1 | -0.14 | -2.01 | +4.6 | +0.29 | -1.93 |
| 10.0 | -1.1 | -0.15 | -2.44 | +6.3 | +0.51 | -2.54 |

(Positive = more downward than the aim; negative floor offset = toward the roof. Beyond 8 mm the jet nears the cone under the nozzle and is no longer free.)

![the jet direction and centre against distance, fl05 and the aim 10 variant](images/mouth/j1_jet_fl05_aim10.png)

- **fl05:** the jet follows the aim to 0.1 degrees up to 8 mm; its centre sits 0.1 to 0.2 mm toward the roof, and at the exit plane the flux centre lies 7 % of the half height toward the roof. Nothing bends upward.
- **Aim 10 variant:** the jet is 2.9 degrees steeper than the aim, not shallower, from the first plane on. The passage walls explain it: in the last 3 mm the roof slopes down at 24 degrees (fl05) or 19 degrees (aim 10) and the floor at 14 or 11 degrees, so the passage converges and the jet takes the mean direction of the walls (about 19 and 15 degrees), not the nominal aim of the path's end tangent. The aim of a design is therefore a nominal number: the direction of the jet is set by the last 3 to 6 mm of the walls, and the roof pushes it down.
- **Sideways drift:** in both designs the jet centre moves sideways, about 0.2 mm per mm of distance (0.65 mm at 0.5 mm, 2.0 mm at 8 mm), the way the path curves toward the nozzle. A split duct with its mouth off the symmetry plane should expect the same.
- **A real Coanda test** needs a curved roof at the mouth. The lip radius is limited to the floor wall minus 1.0 mm (a knife edge otherwise), 0.27 mm for fl05, and the superellipse roof is flat for most of its width, so fl05 has nothing for the jet to cling to. The exponent variants below change the corner curvature only.

## 3. The mouth parameters today, and where the folds come from

The mouth takes nine numbers, and half of the draws inside the search ranges fold the exterior, but the cause is the height of the exit point, not the size of the mouth: with the exit centre held still, every mouth from 4 x 3 to 30 x 12 mm builds without a fold.

| parameter | what it does | search range | spec limit | fl05 |
| --- | --- | --- | --- | --- |
| `exit.w` | mouth width (mm) | 14 to 26 | 2 to 40 | 16.05 |
| `exit.h` | mouth height (mm) | 3 to 7 | 2.5 to 15 | 3.71 |
| `section.n` | superellipse exponent of **every** section, entry included | 2.5 to 6 | 2 to 20 | 3.76 |
| `exit.x_center` | sideways position of the mouth | -4 to 4 | none | -3.67 |
| `exit_z_bottom` | height of the mouth's bottom above the tip; the search sets `z_center` = bottom + h / 2 | 1.7 to 5 | none | 1.99 |
| `exit.floor_wall` | wall under the mouth | 1.2 to 2.0 | 0.8 to 4 | 1.27 |
| `lip_frac` | lip radius = frac x (floor wall - 1.0): a flare of the passage at the mouth | 0 to 1 | `lip_r` 0 to 2 | 0.0055 mm |
| `aim_elev` | direction the air leaves in, below horizontal | 0 to 30 | -5 to 45 | 20.3 |
| `exit.y` | distance of the mouth from the nozzle axis | 12 to 16.2 | none | 14.77 |

**Fold scan** (`duct/mouth_study.py scan`): fl05's passage with 378 mouths, 9 widths (4 to 30 mm), 6 heights (3 to 12 mm), 7 exponents (2 to 50). Each cell uses the gates of the check stage that need no solid (fold, smallest passage 3 mm, wall thickness) and keeps the passage fold (air loft) apart from the exterior fold (outer loft). Tip clearance, clash and the heater-block fit are not in these gates.

| the mouth keeps | ok | exterior-only fold | passage fold | rejected by the spec |
| --- | --- | --- | --- | --- |
| its bottom (how the search places it) | 90 | 180 | 54 | 54 (n = 50) |
| its centre P3 | 324 | 0 | 0 | 54 (n = 50) |

![width against height per exponent, mouth keeping its bottom: ok / exterior-only fold / passage fold / rejected](images/mouth/m1_status_fl05_bottom.png)

![the same, mouth keeping its centre](images/mouth/m1_status_fl05_centre.png)

- **Bottom kept:** the cells that pass are exactly those with h of 4 mm or less (h of 3 mm only at n of 10 and 20), whatever the width. Inside the search range (48 cells) half pass and half fold the exterior; h of 5 to 9 mm folds the exterior and h of 12 mm folds the passage too.
- **Centre kept:** nothing folds, at any width, height or exponent.
- **Why:** `exit_h` changes `z_center` through the bottom, so a taller mouth moves the exit point up by half the extra height. fl05's path then folds the exterior between stations 3 and 5 (t 0.08 to 0.26, where the outer shell blends into the flange), and the passage only at the extreme. The mouth size itself does not fold anything.
- **Same place elsewhere:** the other fl05 variants that fail the check all fold the outer loft at the same stations: exit.y of 17.5, 19 and 21 mm (with thin walls, p1 down to 0.13 mm), aim of 25 and 30 degrees, and the 6 x 6 mm circle. Not one passage fold outside the 12 mm mouth.

This is the layering rule again: the mouth size should not move the exit point P3. Parametrise the mouth by its centre and let tip clearance be a checked relation (floor height = z_center - h / 2 - floor_wall) instead of letting `exit_h` push P3 up.

## 4. Can the mouth go from a tiny circle to a large rectangle?

Not today, for two reasons, and only one is a limit of the mouth family: the search ranges exclude both ends, and the exterior folds a tall mouth.

- **Family:** the mouth is one superellipse with the exponent of every section, so n is also the shape of the entry. n = 2 is an ellipse (a circle when w = h), a large n a rectangle.
- **Tiny circle:** the spec allows it (w and h down to 2 and 2.5 mm, n = 2); the search range does not (w from 14, h from 3). A 6 mm circle bottom-anchored fails the check with exterior folds at stations 3 to 5, not a passage fold.
- **Large rectangle:** the spec stops at n = 20; the search at n = 6. A rectangle needs the corner within about 0.2 mm (half a 0.4 mm line) of the sharp one: n of 28 for 16 x 3.7 mm, 46 for 26 x 7, 56 for 30 x 12.

| mouth (mm) | n = 6 (search max): corner from the box | n = 10 | n = 20 (spec max) | n for 0.2 mm |
| --- | --- | --- | --- | --- |
| 16.05 x 3.71 (fl05) | 0.90 mm | 0.55 | 0.28 | 28 |
| 26 x 7 | 1.47 | 0.90 | 0.46 | 46 |
| 30 x 12 | 1.76 | 1.08 | 0.55 | 56 |
| 6 x 6 | 0.46 | | | 14 |

![the outlines of the mouth at the search range corners and at the extremes](images/mouth/m2_shapes.png)

![how far the corner is from the box against the exponent](images/mouth/m3_corner_curve.png)

- The 48 points of the outline are not the problem: the polygon stays within 0.003 to 0.03 mm of the exact superellipse for every case above, n of 46 included.
- A corner at 0.2 mm from the sharp one is below what a 0.4 mm nozzle prints. Within the spec (n 20) fl05's mouth is at 0.28 mm: near enough. The 26 x 7 mm mouth (0.46 mm) and bigger are not.
- Where it falls short: the spec limit of n (20 against about 50), the search range of n (6), one exponent for the whole passage (so a rectangular mouth makes a rectangular entry; see section 6 for the entry), and the exterior folding that blocks every mouth taller than 4 mm when `exit_h` moves P3.

## 5. The distance of the mouth from the nozzle, and where the aim lands

The net score improves as the mouth comes closer to the nozzle, but the real variable is where the aim line meets the nozzle axis (PX): net peaks when that point is 1.2 to 1.6 mm under the tip, falls slowly below it (2.4 mm: -5 %) and fast above it (at the tip level -11 %, 1.4 mm above -18 %). That supports the PX of 1.25 mm of `PATH_STUDY.md` section 6.

Variants of fl05 (`duct/mouth_variants.py`), everything else unchanged; simulations at the fl05 conditions. The aim point is the depth under the tip at which the line from the mouth centre along the aim crosses the nozzle axis (the same PX as in `PATH_STUDY.md` section 6).

| design | exit.y (mm) | aim | aim point under the tip (mm) | net | uniformity8 | weakest front | hot-end wash | low share | flux height (mm) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `m_aim_10` | 14.77 | 10.0 | -1.44 (above the tip) | 1.040 | 0.148 | 0.804 | 0.286 | 0.55 | 2.47 |
| `m_aim_15` | 14.77 | 15.0 | -0.04 (at the tip level) | 1.131 | 0.120 | 0.819 | 0.273 | 0.63 | 2.11 |
| `m_ey_13p5` | 13.5 | 20.3 | 1.15 | **1.286** | 0.112 | 0.893 | 0.259 | 0.70 | 1.81 |
| fl05 | 14.77 | 20.3 | 1.62 | 1.273 | 0.089 | 0.803 | 0.245 | 0.77 | 1.32 |
| `m_ey_15p4` | 15.4 | 20.3 | 1.85 | 1.270 | 0.084 | 0.779 | 0.240 | 0.79 | 1.13 |
| `m_ey_16` | 16.0 | 20.3 | 2.07 | 1.252 | 0.074 | 0.735 | 0.232 | 0.82 | 0.86 |
| `m_ey_16p8` | 16.8 | 20.3 | 2.37 | 1.221 | 0.055 | 0.647 | 0.222 | 0.85 | 0.45 |

- **Distance:** from 13.5 to 16.8 mm net falls from 1.286 to 1.221 (-5 %), and the weakest front sector from 0.893 to 0.647 (-28 %). The flow itself does not change (duct 0.383 to 0.385 L/s, fan 0.55 L/s, 72.9 Pa in every row): what changes is where the jet lands. A farther mouth drops the jet lower on the cone (the flux height falls from 1.81 to 0.45 mm), which lowers the hot-end wash and the share of the cooling that reaches the part's front.
- **Aim 15 and 10 degrees:** at 15 degrees the aim line reaches the axis at the tip level and net is already 11 % lower (hot-end wash +11 %); at 10 degrees the aim line passes 1.4 mm above the tip, the jet goes at the nozzle and the heater block, the hot-end wash rises by 17 % and net falls by 18 %. That is the case the PX depth of 0.5 to 2 mm is meant to avoid. The entry-rectangle versions (`me_*`) give the same numbers within 0.5 %.
- **The optimum lies at the clearance limit.** The distance of the mouth cannot get below about 13 mm: at exit.y = 13 the duct is 2.9 mm from the heater block, at 12.5 it is 2.4 and at 11 it is 0.9 mm (limit 3.0). So the earlier "solved" distance (from the clearance target, `duct/place_exit.py`) is the best one for fl05's aim, but only because the aim line then meets the axis at 1.2 mm under the tip. Move the aim and the distance moves with it: +1.5 mm of distance per 10 degrees of aim keeps the aim point.
- **The far end is not reachable with fl05's path:** exit.y of 17.5, 19 and 21 mm fold the exterior (and the wall gets as thin as 0.13 mm at 21 mm); aim 25 and 30 degrees fold the exterior too. Never the passage.
- **Jet and aim:** at 4 mm from the mouth the jet follows the aim to 0.3 degrees at 13.5 mm and 0.7 degrees at 16.8 mm, so the aim point above is where the jet goes, to a good approximation.

## 6. The constant entry rectangle (#4) and what it changes

Making the entry a true rectangle changes the passage near the entry and nothing at the mouth: net 1.274 against fl05's 1.273, and the duct flow is the same to the third digit (0.385 L/s). On this evidence the superellipse entry of fl05 is not what limits its airflow.

**What was built** (`section.entry_rect`, `base_v2_cq.exponent_at`, `tests/test_entry_rect.py`): the sections start as a rectangle the size of the blower opening (a superellipse of exponent 100, corner 0.1 mm from sharp) and round to `section.n` over `blend_mm` of path length, the corner rounding (about 1 / n) changing linearly with a smooth start and end. Absent, the geometry and the design ids are unchanged. Extra loft stations along the blend are added unless one would sit within 0.6 mm of a mandatory one (a first version put one 0.015 of t from the flange end station and produced a numerical fold of -0.01 mm in half the variants: found by the scan, fixed, tested). `v2_fs_t35_fl05_er` = fl05 with `entry_rect` {n 100, blend 10 mm}.

| | fl05 | fl05 + entry rectangle |
| --- | --- | --- |
| air in the passage | 5,658 mm3 | 5,883 mm3 (+4 %) |
| clearance to the heater block | 4.65 mm | 4.66 mm |
| lowest point above the tip | 0.91 mm | 0.91 mm |
| passage overhang at 30 / 45 degrees | 299 / 425 mm2 | 306 / 433 mm2 |
| 3D wall p1 | 1.26 mm | 1.11 mm |

Simulation (fl05 conditions), from `duct/mouth_compare.py`:

| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| v2_fs_t35_fl05 | 1.273 | 1.395 | 0.089 | 0.803 | 0.245 | 0.77 | 1.32 | 0.385 | 0.550 | 72.9 |
| v2_fs_t35_fl05_er | 1.274 (+0 %) | 1.396 (+0 %) | 0.089 (-0 %) | 0.805 (+0 %) | 0.245 (-0 %) | 0.77 (+0 %) | 1.32 (-1 %) | 0.385 (-0 %) | 0.557 (+1 %) | 72.7 (-0 %) |

- **No change at the mouth:** the speeds next to every face group agree with fl05's to 0.03 m/s (`c3_rings_fl05_er.png` is the same picture as `c1_rings_fl05.png`), the jet direction agrees to 0.1 degrees and the jet centre to 0.02 mm.
- **The fan sees a little less resistance:** the fan flow goes up 1 % (0.550 to 0.557 L/s) and its pressure down 0.3 % (72.9 to 72.7 Pa), but the flow through the duct does not change (0.385 L/s), so the extra goes to the leak path around the duct, not through it. The score does not move (+0.1 %).
- **Caveat:** the grid is 0.5 mm, and the corner that the entry rectangle fills (the region between the rectangle and fl05's n = 3.76 curve, about 2.9 mm along the diagonal) is six cells across: resolved, but the stagnant air in it is exactly what a 0.5 mm grid would smear. A finer run of both entries (0.25 mm does not fit in memory here; a cropped window of the entry would) would settle it.
- **Cost:** the entry rectangle makes the exterior fold slightly more often: with the mouth's bottom kept, 20 of the 48 cells inside the search range build (24 for fl05), because the outer shell now starts square (`m1_status_fl05_er_bottom.png`); with the exit centre kept nothing folds, as before. The distance variants lose exit.y = 16.8 (it builds for fl05 but folds the exterior with the entry rectangle).

### 6.1 The exponent is what limits the flow, through the mouth area

The airflow through the duct is set by the exit area, and the exponent of the superellipse sets the exit area: a squarer mouth carries more air in proportion, and it is the only change in this study that moved the duct flow.

fl05 (and, in the second block, the entry-rectangle design) with `section.n` changed, everything else unchanged. The exponent is the shape of every section, entry included.

| `section.n` | exit area (mm2) | duct Q (L/s) | fan Q (L/s) | fan dP (Pa) | net | weakest front | uniformity8 | hot-end wash |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2.5 | 50.2 | 0.347 (-10 %) | 0.512 | 74.1 | 1.209 (-5 %) | 0.744 (-7 %) | 0.082 | 0.235 |
| 3.76 (fl05) | 54.6 | 0.385 | 0.550 | 72.9 | 1.273 | 0.803 | 0.089 | 0.245 |
| 6 | 57.3 | 0.400 (+4 %) | 0.566 | 72.3 | 1.295 (+2 %) | 0.817 (+2 %) | 0.087 | 0.249 |
| 10 | 58.6 | 0.410 (+6 %) | 0.577 | 72.0 | 1.307 (+3 %) | 0.844 (+5 %) | 0.091 | 0.253 |

- **Flow follows the exit area almost one to one:** area -8 %, +5 %, +7 % gives duct flow -10 %, +4 %, +6 %. The passage behind the mouth is not the bottleneck at these sizes; the throat is.
- **The entry rectangle does not add to it:** `me_n_2p5`, `me_n_6` and `me_n_10` give the same duct flow and score as `m_n_2p5`, `m_n_6`, `m_n_10` (0.347, 0.400, 0.410 L/s; net 1.207, 1.296, 1.307). So the superellipse costs flow at the mouth (a round mouth wastes its corners), not at the inlet: a rounder entry does no harm, a rounder mouth does.
- **Jet and Coanda:** the jet direction changes by 0.4 degrees at most between n of 2.5 and 10 (`j3_jet_n_aim15.png`: -0.4, +0.0 and +0.3 degrees at 4 mm), so the curvature of the mouth's corners does not bend the jet either.
- **Direction to follow:** n of 10 and above is better in every column but the hot-end wash (+3 %), and the corner of a 16 x 3.7 mm mouth is 0.55 mm from a sharp one at n = 10, 0.28 mm at n = 20. The search range (n 2.5 to 6) stops before the gain does.

![the jet direction and centre against distance for n 2.5, 3.76 and 10, and aim 15](images/mouth/j3_jet_n_aim15.png)

## 7. What the opening needs parameter-wise, and where the parameters fall short

Five changes would let the search reach any mouth from a small circle to a large rectangle, in the order the layers need them (constants > exit > path > passage > walls).

| # | what is wrong today | evidence | what to do |
| --- | --- | --- | --- |
| 1 | The mouth height moves the exit point: the search sets `z_center` = `exit_z_bottom` + `exit_h` / 2, so a taller mouth lifts P3 | with the bottom kept, 90 of 324 buildable mouths pass and every fold is in the exterior but one; with P3 kept, 324 of 324 (section 3) | parametrise the mouth by its centre P3; make the tip clearance a check (floor = z_center - h / 2 - floor_wall, at least 0.9 mm) |
| 2 | The aim and the distance are coupled: for a fixed aim the distance moves the aim point on the nozzle axis | net peaks with the aim point 1.2 to 1.6 mm under the tip, -11 % at the tip level, -18 % above it (section 5) | take PX (the aim point, 1.25 mm, or a range of 0.5 to 2) as the parameter and derive the aim from P3 and PX; the heater-block clearance (about 13 mm of distance for fl05) stays a check |
| 3 | The exponent range stops before the gain does | n 2.5 / 3.76 / 6 / 10: duct flow -10 / 0 / +4 / +6 %, net -5 / 0 / +2 / +3 % (section 6.1); the spec allows n up to 20, the search up to 6 | search n up to 20, and let the corner come within printer resolution: n of 28 for a 16 x 3.7 mm mouth, 46 for 26 x 7 mm |
| 4 | One exponent for the whole passage | the entry rectangle changes nothing in the flow (section 6), so the entry does not need its own shape; but squarer sections everywhere fold the exterior more (n of 6 and above with the bottom kept) | keep one exponent for now; revisit when the exterior is an offset of the passage |
| 5 | Mouth sizes: w 14 to 26, h 3 to 7 | flow follows the exit area almost one to one (section 6.1), and the spec allows 2 to 40 by 2.5 to 15 | widen the ranges once 1 is in place (nothing folds with P3 kept, from 4 x 3 to 30 x 12 mm); tip clearance limits h (floor wall 1.27 mm: h of about 3.3 mm at fl05's centre height, more when P3 is higher) |

**What the exterior does not need to carry.** At the mouth no exterior face touches the air (section 1): the outside is free to be anything that holds the passage, which is what the offset-shell plan asks for. Every fold found in this study sits in the outer loft near the flange (stations 3 to 5), and the passage never folds below a mouth of 12 mm: the folds are an exterior-construction limit, not a limit of the passage or of the mouth.

**The entry (#4).** The inlet superellipse does not choke fl05: the true rectangle leaves duct flow and score where they were (section 6). What restricts the flow is the throat, the mouth (section 6.1). If the inlet is to be nailed down first, the evidence says the mouth area is the thing to fix first, and the entry rectangle can stay optional.

**Open:** the effect of the mouth's centre height and x position on the cooling at fixed PX; a finer grid test of the entry rectangle (a cropped window); and the exterior as an offset shell, after which the distance limit of 16.8 mm (fold) and the folds at aim 25 and 30 degrees should be retested.
