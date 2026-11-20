---
status: current
date: 2026-11-08
scope: flange slab vs ears vs 45 degree gusset: what was measured
designs: v2_cmb_c20x, v2_c20x_ears, v2_c20x_g45
data: 
supersedes: 
superseded_by: 
---
# Flange, plastic and the 45 degree gusset: what was measured (2026-11-08)

Context: the review (`DESIGN_REVIEW_opus.md`) found the flange slab around the entry to be the only dead plastic in the duct, and suggested a footprint flange with 45 degree transitions. All numbers: geometry pipeline only (direct mesher), flat bed not involved, no sims.

## Where the support-needing surface really is
Classifying every overhanging outside face of c20x and d0 by its normal in the section frame: **100 % of the outside overhang is the underside of the floor wall (normal +u)**, none on the flange sides. In the print frame (ring plate flat) the duct leaves the plate and bends up; the floor's outer surface is the outside of that bend and hangs unsupported while its slope is under 45 degrees (about 0.7 to 2.6 mm above the plate over the first 12 mm of the path, then steeper). The flange only changes how wide that surface is.

## Variants on the c20x design (bezier3d, fold-free)
| variant | duct mm3 | fused mm3 | bond mm3 | outside overhang <45 deg mm2 | note |
|---|---|---|---|---|---|
| c20x, slab flange (default) | 4,393 | 10,241 | 44.9 | 576 | reference |
| `flange.ears` (two floor-side ears at the base pads) | 3,935 | 9,785 | 43.6 | 581 | **-458 mm3 (-10 % of the duct), overhang unchanged** |
| slab + `flange.gusset` 50 deg | 4,990 | 10,839 | 44.9 | 509 | +597 mm3 for -67 mm2 |
| slab + gusset 45 / 60 deg | 4,9xx / 5,079 | | | 509 | same |
| ears + gusset 50 deg | 4,676 | 10,523 | 46.9 | stopped | BELOW_PLATE invariant: ear bottoms 0.087 mm under the plate (the section is tilted about 1 degree in the print frame, the far ear drops) |

For d0 (legacy path) the ear flange also saves about 520 mm3 but the outside overhang rises 376 to 472 mm2 (CadQuery meshing numbers; the legacy flange slab covered part of the belly).

## What the gusset is and why it does not pay
`flange.gusset = {slope_deg}` (bezier3d only, off by default): fills under the bend with the shortest support-free ramp in the print frame: a line at the gusset slope tangent to the floor where the floor reaches that slope, hitting the plate at x_a; under x_a the floor is filled down to the plate. Every floor vertex is levelled individually (the section's side axis is tilted about 1 degree in the print frame, a single offset leaves a floating tilted bottom), and the displacement is capped by the world tip-clearance height (nothing may hang below the nozzle tip: the print plate plane and the world horizontal differ by 25 degrees, so filling to the plate would put 0.5 mm of duct under the tip; the first version did, and `check_duct` stopped it).
Result: the cap keeps the fill from ever reaching the plate where it matters, so the gusset adds 600 to 740 mm3 of plastic (the hover gap under the floor) for about 70 mm2 less overhang. **Not recommended.** It stays in the code as an experimental option because it is tested and documented; it is not in the search space.

## Decisions
- Use `flange.ears` (already in the search space as a categorical) where the base footprint is the one in `duct/geom/paths.py` notes: base contact pads of 75 + 19 mm2, both on the floor side. For c20x it removes 458 mm3 at equal overhang.
- Accept the belly overhang as OUTSIDE support (build-plate supports are removable and the profile already allows them); it is what the `support_outside_mm2` objective measures.
- New invariant `BELOW_PLATE`: no duct vertex may be lower than the base plate in the print frame (0.02 mm tolerance). A vertex under the plate lifts the whole plate bottom off the bed in the overhang count (it turned 509 mm2 into 979) and in a real print.
