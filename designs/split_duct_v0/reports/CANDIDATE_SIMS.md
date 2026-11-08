---
status: historical
date: 2026-11-07
scope: sims of the three legacy-path geometry-search candidates
designs: d0
data: 
supersedes: 
superseded_by: REFOLD_BATCH
---
# Geometry-search candidates in the sim (flat bed and 45 degree cone), 2026-11-07

> **Historical:** sims of the three legacy-path candidates of `GEOMETRY_SEARCH.md` (valid, duct present). Result that still stands: optimising overhang alone costs airflow (w138 and w126 lose 40-60 % of the cooling power). Current reference designs: `REFOLD_BATCH.md`.

The three candidates of `GEOMETRY_SEARCH.md` (optimised for overhang only, never simulated before), settled 0.06 s runs, same fan model and metrics as `CONE_VS_FLAT.md` (`duct/run_geo_sims.sh`, `sim/post_v2.py`, `duct/score_v2.py`). d0 for reference.
A first launch failed at the boolean step because the copied param files still carried the search's `name` field; fixed and rerun (no results from the failed launch).

| design | scenario | Q (L/s) | band speed | cooling power 0.5 / 0.6 / 0.8 | uniformity8 | wash ratio | passage overhang 45 / 30 deg (mm2) | outside 45 deg | exit area (mm2) |
|---|---|---|---|---|---|---|---|---|---|
| d0 | flat | 0.87 | 1.83 | 1.046 / 1.148 / 1.431 | 0.14 | 0.53 | 345 / 245 | 376 | 111 |
| d0 | cone | 0.87 | 1.53 | 1.070 / 1.127 / 1.289 | 0.11 | 0.59 | | | |
| w55 | flat | 0.88 | 1.52 | 0.944 / 1.017 / 1.224 | 0.09 | 0.68 | 255 / 159 | 274 | 117 |
| w55 | cone | 0.89 | 1.14 | 0.914 / 0.936 / 1.014 | 0.14 | 0.83 | | | |
| w138 | flat | 0.94 | 0.81 | 0.696 / 0.705 / 0.746 | 0.14 | 1.05 | 188 / 123 | 859 | 96 |
| w138 | cone | 0.94 | 0.57 | 0.643 / 0.615 / 0.583 | 0.07 | 1.32 | | | |
| w126 | flat | 0.81 | 0.76 | 0.620 / 0.626 / 0.672 | 0.02 | 1.11 | 222 / 143 | 279 | 91 |
| w126 | cone | 0.81 | 0.33 | 0.505 / 0.454 / 0.378 | 0.20 | 2.51 | | | |

Cooling power (speed^0.6) against d0 on the same scenario: w55 -11 % (flat) / -17 % (cone); w138 -39 % / -45 %; w126 -45 % / -60 %. All three are still infeasible under the zero-passage-overhang rule.

## Reading
- Optimising overhang alone buys it with airflow. w138 and w126 are the lowest in passage overhang and lose 40 to 60 % of the cooling power; their nozzle-wash ratios exceed 1 (more air at the nozzle than on the surface), w126 on the cone 2.5. They are not usable.
- w55 is the closest to d0: 255 mm2 of passage overhang (-26 % from d0), 11 to 17 % less cooling power, exit area 117 mm2 (a slightly larger exit than d0), and the same front weakness (-Y and +X-Y 0.24 and 0.69 m/s on the flat bed). It is the only candidate worth keeping as a baseline, and it only gains a quarter of the overhang.
- The scoring exit-area guard now reads the real outline area from `check_v2` (a 14 x 7.5 mm superellipse exit is 96 mm2, not the 109 mm2 of width x height).
- Consequence for the search: the full stage (airflow and overhang together, with the 30 degree passage constraint) is needed; the geometry-only front cannot be used to pick designs. Airflow has to be in the loop from the start.
- Pictures: `images/geo_w55_flat_vs_cone.png`, `images/geo_w138_flat_vs_cone.png` (top-view panel is poor on steep slopes).
