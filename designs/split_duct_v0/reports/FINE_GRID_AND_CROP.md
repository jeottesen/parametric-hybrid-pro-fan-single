---
status: current
date: 2026-11-09
scope: the bowed floor in a finer simulation (0.3 and 0.25 mm), and the cropped simulation that makes 0.25 mm possible
designs: v2_fs_t35, v2_fs_t35_fl05
data: evidence/fine_grid
supersedes: 
superseded_by: 
---
# The bulge in the fine simulation, and the cropped domain (2026-11-09)

## Result: the straight floor is a real gain, the 0.5 mm simulation hid it
Cone scenario, 0.06 s of flow, hot-end shell evaluated below 22 mm above the tip in every run (so full and cropped runs are comparable). `v2_fs_t35` = trial 35 with its bowed floor, `v2_fs_t35_fl05` = the same design with `path.floor_blend` 0.5 (`reports/FLOOR_BLEND.md`).

| grid | run | trial 35: net / cooling / uniformity / hot-end ratio | straight floor (blend 0.5): net / cooling / uniformity / hot-end ratio | net score gain |
|---|---|---|---|---|
| 0.5 mm | full domain | 1.140 / 1.288 / 0.142 / 0.175 | 1.204 / 1.325 / 0.084 / 0.113 | +5.6 % |
| 0.3 mm | full domain | 1.242 / 1.442 / 0.164 / 0.220 | 1.598 / 1.746 / 0.098 / 0.101 | +28.7 % |
| 0.3 mm | cropped | 1.230 / 1.424 / 0.156 / 0.204 | 1.535 / 1.688 / 0.104 / 0.104 | +24.8 % |
| 0.25 mm | cropped | 1.395 / 1.592 / 0.155 / 0.170 | 1.741 / 1.901 / 0.124 / 0.088 | +24.8 % |

The straight floor gives about +25 % net score, +19 to +21 % cooling power and roughly half the hot-end air once the grid is fine enough; the 0.5 mm simulation showed +5.6 %. Uniformity is lower for the straight floor at 0.5 and 0.3 mm (0.084 and 0.098 against 0.142 and 0.164) and the gap closes at 0.25 mm (0.124 against 0.155). Plastic and print: duct volume -6 % and outside overhang at 45 degrees 420 against 496 mm2 (`FLOOR_BLEND.md`). Decision (owner's rule, 2026-11-09: take the design without the bulge if the finer simulation still shows a gain): **the straight-floor design replaces trial 35 as the single-duct reference.**

Caveats: two designs only; their mouths differ in height by about 1.5 mm (the lift that trial 35 needs is gone, `FLOOR_BLEND.md`); cone scenario only; absolute numbers keep rising as the grid gets finer (trial 35 cooling power 1.29, 1.44, 1.59 at 0.5, 0.3, 0.25 mm), so the grid is not converged and designs are compared only at the same grid; the viscosity is lowered with the grid (3e-4, 1.8e-4, 1.5e-4 m2/s, the same lattice relaxation as the 0.5 mm runs, 20, 12 and 10 times air).

## The fine and the cropped simulation
- `duct/run_fine.sh <name> <flat|cone>`: full domain at 0.3 mm (`DX` env; 16 million cells, 4.6 GB, 53 minutes on 4 cores). 0.25 mm full would be 27 million cells and about 9 GB: it does not fit this machine.
- `duct/run_crop.sh <name> <flat|cone> <window>`: only a window of the domain is simulated and the blower is replaced by an inlet (`openlb_case/stock_crop`, `duct/geom/crop.py`, `duct/crop_profile.py`). The domain is cut by a plane 1.3 mm downstream of the blower's actuator slab; every fluid cell next to the cut wall carries the velocity AND the pressure that a full run of the same design has there, time-averaged. The window `wxyz` (nozzle frame x -44..20, y -30..56, z -14..30 mm) has 1.9 million cells at 0.5 mm (full 3.4 million), so 0.25 mm is about 12 million cells and 4.9 GB, 70 minutes.
- It needs a full run of the same design for its inlet data (the 0.3 mm full runs served the 0.25 mm crops).
- Validation against the full domain of the same grid (cooling power, net score): 0.5 mm trial 35 -0.7 %, -0.9 %; straight floor +0.6 %, +1.0 %. 0.3 mm trial 35 -1.2 %, -1.0 %; straight floor -3.3 %, -3.9 %. Band speed within 1.8 % (trial 35) and 5.4 % (straight floor); the sector with the largest difference differs by 0.35 to 0.47 m/s, uniformity by up to 13 % because it is a weakest-over-strongest ratio of two noisy sectors. The crop slightly understates the straight floor's gain (+24.8 % against +28.7 %) and keeps the ranking. `python -I duct/compare_crop.py <name> <scenario> <window> 0.06 <dx> 22` compares a cropped run with its full run; `duct/post_zmax.sh` recomputes the hot-end shell below a height for any run.
- What went wrong on the way (each cost a run, each is now fixed or documented): OpenLB's `geometry.clean()` deletes any non-fluid cell with no fluid neighbour, which removed a sheet of inlet cells (the solver now passes `{1, 3, 4}` as bulk materials); an inlet at fixed ambient density lets the flow escape sideways (pressure is imposed as well); sampling pressure mid-slab (25 Pa) instead of downstream of it (61 Pa); an inlet covering only the blower's outlet rectangle misses the air that reaches the duct entrance from the sides (the whole cut plane is the inlet); an open window face a few mm behind the inlet; the outer watchdog stalled a 70 minute run because the solver logs to files (`--stall` must exceed the run time).

## Next
Re-simulate the best search results in the cropped 0.25 mm simulation before choosing one: the 0.5 mm screening of the search underestimates the effect of the floor (+5.6 % against +25 %), so its ranking of `floor_blend` is unreliable. The search space has `floor_blend` since 2026-11-09 (`STUDY_TAG=v2`), not yet run beyond two warm-start trials.
