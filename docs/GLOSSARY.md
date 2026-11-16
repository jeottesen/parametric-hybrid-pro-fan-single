# Glossary: the parts and the words, with pictures

Every term below is something a file, a parameter or a report in this repository uses. The pictures are drawn from the real meshes and functions of the reference design `v2_fs_t35_fl05` (`mise run render-glossary --docs` redraws them), and [BUILDER_WALKTHROUGH.md](BUILDER_WALKTHROUGH.md) shows how the builder uses these pieces step by step. Where a word has a parameter name, it is in `code font`.

## 1. The machine

![the printhead around the duct](images/glossary/g1_assembly.png)

| word | what it is |
|---|---|
| **printhead** | the moving head of the 3D printer (BigBox Hybrid). The duct is a part of it. |
| **nozzle**, **tip** | the E3D V6 nozzle that melts the plastic; its tip is the origin `(0, 0, 0)` of the nozzle frame and the reference for heights. |
| **heater block** | the metal block that holds the nozzle and the heater. The duct must keep its distance from it (limit 3.0 mm; the reference design has 4.8 mm). |
| **heat break**, **heatsink** | the rest of the E3D V6 hot end above the heater block. The finned part is the heatsink. |
| **hot end** | nozzle, heater block, heat break and heatsink together. It is turned 270 degrees about the nozzle axis (`HOT_END_DEGREES` in `sim/blower.py`): the heater block reaches 15 mm from the nozzle axis toward -y and only 8 mm toward +y, the side the blower is on, so the room beside the nozzle on the far side is the open one. The stock files have it at 0. |
| **blower** | the 4020 blower fan that makes the air. The hollow model of it is `data/blower/owner_blower.stl`. |
| **spout** | the blower's outlet tube: a short four-walled rectangular tube on the blower housing, about 3.5 mm long. Measured on the model: it ends at `y = -20.0` in the fan frame, inside it is 17.6 mm high (z 1.2 to 18.8) and about 27 mm wide (the +x wall is slanted); the thick black outline in the picture is where it ends. Constants in `sim/blower.py`. |
| **mount base**, **base** | the fixed fan mount of the printhead that the blower sits on, cut flat at `y = -20.5` in the fan frame (`BASE_CUT_Y`): the base is everything behind that plane. The duct starts at the cut plane and is printed fused to the base as one part. |
| **duct** | the printed part that leads the air from the spout to the nozzle: the outer shell minus the air passage. |
| **print part** | base and duct fused: the one thing that is printed (`print.stl`, `..._print_part.step`). |
| **bed** | the print bed. |
| **tip clearance** | how far the duct stays above the nozzle tip so it never drags through the print (`z_min_above_tip`; limit `TIP_MIN_MM`, 0.9 mm). |

### Coordinate frames

| word | what it is |
|---|---|
| **assembly frame** | printer coordinates, as in the STEP files of the hot end (`data/hybrid_v2`). |
| **nozzle frame** | the assembly frame shifted so the nozzle tip is the origin (the builder subtracts `NOZ`). x, y, z in millimetres, z up, the fan side is +y, the front of the printer is -y. All pictures here use it. |
| **fan frame** (fan-local) | the blower's own coordinates; the blower blows toward -y in it. The spout, the entry and the base cut plane are given in it (`entry.x`, `entry.y`, `entry.z`); the builder converts with `fan_pose()`. |

## 2. The duct

![the duct's parts](images/glossary/g2_duct_parts.png)

| word | what it is |
|---|---|
| **air passage** (`air`) | the inside of the duct: the volume the air flows through. In the files, `air` is its shell. |
| **outer shell** (`outer`) | the outside surface of the duct: passage plus walls. The duct is outer minus air. |
| **wall** (`wall`) | the plastic between the passage and the outside, 2.04 mm for the reference design. The **floor wall** (`exit.floor_wall`) is thinner at the mouth (1.27 mm). |
| **entry** (`entry`) | where the passage starts: the rectangle on the base cut plane, 27.3 x 16.8 mm, that meets the spout. The spout ends at `y = -20.0` and the plane is at `y = -20.5`, so there is a gap of 0.5 mm between them. |
| **exit**, **mouth** (`exit`) | where the air leaves, beside the nozzle: 16.05 x 3.71 mm for the reference design. `exit.y` is how far from the nozzle it sits (solved once from a clearance target by `duct/place_exit.py`, then fixed); `path.aim` is the direction the air leaves in; `exit.lip_r` is an optional rounded flare at the very end. |
| **flange** (`flange`) | the wide flat rectangle where the duct leaves the base: the duct's footprint on the mount, 43 x 21 mm here. Between `flange.hold` and `flange.end` (t = 0.04 to 0.18) the outer outline blends from this rectangle into the tight outline around the passage. The green rings in the picture are the flange at the start and at the end of the blend. Variants: **ears** (`flange.ears`) keep only two small pads on the floor side where the base really has material instead of a full slab; **gusset** (`flange.gusset`) is an experimental ramp under the bend, off by default. |
| **floor**, **roof**, **side** | the lower, upper and lateral walls of a section. The floor is the side that faces down in the world at the exit. |

## 3. How the builder describes the duct

![a section](images/glossary/g3_section.png)

| word | what it is |
|---|---|
| **spec**, **parameter file** | `duct/params/<name>.json`: everything that defines a design. `duct/geom/spec.py` validates it. |
| **design id** | the first 12 hex digits of the hash of the validated spec (without name and note). Results are filed under it; any change to the spec is a new design. |
| **path**, **centre line** | the curve the passage follows from entry to exit: one cubic Bezier curve (`path.lead_in`, `path.lead_out` are the lengths of its two end handles). |
| **t** | position along the path: 0 at the entry, 1 at the exit. |
| **frame** | at each point of the path, three directions: **flow** (along the path), **u** (toward the floor: world down, projected into the section plane) and **side** (across). `frame_at(P, t)`. |
| **section**, **outline** | a flat slice across the duct at some `t`, perpendicular to the path: a closed outline of points. Each section has an **air outline** (the passage) and an **outer outline** (passage plus walls). |
| **superellipse** (`section.n`) | a rounded-rectangle shape with an exponent: 2 is an ellipse, larger is squarer. The reference design uses 3.76. |
| **contraction** (`path.shrink_start`, `shrink_exp`) | the passage shrinks from the entry size to the exit size, starting at `shrink_start`. |
| **floor cut** (`path.floor_blend`, `path.lift: floor_cut`) | the floor is raised where the passage would otherwise bow down or come within the tip clearance of the tip; the roof stays. |

![a loft](images/glossary/g4_loft.png)

| word | what it is |
|---|---|
| **station** | one position `t` at which a section outline is actually drawn for the loft. The reference design has 13. |
| **loft** | the surface through a series of station outlines. |
| **ruled loft** | a loft whose surface between two stations is straight facets (strips of triangles) joining the matching points of the two outlines; this is what the direct mesher builds. All outlines need the same number of points. (A **smooth loft**, `smooth_loft`, uses curved patches instead and needs CadQuery.) |
| **fold** | a loft that doubles back on itself where the section turns too fast; an invalid shape the checks reject. |
| **mesh**, **shell** | a surface made of triangles. `outer` and `air` are shells; `duct_mesh.npz` is a duct as a mesh. |
| **B-rep**, **STEP** | the exact surface description (curved faces, not triangles) used by CAD programs; the STEP files are exported from it (`mise run step`). |

## 4. Checks and simulation words

| word | what it is |
|---|---|
| **stage** | one step of the pipeline: check, mesh, boolean (fuse with the base), fit, overhang, fluid domain, solve, post-processing, score. |
| **fit** | the check that the duct does not collide with the hot end, base, blower housing or bed. |
| **overhang** | surface that leans out more than 45 degrees from the vertical in the print orientation, so the printer needs support under it. The check counts it for the passage and for the outside. |
| **scenario**, **cone** vs **flat** | what the air blows onto in the simulation: a flat bed, or (the reference) a cone-shaped print under the nozzle (12 mm tall, 45 degree slope, 2.5 mm tip radius). |
| **run**, **fidelity** | one simulation of one design in one scenario; fidelity is how long and how finely it was simulated (`t036` is 0.036 s of flow, `d0.25` a 0.25 mm grid). Run folders carry both in their name. |
| **precision** | whether the solver computes in double or float numbers; double is the default. |

## Not defined here yet

The result metrics (cooling power, band speed, front coverage, uniformity, hot-end wash, fan flow) are not explained here; they are defined in `sim/post_v2.py` and `duct/score_v2.py` and in `designs/split_duct_v0/DESIGN.md`. Tell me which ones to add, in plain words, and with a picture where it helps.
