# hybrid-fan-airflow

A parametric print-cooling duct for the single E3D V6 nozzle on a BigBox Hybrid printhead, evaluated with OpenLB airflow simulations (CPU or GPU) and print-frame overhang checks. The long-term goal is a split, two-arm duct. Geometry comes from the E3D BigBox model and the owner's files (personal use), tracked in `data/`. The earlier numba solver phase (`sim/lbm2.py`) is kept for reference; read its limits (imposed flow, high viscosity, 1 mm cells) before trusting any number from it.

- **Set up:** `mise run doctor --fix` (tools, Python environments, git hook, container images, solver binaries; needs mise and podman). `mise tasks` lists the rest; `mise run check` is the definition of done.
- **Read first:** `docs/GLOSSARY.md` (the words, with pictures), `docs/BUILDER_WALKTHROUGH.md` (how a parameter file becomes a solid), the GitHub issues (state and plans), `designs/INDEX.md` (every write-up with status), `CLAUDE.md` (rules and map; useful for people too).
- **Code:** `duct/` (builder, scoring, search; see `duct/LEGACY.md`), `sim/` (metrics), `openlb_case/` (solver cases), `orca/` (slicer check), `tools/` (container images), `tests/`.
- **Outputs are not committed:** per-design results, solver grids and fields are working files; the layout and clean-up rules are in `duct/geom/paths.py` and `duct/artifacts.py`.

## Third-party material
- The printed parts of the printhead (fan mount, X carriage, bearing clamps, IR bracket) come from <https://github.com/jeottesen/e3d-big-box-manual-rebuild> (adapted from Bigbox3DP / E3D, Thingiverse thing 1521722, CC BY-SA 3.0): they are fetched on demand and checked against `data/models.lock.json`, not stored here (`data/NOTES.md`).
- The E3D V6 hot end and fan models in `data/` are the manufacturers' (the E3D model is CC BY-NC); where the source of the manual's files is not named, `data/NOTES.md` says what is known.

## Before this repo gets a remote
- `data/` holds E3D BigBox model files and the owner's files, tracked for personal use only (the E3D model is CC BY-NC). Decide what may be published or move them out (a private remote, Git LFS or a download script) before pushing anywhere public.
- Earlier phases live in `archive/`; nothing there is needed to run the current loop.
