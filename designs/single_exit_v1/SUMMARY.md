# Single-exit low duct (v1): where it's been, where it's at, where it could go

> **Status note (2026-11-08):** this is the archive snapshot of 2026-11-04. Still valid: the candidates d0-d4 (settled runs with the duct in the geometry), the frames and conventions below, the stock/Pro analysis. **Superseded or corrected since:** (1) 30 of the 56 completed trials of the 60-trial search ran without the duct in the CFD geometry (`results/TRIALS_VALIDITY.md`; the best valid value equals the best overall, so d0-d4 stand, but the "about 6 near-zero-airflow designs" note and any statistics of that search do not); (2) "STL only, no STEP" and "ruled lofts leave facets, no fillets" are out of date (STEP export, direct exact meshes, fillets, flange options exist); (3) the d0 3D wall is thinner than the 2D check said (0.38 mm minimum, legacy shear); (4) "Where it could go" was done or replaced: see the GitHub issues, `../split_duct_v0/results/REFOLD_BATCH.md`, `duct/LEGACY.md`. This archive is committed on branch `hybrid-v2-airflow`.

A parametric print-cooling duct for ONE nozzle (E3D V6, 0.6 mm, BigBox Hybrid printhead with a single hotend), built from a CadQuery file driven by a JSON of parameters, fused to the stock Hybrid mount's fixed base so it prints as ONE part. Evaluated with OpenLB (lattice-Boltzmann, isolated-fan model, STL + Bouzidi curved walls), sliced with headless OrcaSlicer, searched with Optuna.

Date of this snapshot: 2026-11-04. Everything here was produced in the worktree `worktrees/hybrid-fan-airflow-hybrid-v2` (branch `hybrid-v2-airflow`, local repo, nothing committed or pushed from this work).

## Frames and conventions (read first)
- Assembly frame in mm, Z up. "Nozzle frame" = assembly minus the nozzle tip (325.88, -258.65, 458.45): origin on the nozzle axis at the tip, bed plane 0.3 mm below the tip.
- The fan sits on the +Y side of the nozzle. "Front of the printer" is assumed to be -Y (the owner's "right V6 from the front" and the IR-bracket-on-the-far-side statements are consistent with it).
- Fan-local frame (used by the mount analysis): x,y across the 40.4 mm fan face, z along the screw axis; the 27 x 18 mm outlet is at y = -17 flowing toward -y. The duct starts at fan-local y = -20.5; the mount above that plane is the fixed base (`geometry/mount_base_fixed_part.stl`).
- Fan: modelled as a pressure-flow curve (Qmax 1.65 L/s, Pmax 82 Pa, quadratic; generic 4020 blower web-listing numbers), meant to represent 100 % speed (the owner confirmed 100 % is right; the Klipper `[fan]` has no limiting `max_power`). Not the owner's exact fan datasheet.

## Where it has been (in order)
1. **Setup.** Local repo `repos/hybrid-fan-airflow`. Assembly rebuilt around the correct fan pose (back face on the clamp ledge, 7.0 mm along the screw axis from the file pose; fan + mount slide as one unit along the clamp's slots). Fit report added for contact checks. The stock mount and the semicircular alternative duct (semicircle) shroud turned out to share an identical ring-plate base above fan-local y = -20.5, so only the part below is the "duct".
2. **Solver.** Own numba LBM first (relative numbers only), then lbmpy (diverged on the STL case), then OpenLB 1.9.0. Real air viscosity is unstable at 0.5 mm cells, so nu = 3e-4 m2/s with LATTICE_U 0.06. The fan became an actuator slab (a body force from the pressure-flow curve) because an imposed inlet did not deliver the nominal flow. Fan-curve sensitivity (Qmax and Pmax +-30 %, linear curve) did not change the ranking of the shroud vs the stock mount.
3. **v0-v2: semicircular-alternative-style C-ring with an arm** (`history/params/v*.json`, code `code/duct_cq.py`). Same flow as semicircular alternative duct but about half the near-nozzle speed; one version clashed with the V6 block. Paused at the owner's request: if you copy semicircular alternative duct, recreate it faithfully first.
4. **Stock Hybrid analysis** (`history/stock_and_pro_analysis/`). The stock duct is a dual-hotend duct; our nozzle is served by the half with fan-local x < -5.1 (far from the IR bracket). Measured: one 63.4 deg fin 1.0 mm thick, outer wall flaring 45 deg, 2.0 mm walls, floor slope about 11 deg, ceiling ramp 56.6 deg, small exit (about 31 mm2, 7.6 x 4.6 mm) that throws a jet about 30 deg below horizontal that lands on the bed 12-13 mm from the nozzle. An independent Opus review agreed on the branch and flagged measurement artefacts. Open question left unresolved: whether the stock duct's inner cell is a dead-end pocket (sections say so, the stock flow image shows a jet there).
5. **s0: stock-style one-branch box with a fin** (`params/s0.json`, `code/stock_like_cq.py`). Long (about 55 mm wide), jet missed the nozzle side, weaker than the stock mount (ring 1.96, tip8 1.67, probe 1.72). Its first sim was invalid: the air solid ended exactly on the duct's end planes so the subtraction left a closed void and the mesh repair threw the duct away; fixed by overlapping the air solid past both ends and checking real solid components.
6. **Pro bracket analysis.** The BigBox Pro stock bracket is a low plenum about 46 x 46 mm, inner height about 7.6 mm, 1.4-1.5 mm walls, thin 15-22 deg converging fins and a V splitter at the nozzle end; its closest approach to the heater block is 0.9 mm. The owner's rule: never closer to the heater block than the Pro. Our hard limit is 3.0 mm.
7. **s1: low one-sided duct** (`params/s1.json`, `code/pro_like_cq.py`). A Bezier path in the y-z plane from the fan outlet to a wide, low exit that faces -Y about 11 mm from the nozzle axis, rectangular sections, 2.0 mm walls and a 1.2 mm floor lip. Large improvement, but a bug was found: the belly of the unlifted duct dipped up to 1.3 mm below the tip (into the bed). Fixed by lifting every section so its lowest outer corner stays at least 0.6 mm above the tip (`z_min_above_tip`).
8. **Optuna.** An 8-trial tryout, then an overnight 60-trial, 3-objective study (`results/trials.csv`, `results/optuna_s1.db`, `results/overnight_report.md`): maximise first-layer speed (mean speed 0-1 mm above the bed, r 3-12 mm), uniformity (weakest/strongest quadrant) and heater-block clearance; hard limits clearance >= 3.0 mm, duct >= 0.5 mm above the tip, no clash with any other part. 15 Latin-hypercube trials then TPE. Top candidates re-run settled (0.06 s) and sliced.

## Where it is now: the five candidates
Settled 0.06 s OpenLB runs, isolated fan at 100 %. Speeds in m/s. Slice = Orca, ring plate flat, normal supports on the build plate only (`designs/split_duct_v0/results/SLICER_PROFILE.md`).

| name | what | first-layer | uniformity | clearance mm | Q L/s @ Pa | ring / tip8 / probe | support, time, g |
|---|---|---|---|---|---|---|---|
| d4 | baseline (s1 lifted) | 0.94 | 0.30 | 3.0 | 0.82 @ 61 | 2.61 / 3.71 / 4.11 | 3.1 %, 51 min, 12.4 |
| **d0** | best first-layer speed | **1.05** | 0.32 | 3.6 | 0.86 @ 59 | 2.57 / 3.96 / 4.21 | 2.4 %, 50 min, 12.3 |
| **d1** | best uniformity | 0.74 | **0.56** | 4.3 | 0.96 @ 54 | 2.24 / 2.92 / 3.72 | 3.0 %, 52 min, 12.6 |
| **d2** | most clearance | 0.75 | 0.54 | **6.1** | 1.00 @ 52 | 2.13 / 3.05 / 3.59 | 6.1 %, 52 min, 12.7 |
| d3 | runner-up, with a splitter | 0.98 | 0.28 | 3.9 | 0.81 @ 62 | 2.27 / 3.61 / 3.74 | 2.8 %, 51 min, 12.6 |


References on the same metrics (older quick runs, `results/metrics/`): Pro 0.30 / 0.11, semicircular alternative duct (semicircle shroud) 0.64 / 0.29, stock Hybrid 0.75 / 0.08 (first-layer / uniformity). The stock Hybrid is a dual-hotend design and is not the right comparison for a single V6; the Pro and semicircular alternative duct are.

Parameters of each candidate: `params/d?.json` (exit position, size, path lead-in/out, contraction start, splitter). Geometry: `geometry/d?_duct_only.stl` and `geometry/d?_base_plus_duct_PRINT.stl` (one printable part, watertight, one solid body). Renders: `results/images/` (part-only views, assembly views, flow vs Pro and semicircular alternative duct, plus the all-candidate streamline, section and bed-layer comparisons).

What the airflow looks like: the jet leaves the wide low mouth, runs along the bed toward the nozzle and splits around it, passing both sides and merging in front; it passes under the heater block at about 2-6 mm above the bed. d1/d2 have the broadest mouths (about 26 mm) and the most even sides; d0 is the most compact and fastest at the layer.

## What is and is not validated
- Validated: watertight single solid, fused to the base with real overlap; no clash with the V6, carriage, bearing traps or IR mount; whole duct at least 0.6 mm above the tip; clearance to the heater block 3.0-6.1 mm (Pro 0.9, stock Hybrid 4.5); Orca slices cleanly in the best orientation; the search is deterministic (the baseline trial reproduced exactly).
- Not validated: nothing has been printed or run on the printer; the fan curve is a generic listing; the first-layer band is the lowest two grid layers where the bed's no-slip layer lowers the speeds, so absolute speeds are low (use it for comparing designs); 0.5 mm grid and the raised viscosity are not checked against a finer mesh; no check of the duct against the heat-creep/thermal side (only distance); STL only, no STEP of the duct (the CadQuery solids are exported, the final combined solid is made with manifold3d).
- Known cosmetic issue: the ruled lofts leave faceted/ribbed surfaces; no fillets or smoothing yet.
- Known unknown: why the stock duct's inner cell seems to be a blind pocket yet shows a jet in the stock flow image (likely mesh-repair or voxelisation effects; only matters if we copy the stock layout again).

## Where it could go
1. **Split duct (the owner's next idea).** Two (or three) exits flanking the nozzle, like the Pro's converging arms with a V splitter, so the front side (-Y) stops being the weak side. Limits: stay well above the Pro's 0.9 mm clearance (we use at least 3.0 mm), nothing below the tip, nothing that touches the V6. The fin/splitter parameter exists but only as a vertical plate in the path; real splitting needs two exit branches and a way to divide the area.
2. **Even-ness on the front.** The weakest quadrant is -Y in all five. A wrap-around or an angled second exit would raise it; uniformity is already an objective.
3. **Smoothing and printability.** Fillets, constant-radius bends, fewer facets; score printability (support %, time) inside the search, not only after.
4. **Robustness of the numbers.** Run the best two or three designs with the fan curve at +-30 %, with a finer grid (0.35 mm) or a grid-convergence check, and with real air viscosity if the solver can do it; confirm the ranking holds.
5. **Deliverables.** STEP export for FreeCAD / CfdOF, a printable STL of the chosen candidate with a seam check, and an assembly drawing; the slot-travel interaction (the clamp allows 0-6 mm of height) was fixed at the stock lowest position here and is a free parameter.
6. **Search upgrades.** More parameters (wall, floor lip, exit angle, path shape), a longer run, and constraint handling for the clearance as a hard feasibility region so fewer trials are wasted (4 of 60 were rejected, the rest valid; about 6 were near-zero-airflow designs that jets missed the layer).

## How to reproduce / extend
All code is in `code/` (a snapshot) and lives in the repo as `duct/` (the live copy). Python venvs: `.venv-lbm` (trimesh, manifold3d, pymeshfix), `/home/claude/workspace/herome-analysis/.venv` (cadquery, shapely, matplotlib, vtk), `.venv-opt` (optuna, scipy). Heavy jobs are wrapped in `/home/claude/workspace/bin/guard` (memory/time/CPU limits; see the workspace CLAUDE.md).
- Build and evaluate one design: `duct/quick_stock.sh <name> 0,1,2,3 4` (params in `duct/params/<name>.json`; set `NO_SLICE=1` to skip Orca, `PHYS_T=0.06` for a settled run).
- Search: `duct/overnight_search.py <total> <chunk_minutes>`, then `duct/overnight_stage2.py`; status with `duct/overnight_status.py`. Background tasks die after 2 h in this environment, so the search runs in chunks.
- Renders: `duct/render_all.py d0 d1 ...`, `duct/render_airflow.py d0 d1 ...`, `sim/render_flow.py`.

## STEP files (added later)
`geometry/step/d0_duct_only.step`, `d1_duct_only.step`, `d2_duct_only.step`: the duct alone as a true B-rep (one valid solid each, volumes within 0.1 % of the mesh builds), in the assembly frame, same coordinates as the STEP files in `data/hybrid_v2`. Made by `code/export_step.py`. The fixed mount base is only available as a mesh (`geometry/mount_base_fixed_part.stl`); the printable one-piece version of each is `geometry/dN_base_plus_duct_PRINT.stl`.
