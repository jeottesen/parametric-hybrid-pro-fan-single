# designs/

**Start with `HANDOFF.md`** (current state, next steps, how to run, lessons); `HANDOFF_HISTORY.md` is the running log up to 2026-11-08.

- `single_exit_v1/` - archive of the single-exit low duct family: candidates d0-d4, the old 60-trial search, renders. A frozen snapshot of 2026-11-04. Its d0-d4 results are valid; 30 of the 56 completed trials of the old search ran without the duct in the CFD geometry (`single_exit_v1/results/TRIALS_VALIDITY.md`).
- `split_duct_v0/` - the working documents of the split-duct effort: `DESIGN.md` (the plan, R1-R6, with a status table), `BASE_V2_PARAMS.md` (parameter and check reference of the current builder), `results/` (every batch write-up; start with `REFOLD_BATCH.md`, the current single-duct reference).

All live code is in `../duct`, `../sim`, `../openlb_case`, `../tests`; `duct/LEGACY.md` says which is live, frozen or retired. The folder `split_duct_v0/duct/` is an untracked snapshot of 2026-11-04 (old builders and params): do not run it.
Everything here is committed on branch `hybrid-v2-airflow` of the local repo (no remote).
