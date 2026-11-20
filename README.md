# hybrid-fan-airflow

A parametric print-cooling duct for the single E3D V6 nozzle on a BigBox Hybrid printhead, evaluated with OpenLB airflow simulations (CPU or GPU) and print-frame overhang checks. The long-term goal is a split, two-arm duct. Geometry comes from the E3D BigBox model and the owner's files (personal use), tracked in `data/`. The earlier numba solver phase (`sim/lbm2.py`) is kept for reference; read its limits (imposed flow, high viscosity, 1 mm cells) before trusting any number from it.

- **Set up:** `mise run doctor --fix` (tools, Python environments, git hook, container images, solver binaries; needs mise and podman). `mise tasks` lists the rest; `mise run check` is the definition of done.
- **Read first:** `docs/GLOSSARY.md` (the words, with pictures), `docs/single-duct/BUILDER_WALKTHROUGH.md` (how a parameter file becomes a solid), the GitHub issues (state and plans), `designs/INDEX.md` (every write-up with status), `CLAUDE.md` (rules and map; useful for people too).
- **Code:** `duct/` (builder, scoring, search; see `duct/LEGACY.md`), `sim/` (metrics), `openlb_case/` (solver cases), `orca/` (slicer check), `tools/` (container images), `tests/`.
- **Outputs are not committed:** per-design results, solver grids and fields are working files; the layout and clean-up rules are in `duct/geom/paths.py` and `duct/artifacts.py`.

## Third-party material
- The printed parts of the printhead (fan mount, X carriage, bearing clamps, IR bracket) come from <https://github.com/jeottesen/e3d-big-box-manual-rebuild> (adapted from Bigbox3DP / E3D, Thingiverse thing 1521722, CC BY-SA 3.0): they are fetched on demand and checked against `data/models.lock.json`, not stored here (`data/NOTES.md`).
- The hot end (the E3D V6 with a heat sink fan duct and its 30 mm fan) is the GrabCAD model [E3D V6 hotend 3](https://grabcad.com/library/e3d-v6-hotend-3) and the 4020 blower fan the GrabCAD model [40x20 blower fan](https://grabcad.com/library/40x20-blower-fan-1). Neither page names a licence (GrabCAD's terms apply; not checked), so their files are not in this repository (`docs/HOT_END.md`, `data/NOTES.md`).

## Model files that are not in this repository
- The third-party model files (the V6 hot end, the 4020 fan, the Pro printhead parts, the printhead assembly, and copies of the printed parts placed in the assembly frame) were removed from the history. The five printed parts of the Hybrid printhead and the three printed parts of the Pro printhead (X carriage, fan bracket inlet and outlet) are fetched on demand (`mise run models:fetch`, `data/models.lock.json`). The hot end (`data/e3d_v6_grabcad.step`) and the 4020 blower fan are local inputs: for a fresh clone download them from the GrabCAD links above and place them as `data/NOTES.md` says. Tests and builds that read them skip or fail until they are there.

## Licence
- **Code, tests, documentation and everything not named below: MIT** (`LICENSE`).
- **The fan mount** (`duct/mount_cq.py`, `docs/MOUNT.md` and the files generated from them): **Creative Commons Attribution-ShareAlike 4.0** (`LICENSES/CC-BY-SA-4.0.txt`, SPDX `CC-BY-SA-4.0`). It is drawn to fit the E3D BigBox Hybrid printhead, whose printed parts are CC BY-SA 3.0 (Bigbox3DP / E3D, Thingiverse thing 1521722); a CC BY-SA 3.0 work may be adapted under a later version of the same licence.
- **Released print parts** (the STEP files attached to design releases: the duct joined to a mounting base cut from the fetched E3D fan mount): **CC BY-SA 4.0**, adapted from the BigBox printed parts by Bigbox3DP / E3D (Thingiverse thing 1521722, CC BY-SA 3.0); sources in `data/NOTES.md`. They are generated for a release, not committed.
- **Third-party material is not covered by either licence** and is credited in `data/NOTES.md`: the printed parts fetched from the manual rebuild repository (CC BY-SA 3.0), the semicircular alternative duct (CC BY, SpoonUnit) and the manufacturers' models. Their files are not part of this repository's licence grant.

## Before this repo gets a remote
- `data/` holds E3D BigBox model files and the owner's files, tracked for personal use only (the E3D model is CC BY-NC). Decide what may be published or move them out (a private remote, Git LFS or a download script) before pushing anywhere public.
- Earlier phases live in `archive/`; nothing there is needed to run the current loop.
