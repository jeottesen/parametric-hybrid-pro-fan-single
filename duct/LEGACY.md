# Which duct code is live, which is frozen (2026-11-08)

**Live (change these):** `base_v2_cq.py` (builder), `geom/` (`spec.py` validation + design id, `invariants.py` stage checks), `build_stock_like.py` (boolean + fuse + exact mesh; shared with the frozen designs), `check_v2.py`, `check_duct.py`, `overhang_check.py`, `export_step.py`,
`quick_v2.sh`, `score_v2.py`, `search_v2.py`, `search_space.py`, `../sim/post_v2.py`, `../tests/`.

**Frozen reference (keep, do not extend):**
- `pro_like_cq.py`: the single-exit builder that made d0 to d4 and `s1`. `base_v2_cq.py` imports it for the fan pose and the frozen `legacy` path; `check_v2.py v2_d0_flat --ref d0` and `tests/test_builder.py` keep proving that base v2 reproduces it exactly. Its results (d0 to d4) are valid; the old search that ran on it is not (see `designs/single_exit_v1/results/TRIALS_VALIDITY.md`).
- `quick_stock.sh`: the old loop for pro_like designs (old metrics, no invariants, no design ids). Use `quick_v2.sh`.

**Retired (kept only because old results reference them; do not run for new work):** `duct_cq.py`, `build_duct.py`, `quick.sh` (the C-ring and arm builder of v0 to v2), `stock_like_cq.py` (the stock-style box `s0`), `optimize.py`, `overnight_search.py`, `overnight_stage2.py`, `overnight_status.py` (the old Optuna search: wide ranges, rejects counted as feasible, half its trials ran without the duct).

Rules for the live code: parameters go through `geom/spec.py` (unknown keys, stale names and invalid combinations stop the run); a design is identified by `spec.design_id`; a stage that finds a violated invariant stops with a reason; a result carries the id of the geometry that produced it and `score_v2` refuses a mismatch; no step reads another step's printed text when a JSON exists (`*_fit.json`, `*_check.json`, `*_overhang.json`, `*_invariants.json`).
