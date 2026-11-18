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

## 5. The distance of the mouth from the nozzle, and the aim

Two things move the score, and the aim moves it more: a steeper aim is clearly better between 10 and 20 degrees (about +2.4 % of net per degree), and a closer mouth is better by about 1.5 % per mm. Holding the aim point on the nozzle axis (PX) does not hold the score: with PX fixed, a farther mouth needs a shallower aim and loses 5 % at 15 mm and 11 % at 16.5 mm.

Variants of fl05 (`duct/mouth_variants.py`), everything else unchanged; simulations at the fl05 conditions. "Aim point" is the depth under the tip at which the line from the mouth centre along the aim crosses the nozzle axis (the PX of `PATH_STUDY.md` section 6).

**Distance at a fixed aim (20.3 degrees)**

| design | exit.y (mm) | aim point (mm) | net | uniformity8 | weakest front | hot-end wash | low share | flux height (mm) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `m_ey_13p5` | 13.5 | 1.15 | **1.286** | 0.112 | 0.893 | 0.259 | 0.70 | 1.81 |
| fl05 | 14.77 | 1.62 | 1.273 | 0.089 | 0.803 | 0.245 | 0.77 | 1.32 |
| `m_ey_15p4` | 15.4 | 1.85 | 1.270 | 0.084 | 0.779 | 0.240 | 0.79 | 1.13 |
| `m_ey_16` | 16.0 | 2.07 | 1.252 | 0.074 | 0.735 | 0.232 | 0.82 | 0.86 |
| `m_ey_16p8` | 16.8 | 2.37 | 1.221 | 0.055 | 0.647 | 0.222 | 0.85 | 0.45 |

**Aim at a fixed distance (14.77 mm)**

| design | aim | aim point (mm) | net | uniformity8 | weakest front | hot-end wash | low share | flux height (mm) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `m_aim_10` | 10.0 | -1.44 (above the tip) | 1.040 | 0.148 | 0.804 | 0.286 | 0.55 | 2.47 |
| `m_aim_15` | 15.0 | -0.04 (at the tip level) | 1.131 | 0.120 | 0.819 | 0.273 | 0.63 | 2.11 |
| fl05 | 20.3 | 1.62 | 1.273 | 0.089 | 0.803 | 0.245 | 0.77 | 1.32 |
| `mo_aim_25` (offset exterior) | 25.0 | 3.04 | 1.313 | 0.071 | 0.778 | 0.235 | 0.83 | 0.95 |
| `mo_aim_30` (offset exterior) | 30.0 | 4.69 | **1.367** | 0.063 | 0.764 | 0.227 | 0.86 | 0.58 |

Aims of 25 and 30 degrees fold the exterior with fl05's walls, so these two were built with the offset exterior (`exterior.mode offset`, section 10); 35 and 40 degrees fold the offset exterior too (the passage bend is tighter than the wall).

**Distance with the aim point held at 1.25 mm** (the aim shallows as the mouth moves away; the mouth is raised 0.06 and 0.09 mm at 15 and 16.5 mm to keep the tip clearance)

| design | exit.y (mm) | aim | net | uniformity8 | weakest front | hot-end wash | flux height (mm) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `m_px_13p5` | 13.5 | 20.7 | 1.289 | 0.113 | 0.895 | 0.258 | 1.79 |
| `m_px_15` | 15.0 | 19.0 | 1.209 | 0.096 | 0.795 | 0.252 | 1.54 |
| `m_px_16p5` | 16.5 | 17.4 | 1.138 | 0.074 | 0.683 | 0.244 | 1.21 |

- **The aim matters most.** From 10 to 20.3 degrees net goes 1.040, 1.131, 1.273 (+22 %), and the hot-end wash falls from 0.286 to 0.245: the shallow jets go at the nozzle and the heater block (at 10 degrees the aim line passes 1.4 mm above the tip). The score keeps rising to 30 degrees (1.313 at 25, 1.367 at 30, +7 % over fl05) while the hot-end wash falls (0.227), but the front coverage pays for it: the weakest sector falls from 0.803 to 0.764 (-5 %) and uniformity8 from 0.089 to 0.063 (-29 %), because a steeper jet lands lower on the cone (flux height 0.58 mm, the aim point 4.7 mm under the tip). Where the net score peaks is above 30 degrees and not reachable yet; the weighting of the score (cooling minus half the hot-end wash) hides the loss of front coverage, which the owner may want to weigh. The PX analysis of `PATH_STUDY.md` section 6 allows 15 to 45 degrees: these results say the shallow end is the poor one.
- **The distance matters less.** At a fixed aim, 13.5 to 16.8 mm goes 1.286 to 1.221 (-5 %) and the weakest front sector falls from 0.893 to 0.647 (-28 %). The flow does not change (duct 0.383 to 0.385 L/s, fan 0.55 L/s, 72.9 Pa in every row): the jet lands lower on the cone (flux height 1.81 to 0.45 mm), which spreads the cooling thinner over the front.
- **The aim point is not the controlling variable.** Held at 1.25 mm, net still falls 1.289, 1.209, 1.138 with the distance, because the aim has to shallow to hold it and the shallower aim costs about what the aim series says (about 2.4 % per degree). An earlier reading of the first tables as "the aim point peaks at 1.2 to 1.6 mm" was the distance and the aim moving together; the three tables above separate them. The aim point is useful as a check (keep it between 0.5 and 2 mm under the tip), not as the parameter.
- **The optimum distance lies at the clearance limit.** The mouth cannot get below about 13 mm: at exit.y = 13 the duct is 2.9 mm from the heater block, at 12.5 it is 2.4 and at 11 it is 0.9 mm (limit 3.0). So the distance that `duct/place_exit.py` solves from the clearance target is the best one for fl05's aim.
- **The far end is not reachable with fl05's path:** exit.y of 17.5, 19 and 21 mm fold the exterior (and the wall gets as thin as 0.13 mm at 21 mm), as does 18 mm with the aim point held; aim 25 and 30 degrees fold it too. Never the passage.
- **Jet and aim:** at 4 mm from the mouth the jet follows the aim to 0.3 degrees at 13.5 mm and 0.7 degrees at 16.8 mm.
- The entry-rectangle versions (`me_*`) give the same numbers within 0.5 %.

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

### 6.2 Does the rounded entry feed the internal folds? (the hypothesis behind #4's rectangle)

No: the entry rectangle leaves the number of passage folds exactly as it was, and the fold margin of the passage moves by hundredths of a millimetre.

The hypothesis was that the rounded corners at the entry are carried by the sections and lofts all the way to the mouth and so contribute to the internal (air loft) folds seen when the mouth size is varied. The same 324-cell scan of mouth sizes (section 3) was run on fl05 and on fl05 with the entry rectangle, bottom kept and centre kept, comparing cell by cell (`duct/mouth_study.py scan --reference`).

| | passage folds | exterior-only folds | ok | air-loft fold margin, change per cell | outer-loft fold margin, change per cell |
| --- | --- | --- | --- | --- | --- |
| bottom kept, fl05 | 54 | 180 | 90 | | |
| bottom kept, entry rectangle | 54 (the same 54 cells, all h = 12 mm) | 189 | 81 | -0.030 to +0.003 mm (mean absolute 0.007) | -0.038 to 0.000 mm |
| centre kept, both | 0 | 0 | 324 | 0.000 (every cell 0.300 mm) | -0.031 to -0.003 mm |

- **Internal folds:** all 54 passage folds are the 12 mm mouths with the bottom kept (P3 8 mm above the tip, a steeper path), in both versions; their margin is -0.23 to -0.10 mm in fl05 and moves by at most 0.03 mm. With P3 held, the air-loft margin is the same 0.300 mm in every cell of both versions: the entry shape does not enter it at all.
- **Exterior folds:** the entry rectangle makes things slightly worse, not better: nine cells turn from ok to exterior-only fold (h = 4 mm at n = 6, all widths), because the outer shell now starts square and has to blend into the flange.
- **Why the corners do not travel:** the air loft fold test compares each outline vertex's advance along the flow from station to station; rounding the entry changes the outline at the first stations only, and the stations that decide the fold in the mouth scan are the ones near the flange and the mouth (t 0.08 to 0.26, and the last). What does fold the passage is the path's geometry (how high P3 is, how steeply the path must climb), which the sections do not set.
- **Where the entry shape could still matter:** the exterior (a square entry makes it a little worse) and the exit-to-entry coupling through one exponent n, which stays untested for the passage alone.

## 7. What the opening needs parameter-wise, and where the parameters fall short

Five changes would let the search reach any mouth from a small circle to a large rectangle, in the order the layers need them (constants > exit > path > passage > walls).

| # | what is wrong today | evidence | what to do |
| --- | --- | --- | --- |
| 1 | The mouth height moves the exit point: the search sets `z_center` = `exit_z_bottom` + `exit_h` / 2, so a taller mouth lifts P3 | with the bottom kept, 90 of 324 buildable mouths pass and every fold is in the exterior except the 12 mm mouths; with P3 kept, 324 of 324 (section 3) | parametrise the mouth by its centre P3; make the tip clearance a check (floor = z_center - h / 2 - floor_wall, at least 0.9 mm) |
| 2 | The aim cannot be searched where it matters: 25 and 30 degrees fold the exterior, and net is still rising at 20 | net 1.040, 1.131, 1.273 for aim 10, 15, 20.3 (+2.4 % per degree), and the distance costs 1.5 % per mm (section 5) | keep the aim and the distance as separate parameters, search the aim up to at least 30 degrees once the exterior no longer folds, and check the aim point (0.5 to 2 mm under the tip) as a relation instead of making it the parameter; the heater-block clearance (about 13 mm of distance for fl05) stays a check |
| 3 | The exponent range stops before the gain does | n 2.5 / 3.76 / 6 / 10: duct flow -10 / 0 / +4 / +6 %, net -5 / 0 / +2 / +3 % (section 6.1); the spec allows n up to 20, the search up to 6 | search n up to 20, and let the corner come within printer resolution: n of 28 for a 16 x 3.7 mm mouth, 46 for 26 x 7 mm |
| 4 | One exponent for the whole passage | the entry rectangle changes nothing in the flow (section 6), so the entry does not need its own shape; but squarer sections everywhere fold the exterior more (n of 6 and above with the bottom kept) | keep one exponent for now; revisit when the exterior is an offset of the passage |
| 5 | Mouth sizes: w 14 to 26, h 3 to 7 | flow follows the exit area almost one to one (section 6.1), and the spec allows 2 to 40 by 2.5 to 15 | widen the ranges once 1 is in place (nothing folds with P3 kept, from 4 x 3 to 30 x 12 mm); tip clearance limits h (estimate, not tested: floor wall 1.27 mm and a 0.9 mm limit leave h of about 3.3 mm at fl05's centre height, more when P3 is higher) |

**What the exterior does not need to carry.** At the mouth no exterior face touches the air (section 1): the outside is free to be anything that holds the passage, which is what the offset-shell plan asks for. Every fold found in this study sits in the outer loft near the flange (stations 3 to 5), and the passage never folds below a mouth of 12 mm: the folds are an exterior-construction limit, not a limit of the passage or of the mouth.

**The entry (#4).** The inlet superellipse does not choke fl05: the true rectangle leaves duct flow and score where they were (section 6). What restricts the flow is the throat, the mouth (section 6.1). If the inlet is to be nailed down first, the evidence says the mouth area is the thing to fix first, and the entry rectangle can stay optional.

**Open:** the effect of the mouth's centre height and x position on the cooling at fixed PX; a finer grid test of the entry rectangle (a cropped window); and the exterior as an offset shell, after which the distance limit of 16.8 mm (fold) and the folds at aim 25 and 30 degrees should be retested.

## 8. How far the aim can turn in every direction before the loft folds

The aim can turn freely toward the side the nozzle is on and not at all back toward the blower: with fl05's walls the exterior limits it to 20 degrees straight ahead and 35 degrees to the +x side, and the passage itself only folds once the aim points back toward the blower.

fl05's passage with the aim (`path.aim.elev`, `path.aim.az`) set to every combination of 13 azimuths (-180 to 180 degrees in 30 degree steps; 0 = away from the blower, -y; positive toward +x) and 14 elevations (-5 to 60 degrees below horizontal; the spec allows -5 to 45, the rest is rejected). The exit point, the path handles, the mouth and the walls stay fl05's; each cell uses the same gates as section 3 and keeps the passage fold (air loft) apart from the exterior fold (outer loft). The three constructions are fl05 (flange blend), fl05 with the entry rectangle, and fl05 with the offset exterior (`exterior.mode offset`: the air shell grown by the wall, no flange).

![the aim turned in every direction: ok, exterior-only fold, passage fold, other, for the flange exterior, the entry rectangle and the offset exterior](images/mouth/m4_angle_maps.png)

Highest aim elevation that builds (all lower elevations down to -5 build too, unless said), by azimuth, in degrees:

| azimuth | fl05 (flange) | with the entry rectangle | offset exterior | what stops the rest |
| --- | --- | --- | --- | --- |
| 0 (away from the blower) | 20 | 20 | 30 | exterior |
| +30 | 30 | 30 | 40 | exterior |
| +60 | 35 | 35 | 45 (the spec limit) | exterior |
| +90 (toward +x) | 35 | 30 | 45 (the spec limit) | exterior |
| -30 | 10 | 5 | 20 | exterior |
| -60 | 0 | -5 | 10 | exterior |
| -90 (toward -x) | none | none | 10 | exterior |
| -120 | none | none | none | exterior, and above 30 degrees the builder refuses the path (within 11 to 17 degrees of vertical, the level-floor frame is ill-defined) |
| +120 | none | none | none | exterior; the passage folds at elevations of 0 and below |
| +150, +180, -150, -180 | none | none | none | the passage folds at 9 to 10 of 11 elevations (the aim points back at the blower) |

- **Passage folds only in the back half:** all 37 passage folds in each construction are at azimuths of 120 degrees and beyond (toward the blower); in the front half-plane (-90 to +90) the air loft never folds at any elevation up to 45. So the limits the aim has in front of the nozzle are limits of the exterior, not of the passage.
- **The exterior sets everything else.** The flange blend limits the elevation at 0 degrees azimuth to 20 degrees. The offset exterior, which has no blend, gains 10 degrees there and at +30, 10 at +60 and +90 (up to the spec's 45) and opens the whole -90 side up to 10 degrees. Beyond that the offset exterior still folds on the inside of tight bends (aim 35 and 40 at 0 degrees): the passage bend is tighter than the wall thickness there.
- **The entry rectangle costs a little:** 35 cells build against 38 for fl05 (the cells at azimuth +90 elevation 35, -30 elevation 10 and -60 elevation 0), never a passage fold more or less.
- The other cells in the polar maps (purple) are the builder refusing the path near vertical, and the wall check failing at one to three cells.

## 9. How the aim is turned, and what it does to the mouth (side and top view)

The aim bends the path but not the sections: up and down it works (the mouth follows the elevation exactly), left and right it does not: with the builder's default the mouth plane faces about 12 degrees whatever azimuth is asked, so the aim scan of section 8 measured paths whose mouth did not turn.

**How the rotation is done.** The path is one cubic Bezier curve from the blower (P0) to the mouth centre (P3) with two handles: P1 = P0 + the blower's flow direction x `lead_in`, P2 = P3 - the aim direction x `lead_out`. The aim is `path.aim.elev` (degrees below horizontal) and `path.aim.az` (degrees from -y, away from the blower, positive toward +x). Turning the aim swings the last handle about P3: P0, P3 and both handle lengths stay put, the centre line bends differently, and its end tangent points where asked (it does, to 0.2 degrees, at every azimuth from -90 to +90). The sections are then placed along the curve by frames (`_frames_from`): the pitch follows the tangent exactly, but the yaw is rate limited, |d yaw| <= `path.yaw_rate_k` x ds / half width (default 0.08), so that the far edge of a wide outline cannot move backwards between two stations (the fold test). Over the roughly 20 mm of path where the tangent turns, that lets the sections yaw only about 12 degrees.

![side view: the aim 0 to 40 degrees below horizontal, the passage cut through the mouth centre](images/mouth/a1_side_view.png)

![top view: the aim turned from -60 to +90 degrees, default frames above, a higher yaw-rate limit with the offset exterior below](images/mouth/a2_top_view.png)

- **Up and down (side view):** the mouth plane's elevation equals the asked elevation (0.0 to 0.1 degrees). The passage is a bowl that widens behind the mouth (y 18 to 30 mm) and narrows to the mouth; the exterior turns orange at 30 and 40 degrees because the outer shell folds against the flange blend, never the passage.
- **Left and right (top view):** the path's end tangent (dashed) turns to the asked azimuth, the mouth plane (red) stays at 9 to 12 degrees. The jet follows the walls, so it would not turn either (the aim 10 variant of section 2 showed the jet following the walls, not the nominal aim).
- **Raising the yaw-rate limit lets the mouth turn, at a price** (mouth plane azimuth reached / verdict, elevation 20.3 degrees):

| asked azimuth | k = 0.08 | k = 0.15 | k = 0.2 | k = 0.3 | k = 0.45 | k = 0.6 | k = 1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **flange exterior** | | | | | | | |
| 15 | 12 / ok | 20 / ok | 25 / exterior fold | 30 / exterior fold | 26 / exterior fold | 23 / exterior fold | 17 / passage fold |
| 30 | 12 / ok | 22 / ok | 29 / ok | 34 / exterior fold | 32 / exterior fold | 31 / exterior fold | 30 / passage fold |
| 45 | 12 / ok | 22 / ok | 29 / ok | 43 / exterior fold | 45 / exterior fold | 45 / exterior fold | 45 / passage fold |
| 60 | 12 / ok | 22 / ok | 29 / ok | 43 / exterior fold | 60 / exterior fold | 60 / exterior fold | 60 / passage fold |
| 90 | 12 / ok | 22 / ok | 29 / exterior fold | 44 / exterior fold | 66 / exterior fold | 75 / exterior fold | 84 / passage fold |
| **offset exterior** | | | | | | | |
| 15 | 12 / ok | 20 / ok | 25 / ok | 30 / ok | 26 / exterior fold | 23 / exterior fold | 17 / passage fold |
| 30 | 12 / ok | 22 / ok | 29 / ok | 34 / ok | 32 / exterior fold | 31 / exterior fold | 30 / passage fold |
| 45 | 12 / ok | 22 / ok | 29 / ok | 43 / ok | 45 / exterior fold | 45 / exterior fold | 45 / passage fold |
| 60 | 12 / ok | 22 / ok | 29 / ok | 43 / ok | 60 / ok | 60 / exterior fold | 60 / passage fold |
| 90 | 12 / ok | 22 / ok | 29 / ok | 44 / ok | 66 / ok | 75 / exterior fold | 84 / passage fold |

- **Reading it:** with the flange exterior the mouth can turn 22 degrees (k = 0.15) or 29 (k = 0.2) fold-free and no further; the offset exterior reaches 44 degrees at k = 0.3 and 60 to 66 degrees at k = 0.45 for aims of 60 to 90. At k = 1 the sections follow the tangent (up to 84 degrees) and the passage itself folds. Turning left (negative azimuth) is worse: for asked -90 to 0 the mouth faces 6 to 31 degrees to the right at every k (k = 0.3: 26 to 31, k = 1: 6 to 17), so the frames cannot be made to face left at all, in line with the empty left half of the polar maps in section 8.
- **Consequence for the design:** the azimuth of the jet is not a parameter of the current builder. The path turns, the mouth does not, and the sections between are sheared. A split duct needs arms whose mouths face the nozzle from the left and the right.

**Three curves instead of one?** The pictures suggest splitting the path the way the duct is built: the entry (a constant: the blower's rectangle, straight for a few mm), the body (a free curve that carries the air to the neighbourhood of the nozzle, folds only for geometric reasons) and the mouth (a short, nearly straight nozzle of fixed length whose axis is the aim and whose walls converge to the mouth). The jet then follows the mouth segment by construction, the aim no longer depends on the body's bends, and the yaw-rate limit only has to hold in the body, where the section is large and the turning gentle. It matches the control sections and loft stations of #17 and the finding that the jet's direction is set by the last 3 to 6 mm of the walls (section 2).

## 10. Controls without exterior walls

The exterior does not matter for the flow: fl05 with the exterior replaced by the air passage grown by the wall (no flange) gives the same airflow within 0.4 % of net score and 0.3 % of duct flow, and the same holds at an aim of 15 degrees.

`exterior.mode offset` (`duct/base_v2_cq.py`, `tests/test_exterior_offset.py`) builds the outer shell as the air shell grown by the wall everywhere and drops the flange stations, so the exterior cannot fold where the flange blend folds; the air passage is identical to the vertex (a test). The duct then touches the base along the entry face only, with no shared volume, so these runs set `MIN_BOND_MM3=0` (the bond check is for the printed part, not for the simulation).

| design (0.5 mm grid, 0.06 s) | net | cooling power | uniformity8 | weakest front | hot-end wash | duct Q (L/s) | fan Q (L/s) | fan dP (Pa) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fl05 (flange exterior) | 1.273 | 1.395 | 0.089 | 0.803 | 0.245 | 0.385 | 0.550 | 72.9 |
| fl05, offset exterior (`v2_fs_t35_fl05_off`) | 1.269 (-0.3 %) | 1.392 | 0.089 | 0.800 | 0.246 | 0.384 | 0.565 (+3 %) | 72.4 |
| aim 15, flange (`m_aim_15`) | 1.131 | 1.267 | 0.120 | 0.819 | 0.273 | 0.378 | 0.544 | 73.1 |
| aim 15, offset (`mo_aim_15`) | 1.126 (-0.4 %) | 1.263 | 0.119 | 0.816 | 0.274 | 0.376 | 0.559 (+2 %) | 72.6 |

- **The jet side is unchanged to a few tenths of a percent** (cooling, uniformity, front coverage, hot-end wash, duct flow, jet position); only the fan flow differs, by 2 to 3 % (the flange seals the entry against the base, the offset duct does not: a small leak path around the entry face), which does not reach the jet.
- This is the evidence for moving the exterior into `outer_wall` (issue #5: a wall-only redesign keeps the stored airflow result). It is not done here because the offset mode changes the printed part; the key is `exterior.mode` for now and is part of the design id.
- **Higher resolution and Coanda:** the pipeline now accepts a finer grid (`--dx`, `--stage-mem`, `--solver-mem`, `--solver-time`); the finer-grid controls with and without walls and the Coanda check have not been run yet.

## 11. Finer grids and a second solver: does the jet attach to the nozzle?

No Coanda attachment shows up in any of the clean runs: not in the lattice-Boltzmann runs at 0.3 mm, and not in a steady RANS model (k-omega SST) in OpenFOAM. All three put the jet on the same path past the mouth.

**Finer LBM grid** (`duct/pipeline.py --dx 0.3 --precision float`, GPU, 0.06 s; viscosity 1.8e-4 as in `FINE_GRID_AND_CROP.md`; double precision does not fit the 8 GB card at 16 million cells, float does, in 11 minutes). Clean runs only, see the caveat below:

| design (0.3 mm, float) | net | cooling power | weakest front | hot-end wash | low share | duct Q (L/s) |
| --- | --- | --- | --- | --- | --- | --- |
| `m_n_2p5` (exponent 2.5) | 1.579 | 1.724 | 1.028 | 0.290 | 0.76 | 0.371 |
| `m_n_10` (exponent 10) | 1.597 | 1.753 | 1.067 | 0.312 | 0.74 | 0.431 |
| `mo_aim_30` (aim 30, no walls) | 1.670 | 1.812 | 0.854 | 0.285 | 0.77 | 0.400 |

The order of the 0.5 mm runs holds (exponent 10 above 2.5, aim 30 the highest net) and every number is higher than at 0.5 mm (net 1.209, 1.307, 1.367), as `FINE_GRID_AND_CROP.md` found: absolute numbers keep rising as the grid gets finer, so designs are compared at the same grid. Jet direction against the walls, planes 0.5 to 8 mm from the mouth (`duct/mouth_jet.py --scenario cone12_d0.3_f2_gpu_t060`): exponent 2.5: 19.4 degrees at every plane (aim 20.3); exponent 10: 19.1 to 19.4; aim 30: 23.4 to 24.9 degrees (the walls point at 23, not at 30, as in section 2). **No lift toward the roof or the nozzle.**

![the speed in the plane through the mouth centre, three finer-grid runs](images/mouth/j4_slices_hires.png)

**Caveat: fl05 itself at 0.3 mm is not usable.** fl05 and its no-walls twin show two extra solid blocks (about 9 x 7 x 4.5 mm each) beside the nozzle tip, in the path of the jet, that none of the other runs have (the solid share in the box next to the tip is 0.23 against 0.00). The fluid STLs of the designs agree (403,202 against 403,255 mm3), a rerun reproduced it; the cause is the STL reader of the solver (below). Those two runs (net 1.232, jet turning up 10 degrees at 8 mm) are what the blocks do to the jet; there is no clean fl05 baseline at 0.3 mm yet. (The 0.3 mm base grids were also rebuilt once between runs, the cause of the first suspicion: two builds of the same grid were not identical in the solid cells near the tip; that is a second thing to look at.)

**The stray blocks, what is known** (`duct/render_solid_blocks.py` draws them, `a3_*` pictures; `duct/check_stray_solid.py` is now a stage of the post-processing and stops a run that has them): they are two boxes beside the nozzle tip, at its height (z -1.7 to 2.8 mm), one on each side along y (+5.3 to +12.2 and -11.5 to -7.0 mm, x -4.5 to +4.8): 9.6 x 4.8 x 4.8 mm (32 x 16 x 16 cells, completely filled) and a stepped piece next to the +y one, 17,100 cells (462 mm3) in all. Tested and ruled out: (1) the geometry: a ray count through the fluid surface of the design finds those regions 100 % fluid; (2) an exact alignment with the voxel grid: moving all the geometry by 0.01 mm changed nothing (solid share in the box beside the tip 0.23), by half a cell (0.15 mm) left 0.21 and moved the metrics (net 1.273, front coverage 0.76), the blocks stayed; (3) a stale base grid: a rerun on the rebuilt grid gave the same blocks. What defines them: post-processing marks a cell solid when its time-averaged velocity is exactly zero, so these are boxes where the solver wrote or computed nothing, in a domain that has fluid there. Only the fl05 family shows them (fl05 and the fl05 without walls, not the exponent, aim 30 or the 0.5 mm runs), although the blocks are far from the duct, so a global property of the mesh or of the solver's domain decomposition is involved. **Cause (found later): the STL reader of OpenLB.** A dump of the material numbers of the grid (`DUMP_GEOMETRY=1` in `openlb_case/stock_fan`) shows the two boxes as wall in the solver's own geometry: the case reads the fluid STL with `RayMode::Robust`, which decides inside or outside once per octree leaf from three rays, and it gets two leaves of this mesh wrong (32 x 16 x 16 and 32 x 24 x 16 cells). The other modes (FastRayZ, X, Y, DoubleRay) classify them as fluid, each with errors of its own elsewhere; an independent test (VTK's enclosed-points) of the 21,126 cells where any mode disagrees with Robust gives: Robust wrong on 19,638, a majority vote of Robust, FastRayZ and FastRayX wrong on 595, the single fast modes on 668 to 1,043 (surface cells). Ruled out on the way: the hot end's rotation (a 0 degree run still has the blocks), the cuboid decomposition (one cuboid, no dropped cells), a non-manifold edge in the fluid STL (one, at 324.8, -259.5, 471.0; repaired with pymeshfix, the blocks stay). `DUMP_RAYMODE=0` selects the majority vote (it removes both blocks); the default is unchanged. The better fix, not built yet, is to classify the cells outside the solver and hand it a mask. The guard is in place so that such a run cannot be mistaken for a result: the 0.5 mm fl05 run passes it (solid share beside the tip 0.002 and 0.0), the defective 0.3 mm run fails it (0.27 and 0.40).

![the stray solid blocks beside the nozzle tip, four views, no air](images/mouth/a3_solid_blocks.png)

![the two blocks close up](images/mouth/a3_solid_blocks_closeup.png)

**Second solver: FreeCAD + CfdOF + OpenFOAM** (`cfd/`, `mise run cfd:setup`, `cfd:case`, `cfd:run`; pins in `cfd/pins.env`; `cfd/README.md`). The case is made in FreeCAD by CfdOF, headless (`FreeCADCmd` in the pinned FreeCAD image), from the STEP files: the fl05 duct, the V6 hot end turned 270 degrees, the bed cone, a box around them; the duct's entry end closed by a slab, the passage's opening (420 mm2) the inlet at 0.40 L/s (the LBM duct flow), the box faces open at total pressure 0, steady incompressible k-omega SST, air. It is written as `jet.FCStd` (open it in FreeCAD with CfdOF) plus the OpenFOAM case folders; meshing (cfMesh, 259,000 cells at 0.8 mm) and solving run in the OpenFOAM image of `kktse/cfdof-openfoam-docker` (v2512): it converged in 157 iterations, 4.5 minutes on 4 cores, 5 minutes with the mesh. The same folders run on any machine (the 32 GB PC: `--memory 20g` and a finer `--cell-mm`).

Height of the fastest air above the tip, along the jet from the mouth toward the nozzle (plane through the mouth centre):

| y (mm) | OpenFOAM k-omega SST, 0.8 mm | LBM 0.5 mm, fl05 | LBM 0.3 mm, exponent 2.5 |
| --- | --- | --- | --- |
| 12 | 3.2 mm, 8.1 m/s | 2.8 mm, 10.5 m/s | 3.2 mm, 10.8 m/s |
| 8 | 1.6, 7.9 | 1.6, 9.8 | 2.0, 10.6 |
| 4 | 0.8, 6.8 | 0.4, 7.6 | 0.8, 9.0 |
| 0 (over the nozzle) | -0.4, 7.4 | 0.0, 8.2 | -0.4, 9.5 |
| -4 | -2.0, 6.3 | 0.4, 7.2 | -0.8, 8.3 |

![speed in the plane through the mouth centre: OpenFOAM RANS against two LBM runs](images/mouth/f1_foam_vs_lbm.png)

- **Same jet path:** within about 0.5 mm over 16 mm of travel: the three methods agree that the jet runs down to the nozzle tip level and under it, with no climb onto the nozzle or the heater block.
- **RANS jet is weaker and wider:** peak 8 m/s against 10.5 to 10.8 m/s, as expected from a coarse 0.8 mm mesh with k-omega SST (more diffusion than the LBM's LES); the speed values are not to be compared with the LBM's, the path is.
- **What is not shown:** the RANS case is the first mesh only (0.8 mm, no refinement near the jet or the walls), the walls use wall functions, and the domain ends 22 mm in front of the nozzle. A finer mesh with refinement along the jet (CfdOF mesh refinement objects) is the next step for a quantitative check, on the 32 GB PC.

### 11.1 The assembly with the air (no-walls runs at 0.3 mm)

`duct/render_assembly_flow.py` draws the duct (grey, translucent), the V6 hot end turned 270 degrees (gold, the heat sink cut off above 24 mm) and the bed cone (pink) with streamlines of the stored velocity field, started on grids across the passage near the entry and near the mouth and coloured by speed (m/s). Left: `v2_fs_t35_fl05_off`, the no-walls fl05 control (carries the extra solid blocks beside the nozzle tip described above: the vertical streamline falling from the mouth is their effect). Right: `mo_aim_30`, the no-walls aim 30 run on a clean grid.

![the assembly with streamlines, two no-walls runs at 0.3 mm](images/mouth/r1_assembly_flow.png)

## 12. Why the mouth cannot face left, and what the search leaves out (the entry, body and mouth question)

Section 9 asked for three curves (entry, body, mouth). I built the simplest version to see whether it helps: the last 4 to 12 mm of the path a straight tube along the aim, the body a cubic that ends tangent to it (a `path.mouth` option in `_curve`, joined C1). It does not help, so it is not in the code. The two grids behind this are `duct/mouth_yaw_grid.py`'s (second grid) and a first one that also varied the tube length.

**What decides how far the mouth can turn.** The sections keep the passage fold-free only while the path's bend radius is at least the half width of the passage there (the inside edge of a wide section moves backwards otherwise). So a turn of the mouth plane by d_psi needs about d_psi x half width of path length, and the passage is widest (a bowl, half width 10 to 15 mm) exactly where the path has room to turn, and narrow only in the last few mm. The yaw-rate limit `path.yaw_rate_k` is that rule with a safety factor; at k = 1 the frames follow the tangent and the passage folds instead of the frames lagging.

**Grid 1** (6,856 cells: aim azimuth -60 to 60, elevation 15 to 30, k 0.08 to 1, tube 0, 4, 8, 12 mm, lead-in and lead-out factors): a cell counts when the verdict is ok and the mouth plane is within 2 degrees of the tangent. 27 cells do, all with tube 0 and an aim to the right (30 to 60 degrees, k 0.2 to 0.45). Tube 4: 2 cells of 1,716, tube 8 and 12: none. The tube moves the bend into the bowl, so the passage folds even where the frames follow.

**Grid 2** (1,920 cells, elevation 20.3, k 0.45 and 1, shrink start 0 to 0.85, shrink exponent 0.5 to 4, lead factors as above): no cell is fold-free and facing the aim at any azimuth from -45 to 15. Cells that do face the aim (within 2 degrees) are 0 at -45, 8 at -30, 33 at -15, 80 at 0, 151 at +15, and every one of them is a passage fold. The path handles and the shrink profile cannot buy a left-facing mouth.

**The default mouth is not aimed by the aim.** The mouth plane of fl05 faces +11.7 degrees (to the right) at every asked azimuth from -60 to +15 with the default k. That number is the blower's entry direction (the frames start at the entry's yaw and cannot leave it fast enough), not a design choice.

**What the aim should be, and what the search does.** The jet should point at the nozzle: from a mouth centre (x_c, y) the azimuth is atan2(-x_c, y). For fl05 (x_c = -3.67, y = 14.77) that is +14 degrees, so the entry's 11.7 degrees happens to be about right and fl05 works. The search space has `exit_x_center` in [-4, 4] and `aim_az` fixed at 0 (`duct/search_space.py`). Measured on fl05 with only `exit.x_center` changed (default frames, flange exterior):

| x_c | mouth plane faces | needed to face the tip | off by | verdict |
| --- | --- | --- | --- | --- |
| -4 | +10.7 | +15.2 | -4.5 | ok |
| -2 | +11.3 | +7.7 | +3.6 | exterior-only fold |
| 0 | +12.0 | 0.0 | +12.0 | exterior-only fold |
| +2 | +12.6 | -7.7 | +20.3 | exterior-only fold |
| +4 | +13.3 | -15.2 | +28.4 | exterior-only fold |

A mouth at x_c = +4 needs -15 degrees and gets +13: the jet crosses the nozzle's plane 7.5 mm to the side of the tip. So the right half of the searched x range is aimed away from the nozzle by construction, and for the left half the aim is right only by accident. This is the crippled part of the search region.

**What to do (proposal, not built).**
1. Derive the aim azimuth from the mouth centre (toward the nozzle tip, with the PX offset) instead of fixing it at 0, and add a check that fails when the mouth plane is more than 2 to 3 degrees off the aim: today the frames lag silently (parameter layers: checks fail instead of silent correction).
2. Until the passage can turn, restrict `exit_x_center` to the side the entry yaw serves (x_c <= 0, about -6 to 0), or take the y range of the mouth into account.
3. To let the mouth face other directions, the width of the passage has to follow the path (half width at most the bend radius), or the entry has to turn first: a body whose width is limited by the curvature, or a second entry orientation for the mirrored arm of the split duct. The first is a change to the passage layer (it costs flow area where it applies) and needs the scorer; I would take it together with the scorer analysis.

### 12.1 The fold test at 12 stations is blind (the sections are a raster of the design)

The default `n_stations` is 12 and `RANGES` allows at most 60. The fold test (`geom.invariants.fold_report`, `path_study.fold_margins`) compares the outlines of consecutive stations, so it can only see what 12 polygons show. `path_study.fold_rate` repeats it at any number of stations and divides the advance of the worst vertex by the path length between the two stations, so the number does not shrink with the spacing (1 = the vertex keeps up with the centre line, 0 = it stands still, below 0 = the loft folds back). Air passage and outer shell, minimum rate at 12 / 60 / 240 stations (tests/test_fold_rate.py):

| design | air | outer shell |
| --- | --- | --- |
| fl05 without walls (offset exterior) | +0.23 / +0.21 / +0.21 | +0.06 / +0.03 / +0.03 |
| fl05 with the flange exterior | +0.23 / +0.21 / +0.21 | +0.02 / **-0.001** / **-0.002** |
| mo_aim_25 | +0.21 / +0.19 / +0.19 | +0.04 / +0.002 / +0.001 |
| mo_aim_30 | +0.20 / +0.17 / +0.17 | +0.02 / **-0.03** / **-0.03** |
| mo_aim_40 | +0.16 / +0.12 / +0.12 | -0.05 / -0.08 / -0.08 |
| m_n_6 (exponent 6) | +0.22 / +0.20 / +0.20 | +0.02 / **-0.01** / **-0.01** |
| m_n_10 (exponent 10) | +0.21 / +0.19 / +0.19 | +0.01 / **-0.02** / **-0.02** |

- The rate has converged at 60 stations (60 and 240 agree to three decimals), so 60 is the cheap dense test (0.5 s per design).
- 8 of 16 designs checked (the reference, the aim, exponent and lip variants) change their verdict between 12 and 60 stations, all of them from ok to a fold of the outer shell; the passage of the ones without a lip never folds (air rate 0.12 or more). The 12-station verdict is a statement about a 12-polygon loft, not about the smooth shape the parameters describe: where the continuous design folds the polygon loft cuts across the overlap.
- The designs with an exit lip (`co_lip*`) show passage folds at 24 stations and more. That is the builder, not the design: the six flare stations of the lip start `lip_r` behind the exit and the last interior stations come closer than that when there are many, so the stations run out of order. Dense stations need the interior ones dropped inside `lip_r` of the exit.
- Consequence for section 12: the left-aim folds (all in the passage) are real at every station count tried (12 to 60, 272 cells, margin -1.2 to -0.3 mm and never positive). The raster does not explain them; it hides smaller folds elsewhere.

## 13. A steady RANS check of the aim ranking and of a Coanda search (OpenFOAM, overnight 2026-11-17)

Setup: `cfd/` toolset, k-omega SST, 0.6 mm base cells with a 0.3 mm cylinder (radius 6 mm) along the jet, 0.40 L/s at the inlet, about 0.8 M cells, 2 ranks. Runs of 1,000 iterations (aim 30 degrees: 2,000; the fl05 with walls reference: 2,000). The residuals of U stall at 3e-3 to 5e-3 from about iteration 300, so these are steady snapshots of a jet that is slightly unsteady, not converged means. `cfd/jet_slice.py`: height of the fastest air above the nozzle tip in the plane through the mouth centre, at four stations downstream (y = 12, 8, 4, 0 mm; the mouth is at y 14.8), heights quantised at 0.4 mm.

| design (aim) | CFD ridge z at y = 12 / 8 / 4 / 0 (mm) | LBM 0.5 mm, same stations |
| --- | --- | --- |
| fl05 with walls (20.3) | 2.4 / 1.2 / 0.8 / -0.8 | 2.8 / 1.6 / 0.4 / 0.0 |
| fl05 no walls (20.3) | 2.4 / 1.2 / 0.8 / -0.8 | 2.8 / 1.6 / 0.4 / 0.0 (artifact overwritten, see below: the walled run's numbers) |
| mo_aim_30 | 2.0 / 0.8 / 0.0 / -0.8 | 2.8 / 0.8 / 0.0 / 0.0 |
| co_e10 (aim 10) | 2.8 / 2.0 / 0.8 / 0.4 | no LBM run |
| co_lip1 (aim 20.3, 1.0 mm floor lip) | 2.8 / 2.0 / 1.2 / -1.2 | no LBM run |
| co_lip1_e10 (aim 10, 1.0 mm lip) | 3.2 / 2.0 / 1.6 / -1.2 | no LBM run |
| mo_aim_15 | **-3.6 / -2.4 / -2.0 / 5.2, peak 4 m/s: not usable** | 3.6 / 2.4 / 1.2 / 0.4 |
| co_lip2_e5 (aim 5, 2.0 mm lip) | **4.0 / 3.2 / -2.8 / 5.6, peak 2 to 7 m/s: not usable** | no LBM run |

- **Coanda: not seen.** The shallow aims (co_e10) and the rounded floor lips (co_lip1, co_lip1_e10; lip radius 1.0 mm against 0.005 mm of fl05) do not lift the ridge: it sits 0.4 mm above the reference at y = 12 and falls on the same slope as the aim. The CFD ridge drops 2.4 mm over 12 mm for aim 10 and 4.0 mm for aim 20.3 with the lip, close to tan(aim) x 12 (2.1 and 4.4 mm). Within the 0.4 mm resolution nothing bends toward a lip.
- **The aim ranking cannot be checked this way.** The ridge of aim 30 differs from aim 20.3 by at most 0.4 mm at each station, which is one cell, while the LBM net score differs by 7 %. The ridge height is not what the score measures (it measures the air reaching the part, with the hot end wash); a RANS check of the ranking needs the same field-based score on the OpenFOAM field, which is not written.
- **CFD and LBM agree on the path for the two designs that have both and are usable** (within 0.8 mm; CFD speeds are 20 % lower near the mouth, 8.2 against 10.5 m/s).
- **Two runs are not usable** (mo_aim_15, co_lip2_e5): peak speeds of 2 to 5 m/s and a ridge that jumps to the bed side. The mesh and the residuals look like the others (mo_aim_15: 774 k cells, Ux residual 4e-3; co_lip2_e5 stopped at iteration 223 when its residual first passed 1e-3, long before the jet could have developed). Cause not found; they need a rerun with a longer minimum and a look at the field, and I would not draw conclusions from them.
- **Bookkeeping:** the two floor-lip runs and the shallow co_lip2_e5 ended with a shell error of `cfd:run` after the solve (the script was edited while the queue was running); their results were reconstructed afterwards by hand (`cfd:reconstruct`). The LBM artifact of the no-walls fl05 at 0.5 mm was overwritten by a float-precision run that is invalid (MASS_BALANCE): rerun it in double after `mise run gpu:build stock_fan_gpu`; the walled fl05's LBM numbers are used above.

