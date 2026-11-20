---
status: erratum
date: 2026-11-07
scope: aim test batch (tilted, thinner mouth) on folded geometry
designs: v2_aim_a10, v2_aim_a10t, v2_aim_a20
data: 
supersedes: 
superseded_by: REFOLD_BATCH
---
# Aim test batch: tilting the mouth down and thinning it (2026-11-07)


> **Erratum (2026-11-08, updated):** the bezier3d ducts in this write-up were self-intersecting solids (a fold of about 280 mm3 at the flange) and the CFD numbers below were produced on that geometry. The fold is fixed and the designs that fold-free (the control, a10t, c15, c20x) were re-run: **see `REFOLD_BATCH.md`**. Result: aiming down and a thinner mouth still help clearly against a fold-free control, but absolute net scores are 0 to 8 % lower on the flat bed and about 20 % lower on the cone, the advantage over legacy d0 is smaller, c20x is no longer best on the flat bed (c15 is) and the old control had to be replaced. The overhang numbers below are also from the folded geometry; the low passage overhang under 30 degrees for bezier3d was an artifact. a10, a20, c20 and c30 fold and are rejected, they have no valid numbers.

Question (from the side-view pictures): a lot of the air leaves the mouth too high, so aim it more at the part and less at the nozzle and heat sink. Design family: legacy d0 re-expressed in `bezier3d` mode (control), plus three variants (all pass clearance >= 3 mm, which needed the exit moved back when tilting):
- **a10**: exit aimed 10 degrees below horizontal, exit 1.5 mm further from the axis.
- **a20**: 20 degrees, exit 3.0 mm further back.
- **a10t**: 10 degrees, exit 1.5 mm back, mouth height 4.5 mm instead of 6.7 (exit area 75 mm2), bottom of the mouth kept.
Settled 0.06 s runs, flat bed and 45 degree cone. Net score = cooling power(0.6) - 0.5 x the same measure on the hot-end shell (nozzle, heat break, heater block and heat sink, 1.5 mm shell); hot-end wash = that shell's speed over the band speed; low share / flux height = the flux toward the nozzle through the plane 6 mm from the axis that is below 2.5 mm above the bed, and its mean height (`sim/post_v2.py`).

**The first run of this batch was invalid.** The `bezier3d` print STLs carried about 50 zero-area fragments, and the mesh repair in the fluid-domain build kept the wrong piece, so the duct was missing (101 to 5,332 mm3 of about 10,400); the fan ran at 1.42 L/s and 21 Pa and the numbers meant nothing (they wrongly suggested `bezier3d` halves the airflow). Fixed (largest component kept in `duct/build_stock_like.py` and `build_fluid_stl.py`; `duct/quick_v2.sh` now stops a run whose duct volume in the fluid geometry differs from the fused part by more than 2 %). All eight runs below were rerun and each fluid-domain duct volume equals its fused volume (10,625 / 10,458 / 10,285 / 10,414 mm3).

| design | scen | Q (L/s) | net | cooling 0.6 | uniformity8 | hot-end wash | heat sink (m/s) | low share | flux height (mm) |
|---|---|---|---|---|---|---|---|---|---|
| legacy d0 | flat | 0.87 | 0.97 | 1.148 | 0.14 | 0.24 | 0.06 | 19 % | 4.9 |
| legacy d0 | cone | 0.87 | 0.96 | 1.127 | 0.11 | 0.26 | 0.05 | 32 % | 4.1 |
| control (bezier3d d0) | flat | 0.92 | 0.94 | 1.130 | 0.13 | 0.26 | 0.06 | 17 % | 5.6 |
| control | cone | 0.92 | 1.01 | 1.184 | 0.08 | 0.25 | 0.05 | 30 % | 4.5 |
| a10 | flat | 0.96 | 0.98 | 1.181 | 0.11 | 0.26 | 0.06 | 22 % | 5.4 |
| a10 | cone | 0.97 | 1.13 | 1.301 | 0.07 | 0.22 | 0.05 | 38 % | 4.0 |
| a20 | flat | 0.96 | 1.01 | 1.182 | 0.10 | 0.21 | 0.05 | 27 % | 4.8 |
| a20 | cone | 0.97 | 1.21 | 1.353 | 0.06 | 0.15 | 0.03 | 49 % | 2.9 |
| a10t | flat | 0.85 | 1.06 | 1.219 | 0.16 | 0.17 | 0.03 | 25 % | 4.7 |
| a10t | cone | 0.86 | 1.20 | 1.339 | 0.08 | 0.14 | 0.03 | 42 % | 3.5 |

## Reading
- `bezier3d` is sound: the control matches legacy d0 (cooling power 1.13 against 1.148 on the flat bed).
- Aiming down works: more of the flow stays low (low share 17 to 27 % flat, 30 to 49 % cone) and the hot-end wash falls (flat 0.26 to 0.21; cone 0.25 to 0.15 with a20). The cone shows it most (net 1.01 to 1.21 for a20) because the cone rewards a jet that falls onto the slope.
- A thinner mouth helps on top of a small tilt: a10t is the best on the flat bed (net 1.06, hot-end wash 0.17, uniformity8 0.16, the best of all rows) at the cost of Q (0.85 L/s) and a smaller exit; on the cone it is level with a20 (1.20 against 1.21).
- Heat-sink air is small everywhere (0.03 to 0.06 m/s) and falls further with aim; the hot-end penalty is mostly nozzle and heater-block shell air.
- Weak spots that remain: the front sectors (-Y and +X-Y), uniformity8 0.06 to 0.16 (the cone gets worse with aim: 0.11 legacy to 0.06 for a20). Aim does not cure the front; a mouth that spreads toward the front, or the split duct, has to.
- Overhang is unchanged by aim in the passage count under 30 degrees (about 19 mm2) but 45 degree passage overhang stays near 250 to 345 mm2, as in the control.
- One tilt and one thin mouth per design: the interaction (thin mouth with a20, or a larger tilt) was not tested.

Pictures: `images/aim_a10t_vs_control_flat.png` (control left, a10t right). The cone picture of a20 was removed in the picture clean-up (issue #11; tag `single-duct-v0.1.0-beta-pictures-before-cleanup` keeps it).
