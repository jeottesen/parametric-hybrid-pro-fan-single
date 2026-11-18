# The fan mount base, drawn from numbers

**Summary.** The plate that carries the blower and the cooling duct on the printhead is drawn here in code (`duct/mount_cq.py`, CadQuery) from about thirty numbers, instead of being copied from the stock model file. It has the same size and the same screw holes as the stock mount's base (96.7 % of the volume of the two shapes is shared), leaves the blower and its opening untouched, and joins the duct the same way.

**Contents:** what the part is · how it is drawn · the numbers · how close it is · pictures · the join with the duct · how to use it · what is not done yet

## What the part is

The stock mount of the printhead is one plastic piece. The cooling duct of this project replaces its lower part and attaches to the rest, which this project calls **the base**: the part on the upper side of the plane where the duct attaches (the "cut plane"). The base is a thin **plate** with three **screw holes**, shaped like a letter C, that the round blower sits in, and two **arms** that stand out of the plate on its back side (the side away from the blower). The airflow simulations, the fit checks and the print checks all use the base, so it is an input of every design.

Coordinates in the code are **fan-local**: millimetres, z along the blower's screws (the arms point toward low z, the blower sits on the plate's high-z face), x and y in the plate, and the duct attaches at y = -20.5. `assembly_frame()` gives the rotation and shift that put the part in the assembly frame of the simulations.

## How it is drawn

The drawing order follows how one would build it with a sketch and an extrusion:

1. **The three screw holes** are defined first (position and diameter). A **boss diameter** around each (8 mm) starts the frame, so that material always surrounds a hole.
2. **The frame is sketched** from circles and lines, with no screw holes in the sketch: a C-shaped ring round the blower opening (a circle of 20.8 mm radius), a straight leg on one side and a slanted foot on the other that reach down to the cut plane, a thicker right side that carries the third hole, and two ears at the top.
3. **The frame is extruded** to the thickness of the plate (z = 13.0 to 20.75 mm).
4. **The two arms are sketched** on the ears (a rounded top, straight sides, and a round clearance cut around each upper screw hole so the blower's screw boss clears the arm), again without holes, and **extruded** from the plate down to the arms' free ends (z = 0.15 to 13.0 mm): the same height as the stock arms.
5. **The screw holes are cut** through everything.
6. **The corners are rounded** (1.0 mm): the sharp vertical corners of the plate, the leg ends and the foot, are filleted. The two ears and the arms above the screw holes are left exactly as drawn.

The blower opening is never closed: nothing is drawn inside the opening circle, and the test suite checks that the volume of the mount inside the opening cylinder is zero.

## The numbers

All in `FanMount` in `duct/mount_cq.py`; millimetres, fan-local.

| what | value |
| --- | --- |
| screw holes (x, y, diameter) | (-17.0, 17.0, 3.4), (17.7, 17.0, 3.4), (17.7, -17.7, 2.8) |
| boss diameter round each hole | 8.0 |
| blower opening: centre, radius | (0.3, -0.3), 20.8 |
| outer edge: left radius, top radius, right radius | 23.3, 24.7, 26.0 |
| left leg: inner face | x = -20.5 (tangent to the opening) |
| right foot: slanted inner face from, to | (16.7, -13.2) to x = 10.8 at the cut plane |
| ears: x of the two, width, centre of the rounded top | -17.0 and 17.7, 7.9, y = 23.4 |
| arm: flat bottom, clearance radius round the hole | y = 20.05, 3.75 |
| heights: arm end, plate bottom, plate top | 0.15, 13.0, 20.75 |
| cut plane (where the duct attaches) | y = -20.5 |
| join: leg overlap into the duct; corner radius (not the ears and arms) | 0.5, 1.0 |

The hole positions are checked in the tests against the mount holes recorded in `data/NOTES.md` (measured on the stock mount, independent of the numbers in the code).

## How close it is

`mise run mount-compare` measures it against the stock base (a local file that is only a measuring reference):

| measure | value |
| --- | --- |
| volume of ours / of the stock base | 5,902 mm3 / 5,894 mm3 |
| volume the two share | 5,798 mm3 |
| overlap (shared volume over the volume of either shape) | 0.967 |
| volume only ours has / only the stock base has | 104 mm3 / 96 mm3 |
| ours inside the blower, ours inside the opening cylinder | 0 mm3, 0 mm3 |

The surfaces are close: the median distance between the two is 0.02 mm, 95 to 96 % of the surface lies within 0.3 mm of the other, and the largest gap is 2.1 mm. The volume only ours has is mostly the join overlap (0.5 mm) described next, and the rounded corners take a little away. The stock base has 0.8 mm3 inside the opening cylinder, a sliver; ours has none.

## Pictures

Made by `mise run render-mount --docs` (seconds, no simulation) in the assembly frame; the part is orange, the stock base grey, the duct blue.

![our mount and the stock base, from three sides](images/mount/mount_pair.png)

*Our mount (top row) and the stock base (bottom row) from the blower side, the back and below. The two are the same size with the same three screw holes, the same two arms on the back and the same open circle for the blower. The corners of the plate are rounded on ours; the ears and the arms above the screw holes are as drawn.*

![where the two differ](images/mount/mount_deviation.png)

*The distance of every point of one to the surface of the other, from blue (the surfaces agree) to red (1 mm or more apart). By the numbers above the median distance is 0.02 mm, 95 to 96 % of the surface is within 0.3 mm and the largest gap is 2.1 mm; the warmer spots are where the two differ.*

![the mount with the best v0 duct](images/mount/mount_with_duct.png)

*The best v0 duct, `v2_fs_t35_fl05_rect`, united with the stock base (top row) and with our mount (bottom row). Both join at the cut plane into one body.*

## The join with the duct

The duct's flange meets the base at the cut plane. Two options make that join easier and are on by default (either can be set to 0):

- `join_overlap`: the legs reach 0.5 mm past the cut plane, into the duct. A union of two solids that only touch on a plane can leave a sliver or a gap from rounding; a real overlap cannot. With the best v0 duct (`v2_fs_t35_fl05_rect`) the overlap volume of the mount and the duct is 16.2 mm3 (the stock base: 9.9 mm3) and the union is one body with the same number of through-holes (genus 5) as with the stock base. Without the overlap the two only touch, the overlap volume is 0 and the union has a different shape (genus 1).
- `corner_radius`: the sharp vertical corners of the plate, the leg ends and the foot corners, are rounded (1.0 mm), so the joint and the plate have no sharp corner. The ears and the arms above the screw holes are not rounded.

## How to use it

- `mise run mount` writes `mount_fan_local.stl` and `mount_assembly.stl` into `duct/out/mount`.
- In code: `import mount_cq; mount_cq.build(mount_cq.FanMount(...))` returns a CadQuery solid; `mount_cq.mesh()` a mesh; `mount_cq.to_assembly(mesh)` moves it into the assembly frame. Every dimension is a field of `FanMount`, so a design with another hole pattern or a different leg is one changed number.
- `mise run test` runs `tests/test_mount_cq.py`.

## What is not done yet

- The pipeline still reads the stock base: its path is written into `duct/pipeline.py` (`BASE_STL`), `duct/quick_v2.sh`, `duct/base_v2_cq.py` (line 462) and `duct/build_stock_like.py`, and the simulation grids are built from the whole stock assembly. Switching a design to this mount needs those places to read one setting, and a fresh simulation of one design on both bases to confirm the airflow does not change. Until then the mount is a drawn, tested part, not yet the one the simulations use.
- Small details of the stock part are not copied: it has extra vertex levels at 15.4 mm and 19.2 mm of height whose features were not examined, and its exact fillets. The two shapes differ by 3.3 % of their combined volume, partly because of the join options and partly of such details.
- The numbers were measured on the stock mount's fit surfaces so that the part is compatible (same holes, same blower seat, same cut plane). The drawing, its structure and its code are our own.

## Licence

The mount (`duct/mount_cq.py`, this page and the files `mise run mount` generates) is licensed under **Creative Commons Attribution-ShareAlike 4.0** (`LICENSES/CC-BY-SA-4.0.txt`): copy, change and redistribute it, with credit and under the same licence. The rest of the repository is MIT. The part is made to fit the E3D BigBox Hybrid printhead, whose printed parts are CC BY-SA 3.0 (Bigbox3DP / E3D, Thingiverse thing 1521722, available in the manual rebuild repository named in `data/NOTES.md`); a CC BY-SA 3.0 work may be adapted under a later version of the same licence.

