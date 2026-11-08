# archive/

Earlier phases of the project, kept for provenance. Nothing here is used by the current duct loop (`duct/`, `sim/`, `tests/`); do not extend it.

| folder | what it was |
|---|---|
| `scripts/` | model preparation and the first renders of the BB Dual / stock Hybrid comparison: `extract_head.py` builds the assembly STLs in `data/hybrid_v2` (the input of `sim/designs.py`), `export_freecad.py`, section and fit renders |
| `stock_duct/` | analysis of the stock and Pro duct shapes (sections, stations, outlet measurements) |
| `lbmpy_test/` | a trial of the lbmpy solver (kept for the comparison in `RESULTS.md`; the project uses OpenLB) |
| `freecad/` | FreeCAD export of the BB Dual shroud and the stock mount (STEP and STL are git-ignored, 71 MB; `cfd_setup.json` is tracked) |

Removed instead of archived: stray slicer outputs `result.json` and `00000.log` from the repository root.
Paths inside the archived scripts still use their old locations (`scripts/...`, `freecad/...`); run them from a checkout of the commit before the archive move if you need them to work unchanged.
