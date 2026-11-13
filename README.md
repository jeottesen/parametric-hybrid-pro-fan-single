# hybrid-fan-airflow

CPU lattice-Boltzmann airflow test of the BigBox Hybrid print-cooling fans over a simulated print bed.
Geometry comes from the E3D BigBox model and the owner's files (personal use); it is tracked in `data/`; solver grids and fields (`runs/*.npz`) are not.
Solver and memory cap are carried over from `docs/airflow-sim` of the Hero Me analysis (D3Q19 BGK, numba). Read its limits before trusting any number:
imposed flow, artificially high viscosity, 1 mm-class cells, approximate sock.

## Hybrid duct design work (2026-11)
A parametric print-cooling duct for the single-V6 Hybrid head, and the groundwork for a split, two-arm duct, developed on branch `hybrid-v2-airflow` with OpenLB (the numba solver above is the earlier phase).

- **Start here:** `designs/HANDOFF.md` (state, next steps, how to run, lessons), `designs/INDEX.md` (every write-up with status), `CLAUDE.md` (rules and map for agents, useful for people too).
- **Code** `duct/` (see `duct/LEGACY.md`), `sim/`, `openlb_case/`, `orca/`; **tests** `tests/run_all.sh` (no sims, about 90 s).
- **Setup from a fresh clone:** `scripts/setup.sh` (mise gives python 3.13 and uv, `.mise.toml`; four pinned virtual environments from `requirements/`), then the two container images (podman): `mise run cpu:image` (gcc 14 + OpenLB 1.9.0 from a checksummed release archive, `tools/openlb/`, about 10 minutes) and `mise run cpu:build` (the four solver cases in `openlb_case/`), `mise run cq:image` (CadQuery, `tools/cadquery/`); then `mise run check`. Nothing else is installed on the host. `HERO_PY=<python>` points at another CadQuery environment. Not scripted: OrcaSlicer 2.4.2 for `orca/` (optional, `orca/README.md`).
- **Outputs are not committed:** `duct/out/` and `runs/*.npz` are working files; the layout and clean-up rules are in `duct/geom/paths.py` and `duct/artifacts.py`.

## Before this repo gets a remote
- `data/` holds E3D BigBox model files and the owner's files, tracked for personal use only (the E3D model is CC BY-NC). Decide what may be published or move them out (a private remote, Git LFS or a download script) before pushing anywhere public.
- Compiled OpenLB binaries and objects are not tracked: build them with `make` in `openlb_case/stock_fan` and `openlb_case/stock_stl` (OpenLB itself is a separate checkout; see `openlb_case/README.md`).
- Earlier phases live in `archive/`; nothing there is needed to run the current loop.
