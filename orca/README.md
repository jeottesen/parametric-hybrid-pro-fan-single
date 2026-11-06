# Headless OrcaSlicer printability check

Replaces the home-made check. Orca 2.4.2 runs without a display (stand-in libs in third_party/orca-2.4.2/stubs; install in third_party/orca-2.4.2/squashfs-root).

- `bigbox_params.json` - source of truth (rebuilt 2026-11-06 after an independent review: base presets now come from one vendor folder, support = normal(auto) + build plate only + threshold 45, 0.25 mm layers, bed 75 C; history and reasons in `designs/split_duct_v0/results/SLICER_FIXES_AND_RESULTS.md`) (printer facts from bigbox-hybrid-pro-klipper, slicing habits from the old Simplify3D Hybrid-Pro profile, filament = assumed generic PETG).
- `make_profiles.py` - writes `profiles/{machine,process,filament}.json` from it.
- `slice.py <label> <stl...> [--up=x,y,z] [--air air.stl] [--support-angle N]` - slice one orientation, report support/time/filament from the G-code (only X/Y extrusion moves are counted; `--air` splits support into inside-passage and outside).
- `orient_sweep.py <label> <stl...>` - slice all 12 candidate orientations (about 3 s each) and rank them by support volume.

Baselines (reference parts, ring plate flat on the bed, fixed profile, one orientation, 2026-11-06): stock Hybrid mount 621 mm3 support (6.1% of the part), 58m 50s, 13.8 g; BB Dual shroud 3082 mm3 (27.3%), 1h22m, 18.3 g; Pro fan bracket outlet (up = +X) 0 mm3, 35m 52s, 10.5 g. The older numbers (8523 and 10296 mm3) used the old profile and a counting bug that included retraction pushes, do not use them.
A new design should come in at or below these, with no support inside the air passages (check with `--air`).
