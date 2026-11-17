# Glossary: the parts and the words, with pictures

This page defines the words the repository uses for the printer, the duct, the shape of the duct, the design files and the simulations. It runs in the order you meet the things: first the printer and the duct, then the shape words, then the parameters the builder reads, then the checks and simulations. A word in `code font` is a name that appears in a file or a parameter file.

The pictures show the best v0 duct, `v2_fs_t35_fl05_rect`, and are regenerated from it under the same file names. `mise run render-glossary --docs` redraws them. [BUILDER_WALKTHROUGH.md](BUILDER_WALKTHROUGH.md) shows step by step how the builder turns a design into the duct.

## Names used in this repository

| name | meaning |
|---|---|
| **v0** | The current design program and its search. It is the initial attempt, made before the analysis described in this repository. |
| **the semicircular alternative duct** | A third-party fan shroud for the same printhead that wraps half way around the nozzle in a semicircle: "BB Dual with original Z Stop Position Part Fan Shroud" by SpoonUnit, <https://www.thingiverse.com/thing:1869814>, licensed under the Creative Commons Attribution licence (CC BY). The project's files and design names call it `bbdual`. It is not part of this repository; `data/NOTES.md` says what was changed. |
| **the stock duct** | The cooling duct that is part of the stock mount of the printhead, as described by its own (stock) files: the `stock_owner*` assemblies in `sim/designs.py`. |
| **the best v0 duct** | The design `v2_fs_t35_fl05_rect`: the `fl05` design whose mounting plate (a flange, see section 2) is widened to the outer rectangle that spans the full width between the mount's two arms. |

Its sibling `v2_fs_t35_fl05` is the reference design the analysis was run on. The air passage of the best v0 duct, including the rounded entry, is identical to that of the reference design, so the numbers quoted for the reference design hold for the passage. Its plate is not the reference design's plate, so numbers for the outer shell or the plate belong to the reference design and are labelled as such. The control design `v2_fs_t35_fl05_off` (the offset exterior, with no plate) is kept for comparison in the airflow analysis.

## Why the duct exists

A 3D printer's nozzle melts plastic. The freshly printed plastic must be cooled by a jet of air, or it sags. A small fan, the **blower**, feeds a printed plastic **duct** that guides the air to the spot under the nozzle.

The project designs that duct with a parametric program: a design is a small file of numbers that say where the air leaves, how wide the passage is and which curve it follows. Each design is simulated with a lattice-Boltzmann fluid solver (see section 4), which models the air on a grid of small cubes, 0.3 to 0.5 mm wide. The simulated airflow is scored, and the search looks for designs with good scores.

## 1. The printer and its parts

![the printhead around the duct](images/glossary/g1_assembly.png)

The picture shows the printhead from the side of the duct, with the blower on one side and the nozzle in the middle. Follow the path of the air from the blower to the nozzle tip.

- **printhead**: the moving head of the 3D printer (BigBox Hybrid). The blower, the duct and the nozzle are all on it, so the duct moves with the nozzle. The duct is a part of it.
- **nozzle** and **tip**: the nozzle melts the plastic. It is an E3D V6, the name of the hot-end model. The tip is the origin `(0, 0, 0)` of the nozzle frame, and heights in the design are measured from it. *Example: a point 5 mm above the tip has z = 5.*
- **heater block**: the metal block that holds the nozzle and its heater. The duct must keep its distance from it: the limit is 3.0 mm. The best v0 duct, `v2_fs_t35_fl05_rect`, has 4.7 mm, and the reference design fl05 has 4.65 mm (4.8 mm was an earlier build).
- **heat break** and **heatsink**: the rest of the hot end above the heater block. The finned part is the heatsink.
- **hot end**: the nozzle, heater block, heat break and heatsink together. It is turned 270 degrees about the nozzle axis (`HOT_END_DEGREES` in `sim/blower.py`). The heater block reaches 15 mm from the nozzle axis toward -y and only 8 mm toward +y, the side the blower is on. The room beside the nozzle on the far side is therefore the open one. The stock files have the hot end at 0 degrees.
- **blower**: the 4020 blower fan that makes the air. Its hollow model is `data/blower/owner_blower.stl`.
- **spout**: the blower's outlet tube, a short tube with four rectangular walls on the blower housing, about 3.5 mm long. Measured on the model, it ends at `y = -20.0` in the fan frame. Inside it is 17.6 mm high (z 1.2 to 18.8) and about 27 mm wide; the +x wall is slanted. The constants are in `sim/blower.py`.
- **mount base**, or **base**: the fixed fan mount of the printhead, which the blower sits on. It is cut flat at `y = -20.5` in the fan frame (`BASE_CUT_Y`); the base is everything behind that plane. The duct starts at this cut plane.
- **duct**: the printed part that leads the air from the spout to the nozzle. It is the outer shell minus the air passage.
- **print part**: the base and the duct fused into one piece. This is the thing that is printed (`print.stl`, `..._print_part.step`).
- **bed**: the print bed, the surface the printed object sits on.
- **tip clearance**: how far the duct stays above the nozzle tip, so that it never drags through the print. It is stored as `z_min_above_tip`, and the limit is `TIP_MIN_MM`, 0.9 mm.

### Coordinate frames

Three coordinate systems appear in the files. Each is a set of three directions (x, y, z) measured in millimetres.

- **assembly frame**: printer coordinates, as in the STEP files of the hot end (`data/hybrid_v2`). STEP files are the standard CAD exchange format, see section 3.
- **nozzle frame**: the assembly frame shifted so that the nozzle tip is the origin. The builder subtracts the nozzle position (`NOZ`). z points up, the blower side is +y and the front of the printer is -y. All pictures in this document use this frame.
- **fan frame** (fan-local): the blower's own coordinates. The blower blows toward -y in this frame. The spout, the entry and the base cut plane are given in it (`entry.x`, `entry.y`, `entry.z`); the builder converts them with `fan_pose()`.

## 2. The duct and its parts

![the duct's parts](images/glossary/g2_duct_parts.png)

The picture shows the best v0 duct, which has a mounting plate (the flange). The air passage is the inside, and the outer shell is the outside.

- **air passage** (`air`): the inside of the duct, the space the air flows through. In the files, `air` is the surface of this space.
- **outer shell** (`outer`): the outside surface of the duct. It is the passage plus the walls, so the duct is the outer shell minus the air passage. *Example: a pipe is the outer surface minus the hole.*
- **wall** (`wall`): the plastic between the passage and the outside. It is 2.04 mm for the reference design. The **floor wall** (`exit.floor_wall`) is thinner at the mouth, 1.27 mm.
- **entry** (`entry`): where the passage starts, a rectangle on the base cut plane, 27.3 x 16.8 mm, that meets the spout. The spout ends at `y = -20.0` and the plane is at `y = -20.5`, so there is a gap of 0.5 mm between them.
- **exit**, or **mouth** (`exit`): where the air leaves, beside the nozzle. It is 16.05 x 3.71 mm for the reference design. `exit.y` is how far from the nozzle it sits. A script (`duct/place_exit.py`) solves it once from a clearance target, and it is then fixed. `path.aim` is the direction the air leaves in, and `exit.lip_r` is an optional rounded flare at the very end.
- **mounting plate**, or **flange** (`flange`): a wide flat rectangle where the duct leaves the base, the duct's footprint on the mount. It is the part that carries the duct on the printhead's mount. The best v0 duct, `v2_fs_t35_fl05_rect`, has one that spans the full width between the mount's two arms (35.69 mm across, 0 to 21.50 mm high measured from the bed plane). The offset exterior of the control design `v2_fs_t35_fl05_off` has none. For the reference design the plate is 43 x 21 mm, and it is blended into the passage between `flange.hold` and `flange.end` (t = 0.04 to 0.18). Two variants exist: **ears** (`flange.ears`) keep only two small pads on the floor side, where the base has material, and **gusset** (`flange.gusset`) is an experimental ramp under the bend, off by default.
- **floor**, **roof**, **side**: the lower, upper and lateral walls of a section. The floor is the side that faces down in the world at the exit.

## 3. Shape words: how the builder describes the duct

The builder makes the duct from a path, a set of slices (sections) along it, and a surface through those slices (the loft).

### The path

- **path**, or **centre line**: the curve the passage follows from the entry to the exit. It is one cubic **Bezier curve**: a smooth curve set by four points, two at the ends and two handles that pull the curve in a direction. `path.lead_in` and `path.lead_out` are the lengths of the two end handles. *Example: a long lead_in pulls the curve away from the blower for longer before it turns.*
- **t**: the position along the path, 0 at the entry (the blower outlet) and 1 at the exit.
- **frame**: at each point of the path, three directions: **flow** (along the path), **u** (toward the floor, that is world down, projected into the section plane) and **side** (across the duct). The floor direction keeps the floor of the duct level for printing. `frame_at(P, t)` returns the frame at any point.

![a section](images/glossary/g3_section.png)

The picture shows one section: a slice across the duct, perpendicular to the path.

- **section**, or **outline**: a flat slice across the duct at one value of `t`. It is a closed outline of points. Each section has an **air outline** (the passage) and an **outer outline** (the passage plus the walls).
- **superellipse** (`section.n`): a rounded rectangle whose shape is set by an exponent. An exponent of 2 gives an ellipse, and larger values give a squarer shape. The reference design uses 3.76.
- **contraction** (`path.shrink_start`, `shrink_exp`): the passage shrinks from the entry size to the exit size, starting at `shrink_start`.
- **floor cut** (`path.floor_blend`, `path.lift: floor_cut`): the floor is raised where the passage would otherwise bow down, or come within the tip clearance of the tip. The roof stays where it is.

![a loft](images/glossary/g4_loft.png)

The picture shows a loft, the surface drawn through a series of section outlines.

- **station**: one value of `t` at which a section outline is actually drawn for the loft. The reference design has 13 stations; see the walkthrough for how they are placed. <!-- unclear: the walkthrough says 12 evenly spaced stations plus the flange stations; confirm the count of 13 for the reference design. -->
- **loft**: the surface through a series of station outlines. *Example: a loft is like a skin stretched over a stack of rings.*
- **ruled loft**: a loft whose surface between two stations is made of straight strips of triangles that join matching points on the two outlines. The direct mesher builds this kind of loft. All outlines need the same number of points. A **smooth loft** (`smooth_loft`) uses curved patches instead and needs CadQuery, a CAD library.
- **fold**: a loft that doubles back on itself where the section turns too quickly. Like a strip of paper folded over on itself, it is an invalid shape, and the checks reject it.
- **mesh**, **shell**: a surface made of triangles. `outer` and `air` are shells, and `duct_mesh.npz` is a duct stored as a mesh.
- **B-rep**, **STEP**: a B-rep (boundary representation) is the exact surface description used by CAD programs, with curved faces rather than triangles. STEP is the standard file format that carries it. The STEP files are exported from the B-rep with `mise run step`.

## 4. The parameters the builder reads

A **spec** (parameter file) is `duct/params/<name>.json`. It holds everything that defines a design. `duct/geom/spec.py` checks it and rejects unknown or contradictory keys. Parameter meanings are in `designs/split_duct_v0/BASE_V2_PARAMS.md`.

- **design id**: the first 12 hex digits of the hash of the validated spec, without the name and the note. Results are filed under it. Any change to the spec makes a new design.
- **parameter layers**: parameters are grouped in layers, and a layer may read only the layers above it. From the top: (0) constants that nothing moves, such as the blower opening, the mount, the nozzle tip and the heater block; (1) the exit, its position, size and aim; (2) the path from the entry to the exit; (3) the passage along the path, its sizes, contraction, `section.n` and floor blend; (4) the walls and the outer outline, `wall`, `exit.floor_wall`, `flange`. If a requirement cannot be met, the check fails and the designer changes a parameter from a higher layer. The builder never corrects a number silently.
- **BUILDER_REV** (`duct/geom/spec.py`): the builder revision. It is raised when a change to the builder moves the geometry that an existing spec makes, so that older results are refused as stale.

## 5. Checks and simulation words

- **stage**: one step of the pipeline: check, mesh, boolean (fusing the duct with the base), fit, overhang, fluid domain, solve, post-processing and score.
- **fit**: the check that the duct does not collide with the hot end, the base, the blower housing or the bed.
- **overhang**: a surface that leans out more than 45 degrees from the vertical, in the print orientation. Such a surface needs support material underneath when printed. The check counts it for the passage and for the outside.
- **scenario**: what the air blows onto in the simulation. It is either a flat bed, or the reference scenario, a cone-shaped print under the nozzle, 12 mm tall, with a 45 degree slope and a 2.5 mm tip radius (`cone`, versus `flat`).
- **run**, **fidelity**: one simulation of one design in one scenario. Fidelity is how long and how finely it was simulated: `t036` is 0.036 s of airflow, and `d0.25` is a 0.25 mm grid. Run folders carry both in their names.
- **precision**: whether the solver computes with double or float numbers (more or fewer digits per number). Double is the default.
- **lattice-Boltzmann (OpenLB)**: the method of the main solver. The air is modelled on a grid of small cubes and its movement is computed cube by cube. OpenLB is the open-source library that implements it; the solve takes about 6 to 8 minutes on the GPU in double precision.
- **RANS, k-omega SST (OpenFOAM)**: the second, independent solver. OpenFOAM is an open-source flow solver. RANS (Reynolds-averaged Navier-Stokes) is a steady-state method that models the turbulence instead of resolving it. k-omega SST is the turbulence model used. The second solver is used to cross-check the first.
- **Coanda effect**: the tendency of a jet to cling to and bend along a curved surface. It matters here because the air leaving the mouth might bend along the curved roof of the duct.
- **cooling power**, **front coverage**, **uniformity**, **hot-end wash**, **net score**: the scores computed from each simulation. The project description says they measure how much cooling air reaches the print, how evenly it does so, and how much of it washes the hot end. The exact definitions are in `sim/post_v2.py` and `duct/score_v2.py`, and in `designs/split_duct_v0/DESIGN.md`.

### Score words

These are the scores computed from each simulation. "Higher is better" or "lower is better" says which way the search reads them.

- **cooling power** (`cooling_power`, higher is better): the average, over the band of the print bed under and around the nozzle, of the air speed raised to the power 0.6. Convective cooling (heat carried away by moving air) grows roughly with speed to that power, so this is a cooling proxy, not a speed.
- **uniformity** (`uniformity8`, higher is better): the weakest of 8 sectors around the nozzle divided by the strongest.
- **front coverage** (`front_coverage`, higher is better): the weakest three adjacent sectors divided by the mean of all sectors. It replaced uniformity as a search objective on 2026-11-10. The tables that say "weakest front" show this same quantity.
- **hot-end wash** (`hotend_wash`, lower is better): how fast the air moves over the hot parts (nozzle, heat break, heater block and heat sink) compared with the speed in the band. Air that hits them cools the hot end, which is unwanted.
- **net score** (`net_score`, higher is better): cooling power minus 0.5 times the average of the air speed raised to the power 0.6 on the hot-end shell below 22 mm above the tip. It is one number that rewards cooling of the print and penalises air hitting the nozzle and heat sink.
