# How the duct builder turns a parameter file into a solid

The builder (`duct/base_v2_cq.py`) makes the print-cooling duct of the Hybrid printhead. The duct has an air passage that runs from the blower outlet to a small exit mouth beside the nozzle, plus the walls around the passage. One JSON file describes a design. The builder turns it into two closed shells: the outer shell and the air passage. Everything after that (the boolean with the printhead base, the fit and overhang checks, the airflow simulation) works on those two shells.

The page follows one design, **`v2_fs_t35_fl05_rect`**, the best v0 duct, through the six stages the builder runs. Its air passage is identical to that of the reference design of the airflow work, `v2_fs_t35_fl05`, which has a different mounting plate. Numbers that the source gives for the reference design therefore hold for the passage. Where a number belongs to the outer shell or to the plate, it is labelled with the design it comes from.

Every picture is made by one command and is exact: the command calls the same functions the builder calls.

```
mise run render v2_fs_t35_fl05_rect --docs     # rewrites docs/images/builder/*.png (a few seconds, no simulation)
mise run render <design>                  # same pictures for any design, into the artifact root
```


Words such as flange, spout, loft and station are defined, with pictures, in [GLOSSARY.md](GLOSSARY.md).

Coordinates are in the nozzle frame, in millimetres, with z pointing up. That is the assembly frame minus the position of the nozzle tip, so `(0, 0, 0)` is the tip of the nozzle (the red cross in stage 1) and z is the height above it. Parameter meanings are in `designs/split_duct_v0/BASE_V2_PARAMS.md`.

## The inputs

The input is `duct/params/v2_fs_t35_fl05_rect.json`, validated by `duct/geom/spec.py`, which rejects unknown or contradictory keys. The design is identified by the hash of the validated spec. The keys that matter for the pictures below are listed here. The values are those of the reference design `v2_fs_t35_fl05`.

| key | value (reference design) | what it does |
|---|---|---|
| `exit` | `w` 16.05, `h` 3.71, `x_center` -3.67, `z_center` 3.84, `y` 14.77 mm | size and position of the mouth. It is stored in the spec and never moved by anything. It was solved once from a clearance target of 4.77 mm by `duct/place_exit.py`. |
| `path` | `lead_in` 11.09, `lead_out` 6.52, `aim` 20.3 degrees below horizontal, `shrink_start` 0.156, `floor_blend` 0.5 | the shape of the centre line and of the contraction |
| `section.n` | 3.76 | the superellipse exponent of the passage section (2 is round, 8 and up is squarish) |
| `wall`, `exit.floor_wall` | 2.04, 1.27 mm | the wall thickness, and the thinner floor at the mouth |
| `flange` | `hold` 0.04, `end` 0.18, a 43 x 21 mm rectangle | where the duct leaves the printhead base. For the reference design this is the plate; the best v0 duct has its own plate, 35.69 mm across the mount's arms and 0 to 21.50 mm high. |
| `exterior.mode` | `offset` for the control design `v2_fs_t35_fl05_off` | the outer shell is the air passage grown by the wall thickness, with no mounting plate |

The start of the path is the blower outlet: the `entry` rectangle of the spec, at x -18.5 to 8.8 and z 1.8 to 18.6 in the fan frame, which is 27.3 x 16.8 mm. It is posed with the fan's position and rotation (`fan_pose`), so it faces the way the blower blows. The reference design was built with a hand-written entry that differs slightly from the blower's measured spout. That open question is in issue #19.

## Stage 1: the path

![the path](images/builder/01_path.png)

The picture shows the centre line in two views. Left is the side view and right is the top view. The solid line is the path and the dashed polygon is its control polygon, the points that pull the curve into shape. The path is one cubic Bezier curve. It starts at the blower outlet and leaves along the outlet's normal for `lead_in` millimetres (the first handle). It arrives at the exit travelling along the aim direction, with `lead_out` millimetres of straight approach (the second handle). On the way to the nozzle the duct drops about 11 mm and turns about 15 mm sideways.

Code: `_entry` (the outlet), `_exit_dir` (the aim), `_curve` (the Bezier curve).

The paths the search space draws, which of them fold and why the exterior is the bottleneck are in [the path study](analysis/05_path_study.md), with pictures.

## Stage 2: the frames

![the frames](images/builder/02_frames.png)

A section is a flat outline in a plane perpendicular to the path. To place it, the builder needs a frame at every point of the path. The picture shows the three directions of the frame: the flow direction in green, the floor direction **u** in blue, and the side vector in orange. The u direction points down in the world, projected into the section plane, so the floor of the duct stays level for printing.

Two protections are built in. The yaw rate of the frame is limited (`yaw_rate_k`). This stops the far edge of the wide flange rectangle from moving backwards between two stations, which would make the loft fold; an outside review found this failure. A path that runs within about 17 degrees of vertical is refused, because the level-floor frame is no longer defined. The builder never moves the path to keep the tip clearance. The clearance is a check: the fit stage rejects a duct that comes too close to the tip. The yaw limit reads only the width of the passage, never the flange or the walls. So a fold of the wide outer outline is a failed check, not a reason to bend the path (see the parameter layers below).

Code: `_frames3d` and `_frames_from` for the frames themselves, `frame_at` for the frame at any position.

## Stage 3: size and walls along the path

![size and walls](images/builder/03_sizes.png)

The position along the path is `t`: 0 at the blower outlet and 1 at the exit. The passage shrinks from the outlet size to the exit size, with a smoothstep curve that starts at `shrink_start`. The floor is raised (green) by `path.floor_blend`, so that it follows a straighter line instead of bowing down while the section is still tall. The roof stays where it is, and the centre of the section moves by half the cut. The right plot shows the wall thickness: 2.04 mm everywhere, except on the floor side, which thins to 1.27 mm at the mouth. The grey band marks the flange blend, where the outer outline is blended from the mounting plate into the passage.

Code: `size_raw`, `size_at`, `cut_at`, `walls_at`.

## Stage 4: the section outlines

![section outlines](images/builder/04_sections.png)

At every station the builder draws two closed outlines in the section plane, with the floor down. The **air outline** (blue) is the passage, here a superellipse. The **outer outline** (orange) is the air outline pushed outwards by the walls. The best v0 duct has a mounting plate, so its outer outline is blended from that plate. The control design `v2_fs_t35_fl05_off` uses the offset exterior, in which the outer outline is the air outline grown by the wall thickness (`exterior.mode offset`), with no plate.

The older exterior mode, which the reference design uses, works differently. Near the blower (`t` between `hold` and `end`, from 0.04 to 0.18) the outer outline is blended from the flange rectangle, the 43 x 21 mm plate that sits on the printhead base at t = 0, into the tight outline around the passage. After that the section only shrinks. The best v0 duct uses this blend with its own, narrower plate.

Every outline has the same number of vertices (48 here), so that the stations can be joined.

Code: `section_pts`, which builds one small frame (`_Section`) and calls one function per outline family: `_superellipse_outline`, `_hexagon_outline`, `_wall_outline` (walls, flange blend, ears, gusset) and `_flange_blend_factor`.

## Stage 5: the stations

![the stations](images/builder/05_stations.png)

The loft goes through a list of stations, placed evenly in arc length along the path (12 of them). The outer loft adds the flange stations of the older exterior mode, and drops any arc station within 0.6 mm of a mandatory one. The air loft never sees the flange, so the passage is the same whatever the flange does. The air loft also starts 0.6 mm behind the blower outlet and ends 1 mm beyond the exit, so the passage opens cleanly through both faces.

Code: `station_ts` (the positions) and `station_specs` (what each station draws).

## Stage 6: the solid

![the solid](images/builder/06_solid.png)

A ruled loft joins consecutive outlines with straight facets, and each strip is subdivided four times to follow the curvature. `duct/geom/mesher.py` builds the two shells directly as triangle meshes with exact topology, in about 0.7 s, without CadQuery. CadQuery (OpenCascade) is used only for STEP export and for the optional smooth loft. The left picture is the outer shell of the best v0 duct, which includes its mounting plate. The right picture is the air passage. Both shells are the input to every later stage.

Code: `duct/geom/mesher.py` (`shells`), and `build` in `base_v2_cq.py` (the CadQuery version).

## After the builder

`duct/quick_v2.sh` (and `duct/pipeline.py`) run the following, in order:

1. the spec check (`check_v2.py`): valid solids, the air outline inside the outer one at 41 stations, a wall of at least 1.2 mm, a passage of at least 3 mm, and the exit area;
2. the mesh stage described above;
3. the boolean (`build_stock_like.py`): the duct is the outer shell minus the air passage, posed in the fan frame and fused with the printhead base into one part. Invariants such as one body and mass balance are checked;
4. the fit check (`check_duct.py`): overlap with the V6 parts, the base, the fan housing and the bed;
5. the overhang check: how much of the surface needs support at 45 degrees in the print orientation;
6. the fluid domain and the OpenLB airflow simulation, about 6 to 8 minutes on the GPU in double precision;
7. the scoring.

`mise run step <design>` exports the duct and the fused print part as STEP files. The STEP B-rep is checked against the meshes the simulations used.

Reference numbers for the reference design `v2_fs_t35_fl05`, from `mise run design v2_fs_t35_fl05` (re-run on 2026-11-16 with the layered builder):

- outer volume 9447 mm3, and air volume 5658 mm3;
- thinnest wall 1.27 mm in the section check (1.21 mm measured in 3D);
- exit area 54.6 mm2;
- clearance to the heater block 4.6 mm;
- the B-rep volumes of the STEP files are within 0.02 % of the meshes.

The air volume, the exit area and the STEP agreement describe the passage and apply to the best v0 duct. The outer volume and the wall values belong to the reference design with its mounting plate and are not given for the best v0 duct.

## Parameter layers

Parameters are layered, and a layer may read only the layers above it (issue #5, the owner's rule):

0. constants that nothing moves: the blower opening, the mount, the split plane, the screw holes, the nozzle tip and the heater block (`sim/blower.py`, `duct/geom/printframe.py`);
1. the exit: position, size and aim, stored in the spec. `exit.y` is a number; `duct/place_exit.py` solves a requested clearance into it once, before the design has an id;
2. the path from the entry to the exit;
3. the passage along the path: sizes, contraction, `section.n` and the floor blend;
4. the walls and the outer outline: `wall`, `exit.floor_wall`, `flange`, and later the outer rectangle, fillet and taper.

When a requirement cannot be met (clearance to the heater block, tip clearance, a fold), the check fails and the designer changes an upper parameter. The builder never corrects silently. `tests/test_layers.py` perturbs every wall-layer key and requires that the mouth, the path frames and the air shell stay identical to the vertex. The design id also carries a builder revision (`BUILDER_REV` in `duct/geom/spec.py`). It is raised when the builder changes the geometry an existing spec makes, so that older results are refused as stale.

## Keeping it from changing by accident

The section outline and path-layer code was split from long functions into the named steps above, without moving a single vertex. Three golden tests pin the behaviour:

- `tests/test_sections_golden.py`: 210 section outlines of 7 designs;
- `tests/test_frames_golden.py`: frames, lift, floor cuts, stations and the solved exit position of 10 designs;
- `tests/test_builder.py`: volumes, folds, floor cut and placement.

`tests/test_render_design.py` checks that every picture on this page can still be drawn for both path modes. A change that is meant to move geometry regenerates the golden files with `UPDATE_GOLDEN=1`, and says why in its commit message.
