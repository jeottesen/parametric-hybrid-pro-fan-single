---
status: reference
date: 2026-11-07
scope: scenario B (cone under the nozzle) vs flat bed on the legacy d0 duct
designs: d0
data: images/d0_cone_vs_flat.png
supersedes: 
superseded_by: 
---
# Scenario B (cone under the nozzle) vs the flat bed: d0, 2026-11-07

> **Note (2026-11-08):** these are legacy d0 runs (frozen path, exact reproduction); the numbers stand. The cooling-power and uniformity definitions are those of `sim/post_v2.py` (unchanged); `hot_end_wash`, ring and front-coverage metrics were added later and are in `REFOLD_BATCH.md`.

Setup: same d0 duct, same fan model, 0.5 mm grid, settled 0.06 s runs (`duct/run_pair_sims.sh`, two jobs on separate core pairs). Flat = bed 0.3 mm under the tip. Cone = bed lowered 12 mm, truncated cone with a flat top of radius 2.5 mm
0.3 mm under the tip and a 45 degree slope (base radius 14.8 mm); domain 105 layers instead of 81 (`SCENARIO=cone`, `openlb_case/stock_stl/build_fluid_stl.py`, `make_cone_base.py`). The flat re-run reproduces the old d0 run to the digit (Q 0.868 L/s at 59.3 Pa).
Metrics: `sim/post_v2.py` (definitions in its docstring): band = fluid cells 0.2 to 1.3 mm from the surface and 3 to 12 mm along the surface from the nozzle axis (flat: the first-layer disc; cone: the slope), 8 sectors of 45 degrees from +X counter-clockwise.

| | flat | cone |
|---|---|---|
| fan point | 0.87 L/s at 59 Pa | 0.87 L/s at 59 Pa |
| band mean speed (m/s) | 1.83 | 1.53 |
| cooling power, mean speed^0.5 / ^0.6 / ^0.8 | 1.046 / 1.148 / 1.431 | 1.070 / 1.127 / 1.289 |
| uniformity8 (weakest / strongest sector) | 0.14 (0.26 on speed^0.6) | 0.11 (0.26) |
| nozzle wash: shell speed, ratio to band | 0.97 m/s, 0.53 | 0.90 m/s, 0.59 |
| sector speeds, +X +X+Y +Y -X+Y -X -X-Y -Y +X-Y | 3.18 2.61 1.18 1.55 2.26 2.77 0.45 0.63 | 1.67 1.79 1.81 1.84 2.16 2.38 0.36 0.27 |

Reading (one design only, so it says nothing about rankings yet):
- Total airflow is unchanged; the cone costs about 16 % of band speed but the exponent matters: at p = 0.5 the cone scores higher than the flat bed, at 0.8 it scores 10 % lower, so the exponent choice is not neutral here. Check rankings at 0.5 and 0.8 once more designs are run.
- The weakest sectors are the front ones (-Y and +X-Y) in both scenarios, and the cone makes the front worse (0.36 and 0.27 m/s against 0.45 and 0.63). The cone removes the strong +X sector of the flat bed (3.18 to 1.67), where the jet runs along the plate; on the cone the air splits around the slope more evenly everywhere except the front.
- The nozzle wash ratio is similar (0.53 to 0.59). No limit is set yet; take it from the baseline (`WASH_LIMIT` in `duct/score_v2.py`).
- Open: the cone top is only 5 cells across at 0.5 mm and the 45 degree slope is a staircase; a finer grid check was not done. d1 to d4 are not run in B, so whether the flat-bed ranking misleads us is still unknown (about 15 min per design on two cores).

Scoring (`duct/score_v2.py`, scored on both: d0 is infeasible in both because of 345 mm2 of passage overhang at 45 degrees; objectives cooling power 1.15 / 1.13, uniformity8 0.143 / 0.113, wash 0.53 / 0.59, clearance 3.6, outside overhang 376 mm2).

Picture: `images/d0_cone_vs_flat.png` (sim/render_cone_vs_flat.py): section through the nozzle, top view of the band, sector bars, both scenarios.

## Thin spire (stringing-test style), 2026-11-07
Same d0, `CONE_TAG=spire12 CONE_SLOPE=75 CONE_TOP_R=1.0` (2 mm top diameter, 75 degree slope, 12 mm tall, base radius about 4.2 mm; coarse: 4 cells across the top at 0.5 mm). Picture: `images/d0_spire_vs_flat.png` (its top-view panel is unreliable on a steep wall).

| | flat | 45 deg cone | 75 deg spire |
|---|---|---|---|
| fan point | 0.87 L/s at 59 Pa | same | 0.87 L/s at 59 Pa |
| band mean speed (m/s) | 1.83 | 1.53 | 1.10 |
| cooling power 0.5 / 0.6 / 0.8 | 1.046 / 1.148 / 1.431 | 1.070 / 1.127 / 1.289 | 0.895 / 0.912 / 0.980 |
| uniformity8 | 0.14 | 0.11 | 0.17 |
| nozzle wash ratio | 0.53 | 0.59 | 0.84 |
| sectors +X +X+Y +Y -X+Y -X -X-Y -Y +X-Y | 3.18 2.61 1.18 1.55 2.26 2.77 0.45 0.63 | 1.67 1.79 1.81 1.84 2.16 2.38 0.36 0.27 | 0.79 1.08 1.14 1.57 1.75 1.56 0.47 0.29 |

On the spire the jet passes over the top and mostly misses the slope: less air reaches the surface (cooling power down about 20 % from flat) and a larger share goes to the nozzle shell (wash ratio 0.84). The front sectors are again the weakest.
