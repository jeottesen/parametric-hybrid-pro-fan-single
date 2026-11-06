> Note 2026-11-06: the support, time and filament columns here come from the old Orca profile and counter and are wrong; corrected numbers are in `designs/split_duct_v0/results/SLICER_FIXES_AND_RESULTS.md`.

# Overnight duct search report

Search: 60 trials started, 56 completed, 4 rejected, Pareto front 14. Objectives: first-layer speed (0-1 mm above the bed, r 3-12 mm), uniformity (weakest/strongest quadrant), heater-block clearance. Hard limits: clearance >= 3.0 mm, duct >= 0.5 mm above the tip, no clash.

## Reference designs (same metrics, older quick runs)
| design | first-layer m/s | uniformity | ring | tip8 | probe |
|---|---|---|---|---|---|
| stock Hybrid | 0.75 | 0.08 | 1.84 | 2.06 | 2.22 |
| BB Dual (slot 3) | 0.64 | 0.29 | 2.60 | 1.64 | 2.33 |
| Pro bracket | 0.30 | 0.11 | 0.91 | 1.39 | 1.66 |
| s0 | 0.66 | 0.03 | 1.96 | 1.67 | 1.72 |
| s1 | 0.91 | 0.31 | 2.85 | 3.74 | 4.20 |

## Candidates, settled 0.06 s runs
| name | why | trial | first-layer | uniformity | clearance mm | Q L/s | dP Pa | ring | tip8 | probe | support / time / g |
|---|---|---|---|---|---|---|---|---|---|---|---|
| d0 | best first-layer speed | 38 | 1.05 | 0.32 | 3.6 | 0.86 | 59 | 2.57 | 3.96 | 4.21 | - ear axis 2998 | 22.6% | 1h 3m 41s | 13.85 | 163  |
| d1 | best uniformity | 25 | 0.74 | 0.56 | 4.3 | 0.96 | 54 | 2.24 | 2.92 | 3.72 | - ear axis 3237 | 24.4% | 1h 4m 49s | 14.37 | 164  |
| d2 | best clearance with >= 60% of the best speed | 59 | 0.75 | 0.54 | 6.1 | 1.00 | 52 | 2.13 | 3.05 | 3.59 | - ear axis 2807 | 21.7% | 1h 2m 25s | 13.70 | 151  |
| d3 | runner-up on the front | 47 | 0.98 | 0.28 | 3.9 | 0.81 | 62 | 2.27 | 3.61 | 3.74 | - ear axis 3542 | 25.5% | 1h 8m 34s | 14.45 | 174  |
| d4 | baseline (s1 raised to 0.5 mm above the tip) | 0 | 0.94 | 0.30 | 3.0 | 0.82 | 61 | 2.61 | 3.71 | 4.11 | - ear axis 3207 | 24.0% | 1h 5m 20s | 14.14 | 168  |

## Parameters of the candidates
| name | exit y | exit bottom z | exit w | exit h | exit x | lead in | lead out | shrink start | splitter |
|---|---|---|---|---|---|---|---|---|---|
| d0 | 11.5 | 1.7 | 16.6 | 6.7 | -3.3 | 11.4 | 7.2 | 0.12 | 0 |
| d1 | 12.3 | 2.4 | 26.7 | 5.8 | -1.4 | 11.6 | 6.0 | 0.03 | 0 |
| d2 | 14.1 | 2.3 | 25.6 | 6.5 | -2.0 | 12.2 | 6.5 | 0.00 | 0 |
| d3 | 11.9 | 2.2 | 18.3 | 6.9 | -3.8 | 10.5 | 5.6 | 0.25 | 1 |
| d4 | 11.0 | 1.7 | 20.0 | 5.0 | 0.0 | 10.0 | 10.0 | 0.20 | 0 |

## Images (under duct/out and runs)
- d0: duct/out/d0_views.png, runs/flow_d0.png
- d1: duct/out/d1_views.png, runs/flow_d1.png
- d2: duct/out/d2_views.png, runs/flow_d2.png
- d3: duct/out/d3_views.png, runs/flow_d3.png
- d4: duct/out/d4_views.png, runs/flow_d4.png

Param files: duct/params/d*.json (candidates) and duct/params/n*.json (every trial). Study database: duct/out/optuna_s1.db.
