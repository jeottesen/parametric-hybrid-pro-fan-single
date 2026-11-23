# Sim-trust runs (v1-draft-horses, issue #29, Phase 2 round 2)

The v0 simulation was reviewed on #29 (findings 7072908111, corrected in 7075731553). This page lists the 28 runs that test the points the review could not settle from stored runs. Each run says what it changes, how to start it, where its result lands, how long it should take and which result would change how far the simulation is trusted. Sir Reynolds Navier-Stoats prepared the list; the supervisor starts every run through the workspace run gate, one GPU run at a time.

The words are in [GLOSSARY.md](../../GLOSSARY.md). The baselines are the 11 stored Phase 0 reruns (cone, 0.06 s, GPU, double, 0.5 mm, fan model 2, GrabCAD hot end), listed in `<artifact root>/v1-draft-horses/v0-reference/summary.json`.

## What is on this branch

| path | what | real sim touched? |
|---|---|---|
| `tools/sim_trust/run.sh` | starts one run by its id (`--list` lists them): prepare, the solver with the run's settings, post | no: calls `duct/pipeline.py prepare` and `post` and `mise-tasks/gpu/run` unchanged |
| `openlb_case/trust_kbc_gpu/` | a copy of `stock_fan.cpp` whose only change is the bulk collision: KBC with Guo forcing in place of Smagorinsky-BGK (R1) | no: a copy |
| `openlb_case/trust_f32_gpu/` | a symlink to the unchanged `stock_fan.cpp`, built in float next to the double binary (R2) | no: the same source, another build folder |
| `duct/params/st_px_a15.json`, `st_px_a17p5`, `st_px_a20`, `st_px_a22p5` | new R7 specs: aim point held, angle changed | no: new files; no v0 spec is edited |

Every run writes to its own artifact root, `<artifact root>/v1-draft-horses/sim-trust/<run id>/`, so runs of the same design with different settings never share a run directory, and no v0 result is touched. The result of a run is `<that root>/d/<design id>/sim/cone12_f2_gpu_t060/res.metrics_v2.json`, with the solver log in `solver/run.log` next to it. A run root holds about 50 MB.

## Builds (the supervisor's job, before the runs)

In the worktree `worktrees/hybrid-fan-airflow-v1-draft-horses-sim-trust`. `mise run doctor --fix` has been run there (the CPU binaries came from the shared store); the GPU binaries have not been built in this worktree.

| build | command | needed by | expected |
|---|---|---|---|
| the real case, double | `mise run gpu:build stock_fan_gpu` | R1 nu75, R3, R4, R5, R7 | copied from the shared store in seconds (same sources as the base worktree's) |
| the real case, float | `OLB_LATTICE=float mise run gpu:build trust_f32_gpu` | R2 | about 5 min compile (store key differs from double) |
| the KBC copy, double | `mise run gpu:build trust_kbc_gpu` | R1 kbc | about 5 min compile. **Not compiled yet:** it uses `collision::KBC` with `forcing::Guo<momenta::Forced>`, a combination the OpenLB 1.9 source allows (KBC is `any_platform` and has `OMEGA`, which Guo requires) but no example uses. If it fails to compile, R1 kbc is blocked and the error goes back to me. |

## Running one

```
cd /home/claude/workspace/worktrees/hybrid-fan-airflow-v1-draft-horses-sim-trust
tools/sim_trust/run.sh <run id>
```

Run it with the host's `python3` on the path, like `duct/pipeline.py`, since the solver step needs podman. It holds the GPU and cores 2,3 (`CORES`); the solver time limit is 3,300 s (`SOLVER_TIME`). It stops before anything starts if the case's binary is missing. A solver that goes unstable stops at the next status line with "NaN - stopping" (exit 2), so a failed KBC or low-viscosity run costs minutes, not the whole limit.

The fixed settings of every run are the Phase 0 reruns': cone, 0.06 s, GPU, 0.5 mm, fan model 2, `FAN_EXP=2`, the default dumps. The table gives what each run changes; "as stored" means the stored rerun's value (`stock_fan_gpu`, ν 3e-4 m²/s, double, `LATTICE_U` 0.06, fan curve 1.65 L/s and 82 Pa, no shift).

## The runs

Times are wall time per run, including prepare (about 1 min with a fresh root) and post (about 1.5 min). The Phase 0 reruns took 8.3 min each (`.jobs/jobs.jsonl`), of which the solver was 6 min (double, 54 MLUPS). The KBC and float times are estimates.

### R1: viscosity and collision model (6 runs, about 70 min)

Question: does the 20 × air viscosity change the ranking? Three designs, each at two settings; the third setting, 3e-4 with BGK, is the stored rerun.

| id | design | changes | expected time |
|---|---|---|---|
| `r1-ref-kbc` | v2_fs_t35_fl05 (reference, aim 20.3) | `trust_kbc_gpu`, ν 1.5e-5 (real air) | 12 to 15 min (KBC costs more per cell than BGK; estimate) |
| `r1-aim10-kbc` | m_aim_10 | same | 12 to 15 min |
| `r1-n10-kbc` | m_n_10 | same | 12 to 15 min |
| `r1-ref-nu75` | v2_fs_t35_fl05 | ν 7.5e-5 (5 × air), the real BGK case | 8.5 min |
| `r1-aim10-nu75` | m_aim_10 | same | 8.5 min |
| `r1-n10-nu75` | m_n_10 | same | 8.5 min |

- **Trust goes up** if the order of the three nets (aim 10 < reference < n 10 today: 1.015, 1.230, 1.269) and of their top-disc and lower-flank band values (the band split of 7075731553, script `<artifact root>/v1-draft-horses/phase2-sim/band_split.py`) holds at 5 × air and at real air, and the exit profile's peak over mean falls toward about 1.2 (turbulent) at real air.
- **Trust goes down** (screening at 3e-4 would then need the KBC case) if any pair swaps order or a gap changes by more than 5 points.
- **Possible failure:** at real air with `LATTICE_U` 0.06 the jet's lattice Mach number is about 0.38, and KBC is not guaranteed stable there. If a KBC run stops on NaN, the fallback is ν 3e-5 (edit the id's line in `run.sh`, a one-word change), not a different collision model. The ν 7.5e-5 BGK runs sit at tau 0.509, which may also stop on NaN; that would itself show that BGK cannot go much below 20 × air at 0.5 mm.

**R1 fallback (added 2026-11-23): `r1-ref-kbc30`, `r1-aim10-kbc30`, `r1-n10-kbc30`, KBC at ν 3e-5 (2 × air), about 8.5 min each.** All three KBC runs at real air (1.5e-5) went NaN abruptly, between steps 2,100 and 2,700. They were stable before that, with a peak lattice speed of 0.26 (the 5 × air BGK runs reach 0.24 and stay stable). Abrupt growth at tau 0.5018 points at the boundaries (Bouzidi walls, interpolated pressure faces), which KBC does not stabilise, rather than at the bulk collision or the Mach number. 3e-5 gives tau 0.5036. If these also go NaN, KBC is blocked at 0.5 mm without changing the boundary treatment (more than a parameter), and R1 reports the 5 × air BGK result as the viscosity answer.

### R2: float against double (3 runs, about 15 min)

Question: is GPU float good enough to screen with, saving about 3 × in solver time? The stored double reruns are the baseline.

| id | design | changes | expected time |
|---|---|---|---|
| `r2-ref-f32` | v2_fs_t35_fl05 | `trust_f32_gpu`, float | about 4.5 min |
| `r2-n2p5-f32` | m_n_2p5 | same | about 4.5 min |
| `r2-aim30-f32` | mo_aim_30 (offset exterior) | same | about 4.5 min |

- **Trust in float goes up** if net, cooling power, duct flow and fan flow agree within 1 % of double and the three keep their order. Float then becomes the screening setting, and double stays for confirmation.
- **Float stays out** if any total differs by more than 2 %, or if a run fails the mass balance, as v0's one float run did (the no-walls fl05, cause never found).

### R2b: float lattice, geometry read in double (3 runs, about 13 min; added 2026-11-23)

R2 showed float is not usable as built: the reference lost 73,045 fluid cells and 40 % of its duct flow, because the STL reader runs in the lattice's precision. The aim 30 run, whose geometry came through intact, agreed with double within 1 % (#29, 7095471063). R2b keeps the float lattice and reads the STL in double, for both the cell classification and the Bouzidi wall distances (`openlb_case/trust_f32dg_gpu`, one change against `stock_fan.cpp`). Build: `OLB_LATTICE=float mise run gpu:build trust_f32dg_gpu`.

| id | design | changes | expected time |
|---|---|---|---|
| `r2b-ref-f32dg` | v2_fs_t35_fl05 | `trust_f32dg_gpu`, float lattice, STL in double | about 4.5 min |
| `r2b-n2p5-f32dg` | m_n_2p5 | same | about 4.5 min |
| `r2b-aim30-f32dg` | mo_aim_30 (offset exterior) | same | about 4.5 min |

- **First check:** the solver's fluid-cell count (material 1 in `solver/run.log`) must equal the double run's (reference 2,973,087; n 2.5 2,973,581). Otherwise the fix did not take.
- **Float is accepted for screening** if, with that check passed, net, cooling power, duct and fan flow are within 1 % of double and the order of the three holds.

### R3: lower lattice speed (1 run, about 14 min)

| id | design | changes | expected time |
|---|---|---|---|
| `r3-ref-lu03` | v2_fs_t35_fl05 | `LATTICE_U` 0.03 (jet lattice Mach about 0.19 instead of 0.38; twice the steps) | about 14 min |

- **Trust goes up** if net and cooling power move by under 2 %: the Mach number is then not distorting the score.
- **Trust goes down** if they move by more than 5 %. Confirmation runs would then use 0.03, and the screening ranking would need a check at 0.03.

### R4: fan curve ±30 % (4 runs, about 34 min)

Question: does the mouth-area gain (n 10 over the reference) survive a weaker or stronger fan? The whole curve is scaled: Qmax and Pmax by 0.7 or 1.3.

| id | design | changes | expected time |
|---|---|---|---|
| `r4-ref-fan70` | v2_fs_t35_fl05 | fan 1.155 L/s, 57.4 Pa | 8.5 min |
| `r4-ref-fan130` | v2_fs_t35_fl05 | fan 2.145 L/s, 106.6 Pa | 8.5 min |
| `r4-n10-fan70` | m_n_10 | fan 1.155 L/s, 57.4 Pa | 8.5 min |
| `r4-n10-fan130` | m_n_10 | fan 2.145 L/s, 106.6 Pa | 8.5 min |

- **Trust goes up** if n 10 stays ahead of the reference by a similar margin at both ends (+3.2 % net today), so the area finding does not depend on the guessed fan curve.
- **Trust goes down** if the margin changes sign or more than doubles. The fan curve then has to be measured or sourced before area is searched.
- These runs do not fix the fan meter, which reads high (about 1.44 × for these ducts, 7075731553). They test the sensitivity to the curve, not the curve itself.

### R5: repeat spread (2 runs, about 17 min)

Question: how much does a result move when the same geometry sits differently on the grid? This sets the noise floor for "different" (5 % in the review, unmeasured).

| id | design | changes | expected time |
|---|---|---|---|
| `r5-ref-sh125` | v2_fs_t35_fl05 | grid origin moved +0.125 mm on x, y and z (a quarter cell) | 8.5 min |
| `r5-ref-sh250` | v2_fs_t35_fl05 | grid origin moved +0.25 mm (half a cell) | 8.5 min |

- **How it is done:** after prepare, `run.sh` moves the origin in `fluid/geom_stl.txt`. The STL stays, so the geometry moves against the cells. Post-processing still assumes the stored base grid's cell positions, so its sampling points sit up to the shift away from the solver's cells, as with any other grid placement.
- **Possible flag:** the duct-in-grid check (`DUCT_NOT_IN_GRID`) may report the shifted duct. The metrics are still written; read the flag as expected, not as a broken run.
- **Use:** the spread of net, front coverage and the sectors across the stored run and these two is the noise floor. If net moves by under 2 %, the review's 5 % floor is conservative. If it moves by more than 5 %, single runs cannot separate designs closer than that, and every decision run needs a repeat.

### R5b: only the mouth moved by a sub-cell step (2 runs, about 17 min; added 2026-11-23)

R5 moved the whole scene against the grid: band cooling power moved by −13 % and +10 % (#29, 7090801727). In a design comparison the hot end, cone and blower stay where they are on the grid and only the duct changes, so R5 measures the noise of absolute numbers, not the noise between designs. R5b measures the latter: the reference with only its mouth moved along y, aim held, on the unchanged scene and grid.

| id | spec | changes | expected time |
|---|---|---|---|
| `r5b-ref-ey125` | st_ref_ey125 | `exit.y` +0.125 mm (a quarter cell) | 8.5 min |
| `r5b-ref-ey250` | st_ref_ey250 | `exit.y` +0.25 mm (half a cell) | 8.5 min |

- No grid shift, so the standard post-processing reads these runs correctly.
- **Use:** a real 0.125 to 0.25 mm move of the mouth should change the score by about 0.2 to 0.4 % (v0: about 1.5 % per mm of distance). Anything beyond about 1 % is grid noise between designs, and it is the floor below which the search cannot rank designs. If it is over 5 %, every search ranking at 0.5 mm needs repeats or a finer grid near the mouth.

### R7: aim point held, angle changed (4 runs, about 34 min)

Question: at a fixed aim point, does a steeper jet cool the newest layer (the cone's top disc) better or worse? v0's aim series held the mouth and turned the aim, so the aim point moved; the review rejected that series as an answer (7075708425, must fix 1).

The new specs hold the aim point (PX) 1.25 mm under the tip and the distance from the mouth centre to PX at 15.77 mm (the reference's own mouth-to-aim-point distance), and swing the mouth on that circle. Only the angle changes. All four use the offset exterior and `path.lead_out` 6.0 (6.52 in the reference), so one exterior and one path setting serve the whole series.

| id | spec | aim | mouth y / z above tip (mm) | lowest point above tip | design id | expected time |
|---|---|---|---|---|---|---|
| `r7-a15` | st_px_a15 | 15 | 15.23 / 2.83 | −0.19 mm (sim only) | f46fa7b8b08d | 8.5 min |
| `r7-a17p5` | st_px_a17p5 | 17.5 | 15.04 / 3.49 | 0.51 mm (sim only) | 286a884d2187 | 8.5 min |
| `r7-a20` | st_px_a20 | 20 | 14.82 / 4.14 | 1.21 mm | f8ddcb83f57c | 8.5 min |
| `r7-a22p5` | st_px_a22p5 | 22.5 | 14.57 / 4.79 | 1.90 mm | ed8a2728f61e | 8.5 min |

- **Why only 15 to 22.5 degrees, not 15 to 30.** The v0 builder cannot go further with the aim point held. All four specs were checked geometry-only (check, mesh, fit and fluid domain; scratch root `<artifact root>/v1-draft-horses/sim-trust/geomcheck/`):
  - Above about 22.5 degrees the mouth sits high enough (5.4 mm at 25 degrees) that the outer loft folds near the entry (stations 2 to 4), with any `lead_out` from 4 to 9 or `lead_in` 7 or 15.
  - Below 20 degrees the mouth sits low enough that the duct's lowest point falls under the 0.9 mm tip limit; a thinner floor wall is refused under 1.2 mm.
  - A longer mouth-to-aim-point distance (19.25 mm) lets 15 degrees clear the tip but thins the walls (`WALL_THIN`) and folds every steeper angle.
- **How the low runs pass:** 15 and 17.5 degrees run with `TIP_MIN_MM=-0.5` (the `LOWTIP` flag in `run.sh`). They are simulation-only shapes, not printable as they are. The cone's top is 0.3 mm under the tip, under the nozzle, 15 mm from the mouth, so the low duct does not touch it.
- **Reading the result:** compare the band split (top disc, upper and lower flank, `band_split.py`), front coverage and hot-end wash across the four. A top-disc trend larger than the R5 noise floor answers the question for this range. A full 15 to 30 degree answer needs the v1 builder (track A), whose sections are centred on the path.

## Total

| group | runs | expected minutes |
|---|---|---|
| R1 viscosity and collision | 6 | 62 to 71 |
| R2 float against double | 3 | about 14 |
| R2b float, geometry in double | 3 | about 13 |
| R3 lattice speed | 1 | about 14 |
| R4 fan curve | 4 | about 34 |
| R5 repeat spread | 2 | about 17 |
| R5b mouth moved only | 2 | about 17 |
| R7 aim point held | 4 | about 34 |
| **all** | **25** | **about 205 to 215 (about 3.5 GPU hours), plus about 15 min of builds** |

Disk: about 25 × 50 MB = 1.25 GB under `<artifact root>/v1-draft-horses/sim-trust/`.

Suggested order (cheap and informative first): the builds, then R2 (if float holds, nothing else changes, but it is the cheapest check), R5, R3, R7, R4, R1 nu75, R1 kbc last (the most likely to fail).

After the runs, I compare each against its baseline with `openlb_case/gpu/compare_metrics.py <stored> <new>` and the band split, and post the results on #29.
