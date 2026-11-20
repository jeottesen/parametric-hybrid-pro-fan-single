# How the duct builder turns a parameter file into a solid

This page describes the generation-0 builder (single-duct 0.x).

The builder (`duct/base_v2_cq.py`) makes the print-cooling duct of the Hybrid printhead. The duct has an air passage that runs from the blower outlet to a small exit mouth beside the nozzle, plus the walls around the passage. One JSON file describes a design. The builder turns it into two closed shells: the outer shell and the air passage. Everything after that (the boolean with the printhead base, the fit and overhang checks, the airflow simulation) works on those two shells.

The page follows one design, the v0 duct (the best v0 duct, see the [glossary](../GLOSSARY.md)), through the six stages the builder runs. The reference design of the airflow work has the same air passage and a different mounting plate, so what the page says about the passage holds for both. Where something belongs to the outer shell or to the plate, the page says so.

Every picture is made by one command and is exact: the command calls the same functions the builder calls.

```
mise run figure --page builder      # rewrites docs/images/builder/*.png (a few seconds, no simulation)
```

Words such as flange, spout, loft and station are defined, with pictures, in [GLOSSARY.md](../GLOSSARY.md).

Coordinates are in the nozzle frame, in millimetres, with z pointing up. That is the assembly frame minus the position of the nozzle tip, so `(0, 0, 0)` is the tip of the nozzle (the red cross in stage 1) and z is the height above it. Parameter meanings are in `designs/split_duct_v0/BASE_V2_PARAMS.md`.

## The inputs

The input is one parameter file in `duct/params/`, validated by `duct/geom/spec.py`, which rejects unknown or contradictory keys. The design is identified by the hash of the validated spec. The keys that matter for the pictures below are these.

| key | what it does |
|---|---|
| `exit` | size and position of the mouth. It is stored in the spec and nothing moves it afterwards. It is solved once from a clearance target by `duct/place_exit.py` |
| `path` | the shape of the centre line (how long it leaves the blower straight, how long it approaches the mouth straight, the aim below horizontal) and of the contraction |
| `section.n` | the superellipse exponent of the passage section: round at 2, squarish at 8 and up |
| `wall`, `exit.floor_wall` | the wall thickness, and the thinner floor at the mouth |
| `flange` | where the duct leaves the printhead base: the mounting plate, and the stretch of the path over which the outer outline blends from it into the passage |
| `exterior.mode` | `offset` makes the outer shell the air passage grown by the wall thickness, with no mounting plate (used by the control design) |

The start of the path is the blower outlet: the `entry` rectangle of the spec, given in the fan frame. It is posed with the fan's position and rotation (`fan_pose`), so it faces the way the blower blows. The reference design was built with a hand-written entry that differs slightly from the blower's measured spout.

## The shape of the reference design

The passage starts as the wide, tall rectangle of the blower outlet and ends as a wide, thin slot beside the nozzle. Between them it loses most of its height but keeps most of its width, so the air leaves as a flat sheet rather than a round jet. The passage has rounded, squarish sections rather than circles, so it uses the room between the fan and the nozzle well.

The centre line drops toward the nozzle and turns sideways on the way, and the air leaves the mouth angled slightly downward onto the print. The floor wall is thinner than the other walls so that the mouth can sit close to the print without the duct growing tall. The six stages below show how each of these features is made.

## Stage 1: the path

![the path](../images/builder/01_path.png)

The picture shows the centre line in two views. Left is the side view and right is the top view. The solid line is the path and the dashed polygon is its control polygon, the points that pull the curve into shape. The path is one cubic Bezier curve. It starts at the blower outlet and leaves along the outlet's normal for `lead_in` millimetres (the first handle). It arrives at the exit travelling along the aim direction, with `lead_out` millimetres of straight approach (the second handle). On the way to the nozzle the duct drops and turns sideways.

Code: `_entry` (the outlet), `_exit_dir` (the aim), `_curve` (the Bezier curve).

Which paths the search space draws, which of them fold and why the exterior is the bottleneck are in [the v0 findings](FINDINGS_0.1.0.md).

## Stage 2: the frames

![the frames](../images/builder/02_frames.png)

*Left, the path from the side: at each station a green arrow points along the flow, a blue one toward the floor, and the grey line is the plane the section is drawn in, square to the flow. Right, the same frame seen looking along the flow, with the section outline laid in it, floor down.*

To draw a section the builder has to know how to hold it: which way is the flow, which way is down and which way is across. A **frame** is that answer at one point of the path. It is three arrows at right angles: one along the flow, one toward the floor (**u**) and one sideways. The section lies in the plane that is square to the flow arrow, and its floor edge lies along u.

Without frames the sections would not line up. A section tilted away from square would cut the passage on a slant, and a section that twists a little between one station and the next would make the loft spiral like a wrung-out cloth. The floor of the duct also has to stay level, because it is printed floor-down. The builder therefore takes u from the world's down direction, projected into the section plane, and builds the sideways arrow from the other two.

Two protections are built in. The turning of the frame, seen from above, is limited: this stops the far edge of the wide mounting-plate outline from moving backwards between two stations, which would make the loft fold, a failure an outside review found. A path that runs within about 17 degrees of vertical is refused, because "toward the floor" is then no longer defined. The builder never moves the path to keep the tip clearance. The clearance is a check, and the fit stage rejects a duct that comes too close to the tip. The turning limit looks only at the width of the passage, never at the flange or the walls, so a fold of the wide outer outline is a failed check, not a reason to bend the path (see the parameter layers below).

Code: `_frames3d` and `_frames_from` for the frames themselves, `frame_at` for the frame at any position.

## Stage 3: size and walls along the path

The position along the path is `t`: 0 at the blower outlet and 1 at the exit. The passage narrows smoothly from the outlet size to the mouth size. It changes slowly at first, then faster, then settles into the mouth size, and `shrink_start` sets where the narrowing begins.

The passage is much taller than it is wide at the outlet and loses most of that height on the way. The floor is raised by `path.floor_blend` so that it follows a straighter line to the mouth instead of bowing down while the section is still tall. The roof stays where it is, and the centre of the section moves with the floor.

The walls are as thick as `wall` everywhere except on the floor side, which thins toward the mouth to `exit.floor_wall`. Near the blower the outer outline blends from the mounting plate into the passage, over the stretch of the path set by `flange.hold` and `flange.end`.

Code: `size_raw`, `size_at`, `cut_at`, `walls_at`.

## Stage 4: the section outlines

![section outlines](../images/builder/04_sections.png)

At every station the builder draws two closed outlines in the section plane, with the floor down. The **air outline** (blue) is the passage, here a superellipse. The **outer outline** (orange) is the air outline pushed outwards by the walls. The v0 duct has a mounting plate, so its outer outline is blended from that plate. The control design with the offset exterior has no plate: there the outer outline is the air outline grown by the wall thickness (`exterior.mode offset`).

The plate exterior, which the v0 duct and the reference design use, works differently. Near the blower (`t` between `hold` and `end`) the outer outline is blended from the flange rectangle, the plate that sits on the printhead base at t = 0, into the tight outline around the passage. After that the section only shrinks. The v0 duct's plate spans the mount's two arms.

Every outline has the same number of vertices, so that the stations can be joined.

Code: `section_pts`, which builds one small frame (`_Section`) and calls one function per outline family: `_superellipse_outline`, `_hexagon_outline`, `_wall_outline` (walls, flange blend, ears, gusset) and `_flange_blend_factor`.

## Stage 5: the stations

![the stations](../images/builder/05_stations.png)

The loft goes through a list of stations, placed evenly in arc length along the path (12 of them by default). The outer loft adds the flange stations of the older exterior mode, and drops any arc station very close to a mandatory one. The air loft never sees the flange, so the passage is the same whatever the flange does. The air loft also starts just behind the blower outlet and ends just beyond the exit, so the passage opens cleanly through both faces.

Code: `station_ts` (the positions) and `station_specs` (what each station draws).

## Stage 6: the solid

![the solid](../images/builder/06_solid.png)

A ruled loft joins consecutive outlines with straight facets, and each strip is subdivided four times to follow the curvature. `duct/geom/mesher.py` builds the two shells directly as triangle meshes with exact topology, in under a second, without CadQuery. CadQuery (OpenCascade) is used only for STEP export and for the optional smooth loft. The left picture is the outer shell of the v0 duct, which includes its mounting plate. The right picture is the air passage. Both shells are the input to every later stage.

Code: `duct/geom/mesher.py` (`shells`), and `build` in `base_v2_cq.py` (the CadQuery version).

## After the builder

`duct/quick_v2.sh` (and `duct/pipeline.py`) run the following, in order:

1. the spec check (`check_v2.py`): valid solids, the air outline inside the outer one at 41 stations, a minimum wall, a minimum passage size, and the exit area;
2. the mesh stage described above;
3. the boolean (`build_stock_like.py`): the duct is the outer shell minus the air passage, posed in the fan frame and fused with the printhead base into one part. Invariants such as one body and mass balance are checked;
4. the fit check (`check_duct.py`): overlap with the V6 parts, the base, the fan housing and the bed;
5. the overhang check: how much of the surface needs support in the print orientation;
6. the fluid domain and the OpenLB airflow simulation, a few minutes on the GPU;
7. the scoring.

`mise run step <design>` exports the duct and the fused print part as STEP files. The STEP B-rep is checked against the meshes the simulations used.

Checked on the reference design: the thinnest wall is a little over 1.2 mm, the clearance to the heater block is a few millimetres above its 3 mm limit, and the exact (STEP) volumes agree with the meshes the simulations used to within a fraction of a percent. These describe the reference design with its own mounting plate.

## Parameter layers

Parameters are layered, and a layer may read only the layers above it, so a lower decision can never undo a higher one:

0. constants that nothing moves: the blower opening, the mount, the split plane, the screw holes, the nozzle tip and the heater block (`sim/blower.py`, `duct/geom/printframe.py`);
1. the exit: position, size and aim, stored in the spec. `exit.y` is a number; `duct/place_exit.py` solves a requested clearance into it once, before the design has an id;
2. the path from the entry to the exit;
3. the passage along the path: sizes, contraction, `section.n` and the floor blend;
4. the walls and the outer outline: `wall`, `exit.floor_wall`, `flange`, and later the outer rectangle, fillet and taper.

When a requirement cannot be met (clearance to the heater block, tip clearance, a fold), the check fails and the designer changes an upper parameter. The builder never corrects silently. `tests/test_layers.py` perturbs every wall-layer key and requires that the mouth, the path frames and the air shell stay identical to the vertex. The design id also carries a builder revision (`BUILDER_REV` in `duct/geom/spec.py`). It is raised when the builder changes the geometry an existing spec makes, so that older results are refused as stale.

## Keeping it from changing by accident

The section outline and path-layer code was split from long functions into the named steps above, without moving a single vertex. Three golden tests pin the behaviour:

- `tests/test_sections_golden.py`: every section outline of several designs;
- `tests/test_frames_golden.py`: frames, lift, floor cuts, stations and the solved exit position of several designs;
- `tests/test_builder.py`: volumes, folds, floor cut and placement.

A change that is meant to move geometry regenerates the golden files with `UPDATE_GOLDEN=1`, and says why in its commit message. `mise run figure --check` guards the pictures on this page (each linked picture is present and tagged); picture code has no unit tests.
