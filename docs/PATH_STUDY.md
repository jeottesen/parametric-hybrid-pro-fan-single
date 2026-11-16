# Path study: how the duct path is defined, which paths fold, and where

History of the study of 2026-11-16 (issues #5, #17 and #20; section 6 is the exit region). Everything here is reproducible: `duct/path_study.py` makes the data (a census of designs, each with the exact fold test), `mise run render-paths <census.json> [--around <around.json>] --docs` draws the pictures. Coordinates are the nozzle frame (millimetres, origin at the nozzle tip, z up).

## 1. The path is one Bezier curve with six numbers

![how the path is defined](images/paths/p1_definition.png)

The centre line of the passage is a cubic Bezier curve with four control points: P0 = the entry centre (a constant: the blower opening), P1 = P0 plus the flow direction times `lead_in`, P2 = P3 minus the aim direction times `lead_out`, P3 = the exit centre. Six numbers define it: the exit centre (x, y, z), the aim elevation (and azimuth), `lead_in` and `lead_out`. The path is pure: after the layered builder nothing downstream (walls, flange) moves it. Shown for the reference design fl05: exit centre (-3.67, 14.77, 3.84), aim 20.3 degrees, `lead_in` 11.09, `lead_out` 6.52.

## 2. Every path the search space can draw

![all paths](images/paths/p2_all_paths.png)

1,500 draws, folds ignored. All paths start with the same steep drop from the entry (fixed by the blower outlet) and spread out afterwards: exits between z = 4 and 9 mm, x = -4 to 4, y = 12 to 16.

## 3. Which of them fold

A fold is a strip of the loft between two consecutive stations that is turned inside out: some point of the outline moves backward along the flow between the two stations. The surface then overlaps itself and the solid is invalid. The test (`geom/invariants.fold_report`) takes the smallest such advance over all vertices and stations.

4,000 designs drawn exactly as the search space draws them (no repair), tested with the exact fold test on the whole design (passage and exterior together):

![folded and fold-free paths](images/paths/p3_folded_and_not.png)

198 (5.0 %) are fold-free. They leave lower and aim flatter than the folded ones.

![the six numbers against the fold verdict](images/paths/p4_parameter_space.png)

In the six path numbers the fold-free designs are where the exit is low (`exit_z_center` up to about 5.8 mm keeps 94 % of them and drops 55 % of the draws), the aim is flat (up to about 12 degrees), `lead_out` short and `lead_in` long; `exit_y` and `exit_x_center` matter little. The fold margin grows with the smallest bend radius of the path (last panel). No box of ranges captures the region: the best narrow box keeps a quarter to three quarters of the fold-free designs at a fold-free rate of 20 to 55 %. It is a tilted slab.

## 4. Where the folds are: mostly the exterior

The same census with the fold test split per loft (the passage, called air, and the exterior shell, called outer):

![where the folds are](images/paths/p5_where_folds_are.png)

- **52 % of the designs (2,060) fold only in the exterior shell; their passage is fine.** 44 % (1,742) fold in the passage too (always together with the exterior), and 5 % in neither.
- Along the path the folds are all in the first part of the path, t between 0.1 and 0.35 (76 % below 0.25): where the steep drop from the entry turns toward the exit, which is also where the flange blends into the tight outline.
- On the outline they sit at one place: vertices 0 and about 44 of 48, the corner of the roof on the -x side of the section, the inside of the downward bend.

![with the exterior ignored](images/paths/p6_passage_only.png)

**With the exterior walls ignored, 56 % of the draws have a passage that does not fold (2,258 designs), against 5 % with the exterior.** The passage-valid paths cover the same region as everything the space can draw; the 2,060 designs that only the exterior spoils are valid air paths thrown away by the wall construction. The construction of the exterior (an outline swept perpendicular to the path, with a wide flange rectangle blending into it) is what folds, not the path.

## 5. Exits anywhere around the nozzle (the split duct's reach)

For the split duct each arm has its own path from the same entry, and its exit can be anywhere around the nozzle. 6,000 exits drawn on the half circle behind and beside the nozzle (angle 0 = straight behind it where the single duct has its mouth, +-90 degrees = the two sides; radius 6 to 16 mm, height 2 to 9 mm, aim roughly at the nozzle within 25 degrees; entry, exit size, walls and section as fl05; the fold test split per loft):

![exits around the nozzle](images/paths/p7_around_the_nozzle.png)

| angle of the exit | passage fold-free | exterior fold-free (fl05 walls) |
|---|---|---|
| -90 to -60 (left side) | 86 % | 39 % |
| -60 to -30 | 98 % | 58 % |
| -30 to 0 | 89 % | 45 % |
| 0 to 30 (behind the nozzle) | 81 % | 22 % |
| 30 to 60 | 69 % | 8 % |
| 60 to 90 (right side) | 56 % | 0.5 % |

- **The passage can reach almost everywhere around the nozzle**: 80 % of all exits, 70 % of the exits at the two sides (1,368 of 1,945 with |angle| at least 60 degrees). It is easiest on the left (the side the entry is on), harder on the right.
- **The current exterior cannot:** 29 % overall and 0.5 % on the right side. Lower exits are better for both (z 2 to 4: 91 % and 51 %; z 6 to 9: 70 % and 14 %). The radius from the nozzle hardly matters.
- Not tested here: the clearance to the heater block and the nozzle (the block reaches from about x = -8 to +15 mm, the hot end then at 0 degrees; section 6 uses the 270 degree assembly), and any airflow; whether an exit at the sides is good for the air needs the simulation.

## 6. Where the exit point may be: PX, the aim and the hot end turned 270 degrees

The sections above let P3 roam freely. Section 6 restricts where it may be, in the order the owner chose: from the physics of the jet inward, with static limits only. Everything here is analysis; the code is `duct/exit_region.py` (which spots the parts leave free), `duct/aim_sweep.py` (rays from PX outward), `duct/exit_constraints.py` (the constraints together) and `mise run render-exit-region` (pictures).

**The aim point PX.** Air should land on the freshly extruded plastic, on the nozzle axis, `PX_DEPTH_MM` = 1.25 mm below the tip: the middle of the usual 0.5 to 2 mm. Higher blows on the heater block and the nozzle (temperature drop, PID instability, premature cooling of the tip, jams); lower blows high-velocity air onto the bed and the first layer. 0.5 to 1 mm suits pointed, high-flow nozzles with narrow exits; 1.5 to 2 mm wide outlets and high static pressure. The duct's underside should be 1.5 to 2.5 mm above the tip so that it never snags curled print edges. The stock Hybrid shroud and the cone of the simulations are left out of the analysis (the new duct replaces the shroud; PX is only an aim point).

**The aim angle.** The line from P3 to PX must point 15 to 45 degrees below horizontal (`AIM_BAND_DEGREES`). The first guess of 30 to 45 is not settled as optimal: short nozzles (V6, MK8) work with about 30 degrees, long melt zones (Rapido, Dragon, Volcano) use 15 to 25 so that the air sweeps across the tip without rising into the block. The Coanda effect (the jet bends off a curved roof, so the duct is often pointed 20 to 30 degrees and the air lifts) means the real jet angle differs from the geometric one: to be measured in the simulations before the band is fixed.

**The hot end is turned 270 degrees** (`HOT_END_DEGREES` in `sim/blower.py`, a constant of every build, fit check and simulation since builder revision 3). The heater block then reaches 15.1 mm from the nozzle axis toward -y and only 7.9 mm toward +y, the side the blower is on: the long part of the block points away from the fan, and the horseshoe of allowed exits opens away from the fan too, which suits the split duct. The stock files have it at 0 degrees; the BB Dual assembly stores its V6 already turned by 270. fl05 still fits (4.7 mm to the block, limit 3.0). Results made before revision 3 are stale.

### Rays from PX outward

A mistake worth recording: the first version of the per-spot line test used 1 mm voxels, which cannot represent the 0.4 mm nozzle tip, and counted many clear lines as blocked, so the region looked far too small. The tests here use exact mesh rays (`duct/aim_sweep.py`, rays at every 5 degrees of azimuth and 1 degree of elevation, for PX 0.5, 1.25 and 2 mm below the tip).

![how far a ray from PX stays clear, by azimuth and elevation, three PX depths](images/exit_region/p8_ray_map.png)

![rays from PX at 15, 30 and 45 degrees](images/exit_region/p9_ray_fans.png)

| PX under the tip | steepest aim that stays clear for 20 mm: worst direction | best direction |
|---|---|---|
| 0.5 mm | 21 degrees | 36 degrees |
| 1.25 mm | 24 degrees | 43 degrees |
| 2.0 mm | 26 degrees | 46 degrees |

- **15 and 30 degree rays** are clear to the edge of the 40 mm study box in most directions (30 degrees: at least 13 to 16 mm everywhere, to the box edge in 76 to 82 % of the directions); **45 degrees** is blocked 5 mm from PX in at least half of the directions at PX 1.25 mm (the nozzle hex and the heater block), and only at PX 2 mm do the four best directions get clear.
- The limit is set by the heater block and the nozzle hex: clear aims are steeper in the four directions across the block's faces and shallower at its corners. A deeper PX allows steeper aims; at 0.5 mm only about 36 degrees is reachable at best.
- So a steep aim from a point near the nozzle is not possible, and a shallow one (15 to 30 degrees) is possible everywhere. That agrees with the two designs we have: both aim at PX at 16 to 22 degrees.

### The constraints, one at a time

Order and numbers: spots of a 0.5 mm grid within 20 mm of PX, hot end at 270, PX 1.25 mm.

| step | spots left |
|---|---|
| free of the parts: at least 0.9 mm above the tip, 3 mm from the heater block, 0.5 mm from the other parts (blower housing, rest of the hot end; carriage, traps and IR mount are outside the box) | 53,835 |
| the line to PX does not meet the hot end | 47,872 |
| aim 15 to 45 degrees | 34,218 |
| at least 5 mm from the heater block | 19,397 |
| at least 3 mm above the tip | 17,579 |

![the remaining region in 3D](images/exit_region/p10_region_3d.png)

![sections through PX](images/exit_region/p11_region_sections.png)

- **Existing designs** (measured on the meshes, centre of the mouth): fl05 7.2 mm from the block, 16 mm from PX, aims 16 to 21 degrees at PX, z = 3.84; the stock Hybrid slot (read off the mount mesh: x -13 to 10, y 12.2, z 1.4 to 4.7, so only about right) 5.4 mm, 13 mm, 16 to 22 degrees, z = 3.0. Neither crosses the hot end. The owner's rule: no duct fits under the block and next to the nozzle, so the spots there are ruled out: the minimum block distance of 5 mm keeps both designs inside.
- **Distance from the block is a weak limit on its own**: raising it from 3 to 10 mm removes only 12 % of the spots in the 80 mm box, because most of the space is far from the hot end; it cuts mostly the thin set of spots near the nozzle. The **distance from PX is the strong one**: the number of spots grows steadily up to the 20 mm cap (the cap is a guess; fl05 is at 16, the stock mount at 13).
- **Minimum height above the tip is weak too**: from 0.9 to 3 mm it removes 9 % (a small cluster of spots at z 1 to 2 mm right at the tip level goes first); 3.0 mm is the duct underside clearance (1.5 to 2.5 mm) plus half the mouth height (about 1.65 to 1.85 mm), an assumption to confirm. At 5 mm 12,019 spots remain.
- **Shape (hot end at 270)**: a horseshoe around the nozzle, open toward -y. Two large lobes at the sides (x about +-13 to +-19 mm) and a thin arch on the fan side (y about 13 to 20 mm), where fl05 and the stock mouth sit; the 0 degree hot end gives about the same total (20,221 against 19,397 spots before the height limit) with the opening toward +x.

![where fl05 and the stock Hybrid sit in the remaining distributions](images/exit_region/p12_distributions.png)

**Caveats.** The line test reads the ray table, which has 5 degree and 1 degree steps and takes the shortest clear distance of the four neighbouring cells (conservative at the edges of a lobe). The aim here is the line from the mouth centre to PX, not the direction of the air leaving the mouth (mouth shape, the Coanda effect). The mouth is a point: its size and shape are not constrained yet.

**Next constraints** (not decided): the range of the distance P3 to PX, the mouth size and shape along the horseshoe (fl05 16 x 3.7 mm, the stock slot about 23 x 3.3), and whether the side lobes or the fan-side arch are the better place for the first arm of the split duct.

## What this means

The part of the duct that touches the air should be defined first and independently: the passage, from the path and the sections, valid on its own (56 % of the draws, up to 98 % in the best region around the nozzle). The exterior is then built around it, in a way that cannot fold where the passage does not: not by sweeping a large outline perpendicular to the path, but for example as an offset of the passage shell by the wall thickness, plus the flange as a separate body joined to it. That also fits the layers (the exterior never constrains the passage) and the split duct (the exterior of two arms is one body around two passages).

For the position of the exit, section 6 gives the static limits so far: a clear line to PX, an aim of 15 to 45 degrees, at least 5 mm from the heater block, at most 20 mm from PX, at least 3 mm above the tip, with the hot end turned 270 degrees. About 17,600 grid spots (0.5 mm) of the 20 mm range remain, a horseshoe open away from the fan.
