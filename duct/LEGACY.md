# Which duct code is live, which is frozen (2026-11-08)

**Layout (2026-11-08):** every base v2 design lives in `duct/out/d/<design id>/` (`geom/paths.py`; the id is the hash of the geometry, so a changed spec gets a new directory): `spec.json`, `parts/` (exact `*_mesh.npz` shells, STLs for tools), `duct`/`print` `.stl` + `_mesh.npz`, `check.json mesh.json invariants.json fit.json overhang.json`, one `stage_<stage>.json` per stage (status, reason, metrics, code hash), `manifest_<scenario>.json`, logs and `summary_<scenario>.txt`. The shells are meshed directly (`geom/mesher.py`, `mesh_build.py`, no CadQuery, about 0.7 s); CadQuery is only for STEP export, `smooth_loft` designs and `USE_CQ=1`. The frozen designs (d0 to d4) keep the flat `duct/out/<name>_*` files; `paths.art()` finds either.

**Live (change these):** `base_v2_cq.py` (outline definitions, path layer, CadQuery solids), `mesh_build.py` + `geom/mesher.py` (direct shells), `manifest.py`, `geom/` (`spec.py` validation + design id, `invariants.py` stage checks, `paths.py` layout, `mesher.py`), `build_stock_like.py` (boolean + fuse + exact mesh; shared with the frozen designs), `check_v2.py`, `check_duct.py`, `overhang_check.py`, `export_step.py`,
`quick_v2.sh`, `score_v2.py`, `search_v2.py`, `search_space.py`, `../sim/post_v2.py`, `../tests/`.

**Frozen reference (keep, do not extend):**
- `pro_like_cq.py`: the single-exit builder that made d0 to d4 and `s1`. `base_v2_cq.py` imports it for the fan pose and the frozen `legacy` path; `check_v2.py v2_d0_flat --ref d0` and `tests/test_builder.py` keep proving that base v2 reproduces it exactly. Its results (d0 to d4) are valid; the old search that ran on it is not (see `designs/single_exit_v1/results/TRIALS_VALIDITY.md`).
- `quick_stock.sh`: the old loop for pro_like designs (old metrics, no invariants, no design ids). Use `quick_v2.sh`.

**Retired (kept only because old results reference them; do not run for new work):** `duct_cq.py`, `build_duct.py`, `quick.sh` (the C-ring and arm builder of v0 to v2), `stock_like_cq.py` (the stock-style box `s0`), `optimize.py`, `overnight_search.py`, `overnight_stage2.py`, `overnight_status.py` (the old Optuna search: wide ranges, rejects counted as feasible, half its trials ran without the duct).

Rules for the live code: parameters go through `geom/spec.py` (unknown keys, stale names and invalid combinations stop the run); a design is identified by `spec.design_id`; a stage that finds a violated invariant stops with a reason; a result carries the id of the geometry that produced it and `score_v2` refuses a mismatch; no step reads another step's printed text when a JSON exists (`*_fit.json`, `*_check.json`, `*_overhang.json`, `*_invariants.json`).
