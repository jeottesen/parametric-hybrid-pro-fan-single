# Path study: how the duct path is defined, which paths fold, and where the exit may be

This study asks which centre paths the duct design search can draw, which of those paths produce an invalid, self-overlapping solid (a fold), and where the exit of the duct may sit around the nozzle. The answer is a set of static limits on the exit position, a finding that most of the fold problem comes from the outer shell rather than from the air passage, and a proposed order for building the duct.

**Contents:** 1. The path is one Bezier curve with six numbers · 2. Every path the search space can draw · 3. Which of them fold · 4. Where the folds are: mostly the exterior · 5. Exits anywhere around the nozzle · 6. Where the exit point may be · What this means · Limits of this analysis · Where the data comes from

## Background

The printed duct is a plastic part that leads cooling air from the blower to the spot under the nozzle. Its shape is set by a small design file of numbers (see `docs/GLOSSARY.md` for the parts and words). The central idea of this study is the **path**: the centre line of the air passage, from the entry (where the air comes in from the blower) to the exit (where it leaves beside the nozzle). A **fold** is a defect in the solid: the surface of the duct doubles back on itself, so the solid is invalid and cannot be printed or simulated.

The study was made on 2026-11-16 under issues #5, #17 and #20. Section 6 covers the exit region. Coordinates are in the nozzle frame: millimetres, origin at the nozzle tip, z pointing up (see `docs/GLOSSARY.md`).

## 1. The path is one Bezier curve with six numbers

A Bezier curve is a smooth curve defined by a few control points: the curve starts at the first point, ends at the last, and is pulled toward the two middle points without passing through them. A cubic Bezier curve uses four points and is the usual way a CAD program describes a smooth bend.

![How the path is defined: the four control points P0 to P3 of the Bezier curve.](../images/paths/p1_definition.png)

*Figure 1. The centre line of the passage is drawn through four points: P0 at the entry, P3 at the exit, and two handles in between that set how the curve leaves and reaches them. Look at how the handles bend the curve away from a straight line.*

The centre line of the passage is a cubic Bezier curve with four control points:

- P0 is the entry centre. It is a constant, because the blower opening is fixed.
- P1 is P0 plus the flow direction times `lead_in`.
- P2 is P3 minus the aim direction times `lead_out`.
- P3 is the exit centre.

Six numbers define the path: the exit centre (x, y, z), the aim (elevation and azimuth, the direction the air leaves in), `lead_in` and `lead_out` (how long the two handles are). The path is pure: after the layered builder runs, nothing downstream (walls, flange) moves it. For the reference design fl05 (`v2_fs_t35_fl05`), the exit centre is (-3.67, 14.77, 3.84) mm, the aim is 20.3 degrees, `lead_in` is 11.09 and `lead_out` is 6.52.

**What this means for the reader:** the search only has to vary six numbers to change the whole passage path, and the rest of the duct follows from them.

## 2. Every path the search space can draw

The question here is what range of paths the design search can produce at all.

![All paths the search space can draw.](../images/paths/p2_all_paths.png)

*Figure 2. The 1,500 paths drawn from the search space, shown together. Look at the common steep start from the entry, and at the spread of the exits after it.*

The study drew 1,500 designs and ignored folds at this stage. All paths start with the same steep drop from the entry, because the entry is fixed by the blower outlet. After that they spread out. The exits lie between z = 4 and 9 mm, x = -4 to 4 mm and y = 12 to 16 mm.

## 3. Which of them fold

A fold is a strip of the loft between two consecutive stations that is turned inside out. A **loft** is the surface that passes through a series of outlines, and a **station** is one position along the path where one of those outlines (a **section**, a flat slice across the duct) is drawn. Here, a fold means that some point of the outline moves backward along the flow between two stations. The surface then overlaps itself, and the solid is invalid.

The test is `geom/invariants.fold_report`. It takes the smallest such backward advance over all vertices and stations.

The study drew 4,000 designs exactly as the search space draws them, with no repair, and tested each with the exact fold test on the whole design (passage and exterior together).

![Folded and fold-free paths.](../images/paths/p3_folded_and_not.png)

*Figure 3. Designs drawn from the search space, split by the fold verdict. Look at the difference in how the fold-free paths leave the entry and aim toward the exit.*

Of the 4,000 designs, 198 (5.0 %) are fold-free. They leave lower and aim flatter than the folded ones.

![The six path numbers against the fold verdict.](../images/paths/p4_parameter_space.png)

*Figure 4. Each of the six path numbers plotted against whether the design folds. Look at the last panel, which shows how the fold margin grows with the smallest bend radius of the path.*

In the six path numbers, the fold-free designs are the ones where:

- the exit is low (`exit_z_center` up to about 5.8 mm keeps 94 % of the fold-free designs and drops 55 % of the draws),
- the aim is flat (up to about 12 degrees),
- `lead_out` is short and `lead_in` is long.

`exit_y` and `exit_x_center` matter little. No box of ranges captures the region: the best narrow box keeps a quarter to three quarters of the fold-free designs, at a fold-free rate of 20 to 55 %. The region is a tilted slab, not a box.

<!-- unclear: the fold margin in the last panel of Figure 4 is described as growing with the smallest bend radius, but the source does not say which unit or quantity the margin is measured in. -->

## 4. Where the folds are: mostly the exterior

The same census was repeated with the fold test split per loft: one loft for the passage (called **air**) and one for the exterior shell (called **outer**). The exterior shell is the outside surface of the duct, the passage plus its walls.

![Where the folds are, split into the passage and the exterior.](../images/paths/p5_where_folds_are.png)

*Figure 5. Each design sorted by where it folds: only in the exterior, in the passage too, or nowhere. Look at how most folded designs fold only in the exterior.*

- **52 % of the designs (2,060) fold only in the exterior shell; their passage is fine.** 44 % (1,742) fold in the passage too, always together with the exterior. 5 % fold in neither.
- Along the path, the folds are all in the first part of the path, between t = 0.1 and 0.35 (76 % below 0.25). Here t is the position along the path, 0 at the entry and 1 at the exit. This is where the steep drop from the entry turns toward the exit, and where the **flange** (the wide flat rectangle where the duct meets its mount) blends into the tight outline.
- On the outline, the folds sit at one place: vertices 0 and about 44 of 48, at the corner of the roof on the -x side of the section, on the inside of the downward bend.

![The passage alone, with the exterior ignored.](../images/paths/p6_passage_only.png)

*Figure 6. The same designs with only the passage checked. Look at how many more designs are valid when the exterior is ignored.*

With the exterior walls ignored, 56 % of the draws have a passage that does not fold (2,258 designs), against 5 % with the exterior. The passage-valid paths cover the same region as everything the search space can draw. The 2,060 designs that only the exterior spoils are valid air paths that the wall construction throws away. The construction of the exterior is what folds, not the path: the exterior is made by sweeping an outline perpendicular to the path, with a wide flange rectangle blending into it.

## 5. Exits anywhere around the nozzle

For a split duct (a duct with two arms, one on each side of the nozzle), each arm has its own path from the same entry, and its exit can be anywhere around the nozzle. The question here is how far around the nozzle a passage can reach.

The study drew 6,000 exits on the half circle behind and beside the nozzle. The angle is measured so that 0 degrees is straight behind the nozzle, where the single duct has its mouth, and plus or minus 90 degrees are the two sides. The radius is 6 to 16 mm, the height 2 to 9 mm, and the aim roughly at the nozzle (within 25 degrees). The entry, the exit size, the walls and the section are those of fl05. The fold test was split per loft, as in section 4.

![Exits drawn around the nozzle.](../images/paths/p7_around_the_nozzle.png)

*Figure 7. Exits drawn on the half circle behind and beside the nozzle, coloured by whether the passage and the exterior fold. Look at the sides of the nozzle, where the exterior fails most often.*

| angle of the exit | passage fold-free | exterior fold-free (fl05 walls) |
|---|---|---|
| -90 to -60 (left side) | 86 % | 39 % |
| -60 to -30 | 98 % | 58 % |
| -30 to 0 | 89 % | 45 % |
| 0 to 30 (behind the nozzle) | 81 % | 22 % |
| 30 to 60 | 69 % | 8 % |
| 60 to 90 (right side) | 56 % | 0.5 % |

*Table 1. Share of exits that fold-free, by angle around the nozzle. The first column is the passage, the second the exterior with the fl05 walls. Read each row as one band of angles.*

- **The passage can reach almost everywhere around the nozzle.** It is fold-free for 80 % of all exits and for 70 % of the exits at the two sides (1,368 of 1,945 with an angle of at least 60 degrees in size). It is easiest on the left, the side the entry is on, and harder on the right.
- **The current exterior cannot.** It is fold-free for 29 % overall and 0.5 % on the right side. Lower exits are better for both: for z 2 to 4 mm the figures are 91 % and 51 %, and for z 6 to 9 mm they are 70 % and 14 %. The radius from the nozzle hardly matters.
- **Not tested here:** the clearance to the heater block and the nozzle. The block reaches from about x = -8 to +15 mm when the hot end is at 0 degrees; section 6 uses the 270 degree assembly. Any airflow is also untested: whether an exit at the sides is good for the air needs the simulation.

## 6. Where the exit point may be

Sections 1 to 5 let P3 (the exit) roam freely. Section 6 restricts where it may be. The limits are taken in the order the owner chose: first the physics of the jet, then the geometry, with static limits only. Everything in this section is analysis; the code is `duct/exit_region.py` (which finds the spots the parts leave free), `duct/aim_sweep.py` (rays from the aim point outward), `duct/exit_constraints.py` (the constraints together) and `mise run render-exit-region` (pictures).

**The aim point PX.** The air should land on the freshly extruded plastic, on the nozzle axis, `PX_DEPTH_MM` = 1.25 mm below the tip. This is the middle of the usual 0.5 to 2 mm. PX is only an aim point: the air is meant to hit it, not to stop there. Aiming higher blows on the heater block and the nozzle, which causes a temperature drop, PID instability (the heater control becomes unsteady), premature cooling of the tip, and jams. Aiming lower blows high-velocity air onto the bed and the first layer. 0.5 to 1 mm suits pointed, high-flow nozzles with narrow exits; 1.5 to 2 mm suits wide outlets and high static pressure. The duct's underside should be 1.5 to 2.5 mm above the tip so that it never snags curled print edges. The stock Hybrid shroud (the part the new duct replaces) and the cone of the simulations are left out of the analysis.

**The aim angle.** The line from P3 to PX must point 15 to 45 degrees below horizontal (`AIM_BAND_DEGREES`). The first guess of 30 to 45 degrees is not settled as optimal. Short nozzles (V6, MK8) work with about 30 degrees. Long melt zones (Rapido, Dragon, Volcano) use 15 to 25 degrees, so that the air sweeps across the tip without rising into the block. The Coanda effect is the tendency of a jet to cling to and bend along a curved surface: the air bends off a curved roof, so the duct is often pointed 20 to 30 degrees and the air lifts. This means the real jet angle differs from the geometric one, and it is to be measured in the simulations before the band is fixed.

**The hot end is turned 270 degrees.** The hot end is the nozzle, heater block, heat break and heatsink together. `HOT_END_DEGREES` in `sim/blower.py` sets the turn. It is a constant of every build, fit check and simulation since builder revision 3. With the hot end at 270 degrees, the heater block reaches 15.1 mm from the nozzle axis toward -y and only 7.9 mm toward +y, the side the blower is on. The long part of the block therefore points away from the fan, and the horseshoe of allowed exits opens away from the fan too, which suits the split duct. The stock files have the hot end at 0 degrees; the semicircular alternative duct assembly stores its V6 already turned by 270 degrees. The reference fl05 still fits: it is 4.7 mm from the block, against a limit of 3.0 mm. Results made before builder revision 3 are for the 0 degree assembly and are stale.

### Rays from PX outward

A ray is a straight line from a point, tested against the surface of the model to see whether it hits anything. A mistake is worth recording here. The first version of the per-spot line test used 1 mm voxels (small cubes that make up the model). Such cubes cannot represent the 0.4 mm nozzle tip, so the test counted many clear lines as blocked, and the region looked far too small. The tests in this section use exact mesh rays (`duct/aim_sweep.py`): rays at every 5 degrees of azimuth (the direction around the axis) and every 1 degree of elevation (the angle up or down), for PX 0.5, 1.25 and 2 mm below the tip.

![How far a ray from PX stays clear, by azimuth and elevation, for three PX depths.](../images/exit_region/p8_ray_map.png)

*Figure 8. For each direction from PX, how steep a ray can be before it meets the model. Look at the four directions across the heater block's faces, where the steep aims are blocked.*

![Rays from PX at 15, 30 and 45 degrees.](../images/exit_region/p9_ray_fans.png)

*Figure 9. Fans of rays from PX at three aim angles. Look at where the 45 degree rays hit the nozzle hex or the heater block.*

| PX under the tip | steepest aim that stays clear for 20 mm: worst direction | best direction |
|---|---|---|
| 0.5 mm | 21 degrees | 36 degrees |
| 1.25 mm | 24 degrees | 43 degrees |
| 2.0 mm | 26 degrees | 46 degrees |

*Table 2. The steepest aim that stays clear for 20 mm from PX, in the worst and in the best direction, for three PX depths.*

- **15 and 30 degree rays** are clear to the edge of the 40 mm study box in most directions. At 30 degrees the rays are clear for at least 13 to 16 mm everywhere, and to the box edge in 76 to 82 % of the directions. **45 degree rays** are blocked 5 mm from PX in at least half of the directions at PX 1.25 mm (blocked by the nozzle hex and the heater block). Only at PX 2 mm do the four best directions get clear.
- The limit is set by the heater block and the nozzle hex (the six-sided body of the nozzle). Clear aims are steeper in the four directions across the block's faces, and shallower at its corners. A deeper PX allows steeper aims; at 0.5 mm only about 36 degrees is reachable at best.
- So a steep aim from a point near the nozzle is not possible, and a shallow one (15 to 30 degrees) is possible everywhere. This agrees with the two existing designs, which both aim at PX at 16 to 22 degrees.

### The constraints, one at a time

The constraints are applied in order to a set of candidate spots: points of a 0.5 mm grid within 20 mm of PX, with the hot end at 270 degrees and PX 1.25 mm below the tip. The table shows how many spots remain after each step.

| step | spots left |
|---|---|
| free of the parts: at least 0.9 mm above the tip, 3 mm from the heater block, 0.5 mm from the other parts (blower housing, rest of the hot end; carriage, traps and IR mount are outside the box) | 53,835 |
| the line to PX does not meet the hot end | 47,872 |
| aim 15 to 45 degrees | 34,218 |
| at least 5 mm from the heater block | 19,397 |
| at least 3 mm above the tip | 17,579 |

*Table 3. Grid spots left after each constraint, applied in order.*

![The remaining region in 3D.](../images/exit_region/p10_region_3d.png)

*Figure 10. The grid spots that survive all constraints, in three dimensions around the nozzle.*

![Sections through PX.](../images/exit_region/p11_region_sections.png)

*Figure 11. Sections through PX showing the surviving region. Look at where the region is cut by the heater block and by the height limit.*

- **Existing designs.** Measured on the meshes, at the centre of the mouth: fl05 is 7.2 mm from the block, 16 mm from PX, aims 16 to 21 degrees at PX, and its exit is at z = 3.84 mm. The stock Hybrid slot (read off the mount mesh: x -13 to 10 mm, y 12.2 mm, z 1.4 to 4.7 mm, so only about right) is 5.4 mm from the block, 13 mm from PX, aims 16 to 22 degrees at PX, and its exit is at z = 3.0 mm. Neither crosses the hot end. The owner's rule is that no duct fits under the block and next to the nozzle, so those spots are ruled out. The minimum block distance of 5 mm keeps both designs inside.
- **Distance from the block is a weak limit on its own.** Raising it from 3 to 10 mm removes only 12 % of the spots in the 80 mm box, because most of the space is far from the hot end. It mostly cuts the thin set of spots near the nozzle.
- **Distance from PX is the strong limit.** The number of spots grows steadily up to the 20 mm cap. The cap is a guess: fl05 is at 16 mm and the stock mount at 13 mm.
- **Minimum height above the tip is weak too.** From 0.9 to 3 mm it removes 9 % of the spots: a small cluster of spots at z 1 to 2 mm, right at the tip level, goes first. The 3.0 mm value is the duct underside clearance (1.5 to 2.5 mm) plus half the mouth height (about 1.65 to 1.85 mm). This is an assumption to confirm. At 5 mm, 12,019 spots remain.
- **Shape with the hot end at 270 degrees.** The region is a horseshoe around the nozzle, open toward -y. It has two large lobes at the sides (x about ±13 to ±19 mm) and a thin arch on the fan side (y about 13 to 20 mm), where fl05 and the stock mouth sit. With the hot end at 0 degrees the total is about the same (20,221 spots against 19,397 before the height limit), but the opening points toward +x.

<!-- unclear: the 0 degree comparison gives 20,221 spots "before the height limit", which matches the 19,397 row of the constraint table (after the 5 mm block limit). It is not stated whether 20,221 also includes the 5 mm block limit, or only the steps before it. -->

![Where fl05 and the stock Hybrid sit in the remaining distributions.](../images/exit_region/p12_distributions.png)

*Figure 12. The distributions of the surviving spots, with the positions of fl05 and the stock Hybrid marked. Look at where the two existing designs fall inside the surviving region.*

**Caveats.** The line test reads the ray table, which has 5 degree and 1 degree steps. It takes the shortest clear distance of the four neighbouring cells, which is conservative at the edges of a lobe. The aim tested here is the line from the mouth centre to PX, not the direction the air actually leaves the mouth, which depends on the mouth shape and the Coanda effect. The mouth is treated as a point: its size and shape are not constrained yet.

**Next constraints (not decided):** the range of the distance from P3 to PX; the mouth size and shape along the horseshoe (fl05 is 16 x 3.7 mm, the stock slot about 23 x 3.3 mm); and whether the side lobes or the fan-side arch are the better place for the first arm of the split duct.

<!-- unclear: the stock Hybrid is referred to as "the stock Hybrid slot" in the existing-designs bullet, and as "the stock mount" in the distance-from-PX bullet (13 mm). It is not stated whether these are the same object or two different references. -->

## What this means

The proposed direction is that the part of the duct that touches the air should be defined first, and independently. This is the passage, built from the path and the sections, and it is valid on its own: 56 % of the draws, and up to 98 % in the best region around the nozzle. The exterior would then be built around it, in a way that cannot fold where the passage does not. The source suggests not sweeping a large outline perpendicular to the path, but building the exterior, for example, as an offset of the passage shell by the wall thickness, plus the flange as a separate body joined to it. This also fits the layers (the exterior never constrains the passage) and the split duct (the exterior of two arms is one body around two passages).

For the position of the exit, section 6 gives the static limits so far: a clear line to PX, an aim of 15 to 45 degrees, at least 5 mm from the heater block, at most 20 mm from PX, at least 3 mm above the tip, and the hot end turned 270 degrees. About 17,600 grid spots (0.5 mm) of the 20 mm range remain, forming a horseshoe open away from the fan.

## Limits of this analysis

- The fold test is exact for the designs as drawn, but the search draws are not repaired. A design that folds is not a usable design; the study does not show how to repair the folded ones.
- The exterior analysis in sections 4 and 5 uses the fl05 walls. Other wall choices were not tested here.
- Section 5 does not test the clearance to the heater block and the nozzle, and does not test any airflow. Whether an exit at the sides is good for the air needs the simulation.
- Section 6 is static: it checks positions, not the air. The aim band of 15 to 45 degrees is not settled. The Coanda effect has not been measured in the simulations, so the real jet angle is unknown.
- The aim is taken from the mouth centre to PX, not from the air leaving the mouth. The mouth is a point with no size or shape constraint yet.
- The ray table has 5 degree and 1 degree steps. The stock Hybrid slot was read off the mount mesh and is only about right.
- The 3.0 mm height limit is an assumption to confirm, and the 20 mm cap on the distance from PX is a guess.
- Results made before builder revision 3 are for the 0 degree hot end assembly and are stale.

## Where the data comes from

- `duct/path_study.py` makes the census of designs, each with its exact fold test. `mise run render-paths <census.json> [--around <around.json>] --docs` draws the pictures in sections 1 to 5.
- `geom/invariants.fold_report` is the fold test.
- `duct/exit_region.py`, `duct/aim_sweep.py`, `duct/exit_constraints.py` and `mise run render-exit-region` make the section 6 analysis and pictures.
- `HOT_END_DEGREES` (the 270 degree turn) is in `sim/blower.py`. The constants `PX_DEPTH_MM` and `AIM_BAND_DEGREES` are named in the source, without their file.
- The study was made on 2026-11-16 under issues #5, #17 and #20.
