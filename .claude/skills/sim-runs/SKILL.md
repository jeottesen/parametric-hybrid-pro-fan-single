---
name: sim-runs
description: Use before starting, reading or comparing a simulation or search run: solver precision (double or float), FAN_MODEL, building solver binaries, where results and binaries live, or when a result looks stale or refuses to rerun.
---

# Running sims

## Ask first
A sim or search needs the owner's OK because it takes hours and costs credits; an approved plan counts (the rule is in CLAUDE.md). Heavy-job limits and the run gate: `/etc/claude-code/CLAUDE.md` and `/home/claude/workspace/CLAUDE.md`. Use `cpu:run` and `gpu:run`; they apply the limits.

## Precision
- The solver runs in **double** by default, because in float the per-sector results scatter up to 15 % between CPU and GPU, while in double they agree. `SOLVER_PRECISION=float` is the opt-in (`OLB_LATTICE=float` builds float).
- `cpu:build` and `gpu:build` record the precision they built; `cpu:run` and `gpu:run` refuse a binary of another precision.
- Results record `run.precision`. One without it comes from an older build and is stale: a new run will not overwrite it without `FORCE_RERUN=1`. Do not reason about old float results; regenerate them. (Double became the default on 2026-11-14.)

## Fan model
`sim/blower.py` holds the fan models; `FAN_MODEL` 2 is the default. Results from before 2026-11-10 are model 1 and need `FAN_MODEL=1` to be read. Never compare numbers across models.

## Where things live
- Results go to the artifact root (`mise run artifacts`: `<git dir>/artifacts`, shared by every worktree; `ARTIFACT_ROOT` overrides it, tests use their own). Never commit them and never create results folders in the tree. Base grids are rebuilt there from `data/` when missing.
- Compiled solver binaries are shared the same way: `<artifact root>/bin/<hash>/`, keyed by case sources, image and precision. `cpu:build` and `gpu:build` copy a finished one in seconds instead of compiling in each worktree.
- A result belongs to one `design_id` (see `builder`); never mix designs or builds.
