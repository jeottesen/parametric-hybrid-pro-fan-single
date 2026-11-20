---
status: current
date: 2026-11-06
scope: overhang check in the print frame and the support-angle convention
designs: d0, d1, d2, d3, d4
data: evidence/overhang_tests, evidence/orientation
supersedes: 
superseded_by: 
---
# Overhang check (print frame) and the support-angle convention

> **Note (2026-11-08):** the overhang areas below were measured on CadQuery-tessellated STLs. The pipeline now meshes the shells directly (`duct/geom/mesher.py`): passage areas are identical, outside areas differ by a few percent (d0: 375.7 -> 397.0 mm2) because the overhang area depends on how curved faces are triangulated. Compare designs only within the same pipeline. The bezier3d low passage overhang quoted in older write-ups was a fold artifact.

Tools: `duct/overhang_check.py <name>` (about 1 s per design, deterministic), `duct/overhang_tests.py` (slope test pieces), `orca/slice.py --support-angle N`, `duct/render_orient.py` and `duct/render_supports.py` (renders). JSON per design: `overhang_<name>.json`. Print frame = ring plate flat ("- ear axis", up = (0, -0.90631, 0.42262) in the model frame), the same rotation `orca/slice.py` uses; renders of the orientations are in `orientation/`.

## Method
Rotate the one-piece print STL into the print frame, take every triangle whose normal points down (not resting on the bed), and sum the area whose slope from horizontal is shallower than a threshold (30 and 45 degrees). Each such triangle is classed PASSAGE (lies within 0.3 mm of the air solid `duct/out/<name>_parts/air.stl`) or OUTSIDE. Rule from DESIGN.md R5.2: passage area at 45 degrees must be 0 (hard); outside area is minimised.

## Angle convention (Orca `support_threshold_angle`)
The threshold is the slope from horizontal below which support is generated, so a higher value is stricter. Lean-to test pieces (`overhang_tests/`, underside slope 25, 40, 50 degrees): at threshold 30 only the 25 degree piece gets support; at 45 the 25 and 40 degree pieces do; the 50 degree piece never. The checker agrees with Orca on all six cases. The fixed mount base alone has 0 mm2 of overhang at 30 and 45.

## Overhang area of d0 to d4 and s1 (mm2)
| design | 30 passage | 30 outside | 45 passage | 45 outside |
|---|---|---|---|---|
| d0 | 244.5 | 375.7 | 345.3 | 375.7 |
| d1 | 309.5 | 255.5 | 393.8 | 382.7 |
| d2 | 279.9 | 361.2 | 346.4 | 373.9 |
| d3 | 281.2 | 429.6 | 317.3 | 429.6 |
| d4 | 339.7 | 335.8 | 411.7 | 441.4 |
| s1 | 341.6 | 333.3 | 413.2 | 437.9 |
Reference parts in the same orientation (no air solid, all counted as outside): stock Hybrid mount 721 / 943 mm2 at 30 / 45 degrees; Pro outlet (up = +X) 0 / 0.

Every candidate has 245 to 340 mm2 of passage ceiling shallower than 30 degrees, so none passes the R5.2 rule. Base v2 needs self-supporting passage roofs (teardrop or diamond, roof direction set in the print frame). Area is a proxy; Orca support volume also depends on height and bridging.
