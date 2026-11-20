# Headless OrcaSlicer printability check

Orca 2.4.2 runs without a display (stand-in libs in third_party/orca-2.4.2/stubs; install in third_party/orca-2.4.2/squashfs-root).

- `bigbox_params.json` - source of truth (settings and reasons: [The printer profile](#the-printer-profile)) (printer facts from bigbox-hybrid-pro-klipper, slicing habits from the old Simplify3D Hybrid-Pro profile, filament = assumed generic PETG).
- `make_profiles.py` - writes `profiles/{machine,process,filament}.json` from it.
- Where results go: `slice.py ... --design <name>` (and `ORCA_DESIGN=<name>` for `orient_sweep.py`) writes to `duct/out/d/<design id>/slice/<label>/`, managed with the rest of the design (`duct/artifacts.py`: `result.json`, `orca.log`, `process.json` are kept; `plate_1.gcode` and `part.stl` are regenerable). Without it the slice goes to `orca/out/<label>/`, which holds the slices of reference and frozen parts (stock mount, semicircular alternative duct, Pro, d0 to d4); G-code and `part.stl` there are git-ignored, the results are tracked.
- `slice.py <label> <stl...> [--up=x,y,z] [--air air.stl] [--support-angle N]` - slice one orientation, report support/time/filament from the G-code (only X/Y extrusion moves are counted; `--air` splits support into inside-passage and outside).
- `orient_sweep.py <label> <stl...>` - slice all 12 candidate orientations (about 3 s each) and rank them by support volume.

## The printer profile

The profile is the OrcaSlicer 2.4.2 setup for the BigBox Hybrid Pro with its 0.6 mm nozzle: machine and process presets from the `Custom` vendor folder (MyKlipper 0.6 nozzle, 0.28 mm Extra Draft) and generic PETG from `OrcaFilamentLibrary`, with the overrides in `bigbox_params.json` applied on top. Printer facts (300 x 200 x 250 mm, 150 mm/s, glass bed) come from the bigbox-hybrid-pro-klipper repo, and print habits from the old Simplify3D Hybrid-Pro profiles, adapted to 0.6 mm. The settings that matter for these ducts are 0.25 mm layers (first 0.3), 3 walls, gyroid 25 %, normal supports on the build plate only with a 45 degree threshold, so that no support lands inside a passage, PETG at 240 C with a 75 C bed, flow 0.95 and 1.5 mm retraction. `make_profiles.py` writes the Orca JSON files from `bigbox_params.json`, and `slice.py` (with `--air` to split support inside and outside the passages) and `orient_sweep.py` use them for every design, reading support, time and filament from the G-code. Check the effective settings in the G-code header of any result you quote.
