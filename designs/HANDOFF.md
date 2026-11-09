# Handoff: Hybrid duct (single V6), state of 2026-11-08

Worktree `worktrees/hybrid-fan-airflow-hybrid-v2`, branch `hybrid-v2-airflow` (local, nothing pushed). The running log of everything up to now is `designs/HANDOFF_HISTORY.md`; this file is the current state and the plan.

## 1. Where we are
A parametric single-exit duct for the one-V6 Hybrid head, fused to the fixed mount base, evaluated with OpenLB (flat bed and a 45 degree cone under the nozzle), with print-frame overhang checks. The groundwork for the split (two-arm) duct is done and tested; the **single-duct full search is the next step**, then the split duct.

| area | state |
|---|---|
| builder (`duct/base_v2_cq.py`) | legacy path frozen (reproduces d0 exactly); bezier3d path layer fold-free (lift in the curve, yaw-limited frames, arc-length stations); sections: rect / superellipse, roofs (experimental, off), flange slab / ears (footprint flange), gusset (experimental, not recommended), exit placement solved from a clearance target |
| mesh | direct ruled-loft mesher (`duct/geom/mesher.py`, `triangle` for caps), exact meshes, no OpenCascade in the loop (about 0.7 s); CadQuery only for STEP / smooth lofts |
| pipeline (`duct/quick_v2.sh`) | spec check -> mesh -> boolean + invariants -> fit/clearance -> print-frame overhang -> fluid STL -> OpenLB -> metrics -> score -> manifest; one directory per design `duct/out/d/<design id>/`; every stage writes `stage_<name>.json`; results carry the design id and a mismatch is refused |
| metrics / score | cooling power (speed^0.6), 8-sector uniformity, hot-end wash (nozzle, heat break, block, heat sink), aim and ring metrics, front coverage; `net_score` = cooling power - 0.5 x hot-end shell air |
| search (`duct/search_v2.py`, `search_space.py`) | rewritten: rejects recorded as infeasible, seed per chunk and worker, normalised constraints, Optuna 5 `set_constraint`, warm start with the 4 known fold-free designs, two parallel workers; geometry stage run once (200 trials); **the first full-stage batch ran on 2026-11-08 (study `full_cone`)**; a 5-trial smoke run of the full-stage path with the solver switched off passed (4 warm-start designs ran spec -> mesh -> boolean -> fit -> overhang -> fluid build, then stopped where the solver starts; a random design was rejected with reason WALL) |
| tests | `tests/run_all.sh` (no sims, a couple of minutes); past bugs are kept as regression and mutation tests (`tests/README.md`) |
| owner decision (2026-11-08) | **option B**: passage overhang under 30 degrees is the 3rd search objective (with net score and uniformity), hard cap 350 mm2 (`PASSAGE30_CAP`); outside overhang and duct volume are reported only |

## 2. Reference results (single duct, settled 0.06 s; `designs/split_duct_v0/reports/REFOLD_BATCH.md`)
| design | net flat / cone | cooling power flat / cone | hot-end wash | uniformity8 | Q L/s | passage30 mm2 |
|---|---|---|---|---|---|---|
| legacy d0 | 0.97 / 0.96 | 1.148 / 1.127 | 0.24 / 0.26 | 0.14 / 0.11 | 0.87 | 245 |
| control (bezier3d, 3.6 mm clearance) | 0.81 / 0.74 | 1.04 / 0.96 | 0.38 / 0.50 | 0.19 / 0.14 | 0.85 | 225 |
| a10t (10 deg, 4.5 mm mouth) | 1.01 / 0.96 | 1.17 / 1.11 | 0.20 / 0.24 | 0.21 / 0.14 | 0.73 | 280 |
| c15 (15 deg, 4.5 mm mouth) | 1.05 / 1.01 | 1.18 / 1.14 | 0.16 / 0.19 | 0.18 / 0.14 | 0.73 | 269 |
| c20x (20 deg, 3.5 mm mouth) | 1.02 / 1.18 | 1.13 / 1.26 | 0.13 / 0.09 | 0.11 / 0.14 | 0.65 (guard 0.6) | 306 |
Aim down and a thin mouth clearly help (single jet instead of a split one with a branch up the heater block). The **front (-Y) sectors stay weak** in every design (weakest three adjacent sectors carry 0.63-0.83 of the mean): that is the job of the split duct. 0.036 s screening ranks these designs exactly like 0.06 s (`FIDELITY_CHECK.md`); near-ties (net within 0.02) must be re-run at 0.06 s.

## 3. Next steps, in order
**N1. Full search: first batch done (2026-11-08, `reports/FULL_SEARCH_V1.md`).** 55 trials, 30 simulated; nothing clearly beats the c20x reference. More of the same space mostly adds similar designs. Before another run, change the space: drop the roof parameters (13 of 14 roof trials were rejected before the solver) and widen the aim range above 30 degrees. How to run: `duct/run_search.sh <total_trials> [chunk_minutes]` as a Bash background task (never a trailing `&`), TOTAL counts all trials, chunks of at most 100 minutes continue the same study; watch `duct/out/search_v2.log`; `touch duct/out/STOP` ends a chunk. Check progress through the log and the study database, **not `ps`** (it does not show these processes here), and never mark a trial failed without confirming its workers are gone. Ask the owner before starting a new run (credits).

**N2. Analyse the front (done for the first batch, `reports/FULL_SEARCH_V1.md`; reruns and mount height in `reports/MOUNT_HEIGHT_AND_RERUNS.md`: trial 35 is the single-duct reference, the lowest slot position is best).** From the Optuna study: Pareto front (net, uniformity8, passage30), feasible only; look at which parameters the front shares (aim, mouth height, clearance target, flange), Q against the 0.6 L/s guard, and duct volume. Re-run the front's near-ties at 0.06 s (`PHYS_T=0.06 SCENARIO=cone duct/quick_v2.sh <name>`; add flat). Write `reports/FULL_SEARCH.md`, update this handoff.

**N3. Print a passage coupon** (teardrop and flat roofs, 10 and 15 mm spans, 0.25 mm layers; `SLICER_PROFILE.md`). It decides where on the passage-overhang axis a real design may sit (the 350 cap and the objective are placeholders until then), and whether roofs (gable/teardrop, built but experimental) are worth revisiting. Also confirm flow and pressure advance for the filament.

**N4. Split duct (the reason for all of this).** Prerequisites are done (invariants, fold predictor, path layer, exact-mesh hand-off, footprint flange, spec/ids/manifests, ring and front-coverage metrics, placement solver, tests). Remaining, from `DESIGN_REVIEW_opus.md` section F:
1. Spec for N branches: trunk from the fan outlet to the nozzle's centre plane (x = 0) then two arms **mirrored at the spec level** (mirror control points and exit, then build; never mirror a solid: that gives inverted meshes, the failure class of this project), symmetric by default with a flag; per-arm exit position, aim, width, height.
2. Clearance and placement **per arm** (the heater block spans x -7.9..15.1 mm, so the +x arm limits a symmetric pair); `clearance_to_block` already measures the whole duct, extend to per-arm exits.
3. Frames for arms that point at the bed: `_frames3d` raises on a vertical tangent; use a rotation-minimising frame with a roof reference (print-up projected); decide the roof rule per arm from the frame, not "always -u".
4. Booleans: `air = trunk U armA U armB`, `outer` likewise, `duct = outer - air`; invariants: arm air solids do not intersect beyond the split (< 0.1 mm3), splitter >= 1.2 mm thick (1.5 mm nominal, pointed leading edge), duct is ONE component (`build_stock_like.save` keeps the largest component: a detached arm would be dropped silently; fix first).
5. Metrics: per-arm flow split (each 35-65 % of Q), total exit area guard (sum of both mouths), aim plane replaced by the ring metrics (already in `post_v2`), uniformity8 / hot-end metrics reviewed for two jets. First test: split-d0 (trunk to x = 0, two half-width side-by-side mouths) must be fold-free, one solid, within a few percent of the single duct's air volume.
6. Print orientation stays ring-plate flat (print-up has zero x component, so the x = 0 plane is a symmetry plane of the print; a splitter wall in it is vertical in print).
7. A search for the split duct, reusing `search_v2.py` / `score_v2.py` with the options chosen in N3.

**N5. Smaller open items.** Stage JSON for the sim scripts beyond `post_v2`; arc-length stations for legacy designs (frozen on purpose); the legacy w55 fold (-0.45 mm) is known and flagged; the 45 degree gusset is built but not recommended (`FLANGE_AUDIT.md`); `constraints_func` is gone, but Optuna's own API will keep moving (Rustuna was assessed: not now).

## 4. How to run things (cheat sheet)
- Interpreters: `.venv-lbm` (mesh, boolean, score, spec, tests; extra packages in `duct/requirements-lbm.txt`), `/home/claude/workspace/herome-analysis/.venv` (CadQuery, shapely, matplotlib), `.venv-opt` (Optuna). Always `python -I`.
- Heavy jobs under `/home/claude/workspace/bin/guard` (memory/time watchdog; 7.9 GB RAM, 4 cores). Solver runs: at most two at a time on separate core pairs. Long jobs: Bash `run_in_background`, never `( cmd & )`.
- Tests: `tests/run_all.sh` (all) or `--fast`. The sampling tests use pinned seeds (`tests/helpers.py`); if a path/section change flips one, re-run the fold census.
- One design, geometry only: `NO_SIM=1 SCENARIO=cone duct/quick_v2.sh <name> 0,1 2`; up to the fluid build without the solver: `STOP_BEFORE_SOLVER=1`; a settled sim: `SCENARIO=flat|cone PHYS_T=0.06 duct/quick_v2.sh <name> <cores> 2` (flat on cores 2,3 and cone on 0,1 side by side, starting the second 60 s later so they do not rebuild the same directory at once). Settled batches: `duct/run_refold_sims.sh`, `duct/run_screen_check.sh` are the templates.
- **Artifact layout (2026-11-08).** Everything of a design is under `duct/out/d/<design id>/`; each simulation run has its own directory `sim/<scenario>_<fidelity>/` (for example `cone12_t036`; flat is `flat_t036`; fidelity = PHYS_T in thousandths) with the grid, `res.metrics_v2.json`, pictures, logs and `run.json` (what each file is). The fluid-domain STLs and the VTK dumps are scratch inside it and are deleted by `quick_v2.sh` once the metrics exist (`KEEP_SCRATCH=1` keeps them); two fidelities of one design no longer overwrite each other. `duct/artifacts.py`: `list`, `verify`, `gc [--apply] [--regenerable]` (dry run by default; only files classified scratch/regenerable), `prune <name>`, `migrate`. Old runs of the current reference designs were migrated (t036); runs of older specs stay in `runs/` as unattached. Slices of a design (OrcaSlicer, `orca/slice.py --design <name>`) go in `slice/<label>/` of the same directory; reference and frozen parts stay in `orca/out/`. Frozen d0 to d4 keep the flat `runs/` files.
- Design directory of a name: `.venv-lbm/bin/python -I duct/geom/paths.py <name>`. Score: `duct/score_v2.py <name> flat|cone`; manifest: `duct/manifest.py`.
- Specs: `duct/params/*.json` validated by `duct/geom/spec.py` (unknown keys, name == file name, invalid combinations); parameter reference `designs/split_duct_v0/BASE_V2_PARAMS.md`; which code is live or frozen: `duct/LEGACY.md`.

## 5. Lessons the next person needs (each cost real time)
- **The duct was silently missing from the CFD geometry three times** (STL round trip, repair keeping a fragment, a doubled path). Defences now: exact `*_mesh.npz` hand-off, duct-volume guard in `quick_v2.sh`, duct-in-solver-grid check and unloaded-fan flag in `post_v2` (Q > 1.3 L/s or dP < 30 Pa = INVALID), design-id stamps (`STALE_RESULT`). 30 of 56 trials of the old 60-trial search were invalid (`designs/single_exit_v1/results/TRIALS_VALIDITY.md`).
- **bezier3d lofts used to fold** (about 280 mm3 inverted at the flange) and no standard check sees it: `geom/invariants.py` fold predictor and even-odd-vs-signed volume do. Results computed before the fix are stamped stale or marked in the old write-ups' errata.
- **The tip-clearance lift raises the WHOLE path, ends included** (`_frames3d`): a design that needs 1.5 mm of lift gets its mouth 1.5 mm higher than `exit.z_center` says and its flange end 1.5 mm higher than the base footprint. Trial 35 needed it because its floor bows down (centre-line sweep with the narrowing about the centre); the lift also hid a 0.13 mm BELOW_PLATE overrun of the flange edge. So `exit_z_bottom` (1.7 to 3.0) is not the real mouth height of lifted designs, and any change of the lift moves the mouth. `path.floor_blend` removes the cause for the floor; see `reports/FLOOR_BLEND.md`. Trial 35 also sits on the fold boundary (a 0.7 mm higher exit folds it).
- The 2D wall check is optimistic: true 3D wall (`wall_report`) of d0 is 0.38 mm min (legacy shear). Enforced for bezier3d (p1 >= 0.8, min >= 0.5).
- Outside-overhang area depends on triangulation (d0: 375.7 CadQuery tessellation, 397.0 direct mesher; passage areas identical): compare designs only within the same pipeline.
- Print-frame facts: print-up = (0, -0.906, 0.423); all outside overhang is the underside of the floor where the duct bends up off the plate; a duct vertex more than 0.06 mm under the base plate is rejected (BELOW_PLATE).
- Sim facts: solver time at 0.036 s is 7.3 min flat / 9.0 min cone (2 cores), 0.06 s is 11.5 / 14.3 min; outputs are huge, delete `tmp/vtkData` after post-processing.
- Quick-and-dirty `sed` edits to long one-line Python have broken things twice (a comment swallowing the rest of a line, a dropped assignment): re-run the tests after every edit.

## 6. Open questions for the owner
1. Passage overhang: after the full search, which point of the front is acceptable until a coupon is printed (the cap of 350 mm2 is a placeholder)?
2. Smallest acceptable exit area and mouth height (c20x: 58 mm2, 3.5 mm, Q 0.65 L/s against the 0.6 guard): is the 0.6 L/s floor right for this fan at the real operating point?
3. The nozzle-wash weight (0.5) in `net_score`, and whether heat-sink air should count as strongly as nozzle air.
4. Which filament (heat creep near the heater block is the main risk of anything that wraps).
5. Keep-out volumes not yet known (wiring, probe, filament sensor).

## 7. Documents
- **Write-ups:** `designs/INDEX.md` (generated from the front-matter of `designs/split_duct_v0/reports/*.md`: status, date, designs, superseded-by; rebuild with `python -I duct/docs_index.py write`, check with `... verify`). Start with `REFOLD_BATCH.md` (the single-duct reference) and `DESIGN_REVIEW_opus.md` (the split-duct readiness list).
- **Reference:** `designs/split_duct_v0/BASE_V2_PARAMS.md` (parameters, checks, hard limits, search space), `designs/split_duct_v0/DESIGN.md` (the original plan R1-R6 with a status table; the body is not updated line by line), `duct/LEGACY.md` (live / frozen / retired code), `tests/README.md`, `orca/README.md`, `openlb_case/README.md`.
- **History and archives:** `designs/HANDOFF_HISTORY.md` (dated log, including the clean-ups), `designs/single_exit_v1/` and `designs/split_duct_v0/PARENT_SUMMARY.md` (frozen snapshot of the first family), `archive/ARCHIVE.md` (earlier phases of the project).
- **Where each kind of fact lives:** rules and commands in `CLAUDE.md`; setup in `README.md`; state, plan and lessons here; numbers (test counts, trial counts, timings) only in dated reports or in the tools that produce them, never in these guides.
