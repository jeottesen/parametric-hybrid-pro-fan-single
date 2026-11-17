# Airflow comparison: the best v0 duct against the stock duct and the semicircular alternative duct

This document compares the simulated airflow of three cooling ducts for the same printhead, in one identical simulation setup. The best v0 duct, `v2_fs_t35_fl05_rect`, gives the highest band cooling power, evenness and front coverage of the three, and the highest net score (1.271, against 0.812 for the stock duct and 0.937 for the semicircular alternative duct), but it also has the most air on the hot end, and each duct was simulated once.

Contents: what is compared; the setup; results; reading the table; what is not comparable; figures; limits of this analysis; where the data comes from.

## What is compared and why

- **The best v0 duct**, `v2_fs_t35_fl05_rect` (design id `cf72a5464001`). It is the best design the v0 search found under the cone scenario, and it has a mounting plate (the flange, a flat plate where the duct meets the mount).
- **The stock duct**, assembly `stock_owner7_s0`. It is the duct that is part of the stock mount of the printhead, with its own duct and the owner's blower model. It is the baseline that comes with the stock printhead.
- **The semicircular alternative duct**, assembly `bbdual_owner7_s0`. It is a third-party duct for the same printhead that wraps half way around the nozzle in a semicircle. It is "BB Dual with original Z Stop Position Part Fan Shroud" by SpoonUnit (<https://www.thingiverse.com/thing:1869814>), licensed under the Creative Commons Attribution licence (CC BY); the project placed and cut it for the simulations (see `data/NOTES.md`).

The stock duct and the alternative were not designed for the cone scenario that was used here, and the best v0 duct was. The comparison therefore favours the best v0 duct (see the limits).

## The setup in plain words

All three ducts were run with the same settings. Each setting is explained in one sentence.

- **Solver**: OpenLB, a lattice-Boltzmann solver. Lattice-Boltzmann is a method that models the air on a grid of small cubes and computes its movement cube by cube. It ran on the GPU.
- **Precision**: double. The solver computes with double-precision numbers, which keep more digits per number than float.
- **Grid**: 0.5 mm. Each grid cell, the small cube the air is modelled in, is 0.5 mm wide.
- **Scenario**: `cone`. A truncated cone stands under the nozzle, with its bed 12 mm lower, a 45 degree slope and a top radius of 2.5 mm. The air blows onto this cone.
- **Simulated time**: 0.06 s. The solver simulates 0.06 s of airflow, and the results are averaged over the last quarter of that time.
- **Fan model**: 2. The fan is modelled as a curve of pressure against flow (the constants are `FAN_QMAX_LS=1.65`, `FAN_PMAX_PA=82`, `FAN_EXP=2`). The air the fan delivers therefore depends on how much resistance the duct gives it.
- **Viscosity**: 3e-4 in solver units. Viscosity is the air's internal friction; this value is the one set for all runs.
- **Hot end**: the E3D V6 hot end (the nozzle and its heater block) is turned 270 degrees about the nozzle axis.
- **Speed scale**: the project's 75 m/s per lattice unit. Speeds are therefore for comparing the ducts with one another; they are not absolute speeds.

All three runs passed every validity check of the pipeline.

## Results

Each row is one measurement. The "better" column says which direction the project's score words use (see [GLOSSARY.md](../GLOSSARY.md), "Score words"). Rows marked "not scored" are measurements without a stated direction. Units: L/s is litres per second, m/s metres per second, Pa pascal, mm millimetres.

| measurement (plain meaning) | better | best v0 duct | stock duct | semicircular alternative |
|---|---|---|---|---|
| validity checks | pass | valid | valid | valid |
| fan flow, L/s (air the fan delivers at its working point) | not scored | 0.550 | 0.770 | 1.098 |
| fan pressure, Pa (pressure the fan works against) | not scored | 72.9 | 64.2 | 45.7 |
| air through the 6 mm ring, L/s (air flowing inward toward the nozzle region) | not scored | 0.285 | 0.057 | 0.079 |
| share of ring air within 2.5 mm of the bed level | not scored | 0.80 | 0.98 | 0.99 |
| band mean speed, m/s (mean speed on the cooling band under the nozzle) | not scored | 2.08 | 1.17 | 1.38 |
| cooling power (band mean of speed^0.6, m/s^0.6) | higher | 1.394 | 0.885 | 1.025 |
| uniformity (slowest / fastest of 8 sectors; 1 is even) | higher | 0.087 | 0.008 | 0.021 |
| uniformity of cooling power | higher | 0.228 | 0.050 | 0.085 |
| front coverage (weakest three adjacent sectors / mean of all sectors) | higher | 0.564 | 0.262 | 0.278 |
| hot-end wash (cooling-power measure of air on the hot end below 22 mm) | lower | 0.247 | 0.147 | 0.176 |
| hot-end wash, mean speed, m/s | lower | 0.227 | 0.066 | 0.093 |
| share of crossing air low enough to hit the layer (jet aim) | not scored | 0.77 | 0.97 | 0.91 |
| height of that air above the bed level, mm (flux-weighted) | not scored | 1.35 | -3.98 | -1.22 |
| **net score** (cooling power minus 0.5 times hot-end wash) | higher | **1.271** | **0.812** | **0.937** |

- Net score: the best v0 duct's 1.271 is printed by the score program `duct/score_v2.py`. The stock duct's 0.812 and the alternative's 0.937 were computed by hand with the same formula; the score program does not handle assemblies.
- Duct flow (air carried by the passage, measured at four stations): 0.385 L/s for the best v0 duct, which is 70 % of its fan flow. It cannot be measured for the stock duct or the alternative, so it is not in the table.
- Cooling band: 3044 cells for the best v0 duct and the stock duct, 3029 for the alternative (a 0.5 % difference from its grid). A cell is one grid cube.
- Clearance from the duct to the heater block: 4.67 mm for the best v0 duct. It was not computed for the other two.

## Reading the table

The best v0 duct puts more air on the cooling band than the other two, and the air is spread more evenly around the nozzle. Its cooling power is 1.394, against 0.885 for the stock duct and 1.025 for the alternative, and its front coverage is 0.564, against 0.262 and 0.278. Its net score is the highest of the three because the cooling gain is larger than the penalty for hot-end wash.

The best v0 duct also has the most hot-end wash: 0.247, against 0.147 and 0.176. The net score penalises this at half weight. The table shows that the duct sends more air to the nozzle and the heat sink than the other two, which is the price of the cooling gain in this setup.

The fan flow differs between the three ducts: 0.550, 0.770 and 1.098 L/s. This does not show that one duct moves more air than another in the same conditions. The fan curve gives a different working point for each duct, depending on how much resistance the duct adds. The alternative has the largest fan flow, but only 0.079 L/s of it flows inward through the ring, so most of its air does not reach the nozzle region.

The net score is one number built from the project's chosen weights. The stock duct and the alternative differ in net score (0.812 and 0.937), but with one run per duct it is not known whether that gap is larger than run-to-run variation. <!-- unclear: run-to-run variation was not measured; the owner should decide whether the stock/alternative gap needs a repeat run. -->

The results show one simulated run of each duct in one setup. They do not show how the ducts would cool a real print.

## What is not comparable

- **Duct flow** exists only for the best v0 duct. For the other two only the fan flow and the ring air are available.
- **Fan flow** depends on each duct's resistance (the fan curve), so it differs by design and is not a measure of duct quality on its own.
- **Net score of the stock duct and the alternative** was computed by hand with the score's formula, not by the score program.
- **Score constraints** (clearance, overhang, flow floor) were not evaluated for the stock duct or the alternative.
- **Geometry sources differ.** The best v0 duct enters the simulation through its exact mesh. The stock duct and the alternative are voxelised from point clouds by `sim/build_scene.py`. The domain builder is the same, but the geometry sources differ slightly.
- **Not tuned equally.** The stock duct and the alternative were not tuned for this cone scenario. The best v0 duct was searched under it.
- **The grid check of the best v0 duct** reports 86 % of its cells as solid (weakest slice 0.75). The pipeline does not flag this.

## Figures

![Speed in the plane through the nozzle axis along Y, from the blower side to the duct mouth](../images/airflow/01_plane_yz_nozzle.png)

*Figure 1. Speed in the plane through the nozzle axis along Y, from the blower side to the duct mouth. One panel per duct, all on one colour scale from 0 to 8 m/s (viridis), solids in grey, axes in the nozzle frame.*

![Speed in the plane through the nozzle axis along X](../images/airflow/02_plane_xz_nozzle.png)

*Figure 2. Speed in the plane through the nozzle axis along X, same colour scale and axes as Figure 1. Compare how far the fast air reaches from the nozzle in each panel.*

![Speed map at bed level](../images/airflow/03_bed_level_speed.png)

*Figure 3. Speed in a horizontal plane 0.75 mm above the usual bed plane (the height of the cone's top disc), 56 x 56 mm, solids in grey. This is the layer the cooling air has to reach.*

![Band-mean speed in each of 8 sectors around the nozzle](../images/airflow/04_sector_speed.png)

*Figure 4. Band-mean speed in each of the 8 sectors around the nozzle, one bar group per duct. Each sector is 45 degrees, numbered from +X counter-clockwise. The values are in the table below.*

| sector (from +X, counter-clockwise) | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| best v0 duct, m/s | 2.55 | 3.05 | 2.72 | 2.79 | 3.19 | 2.09 | 0.28 | 0.34 |
| stock duct, m/s | 0.39 | 1.27 | 1.98 | 3.25 | 2.10 | 0.33 | 0.05 | 0.02 |
| semicircular alternative, m/s | 0.26 | 0.93 | 2.18 | 2.47 | 3.18 | 1.60 | 0.14 | 0.07 |

The best v0 duct's sectors 7 and 8 are its weakest, at 0.28 and 0.34 m/s. The stock duct's strongest sector is 4 (3.25 m/s), and its weakest are 7 and 8.

## Limits of this analysis

- **One run per duct**, at 0.06 s, with no repeat. Run-to-run variation was not measured.
- **Coarse grid**: 0.5 mm. Thin duct walls and the 1.5 mm shells around the hot end are coarse at this resolution, so the relative differences matter more than the absolute values.
- **Speeds are relative**, because of the project's 75 m/s per lattice unit scale.
- **No clearance, overhang or print checks** were run for the stock duct or the alternative.
- **Pictures**: the four figures were generated and checked for existence and size only. Their captions follow the descriptions in the analysis notes and were not checked by eye.
- **Duct flow and mass balance** are not available for two of the three ducts.

A valid double-precision result for `v2_fs_t35_fl05_off` now exists: its net score is 1.268, which agrees with the best v0 duct's 1.271.

## Where the data comes from

- Scripts: `duct/pipeline.py` (runs the best v0 duct), `duct/assembly_run.py` (runs the stock duct and the alternative through the same stages), `duct/compare_airflow.py` (draws the four figures). The score is printed by `duct/score_v2.py`, and the metrics are written by `sim/post_v2.py`.
- Artifact root: `/home/claude/workspace/repos/hybrid-fan-airflow/.git/artifacts/`
  - best v0 duct: `d/cf72a5464001/sim/cone12_f2_gpu_t060/res.metrics_v2.json`, score line in `d/cf72a5464001/summary_cone.txt`, clearance in `fit.json`
  - stock duct: `assemblies/stock_owner7_s0/cone12_f2_gpu_t060/res.metrics_v2.json`
  - semicircular alternative: `assemblies/bbdual_owner7_s0/cone12_f2_gpu_t060/res.metrics_v2.json`
