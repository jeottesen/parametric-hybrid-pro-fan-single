# How the duct builder turns a parameter file into a solid

The builder (`duct/base_v2_cq.py`) makes the print-cooling duct of the Hybrid printhead: an air passage from the blower outlet to a small exit mouth beside the nozzle, plus the walls around it. One JSON file describes a design; the builder turns it into two closed shells (the outer shell and the air passage), and everything after that (boolean with the printhead base, fit and overhang checks, the airflow simulation) works on those shells.

This page follows one design, **`v2_fs_t35_fl05`** (the reference design of the airflow work), through the six stages the builder runs. Every picture is made by one command and is exact: it calls the same functions the builder calls.

```
mise run render v2_fs_t35_fl05 --docs     # rewrites docs/images/builder/*.png (a few seconds, no simulation)
mise run render <design>                  # same pictures for any design, into the artifact root
```

Words like flange, spout, loft and station are defined, with pictures, in [GLOSSARY.md](GLOSSARY.md).

Coordinates are the nozzle frame in millimetres, z up: the assembly frame minus the position of the nozzle tip, so `(0, 0, 0)` is the tip of the nozzle (the red cross in stage 1) and z is the height above it. Parameter meanings are in `designs/split_duct_v0/BASE_V2_PARAMS.md`.

## The inputs

`duct/params/v2_fs_t35_fl05.json` (validated by `duct/geom/spec.py`, which rejects unknown or contradictory keys; the design is identified by the hash of the validated spec). The keys that matter for the pictures below:

| key | value here | what it does |
|---|---|---|
| `exit` | `w` 16.05, `h` 3.71, `x_center` -3.67, `z_center` 3.84, `y` 14.77 mm | size and position of the mouth, stored in the spec and never moved by anything (it was solved once from a clearance target of 4.77 mm by `duct/place_exit.py`) |
| `path` | `lead_in` 11.09, `lead_out` 6.52, `aim` 20.3 degrees below horizontal, `shrink_start` 0.156, `floor_blend` 0.5 | shape of the centre line and of the contraction |
| `section.n` | 3.76 | superellipse exponent of the passage section (2 round, 8 and up squarish) |
| `wall`, `exit.floor_wall` | 2.04, 1.27 mm | wall thickness, and the thinner floor at the mouth |
| `flange` | `hold` 0.04, `end` 0.18, a 43 x 21 mm rectangle | where the duct leaves the printhead base |

The start of the path is the blower outlet, the `entry` rectangle of the spec (x -18.5 to 8.8, z 1.8 to 18.6 in the fan frame, so 27.3 x 16.8 mm), posed with the fan's position and rotation (`fan_pose`); it faces the way the blower blows. (The reference design was built with a hand-written entry that differs slightly from the blower's measured spout; that open question is in issue #19.)

## Stage 1: the path

![the path](images/builder/01_path.png)

The centre line is one cubic Bezier curve. It starts at the blower outlet, leaves along the outlet's normal for `lead_in` millimetres (the first control handle), and arrives at the exit travelling along the aim direction, with `lead_out` millimetres of straight approach (the second handle). The dashed polygon is the control polygon; the solid line is the path. Left: side view; right: top view. The duct drops about 11 mm and turns about 15 mm sideways on the way to the nozzle.

Code: `_entry` (the outlet), `_exit_dir` (aim), `_curve` (the Bezier).

### The path numbers and the folds (study of 2026-11-16)

The path has six numbers: the exit centre (x, y, z), the aim elevation, `lead_in` and `lead_out`; the four Bezier control points are made from them as in the figure above (`duct/path_study.py`, `mise run render-paths`).

![how the path is defined](images/paths/p1_definition.png)

Every path the search space can draw, folds ignored (1,500 draws): all start with the same steep drop from the entry (fixed by the blower outlet) and differ afterwards.

![all paths](images/paths/p2_all_paths.png)

4,000 designs drawn exactly as the search space draws them (no repair) and tested with the exact fold test: 198 (5.0 %) are fold-free. The fold-free paths leave lower and aim flatter than the folded ones.

![folded and fold-free paths](images/paths/p3_folded_and_not.png)

In the six path numbers the fold-free designs lie where the exit is low (`exit_z_center` up to about 5.8 mm keeps 94 % of them while dropping 55 % of the draws), the aim is flat (up to about 12 degrees), `lead_out` is short and `lead_in` long; `exit_y` and `exit_x_center` matter little. The last panel shows why: the fold margin of a design grows with the smallest bend radius of its path, and the fold-free designs all have one of at least 8.6 mm. No box of ranges captures the region (the best narrow box keeps a quarter to three quarters of the fold-free designs at a fold-free rate of 20 to 55 %): it is a tilted slab, so the interactions between the numbers matter.

![the six numbers against the fold verdict](images/paths/p4_parameter_space.png)

## Stage 2: the frames

![the frames](images/builder/02_frames.png)

A section is a flat outline in a plane perpendicular to the path. To place it the builder needs a frame at every point: the flow direction (green), a floor direction **u** (blue, pointing down in the world, projected into the section plane, so the floor of the duct stays level for printing) and a side vector (orange) across the duct.

Two protections are built in. The yaw rate of the frame is limited (`yaw_rate_k`) so the far edge of the wide flange rectangle can never move backwards between two stations (the loft would fold: the failure an outside review found), and a path that runs within about 17 degrees of vertical is refused because the level-floor frame is no longer defined. Nothing moves the path to keep the tip clearance: the clearance is a check (the fit stage rejects a duct that comes too close to the tip). The yaw limit reads only the width of the passage, never the flange or the walls, so a fold of the wide outer outline is a failed check, not a reason to bend the path (the parameter layers below).

Code: `_frames3d`, `_frames_from` for the frames themselves, `frame_at` for a frame at any position.

## Stage 3: size and walls along the path

![size and walls](images/builder/03_sizes.png)

Position along the path is `t` (0 at the blower outlet, 1 at the exit). The passage shrinks from the outlet size to the exit size with a smoothstep that starts at `shrink_start`. `path.floor_blend` raises the floor (green) so that it follows a straighter line instead of bowing down while the section is still tall; the roof stays and the section centre moves by half the cut. The right plot is the wall thickness: 2.04 mm everywhere except the floor side, which thins to 1.27 mm at the mouth. The grey band is the flange blend (stage 4).

Code: `size_raw`, `size_at`, `cut_at`, `walls_at`.

## Stage 4: the section outlines

![section outlines](images/builder/04_sections.png)

At every station the builder draws two closed outlines in the section plane (floor down): the **air** outline (blue; here a superellipse) and the **outer** outline (orange): the air outline pushed outwards by the walls. Near the blower (`t` between `hold` and `end`) the outer outline is blended from the flange rectangle, the 43 x 21 mm plate that sits on the printhead base (t = 0), into the tight outline around the passage. After that the section only shrinks.

Every outline has the same number of vertices (48 here) so the stations can be joined.

Code: `section_pts`, now one small frame (`_Section`) and one function per outline family: `_superellipse_outline`, `_hexagon_outline`, `_wall_outline` (walls, flange blend, ears, gusset), `_flange_blend_factor`.

## Stage 5: the stations

![the stations](images/builder/05_stations.png)

The loft goes through a list of stations: evenly spaced in arc length along the path (12 of them). The outer loft adds the flange stations and drops any arc station within 0.6 mm of a mandatory one; the air loft never sees the flange, so the passage is the same whatever the flange does. The air loft also starts 0.6 mm behind the blower outlet and ends 1 mm beyond the exit so the passage opens cleanly through both faces.

Code: `station_ts` (positions), `station_specs` (what each station draws).

## Stage 6: the solid

![the solid](images/builder/06_solid.png)

A ruled loft joins consecutive outlines with straight facets (each strip is subdivided four times to follow the curvature). `duct/geom/mesher.py` builds the two shells directly as triangle meshes with exact topology in about 0.7 s, without CadQuery; CadQuery (OpenCascade) is only used for STEP export and for the optional smooth (non-ruled) loft. Left: the outer shell, including the flange plate at the blower; right: the air passage.

Code: `duct/geom/mesher.py` (`shells`), `build` in `base_v2_cq.py` (the CadQuery version).

## After the builder

`duct/quick_v2.sh` (and `duct/pipeline.py`) run, in order: the spec check (`check_v2.py`: valid solids, the air outline inside the outer one at 41 stations, wall at least 1.2 mm, passage at least 3 mm, exit area), the mesh stage above, the boolean (`build_stock_like.py`: duct = outer shell minus air passage, posed in the fan frame and fused with the printhead base into one part; invariants such as one body and mass balance are checked), the fit check (`check_duct.py`: overlap with the V6 parts, base, fan housing and bed), the overhang check (how much of the surface needs support at 45 degrees in the print orientation), the fluid domain, the OpenLB airflow simulation (about 6 to 8 minutes on the GPU in double precision), and the scoring. `mise run step <design>` exports the duct and the fused print part as STEP (true B-rep, checked against the meshes the simulations used). Reference numbers for this design, from `mise run design v2_fs_t35_fl05` (re-run on 2026-11-16, layered builder): outer volume 9447 mm3, air volume 5658 mm3, thinnest wall 1.27 mm in the section check (1.21 mm measured in 3D), exit area 54.6 mm2, clearance to the heater block 4.6 mm, B-rep volumes of the STEP files within 0.02 % of the meshes.

## Parameter layers

Parameters are layered, and a layer may read only the layers above it (issue #5, rule of the owner):

0. constants that nothing moves: the blower opening, the mount, the split plane, the screw holes, the nozzle tip, the heater block (`sim/blower.py`, `duct/geom/printframe.py`);
1. the exit: position, size and aim, stored in the spec (`exit.y` is a number; `duct/place_exit.py` solves a requested clearance into it once, before the design has an id);
2. the path from the entry to the exit;
3. the passage along the path (sizes, contraction, `section.n`, the floor blend);
4. the walls and the outer outline (`wall`, `exit.floor_wall`, `flange`, and later the outer rectangle, fillet and taper).

When a requirement cannot be met (clearance to the heater block, tip clearance, a fold) the check fails and the designer changes an upper parameter; the builder never corrects silently. `tests/test_layers.py` perturbs every wall-layer key and demands that the mouth, the path frames and the air shell stay identical to the vertex. The design id also carries a builder revision (`BUILDER_REV` in `duct/geom/spec.py`): it is bumped when the builder changes the geometry an existing spec makes, so older results are refused as stale.

## Keeping it from changing by accident

The section outline and path-layer code was split from long functions into the named steps above without moving a single vertex: three golden tests pin the behaviour (`tests/test_sections_golden.py`: 210 section outlines of 7 designs, `tests/test_frames_golden.py`: frames, lift, floor cuts, stations and the solved exit position of 10 designs, `tests/test_builder.py`: volumes, folds, floor cut, placement) and `tests/test_render_design.py` checks that every picture here can still be drawn for both path modes. A change that is supposed to move geometry regenerates the golden files with `UPDATE_GOLDEN=1` and says why in its commit message.
