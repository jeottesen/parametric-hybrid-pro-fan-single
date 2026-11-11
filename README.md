# hybrid-fan-airflow

CPU lattice-Boltzmann airflow test of the BigBox Hybrid print-cooling fans over a simulated print bed.
Geometry comes from the E3D BigBox model and the owner's files (personal use); it is tracked in `data/`; solver grids and fields (`runs/*.npz`) are not.
Solver and memory cap are carried over from `docs/airflow-sim` of the Hero Me analysis (D3Q19 BGK, numba). Read its limits before trusting any number:
imposed flow, artificially high viscosity, 1 mm-class cells, approximate sock.

## Hybrid duct design work (2026-11)
A parametric print-cooling duct for the single-V6 Hybrid head, and the groundwork for a split, two-arm duct, developed on branch `hybrid-v2-airflow` with OpenLB (the numba solver above is the earlier phase).

- **Start here:** `designs/HANDOFF.md` (state, next steps, how to run, lessons), `designs/INDEX.md` (every write-up with status), `CLAUDE.md` (rules and map for agents, useful for people too).
- **Code** `duct/` (see `duct/LEGACY.md`), `sim/`, `openlb_case/`, `orca/`; **tests** `tests/run_all.sh` (no sims, about 90 s).
- **Setup from a fresh clone:** `scripts/setup.sh` (mise gives python 3.13 and uv, `.mise.toml`; three pinned virtual environments from `requirements/{lbm,opt,cq}.txt`; OpenLB 1.9.0 downloaded from GitLab, checksummed and built from source into `third_party/`, config in `third_party_config/openlb-config.mk`; then the four solver cases in `openlb_case/`), then `tests/run_all.sh`. Needs g++ 12 or newer with OpenMP, make, curl. `OLB_ROOT=<path>` points at an OpenLB install elsewhere, `HERO_PY=<python>` at another CadQuery environment. Not scripted: the memory watchdog `guard` (provided by the workspace) and OrcaSlicer 2.4.2 for `orca/` (optional, `orca/README.md`).
- **Outputs are not committed:** `duct/out/` and `runs/*.npz` are working files; the layout and clean-up rules are in `duct/geom/paths.py` and `duct/artifacts.py`.

## Before this repo gets a remote
- `data/` holds E3D BigBox model files and the owner's files, tracked for personal use only (the E3D model is CC BY-NC). Decide what may be published or move them out (a private remote, Git LFS or a download script) before pushing anywhere public.
- Compiled OpenLB binaries and objects are not tracked: build them with `make` in `openlb_case/stock_fan` and `openlb_case/stock_stl` (OpenLB itself is a separate checkout; see `openlb_case/README.md`).
- Earlier phases live in `archive/`; nothing there is needed to run the current loop.
