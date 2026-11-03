# Headless OrcaSlicer printability check

Replaces the home-made check. Orca 2.4.2 runs without a display (stand-in libs in third_party/orca-2.4.2/stubs; install in third_party/orca-2.4.2/squashfs-root).

- `bigbox_params.json` - source of truth (printer facts from bigbox-hybrid-pro-klipper, slicing habits from the old Simplify3D Hybrid-Pro profile, filament = assumed generic PETG).
- `make_profiles.py` - writes `profiles/{machine,process,filament}.json` from it.
- `slice.py <label> <stl...> [--up=x,y,z]` - slice one orientation, report support/time/filament from the G-code.
- `orient_sweep.py <label> <stl...>` - slice all 12 candidate orientations (about 3 s each) and rank them by support volume.

Baselines (printed reference parts, best orientation = ring plate flat on the bed): BB Dual shroud 10296 mm3 support (62% of the part), 1h38m, 21.0 g; stock Hybrid mount 8523 mm3 (60%), 1h22m, 18.5 g.
A new design should come in at or below these.
