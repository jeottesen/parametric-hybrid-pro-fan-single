# Headless OrcaSlicer printability check

Replaces the home-made check. Orca 2.4.2 runs without a display (stand-in libs in third_party/orca-2.4.2/stubs; install in third_party/orca-2.4.2/squashfs-root).

- `bigbox_params.json` - source of truth (settings and reasons: `designs/split_duct_v0/reports/SLICER_PROFILE.md`) (printer facts from bigbox-hybrid-pro-klipper, slicing habits from the old Simplify3D Hybrid-Pro profile, filament = assumed generic PETG).
- `make_profiles.py` - writes `profiles/{machine,process,filament}.json` from it.
- Where results go: `slice.py ... --design <name>` (and `ORCA_DESIGN=<name>` for `orient_sweep.py`) writes to `duct/out/d/<design id>/slice/<label>/`, managed with the rest of the design (`duct/artifacts.py`: `result.json`, `orca.log`, `process.json` are kept; `plate_1.gcode` and `part.stl` are regenerable). Without it the slice goes to `orca/out/<label>/`, which holds the slices of reference and frozen parts (stock mount, semicircular alternative duct, Pro, d0 to d4); G-code and `part.stl` there are git-ignored, the results are tracked.
- `slice.py <label> <stl...> [--up=x,y,z] [--air air.stl] [--support-angle N]` - slice one orientation, report support/time/filament from the G-code (only X/Y extrusion moves are counted; `--air` splits support into inside-passage and outside).
- `orient_sweep.py <label> <stl...>` - slice all 12 candidate orientations (about 3 s each) and rank them by support volume.

Baselines (reference parts, ring plate flat on the bed, one orientation): stock Hybrid mount 621 mm3 support (6.1% of the part), 58m 50s, 13.8 g; semicircular alternative duct 3082 mm3 (27.3%), 1h22m, 18.3 g; Pro fan bracket outlet (up = +X) 0 mm3, 35m 52s, 10.5 g.
A new design should come in at or below these, with no support inside the air passages (check with `--air`).
