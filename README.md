# hybrid-fan-airflow

CPU lattice-Boltzmann airflow test of the BigBox Hybrid print-cooling fans over a simulated print bed.
Geometry comes from the E3D BigBox model and the owner's files (personal use); it is tracked in `data/`; solver grids and fields (`runs/*.npz`) are not.
Solver and memory cap are carried over from `docs/airflow-sim` of the Hero Me analysis (D3Q19 BGK, numba). Read its limits before trusting any number:
imposed flow, artificially high viscosity, 1 mm-class cells, approximate sock.

## Hybrid duct design work (2026-11)
A parametric print-cooling duct for the single-V6 Hybrid head, and the groundwork for a split, two-arm duct, developed on branch `hybrid-v2-airflow` with OpenLB (the numba solver above is the earlier phase).

- **Start here:** `designs/HANDOFF.md` (state, next steps, how to run, lessons), `designs/INDEX.md` (every write-up with status), `CLAUDE.md` (rules and map for agents, useful for people too).
- **Code** `duct/` (see `duct/LEGACY.md`), `sim/`, `openlb_case/`, `orca/`; **tests** `tests/run_all.sh` (no sims, about 90 s).
- **Setup:** three Python venvs (mesh/score/tests `.venv-lbm` with `duct/requirements-lbm.txt`; CadQuery for the builder and renders; Optuna `.venv-opt`), OpenLB built in `openlb_case/` (the `stock_fan` binary), OrcaSlicer 2.4.2 for `orca/`. Exact paths used on the owner's machine are in the scripts; adjust them for another machine.
- **Outputs are not committed:** `duct/out/` and `runs/*.npz` are working files; the layout and clean-up rules are in `duct/geom/paths.py` and `duct/artifacts.py`.

## Before this repo gets a remote
- `data/` holds E3D BigBox model files and the owner's files, tracked for personal use only (the E3D model is CC BY-NC). Decide what may be published or move them out (a private remote, Git LFS or a download script) before pushing anywhere public.
- Top-level `result.json` and `00000.log` are stray outputs, and `stock_duct/`, `lbmpy_test/`, `freecad/` and `scripts/` belong to earlier phases; decide whether to keep, archive or drop them.
- The history up to now contains about 84 MB of generated files from `duct/out/` (committed by mistake and untracked since, `960a4be`); rewrite the unpushed commits first if the remote should stay small.
