# Path study: how the duct path is defined, which paths fold, and where

History of the study of 2026-11-16 (issue #5 and #17). Everything here is reproducible: `duct/path_study.py` makes the data (a census of designs, each with the exact fold test), `mise run render-paths <census.json> [--around <around.json>] --docs` draws the pictures. Coordinates are the nozzle frame (millimetres, origin at the nozzle tip, z up).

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
- Not tested here: the clearance to the heater block and the nozzle (the block reaches from about x = -8 to +15 mm), and any airflow; whether an exit at the sides is good for the air needs the simulation.

## What this means

The part of the duct that touches the air should be defined first and independently: the passage, from the path and the sections, valid on its own (56 % of the draws, up to 98 % in the best region around the nozzle). The exterior is then built around it, in a way that cannot fold where the passage does not: not by sweeping a large outline perpendicular to the path, but for example as an offset of the passage shell by the wall thickness, plus the flange as a separate body joined to it. That also fits the layers (the exterior never constrains the passage) and the split duct (the exterior of two arms is one body around two passages).
