# Mouth shape and position

The mouth is the opening at the end of the duct through which the cooling air leaves, beside the nozzle. This document covers which of its parameters control its size, shape and position, why the parametric search folds the duct's outer surface for some of them, and what the opening would need to reach a wider range of shapes.

**Contents:** 1. The mouth parameters today and where the folds come from · 2. From a tiny circle to a large rectangle · 3. The distance from the nozzle and the aim · 4. The constant entry rectangle · 5. The exponent sets the flow through the mouth area · 6. Whether the rounded entry feeds the internal folds · What the opening needs · Limits of this analysis · Where the data comes from

Terms used here: the **mouth** and **exit** are the same opening; **P3** is the centre point of the mouth; **fl05** is the reference design `v2_fs_t35_fl05` (a mounting plate, the flange, included), and `v2_fs_t35_fl05_off` is its no-wall sibling. For the other words, see [the glossary](../GLOSSARY.md).

## 1. The mouth parameters today and where the folds come from

**Question.** Which of the nine mouth parameters move the mouth, and what makes the search fail to build some of its draws?

A **fold** is a surface that doubles back on itself where a shape turns too sharply; the checks reject any design with one. A **flange** is the wide flat rectangle where the duct meets its mounting base. A **spec** is the validated parameter file of a design (`duct/params/<name>.json`), and a **spec limit** is the range that file's validation accepts, which is wider than the search range.

The mouth takes nine numbers. Half of the draws inside the search ranges fold the outer surface. The cause is the height of the exit point, not the size of the mouth: with the exit centre held still, every mouth from 4 x 3 to 30 x 12 mm builds without a fold.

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

The **superellipse exponent** (`section.n`) sets the shape of a cross-section: 2 gives an ellipse, and larger values give a squarer shape with straighter sides and tighter corners.

**What was done.** The fold scan (`duct/mouth_study.py scan`) built fl05's passage with 378 mouths: 9 widths (4 to 30 mm), 6 heights (3 to 12 mm) and 7 exponents (2 to 50). Each cell used the checks that need no solid body: the fold check, the smallest passage (3 mm) and the wall thickness. The scan kept the fold of the passage (the air loft) apart from the fold of the outer surface (the outer loft). Tip clearance, clash and the fit to the heater block are not part of these checks.

| the mouth keeps | ok | exterior-only fold | passage fold | rejected by the spec |
| --- | --- | --- | --- | --- |
| its bottom (how the search places it) | 90 | 180 | 54 | 54 (n = 50) |
| its centre P3 | 324 | 0 | 0 | 54 (n = 50) |

![width against height per exponent, mouth keeping its bottom: ok / exterior-only fold / passage fold / rejected](../images/mouth/m1_status_fl05_bottom.png)

*Each cell is one width, height and exponent combination, coloured by its result. Look for the low heights: with the bottom kept, the passing cells sit at a height of 4 mm or less.*

![the same, mouth keeping its centre](../images/mouth/m1_status_fl05_centre.png)

*The same grid with the centre P3 held still. Every cell builds, so no colour other than ok appears.*

- **Bottom kept:** the cells that pass are exactly those with h of 4 mm or less (h of 3 mm only at n of 10 and 20), whatever the width. Inside the search range (48 cells) half pass and half fold the exterior; h of 5 to 9 mm folds the exterior and h of 12 mm folds the passage too.
- **Centre kept:** nothing folds, at any width, height or exponent.
- **Why:** `exit_h` changes `z_center` through the bottom, so a taller mouth moves the exit point up by half the extra height. fl05's path then folds the exterior between stations 3 and 5 (t 0.08 to 0.26, where the outer shell blends into the flange), and the passage only at the extreme. A **station** is one position along the duct at which the cross-section outline is drawn for the surface (the **loft**); `t` is the position along the path, 0 at the entry and 1 at the exit. The mouth size itself does not fold anything.
- **Same place elsewhere:** the other fl05 variants that fail the check all fold the outer loft at the same stations: exit.y of 17.5, 19 and 21 mm (with thin walls, p1 down to 0.13 mm), aim of 25 and 30 degrees, and the 6 x 6 mm circle. Not one passage fold outside the 12 mm mouth.

This is the layering rule again: the mouth size should not move the exit point P3. The parameters are arranged in layers (constants, then exit, path, passage and walls), and a lower layer should not move a higher one. The source's proposed fix is to parametrise the mouth by its centre and let tip clearance be a checked relation (floor height = z_center - h / 2 - floor_wall) instead of letting `exit_h` push P3 up.

## 2. From a tiny circle to a large rectangle

**Question.** Can the mouth go from a tiny circle to a large rectangle?

**Answer.** Not today, for two reasons, and only one is a limit of the mouth family: the search ranges exclude both ends, and the exterior folds a tall mouth.

- **Family:** the mouth is one superellipse with the exponent of every section, so n is also the shape of the entry. n = 2 is an ellipse (a circle when w = h), a large n a rectangle.
- **Tiny circle:** the spec allows it (w and h down to 2 and 2.5 mm, n = 2); the search range does not (w from 14, h from 3). A 6 mm circle bottom-anchored fails the check with exterior folds at stations 3 to 5, not a passage fold.
- **Large rectangle:** the spec stops at n = 20; the search at n = 6. A rectangle needs its corner within about 0.2 mm (half a 0.4 mm line) of the sharp corner: n of 28 for 16 x 3.7 mm, 46 for 26 x 7, 56 for 30 x 12. The **corner** is how far the superellipse outline sits from the sharp corner of its bounding box.

| mouth (mm) | n = 6 (search max): corner from the box | n = 10 | n = 20 (spec max) | n for 0.2 mm |
| --- | --- | --- | --- | --- |
| 16.05 x 3.71 (fl05) | 0.90 mm | 0.55 | 0.28 | 28 |
| 26 x 7 | 1.47 | 0.90 | 0.46 | 46 |
| 30 x 12 | 1.76 | 1.08 | 0.55 | 56 |
| 6 x 6 | 0.46 | | | 14 |

![the outlines of the mouth at the search range corners and at the extremes](../images/mouth/m2_shapes.png)

*The mouth outlines at the corners of the search range and at the extremes of the spec. Compare how sharp the corners are at each exponent.*

![how far the corner is from the box against the exponent](../images/mouth/m3_corner_curve.png)

*How far the corner sits from the box as the exponent rises. Read it against the table above: a large rectangle needs an exponent far past the search range.*

- The 48 points of the outline are not the problem: the polygon stays within 0.003 to 0.03 mm of the exact superellipse for every case above, n of 46 included.
- A corner at 0.2 mm from the sharp one is below what a 0.4 mm nozzle prints. Within the spec (n 20) fl05's mouth is at 0.28 mm: near enough. The 26 x 7 mm mouth (0.46 mm) and bigger are not.
- Where it falls short: the spec limit of n (20 against about 50), the search range of n (6), one exponent for the whole passage (so a rectangular mouth makes a rectangular entry; see section 4 for the entry), and the exterior folding that blocks every mouth taller than 4 mm when `exit_h` moves P3.

## 3. The distance from the nozzle and the aim

**Question.** How much do the distance of the mouth from the nozzle and the direction of the air (the aim) change the score?

**Score terms.** The **net score** is the single number the search ranks designs by; in this study it is cooling minus half the hot-end wash (the air that reaches and washes the hot end). **Front coverage** is how evenly the cooling reaches the front of the print: here it is reported as the weakest front sector and as the uniformity figure (uniformity8). The **aim point** is the depth under the tip at which the line from the mouth centre along the aim crosses the nozzle axis (the PX of `05_path_study.md`, section 6).

**Finding.** Two things move the score, and the aim moves it more: a steeper aim is clearly better between 10 and 20 degrees (about +2.4 % of net per degree), and a closer mouth is better by about 1.5 % per mm. Holding the aim point on the nozzle axis (PX) does not hold the score: with PX fixed, a farther mouth needs a shallower aim and loses 5 % at 15 mm and 11 % at 16.5 mm.

**What was done.** Variants of fl05 were built with `duct/mouth_variants.py`, everything else unchanged, and simulated at the fl05 conditions.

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

Aims of 25 and 30 degrees fold the exterior with fl05's walls, so these two were built with the offset exterior (`exterior.mode offset`, see `05_path_study.md`); 35 and 40 degrees fold the offset exterior too (the passage bend is tighter than the wall).

**Distance with the aim point held at 1.25 mm** (the aim shallows as the mouth moves away; the mouth is raised 0.06 and 0.09 mm at 15 and 16.5 mm to keep the tip clearance)

| design | exit.y (mm) | aim | net | uniformity8 | weakest front | hot-end wash | flux height (mm) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `m_px_13p5` | 13.5 | 20.7 | 1.289 | 0.113 | 0.895 | 0.258 | 1.79 |
| `m_px_15` | 15.0 | 19.0 | 1.209 | 0.096 | 0.795 | 0.252 | 1.54 |
| `m_px_16p5` | 16.5 | 17.4 | 1.138 | 0.074 | 0.683 | 0.244 | 1.21 |

- **The aim matters most.** From 10 to 20.3 degrees net goes 1.040, 1.131, 1.273 (+22 %), and the hot-end wash falls from 0.286 to 0.245: the shallow jets go at the nozzle and the heater block (at 10 degrees the aim line passes 1.4 mm above the tip). The score keeps rising to 30 degrees (1.313 at 25, 1.367 at 30, +7 % over fl05) while the hot-end wash falls (0.227), but front coverage pays for it: the weakest sector falls from 0.803 to 0.764 (-5 %) and uniformity8 from 0.089 to 0.063 (-29 %), because a steeper jet lands lower on the cone (flux height 0.58 mm, the aim point 4.7 mm under the tip). The **cone** is the printed test shape under the nozzle that the simulated air hits; the **flux height** is where on that cone the jet lands. Where the net score peaks is above 30 degrees and is not reachable yet. The weighting of the score (cooling minus half the hot-end wash) hides the loss of front coverage, which the owner may want to weigh. The PX analysis (`05_path_study.md`, section 6) allows 15 to 45 degrees: these results say the shallow end is the poor one.
- **The distance matters less.** At a fixed aim, 13.5 to 16.8 mm goes 1.286 to 1.221 (-5 %) and the weakest front sector falls from 0.893 to 0.647 (-28 %). The flow does not change (duct 0.383 to 0.385 L/s, fan 0.55 L/s, 72.9 Pa in every row): the jet lands lower on the cone (flux height 1.81 to 0.45 mm), which spreads the cooling thinner over the front.
- **The aim point is not the controlling variable.** Held at 1.25 mm, net still falls 1.289, 1.209, 1.138 with the distance, because the aim has to shallow to hold it and the shallower aim costs about what the aim series says (about 2.4 % per degree). An earlier reading of the first tables as "the aim point peaks at 1.2 to 1.6 mm" was the distance and the aim moving together; the three tables above separate them. The aim point is useful as a check (keep it between 0.5 and 2 mm under the tip), not as the parameter.
- **The optimum distance lies at the clearance limit.** The mouth cannot get below about 13 mm: at exit.y = 13 the duct is 2.9 mm from the heater block, at 12.5 it is 2.4 and at 11 it is 0.9 mm (limit 3.0). So the distance that `duct/place_exit.py` solves from the clearance target is the best one for fl05's aim.
- **The far end is not reachable with fl05's path:** exit.y of 17.5, 19 and 21 mm fold the exterior (and the wall gets as thin as 0.13 mm at 21 mm), as does 18 mm with the aim point held; aim 25 and 30 degrees fold it too. Never the passage.
- **Jet and aim:** at 4 mm from the mouth the jet follows the aim to 0.3 degrees at 13.5 mm and 0.7 degrees at 16.8 mm.
- The entry-rectangle versions (`me_*`) give the same numbers within 0.5 %.

## 4. The constant entry rectangle

**Question.** If the entry (the start of the passage, where it meets the spout) is made a true rectangle instead of a superellipse, does the airflow change?

**What was built.** The entry rectangle (`section.entry_rect`, `base_v2_cq.exponent_at`, tested in `tests/test_entry_rect.py`) starts the sections as a rectangle the size of the blower opening (a superellipse of exponent 100, corner 0.1 mm from sharp). It rounds to `section.n` over `blend_mm` of path length, with the corner rounding (about 1 / n) changing linearly with a smooth start and end. When the option is absent, the geometry and the design ids are unchanged. Extra loft stations are added along the blend unless one would sit within 0.6 mm of a mandatory one. A first version put one 0.015 of t from the flange end station and produced a numerical fold of -0.01 mm in half the variants; the scan found it, it was fixed, and a test now covers it. `v2_fs_t35_fl05_er` is fl05 with `entry_rect` {n 100, blend 10 mm}.

**Finding.** Making the entry a true rectangle changes the passage near the entry and nothing at the mouth: net 1.274 against fl05's 1.273, and the duct flow is the same to the third digit (0.385 L/s). On this evidence the superellipse entry of fl05 is not what limits its airflow.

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

<!-- unclear: the simulation table above has no header row in the source; the column names are not given. Owner to confirm the column order (it follows the order of the table in section 3 and the duct, fan and pressure figures). -->

- **No change at the mouth:** the speeds next to every face group agree with fl05's to 0.03 m/s (`c3_rings_fl05_er.png` is the same picture as `c1_rings_fl05.png`), the jet direction agrees to 0.1 degrees and the jet centre to 0.02 mm.
- **The fan sees a little less resistance:** the fan flow goes up 1 % (0.550 to 0.557 L/s) and its pressure down 0.3 % (72.9 to 72.7 Pa), but the flow through the duct does not change (0.385 L/s), so the extra goes to the leak path around the duct, not through it. The score does not move (+0.1 %).
- **Caveat:** the grid is 0.5 mm (a **grid cell** is one small cube of the simulated air), and the corner that the entry rectangle fills (the region between the rectangle and fl05's n = 3.76 curve, about 2.9 mm along the diagonal) is six cells across: resolved, but the stagnant air in it is exactly what a 0.5 mm grid would smear. A finer run of both entries (0.25 mm does not fit in memory here; a cropped window of the entry would) would settle it.
- **Cost:** the entry rectangle makes the exterior fold slightly more often: with the mouth's bottom kept, 20 of the 48 cells inside the search range build (24 for fl05), because the outer shell now starts square (`m1_status_fl05_er_bottom.png`); with the exit centre kept nothing folds, as before. The distance variants lose exit.y = 16.8 (it builds for fl05 but folds the exterior with the entry rectangle).

## 5. The exponent sets the flow through the mouth area

**Question.** Why does the exponent matter for the airflow, given that the entry rectangle did not?

**Finding.** The airflow through the duct is set by the exit area, and the exponent of the superellipse sets the exit area: a squarer mouth carries more air in proportion, and it is the only change in this study that moved the duct flow.

**What was done.** fl05 was run with `section.n` changed and everything else unchanged. The exponent is the shape of every section, entry included. The second block of the table is the entry-rectangle design with the same change.

| `section.n` | exit area (mm2) | duct Q (L/s) | fan Q (L/s) | fan dP (Pa) | net | weakest front | uniformity8 | hot-end wash |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2.5 | 50.2 | 0.347 (-10 %) | 0.512 | 74.1 | 1.209 (-5 %) | 0.744 (-7 %) | 0.082 | 0.235 |
| 3.76 (fl05) | 54.6 | 0.385 | 0.550 | 72.9 | 1.273 | 0.803 | 0.089 | 0.245 |
| 6 | 57.3 | 0.400 (+4 %) | 0.566 | 72.3 | 1.295 (+2 %) | 0.817 (+2 %) | 0.087 | 0.249 |
| 10 | 58.6 | 0.410 (+6 %) | 0.577 | 72.0 | 1.307 (+3 %) | 0.844 (+5 %) | 0.091 | 0.253 |

- **Flow follows the exit area almost one to one:** area -8 %, +5 %, +7 % gives duct flow -10 %, +4 %, +6 %. The passage behind the mouth is not the bottleneck at these sizes; the throat (the narrowest part, at the mouth) is.
- **The entry rectangle does not add to it:** `me_n_2p5`, `me_n_6` and `me_n_10` give the same duct flow and score as `m_n_2p5`, `m_n_6`, `m_n_10` (0.347, 0.400, 0.410 L/s; net 1.207, 1.296, 1.307). So the superellipse costs flow at the mouth (a round mouth wastes its corners), not at the inlet: a rounder entry does no harm, a rounder mouth does.
- **Jet and Coanda:** the **Coanda effect** is a jet clinging to and bending along a curved surface. The jet direction changes by 0.4 degrees at most between n of 2.5 and 10 (`j3_jet_n_aim15.png`: -0.4, +0.0 and +0.3 degrees at 4 mm), so the curvature of the mouth's corners does not bend the jet either.
- **Direction to follow:** n of 10 and above is better in every column but the hot-end wash (+3 %), and the corner of a 16 x 3.7 mm mouth is 0.55 mm from a sharp one at n = 10, 0.28 mm at n = 20. The search range (n 2.5 to 6) stops before the gain does.

![the jet direction and centre against distance for n 2.5, 3.76 and 10, and aim 15](../images/mouth/j3_jet_n_aim15.png)

*The jet's direction and centre against distance from the nozzle, for three exponents (2.5, 3.76 and 10) at an aim of 15 degrees. The text gives the direction change at 4 mm for each.*

<!-- unclear: the source does not describe the panel layout of j3_jet_n_aim15.png; the caption above names only what the source says the figure shows. Owner to confirm. -->

## 6. Whether the rounded entry feeds the internal folds

**Question.** The hypothesis behind the entry rectangle (issue #4 in the project's GitHub issue tracker, which proposed a constant rectangular entry and a print frame for the mount) was that the rounded corners at the entry are carried by the sections and lofts all the way to the mouth, and so add to the internal (air loft) folds seen when the mouth size is varied. Is that true?

**Finding.** No: the entry rectangle leaves the number of passage folds exactly as it was, and the fold margin of the passage moves by hundredths of a millimetre.

**What was done.** The same 324-cell scan of mouth sizes (section 1) was run on fl05 and on fl05 with the entry rectangle, bottom kept and centre kept, comparing cell by cell (`duct/mouth_study.py scan --reference`).

| | passage folds | exterior-only folds | ok | air-loft fold margin, change per cell | outer-loft fold margin, change per cell |
| --- | --- | --- | --- | --- | --- |
| bottom kept, fl05 | 54 | 180 | 90 | | |
| bottom kept, entry rectangle | 54 (the same 54 cells, all h = 12 mm) | 189 | 81 | -0.030 to +0.003 mm (mean absolute 0.007) | -0.038 to 0.000 mm |
| centre kept, both | 0 | 0 | 324 | 0.000 (every cell 0.300 mm) | -0.031 to -0.003 mm |

- **Internal folds:** all 54 passage folds are the 12 mm mouths with the bottom kept (P3 8 mm above the tip, a steeper path), in both versions; their margin is -0.23 to -0.10 mm in fl05 and moves by at most 0.03 mm. With P3 held, the air-loft margin is the same 0.300 mm in every cell of both versions: the entry shape does not enter it at all.
- **Exterior folds:** the entry rectangle makes things slightly worse, not better: nine cells turn from ok to exterior-only fold (h = 4 mm at n = 6, all widths), because the outer shell now starts square and has to blend into the flange.
- **Why the corners do not travel:** the air loft fold test compares each outline vertex's advance along the flow from station to station. Rounding the entry changes the outline at the first stations only, and the stations that decide the fold in the mouth scan are the ones near the flange and the mouth (t 0.08 to 0.26, and the last). What does fold the passage is the path's geometry (how high P3 is, how steeply the path must climb), which the sections do not set.
- **Where the entry shape could still matter:** the exterior (a square entry makes it a little worse) and the exit-to-entry coupling through one exponent n, which stays untested for the passage alone.

## What the opening needs

Five changes would let the search reach any mouth from a small circle to a large rectangle. They are listed in the order the parameter layers need them (constants, then exit, path, passage, walls).

| # | what is wrong today | evidence | what to do |
| --- | --- | --- | --- |
| 1 | The mouth height moves the exit point: the search sets `z_center` = `exit_z_bottom` + `exit_h` / 2, so a taller mouth lifts P3 | with the bottom kept, 90 of 324 buildable mouths pass and every fold is in the exterior except the 12 mm mouths; with P3 kept, 324 of 324 (section 1) | parametrise the mouth by its centre P3; make the tip clearance a check (floor = z_center - h / 2 - floor_wall, at least 0.9 mm) |
| 2 | The aim cannot be searched where it matters: 25 and 30 degrees fold the exterior, and net is still rising at 20 | net 1.040, 1.131, 1.273 for aim 10, 15, 20.3 (+2.4 % per degree), and the distance costs 1.5 % per mm (section 3) | keep the aim and the distance as separate parameters, search the aim up to at least 30 degrees once the exterior no longer folds, and check the aim point (0.5 to 2 mm under the tip) as a relation instead of making it the parameter; the heater-block clearance (about 13 mm of distance for fl05) stays a check |
| 3 | The exponent range stops before the gain does | n 2.5 / 3.76 / 6 / 10: duct flow -10 / 0 / +4 / +6 %, net -5 / 0 / +2 / +3 % (section 5); the spec allows n up to 20, the search up to 6 | search n up to 20, and let the corner come within printer resolution: n of 28 for a 16 x 3.7 mm mouth, 46 for 26 x 7 mm |
| 4 | One exponent for the whole passage | the entry rectangle changes nothing in the flow (section 4), so the entry does not need its own shape; but squarer sections everywhere fold the exterior more (n of 6 and above with the bottom kept) | keep one exponent for now; revisit when the exterior is an offset of the passage |
| 5 | Mouth sizes: w 14 to 26, h 3 to 7 | flow follows the exit area almost one to one (section 5), and the spec allows 2 to 40 by 2.5 to 15 | widen the ranges once 1 is in place (nothing folds with P3 kept, from 4 x 3 to 30 x 12 mm); tip clearance limits h (estimate, not tested: floor wall 1.27 mm and a 0.9 mm limit leave h of about 3.3 mm at fl05's centre height, more when P3 is higher) |

**What the exterior does not need to carry.** At the mouth no exterior face touches the air. The outside is free to be anything that holds the passage, which is what the offset-shell plan asks for. Every fold found in this study sits in the outer loft near the flange (stations 3 to 5), and the passage never folds below a mouth of 12 mm: the folds are an exterior-construction limit, not a limit of the passage or of the mouth.

**The entry.** The inlet superellipse does not choke fl05: the true rectangle leaves duct flow and score where they were (section 4). What restricts the flow is the throat, the mouth (section 5). If the inlet is to be nailed down first, the evidence says the mouth area is the thing to fix first, and the entry rectangle can stay optional.

**Open:** the effect of the mouth's centre height and x position on the cooling at fixed PX; a finer grid test of the entry rectangle (a cropped window); and the exterior as an offset shell, after which the distance limit of 16.8 mm (fold) and the folds at aim 25 and 30 degrees should be retested.

## Limits of this analysis

- The fold scan applies only the checks that need no solid body. Tip clearance, clash and the heater-block fit were not part of it, so a mouth that passes the scan may still fail those checks.
- The tip-clearance figure for the smallest mouth height (about 3.3 mm) is an estimate and was not tested.
- The simulations use a 0.5 mm grid, and the entry-rectangle result is not settled at a finer grid. A 0.25 mm run does not fit in memory on this machine; a cropped window of the entry would.
- The aim results above 30 degrees, and the net score's peak, were not reached. The aims of 25 and 30 degrees were built with the offset exterior, so they are not directly comparable with the fl05 walls.
- The score weights cooling against the hot-end wash, which hides the loss of front coverage at steep aims.
- The distance and aim variants were simulated at the fl05 conditions only.
- The exterior folds reported here are for fl05's path. The offset-shell exterior has not been tested for the mouth limits.

## Where the data comes from

- Source text: `docs/MOUTH_ANALYSIS.md`, sections 3 to 7 (the mouth parameters and fold scan; the circle to rectangle question; the distance and aim variants; the entry rectangle; the exponent; the hypothesis about the internal folds; what the opening needs).
- Scripts: `duct/mouth_study.py` (`scan`, with `--reference` for the comparison of fl05 against the entry-rectangle design), `duct/mouth_variants.py` (the distance and aim variants), `duct/mouth_compare.py` (the simulation comparison of fl05 and `v2_fs_t35_fl05_er`), `duct/place_exit.py` (solves `exit.y` from the clearance target).
- Builder code: `section.entry_rect` and `base_v2_cq.exponent_at` in the builder; tests in `tests/test_entry_rect.py`.
- Designs: `v2_fs_t35_fl05` (the reference), `v2_fs_t35_fl05_er` (the entry rectangle), `v2_fs_t35_fl05_off` (the no-wall sibling), and the `m_*`, `me_*`, `mo_*` variants named in the tables.
- Path definitions (PX, the aim range): `PATH_STUDY.md` section 6, as cited in the source; see also [05_path_study.md](05_path_study.md).
- Figures: `docs/images/mouth/` (`m1_status_fl05_bottom.png`, `m1_status_fl05_centre.png`, `m2_shapes.png`, `m3_corner_curve.png`, `j3_jet_n_aim15.png`).
- Other figures named in the source text but not embedded here: `c1_rings_fl05.png`, `c3_rings_fl05_er.png`, `m1_status_fl05_er_bottom.png`.
- Term definitions: [GLOSSARY.md](../GLOSSARY.md).
