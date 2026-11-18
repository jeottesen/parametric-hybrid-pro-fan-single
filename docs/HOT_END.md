# The hot end: the GrabCAD V6 with its heat sink fan

**Summary.** The hot end of every build, check and simulation is the owner's GrabCAD model "E3D V6 hotend 3", read from a local STEP file and placed in the assembly frame by `sim/v6_grabcad.py`. It has what the project's older V6 files did not: the shroud round the heat sink and the 30 mm fan on it. The heater block points to the front as before; the shroud and its fan turn on their own, to the right seen from the front, as on the owner's printer.

**Contents:** the model · the frame and the directions · what is placed where · how it compares with the old V6 files · checks · how to use it · what is not done

## The model

- Source: <https://grabcad.com/library/e3d-v6-hotend-3>. The page names no licence, so GrabCAD's terms apply (not checked: the site cannot be reached from the build machine). The file is the owner's local copy, `data/e3d_v6_grabcad.step`; it is gitignored and not redistributed. For a fresh clone, download it from the link and put it there.
- One STEP file with seven solids. `sim/v6_grabcad.py` tells them apart by their bounding boxes and refuses a file that does not hold each of them exactly once: nozzle, heater block, heat break, heat sink, the **heat sink duct** (the shroud), the **heat sink fan** (a 30 x 30 x 10 mm frame) and the fan's rotor.
- The project's own V6 files (the four stock parts from the BigBox assembly) were deleted on 2026-11-18 and nothing reads them any more: `load_parts` in `sim/designs.py` skips any V6 or nozzle file in a design's folder.

## The frame and the directions

- Directions are angles in degrees, counter-clockwise seen from above, 0 = +x. The **front** of the printer is the side opposite the 4020 blower mount; the mount is behind the nozzle at +y, so the front is -y and **to the right seen from the front is +x**.
- `hot_end_degrees` of a design is where the heater block's long part points (default 0 = +x, the pose of the stock files the project started with). The duct assemblies use `HOT_END_DEGREES` (270, owner decision 2026-11-16: toward the front, away from the blower).
- The heat sink shroud and fan are turned separately (`fan_toward`, default 0 = to the right seen from the front). They turn about the same vertical axis through the nozzle tip, so the shroud stays round the heat sink.
- The nozzle tip is on `NOZZLE_TIP` (the Pro printhead holds its V6 32 mm toward -x, `hot_end_tip` of the `pro_stock` design).

## What is placed where (nozzle frame, mm, relative to the tip)

| part | reach | notes |
| --- | --- | --- |
| heater block | 15.5 toward its long side, 4.5 to the other; z 5.0 to 16.5 | the old file: 15.05 and 7.95 |
| heat break | z 11.5 to 33.4 | |
| heat sink | z 18.6 to 61.3, diameter 22.3 | |
| heat sink duct | 22 x 30 x 30, z 18.6 to 48.6, x -7 to 15 | |
| heat sink fan | x 15 to 25 (to the right), 30 x 30, z 18.6 to 48.6 | |

## How it compares with the old V6 files

- The tip is the fixed point, so the heater block sits 1.0 mm and the heat sink 0.6 mm lower than in the old files (the old nozzle sat about a millimetre lower relative to the rest). The nozzle's hexagon is turned a quarter turn, which does not matter for the airflow.
- The heater block's short side is 4.5 mm long instead of 8 mm. With the block turned to 270 degrees that is the side toward the blower, so the clearance from the duct to the heater block grows (best v0 duct, `v2_fs_t35_fl05_rect`: 11.8 mm by the fit check).
- The heat sink touches the carriage by 2.5 mm³ (the old files: 10.6 mm³); the shroud and the fan touch no other part and not the duct (nearest approach 10 mm).
- The fluid domain and the fit check contain the shroud, the fan and its rotor as solids. So does the OpenFOAM case (`cfd/build_case.py` places the same file the same way inside FreeCAD, sharing the role rules in `sim/v6_roles.py`); built at 2 mm it leaves two tiny closed pockets of 13 and 15.5 mm³ where parts overlap, next to a main domain of 159,600 mm³, and the full mesh and solve have not been run.
- The hot-end-wash numbers of the post-processing changed with the geometry (`tests/golden/post_v2_fl05_cone12.*` were regenerated on purpose, against the old simulation field).

## Checks

`tests/test_v6_grabcad.py` (the seven solids are found, the tip is on `NOZZLE_TIP`, the block and the fan point where asked and turn independently) and `tests/test_hot_end.py` (the pose in each assembly). Both skip when `data/e3d_v6_grabcad.step` is missing.

## How to use it

- `mise run render-v6` draws the hot end in the printhead from the front, above and the right (`hot_end.png` in the artifact root).
- In code: `designs.load_parts(design)` returns the hot end as `"v6"` (heat break, heater block, heat sink, nozzle) and `"hot_end_fan"` (duct, fan, rotor); `v6_grabcad.placed(block_long_toward, fan_toward, tip=...)` places it directly.

## What is not done

- No simulation has run with this hot end: the GPU of the build machine was unavailable. Results made with the old V6 files have no heat sink fan duct and are not comparable.
- The old and the new hot end are not compared in the airflow documents.
