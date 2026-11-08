# Tests

Run everything: `tests/run_all.sh` (about 50 s, no sims; `--fast` skips the pipeline file). Each file runs under the venv that has its dependencies (`.venv-lbm` for mesh/score/spec, the herome venv for CadQuery, `.venv-opt` for Optuna). Plain `unittest`, so no install is needed; pytest also collects them.

| file | venv | what it guards (the incident it would have caught) |
|---|---|---|
| `test_spec.py` | lbm | every shipped param file validates; stale `name` field (NAME_MISMATCH); typo'd / inert / mode-invalid keys; knife-edge exit lip; design id ignores name and float noise but changes with geometry; 300 random search samples validate or raise a known code |
| `test_invariants.py` | lbm | even-odd vs signed volume (a folded loft hides in the signed volume); dropped-component rule; boolean/fuse balance and bond; unloaded-fan flag; duct present in the solver grid; thick-material audit (block vs 2 mm wall); d0 hand-off mesh golden volume and manifold round trip |
| `test_score.py` | lbm | constraint signs and scales; clearance judged at full precision (2.96 mm is a violation); search objective directions; stale result refused (design id mismatch); d0 golden score |
| `test_builder.py` | herome | flat legacy reproduces d0 (12197 / 7939 mm3); cache isolation (stale-cache bug); fold-free designs stay fold-free, known folds flagged, predictor sensitive to the yaw limit; builder writes its parts (swallowed-line bug) and rejects a stale name; outline areas; sampled designs build or are rejected; fold-free samples build valid solids; true 3D wall report (the 2D check said 1.2 mm where d0's real minimum is 0.38); arc-length, de-duplicated stations for bezier3d with the legacy stations frozen |
| `test_search.py` | opt | sampler seed changes per chunk (no replay of random start-up trials); constraints read normalised violations; reason codes; worst values follow objective directions; rejects never pruned |
| `test_pipeline.py` | lbm (runs the real scripts) | d0 geometry pipeline golden numbers (volumes, bond, overhang, clearance, design id); the manifest collects stage results and matches the spec; a folded design stops the run; fold-free bezier3d passes all invariants; **the fluid domain does not overlap the duct** (checked on the final fluid STL, independent of the loader) |

Mutation check done 2026-11-08: reintroducing five of the original bugs (yaw limit off, builder swallowing its export line, blind self-intersection check, no file-name check, fluid builder dropping the duct) each fails exactly the test aimed at it.

Not covered yet: the CFD stage (needs a sim; `sim/post_v2.py` is only checked through `score_v2` on stored results), the two-arm builder (does not exist), the exit-lip and wall-thickness 3D checks (review items 8), and the OpenLB case itself.
