# Hybrid fan airflow: the duct's mouth, path and airflow

This folder is the overview of the analysis of the cooling duct's mouth, its path and the airflow they produce. Start with the question and the main findings below; the numbered documents hold the detail, the methods and the limits.

## The question

The printer's nozzle melts plastic, and the freshly printed plastic has to be cooled by a jet of air or it sags. A small blower fan feeds a printed plastic duct that guides the air to the spot under the nozzle. The duct ends in a mouth, the opening where the air leaves beside the nozzle. The analysis set out to learn three things: which mouth shapes and positions are possible at all, how far the aim (the direction the air leaves in) can be turned, and whether the air actually follows the duct's walls as the design assumes. The path is the curved passage the air follows from the blower to the mouth. The question matters because the design program searches over these numbers, and before this analysis it was not known which of them can be changed freely, which combinations give a valid solid (one that does not fold), or how the air leaves the mouth. The answers decide what the next version of the program should search.

## The approach

Each design is a small file of numbers, and a parametric program (called v0 here, the initial attempt made before this analysis) turns it into a solid. The solid is checked for folds (a surface that turns inside out and makes the shape invalid) and for clearance from the hot end. The reference design is `v2_fs_t35_fl05`, which has a mounting plate (the flange); the best v0 duct is `v2_fs_t35_fl05_rect`, the reference design with its mounting plate widened to the outer rectangle that spans the mount's two arms. The best v0 duct's air passage, including its rounded entry, is the same as the reference's. The control `v2_fs_t35_fl05_off` (the offset exterior, with no plate) is used in the airflow comparison. The airflow of the reference design and of variants that change one thing each was simulated with a lattice-Boltzmann solver (LBM, which models the air on a grid of small cubes called grid cells, 0.5 mm or 0.3 mm here). A steady RANS model (Reynolds-averaged, which averages out the turbulence; here the k-omega SST turbulence model, run in OpenFOAM) cross-checks the result. Each run is scored by cooling power (the average, over the band of the print bed under and around the nozzle, of the air speed raised to the power 0.6, a proxy for cooling), front coverage (the weakest three adjacent sectors around the nozzle divided by the mean of all sectors) and net score (cooling power minus 0.5 times the average of the same speed term on the hot-end shell, which rewards cooling of the print and penalises air hitting the nozzle and heat sink). Hot-end wash, the air that hits the hot end, is also reported. The full definitions are in the "Score words" part of [../GLOSSARY.md](../GLOSSARY.md). A path study tested thousands of drawn paths for folds without any simulation.

## Main findings

1. **The air touches only the inside of the passage.** On the inner faces of the mouth the air reaches 6.5 to 8.4 m/s in the last 3 mm (floor 7.51, roof 8.41, sides 6.53), while the outside faces see only 0.04 to 0.41 m/s and none above 1 m/s. The outside of the mouth therefore does no work on the jet. See [02_air_contact_and_coanda.md](02_air_contact_and_coanda.md).

2. **The jet follows the walls, not the nominal aim.** In `v2_fs_t35_fl05` the jet stays within 0.1 degrees of the aim up to 8 mm from the mouth. A variant with a 10 degree aim has its jet 2.9 degrees steeper than the aim, because the roof and floor converge in the last 3 to 6 mm and set the jet's direction. See [02_air_contact_and_coanda.md](02_air_contact_and_coanda.md).

3. **No Coanda lift was found.** The Coanda effect (a jet that clings to and bends along a curved surface) would show as the jet bending toward the roof or the nozzle. At 0.3 mm the LBM jet runs at 19.4 degrees at every plane for an exponent of 2.5 (aim 20.3). In the RANS runs the shallow-aim and lip variants sit within 0.4 mm of the reference ridge and fall with the aim. The two solvers agree on the path within about 0.8 mm for the two designs that both were run on. See [02_air_contact_and_coanda.md](02_air_contact_and_coanda.md).

4. **The folds come from the height of the exit point, not the mouth size.** Of 378 mouths in the fold scan, 90 build when the mouth keeps its bottom, 180 fold only the exterior, 54 fold the passage, and 54 are rejected by the specification. When the mouth keeps its centre, all 324 buildable mouths pass with no fold, because a taller mouth moves the exit point up by half its extra height. See [03_mouth_shape_and_position.md](03_mouth_shape_and_position.md).

5. **The mouth can go from a small circle to a large rectangle, but only with a squarer shape than the search allows.** A rectangle needs the corner within about 0.2 mm of a sharp one: an exponent (the squareness of the superellipse, the rounded-rectangle shape of each section) of 28 for a 16 x 3.7 mm mouth, 46 for 26 x 7 mm and 56 for 30 x 12 mm. The specification stops at 20 and the search at 6. At the specification's limit of 20, `v2_fs_t35_fl05`'s corner is 0.28 mm from the sharp one, which the analysis calls near enough for a 0.4 mm nozzle; a 26 x 7 mm mouth is at 0.46 mm even at exponent 20, and larger mouths are not near enough. See [03_mouth_shape_and_position.md](03_mouth_shape_and_position.md).

6. **The exponent sets the airflow through the mouth area.** Moving the exponent from 2.5 to 10 changes the exit area from 50.2 to 58.6 mm2 and the duct flow from 0.347 to 0.410 L/s (-10 % to +6 % against 0.385 L/s at 3.76). The net score moves from 1.209 to 1.307. A rectangular entry (a true rectangle at the blower opening) changed the net score from 1.273 to 1.274 and left the duct flow at 0.385 L/s, so the mouth, not the entry, is the throat. See [03_mouth_shape_and_position.md](03_mouth_shape_and_position.md).

7. **The aim matters most, and a closer mouth helps a little.** The net score rises from 1.040 to 1.273 as the aim goes from 10 to 20.3 degrees, about 2.4 % per degree. Moving the mouth closer gains about 1.5 % per mm. At a fixed aim, 13.5 to 16.8 mm moves the net score from 1.286 to 1.221, and the weakest front sector falls from 0.893 to 0.647. See [03_mouth_shape_and_position.md](03_mouth_shape_and_position.md).

8. **A steeper aim scores higher but covers the front worse.** At 30 degrees the net score reaches 1.367 (+7 % over `v2_fs_t35_fl05`), but the weakest front sector falls from 0.803 to 0.764 (-5 %) and uniformity (the spread of the cooling over the front sectors) from 0.089 to 0.063 (-29 %), because the jet lands lower on the cone. Whether the score or the coverage should decide is left to the owner. See [03_mouth_shape_and_position.md](03_mouth_shape_and_position.md).

9. **The exterior limits how far the aim can turn.** With the flange exterior, the aim can reach 20 degrees straight ahead and 35 degrees toward +x before the exterior folds; the offset exterior (no flange, the passage grown by the wall) reaches 30 degrees straight ahead and 45 degrees (the specification limit) toward +60 and +90. The passage itself folds only in the back half, toward the blower. See [04_turning_the_aim.md](04_turning_the_aim.md).

10. **The mouth cannot face left.** With the default frames the mouth plane faces about 11.7 degrees to the right at every asked azimuth from -60 to +15 degrees. For asked azimuths of -90 to 0 it faces 6 to 31 degrees to the right at every tested bending limit, so the aim cannot be turned to the left by the present builder. See [04_turning_the_aim.md](04_turning_the_aim.md).

11. **The fold test at 12 stations is blind.** The default builder uses 12 stations (cross-sections along the path). Of 16 designs checked, 8 change their verdict at 60 stations, all from ok to a fold of the outer shell. For `v2_fs_t35_fl05` the outer shell's fold rate is +0.02 at 12 stations and -0.001 at 60, so a design that passes at 12 can fold. See [04_turning_the_aim.md](04_turning_the_aim.md).

12. **The exterior does not change the airflow.** The offset exterior of `v2_fs_t35_fl05` (`v2_fs_t35_fl05_off`) gives a net score of 1.269 against 1.273 (-0.3 %) and duct flow of 0.384 against 0.385 L/s; at an aim of 15 degrees the change is -0.4 %. Only the fan flow differs, by 2 to 3 %, through a leak around the entry. See [01_methods_and_checks.md](01_methods_and_checks.md).

13. **Most folds are in the exterior, not the passage.** Of 4,000 drawn designs, 198 (5.0 %) are fold-free, 2,060 (52 %) fold only in the exterior shell, and 1,742 (44 %) also fold the passage. With the exterior ignored, 56 % (2,258) have a fold-free passage. See [05_path_study.md](05_path_study.md).

14. **The passage can reach almost any exit around the nozzle, the exterior cannot.** 80 % of 6,000 drawn exits on the half circle behind and beside the nozzle have a fold-free passage, but only 29 % have a fold-free exterior with the current walls, and 0.5 % on the right side. After the hot-end constraints, about 17,600 of the 0.5 mm grid spots within 20 mm of the aim point remain, forming a horseshoe open away from the fan. See [05_path_study.md](05_path_study.md).

## What did not work or could not be checked

- **No real Coanda test yet.** The lip radius (the rounding at the very end of the passage) may be at most 0.27 mm for `v2_fs_t35_fl05` (its floor wall minus 1.0 mm) and is actually 0.0055 mm, almost a sharp edge; its roof is flat for most of its width, so the jet has nothing to cling to. The curved-roof variants change only the corner curvature.
- **The fine-grid baseline is not usable.** The 0.3 mm run of `v2_fs_t35_fl05` and its no-walls twin contain two stray solid blocks beside the nozzle tip, about 17,100 cells (462 mm3) in all, that the other runs do not have. The cause is the STL reader of the solver (its default ray mode misclassifies two leaves of the octree), which is confirmed; a fix that classifies the cells outside the solver is not built. The 0.5 mm run passes the guard that catches such blocks.
- **The RANS aim ranking cannot be checked this way.** The ridge of aim 30 differs from aim 20.3 by at most one cell (0.4 mm), while the LBM net score differs by 7 %. Two RANS runs (`mo_aim_15`, `co_lip2_e5`) gave peak speeds of 2 to 7 m/s and are not usable; the cause was not found.
- **The entry rectangle was checked only at 0.5 mm.** Its corner is six cells across at that grid, so the stagnant air there could be smeared. A finer run of a cropped window was not done.
- **The left-facing mouth is a proposal, not a built change.** The three-curve idea (entry, body, mouth) was tried in its simplest form and did not help; the fix that would let the mouth face left, letting the passage width follow the bend radius, is described but not built.
- **The mouth size is not constrained yet.** The path study's limit of 20 mm from the aim point is a guess, and the mouth size and shape along the horseshoe are not decided.
- **The tiny circle is not in the search range.** A 6 mm circle, bottom-anchored, fails the check with exterior folds at stations 3 to 5.
- **Offset exterior is not in the design yet.** It changes the printed part, so it is selected by a key (`exterior.mode`) and is not moved into the wall layer.

## How to read this folder

For a newcomer, read in this order:

1. [01_methods_and_checks.md](01_methods_and_checks.md): what is simulated, how the scores are made, and how far the numbers can be trusted.
2. [02_air_contact_and_coanda.md](02_air_contact_and_coanda.md): where the air touches the duct, and the search for the Coanda effect.
3. [03_mouth_shape_and_position.md](03_mouth_shape_and_position.md): the mouth parameters, their effect on the score and on folds.
4. [04_turning_the_aim.md](04_turning_the_aim.md): how far the aim can turn, and why the mouth cannot face left.
5. [05_path_study.md](05_path_study.md): how the duct path is defined and which paths fold.
6. [06_airflow_comparison.md](06_airflow_comparison.md): the best duct against the stock duct and the semicircular alternative duct, written separately.

The terms used throughout are defined in [../GLOSSARY.md](../GLOSSARY.md). Where a number is not explained in a document, its source is named there.

For someone who wants to change the design program, read:

1. [05_path_study.md](05_path_study.md) first, for how the path is defined and where it folds.
2. [03_mouth_shape_and_position.md](03_mouth_shape_and_position.md), for the five changes the mouth parameters need (exit point as the centre, a wider aim and exponent range, and the mouth size).
3. [04_turning_the_aim.md](04_turning_the_aim.md), for the aim limits and the fold test, which should be run at 60 stations rather than 12.
4. [01_methods_and_checks.md](01_methods_and_checks.md), for the controls and the stray-block defect that a finer run needs to avoid.
5. [02_air_contact_and_coanda.md](02_air_contact_and_coanda.md) and [06_airflow_comparison.md](06_airflow_comparison.md), before deciding what a score should reward.

The sources of this overview are [../MOUTH_ANALYSIS.md](../MOUTH_ANALYSIS.md), [../PATH_STUDY.md](../PATH_STUDY.md) and [../GLOSSARY.md](../GLOSSARY.md).

## Note on v0

The design program and the search described in this folder are called v0: the initial attempt, made before this analysis. A new version will be derived from these results, so the numbers here describe what v0 can and cannot reach, not what a future design must be.

How the automatic design search works, with pictures of its requirements, is explained in [../SEARCH_WALKTHROUGH.md](../SEARCH_WALKTHROUGH.md).
