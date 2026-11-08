# Split duct: working documents

Status and plan: `../HANDOFF.md`. This folder holds the documents of the effort (the code lives in `../../duct`, tests in `../../tests`):
- `DESIGN.md` - the plan (R1-R6) with a status table at the top; `BASE_V2_PARAMS.md` - parameters and checks of the current builder (`duct/base_v2_cq.py`).
- `reports/` - the write-ups, each with front-matter (status current / reference / historical / erratum, date, designs, data, supersedes); the table is `../INDEX.md`. `images/` - pictures named in the reports; `evidence/` - raw data they cite (search databases and logs, 0.06 s metrics backup, overhang JSON, orientation renders, slope test STLs). Current single-duct reference: `REFOLD_BATCH.md`; screening fidelity: `FIDELITY_CHECK.md`; why passage overhang is an objective: `GEOMETRY_SEARCH_V2.md`; flange and plastic: `FLANGE_AUDIT.md`; architecture review and the split-duct readiness list: `DESIGN_REVIEW_opus.md`. Older batches carry a "historical" banner.
- `PARENT_SUMMARY.md` - copy of the single-exit archive summary (same banner as `../single_exit_v1/SUMMARY.md`).

(The old untracked code snapshot that used to be in `duct/` here was removed on 2026-11-08; the live code is `../../duct`.) The symlinks (`data`, `sim`, `orca`, `openlb_case`, `runs`, `.venv-*`) point to the shared repo directories. Per-run simulation outputs are not here: they live with their design in `duct/out/d/<design id>/sim/` (`duct/artifacts.py`).

## Hard limits (enforced by the pipeline)
Heater-block clearance >= 3.0 mm (BigBox Pro stock 0.9 mm), whole duct >= 0.5 mm above the nozzle tip, no clash with any part other than the base, one watertight solid fused to the base with a real bond, no duct vertex under the base plate in the print frame, no folded loft, true 3D wall p1 >= 0.8 mm (bezier3d).

## Run
```
cd ../..                                              # repo root
NO_SIM=1 SCENARIO=cone duct/quick_v2.sh <name> 0,1 2   # geometry stages for duct/params/<name>.json
tests/run_all.sh                                       # 88 tests, about 70-90 s
```
Heavy jobs run under `/home/claude/workspace/bin/guard`; long jobs with the Bash tool's `run_in_background`.
