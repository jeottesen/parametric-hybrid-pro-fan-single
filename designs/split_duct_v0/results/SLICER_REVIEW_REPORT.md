# Slicer settings and support comparison: report for an independent 3D-printing review (2026-11-06)

> **Superseded 2026-11-06:** the support volumes, times and the slicer-profile description in this file used the old profile (wrong vendor base presets) and a volume counter that included retraction pushes. Corrected numbers and the fixed profile: `SLICER_FIXES_AND_RESULTS.md`. The geometric overhang results (`overhang_check.py`, area tables) and the angle-convention test are still valid.


Author: the assistant working with the owner. Purpose: the owner wants an expert to (1) validate the OrcaSlicer settings used for every support number below, (2) double-check the results and comparisons, (3) give an independent analysis of the slicer settings for the shroud (fan duct) parts. Nothing here has been printed.

All paths are relative to `/home/claude/workspace/worktrees/hybrid-fan-airflow-hybrid-v2/` (the repo worktree) unless absolute.

## 1. What is being compared
Fan-duct designs for the BigBox Hybrid Pro printer (E3D V6, 0.6 mm nozzle, Klipper, bed 300 x 200 mm, height 250 mm; spec sheet `/home/claude/workspace/repos/bigbox-hybrid-pro-klipper/printer_data/config/docs/printer-spec-sheet.md`).
- **d0 to d4**: our new single-exit low-duct candidates, each the stock Hybrid fixed mount base fused with a generated duct as ONE printable part (`duct/out/dN_print.stl`, also archived in `designs/single_exit_v1/geometry/dN_base_plus_duct_PRINT.stl`). Internal air passages are part of the model.
- **Stock Hybrid fan mount**: `data/hybrid_v2/08_Hybrid_v1_1_0_Fan_Mount_v1.stl`.
- **Pro fan bracket outlet**: `data/pro/01_Fan_Bracket_Outlet_v1.stl` (only the outlet half of the Pro bracket; the inlet piece 02 was not sliced).
- BB Dual shroud (`data/alt/assembly3/shroud_zs-1.stl`) has only the old 30 degree result: 10296 mm3.
Print orientation used (verified by the owner on renders, `designs/split_duct_v0/results/orientation/*.png`): ring plate flat on the bed for d0 to d4 and the stock mount (up vector (0, -0.90631, 0.42262) in model frame, "- ear axis" of `data/alt/split/cut.json`); for the Pro outlet, up = +X of its file frame (picked by an orientation sweep, not checked against a sensible real-world orientation). Parts are centred on the bed at (150, 100), Z = 0, by `orca/slice.py`.

## 2. How the slicer profile was built (history traced)
Tools: OrcaSlicer 2.4.2 headless (`/home/claude/workspace/third_party/orca-2.4.2`), `orca/make_profiles.py` reads `orca/bigbox_params.json` ("source of truth") and writes `orca/profiles/{machine,process,filament}.json`. Introduced in git commit `babcd7e` (2026-11-03, "Headless OrcaSlicer: profiles from the BigBox printer config..."). The only later edits are today's (uncommitted, see section 3).
Layering, lowest to highest priority:
1. **Orca bundled presets (the "defaults")**: machine `MyKlipper 0.6 nozzle`, process `0.28mm Extra Draft @MyKlipper`, filament `Generic PETG @System`, all flattened through their `inherits` chains. Note the profile files also carry `inherits` to these names, so any key not written out in our JSON resolves to those defaults.
2. **`orca/bigbox_params.json` overrides**, whose own `_note` says: printer facts from `repos/bigbox-hybrid-pro-klipper` (printer.cfg, docs/printer-spec-sheet.md); slicing habits from the old Simplify3D Hybrid-Pro profiles (BigBox3D/Simplify3D and Alex9779/BigBox-Settings), "adapted from the 0.4 mm nozzle to the 0.6 mm nozzle now fitted"; filament = an ASSUMED generic PETG.
3. **The manual rebuild repo** (`/home/claude/workspace/repos/e3d-big-box-manual-rebuild`) contains no slicer values itself. It only links the Simplify3D profiles (`notes/external-links.md`, `manual/Older_Version_Content.md`, `manual/Downloads.md`); the originals were downloaded to `/home/claude/workspace/third_party/bigbox-profiles/{Alex9779,BigBox3D}_BigBox_Hybrid-Pro.fff`.
Source values in those two S3D profiles versus ours:

| setting | Alex9779 Hybrid-Pro | BigBox3D Hybrid-Pro | ours (0.6 nozzle) |
|---|---|---|---|
| layer height | 0.2 | 0.25 | 0.3 |
| perimeters | 2 | 3 | 2 wall loops |
| top / bottom solid layers | 3 / 3 | 3 / 3 | 3 / 3 |
| infill | 20 % | 22 % | 20 % |
| supports generated | off | off | on |
| support angle threshold | max overhang 50 | 25 | 45 (set 2026-11-06; it was 30) |
| support grid spacing | 1 | 3 | tree supports now |
Our process name is "0.30mm BigBox Hybrid Pro". Hard-coded facts in the machine profile: printable area 300 x 200, height 250, max speed 150 mm/s xy, acceleration 2000, retraction 1.5 mm at 70 mm/s, z-hop 0.25, klipper `START_PRINT` / `END_PRINT` macros, nozzle 0.6. Filament: PETG, 240 C nozzle, 80 C bed, flow ratio 0.9 (note), fan 30 to 60 %.
Where we differ from the Orca default process (`0.28mm Extra Draft @MyKlipper`) after flattening (full diff is reproducible by flattening the base chain and comparing with `orca/profiles/process.json`): layer 0.3 (first layer 0.3); all line widths 0.66 (top 0.62, support 0.6); 2 walls; 3 top / 3 bottom layers; infill 20 %; speeds outer wall 30, inner wall 45, sparse infill 50, solid infill 45, top 30, first layer 20/25, travel 120, bridge 25, support 45; accelerations default 1500, outer wall 1000, first layer 800, travel 2000; bridge flow 0.95; elephant foot 0.1; seam nearest; **detect_overhang_wall = 0**; minimum_sparse_infill_area 0; reduce_infill_retraction 0; skirt height 2; support settings below.

## 3. Support settings changed today (the cause of the numbers below)
All edits are in `orca/bigbox_params.json`, then `python orca/make_profiles.py`, uncommitted:
- `support_threshold_angle`: 30 -> **45**. Verified convention with lean-to test pieces of 25/40/50 degree underside slope (`designs/split_duct_v0/results/overhang_tests/`, built by `duct/overhang_tests.py`, sliced via the new `orca/slice.py --support-angle`): at 30 only the 25 degree piece gets support (980 mm3); at 45 the 25 and 40 degree pieces do (980, 1073 mm3), the 50 degree piece never. So higher = stricter, as intended.
- `support_critical_regions_only`: 0 -> **1** (the "only critical regions" option).
- `support_type`: normal(auto) -> **tree(auto)**.
Other support values unchanged: on build plate only = 0, base pattern rectilinear, support line width 0.6, support speed 45, interface spacing 0 (inherited as 0 from our JSON), top Z distance 0.15, XY distance 0.5, base pattern spacing 2.

## 4. Results (Orca G-code volumes: support = extrusion moves under `;TYPE:Support*`, computed in `orca/slice.py`)
Orientation sweeps (12 orientations each) with the profile at 30 degree normal, 45 normal, 45 normal + critical: in every case the ring-plate-flat orientation was the best for the Hybrid parts and +X for the Pro outlet. Then single-orientation slices with tree + critical + 45 (no sweep).

| part | normal, 30 deg (original) | normal, 45 deg | normal, 45 + critical | tree, 45 + critical | tree, 45, critical off (control) |
|---|---|---|---|---|---|
| stock Hybrid mount | 8523 mm3 (60 %), 1h22m, 18.5 g | 10074 (70 %), 1h28m, 20.2 g | 10074 (identical) | 8343 (57 %), 1h39m, 16.5 g | 10138, 1h49m, 17.7 g |
| Pro outlet | 0, 40m32s, 10.4 g | 0 | 0 | 0, 40m32s, 10.4 g | not run |
| d0 | 2998 (22.6 %), 1h04, 13.9 g | 3400 (25.6 %), 1h05, 14.2 g | 3400 | **0**, 54m37s, 11.1 g | 3729, 1h12m, 13.0 g |
| d1 | 3237 | 3606 | 3606 | 0 (54m28s, 11.4 g) | not run |
| d2 | 2807 | 4366 | 4366 | 0 (53m31s, 11.0 g) | not run |
| d3 | 3542 | 3871 | 3871 | 0 (57m24s, 11.5 g) | not run |
| d4 | 3207 | 3721 | 3721 | 0 (55m21s, 11.2 g) | not run |
Observation 1: "critical regions only" did nothing with normal supports (identical to the 45 result; the G-code header does show the option set to 1). Observation 2: with tree supports and critical-only, all five of our designs get zero support, while the stock mount still gets 8343 mm3. d0's slice with critical-only has only 77 mm3 of Bridge extrusion.

## 5. Independent geometric check (not slicer-based)
`duct/overhang_check.py <name>` rotates the print STL into the print frame (same rotation as `orca/slice.py`) and sums downward-facing triangle area whose slope from horizontal is under a threshold, split into PASSAGE (the triangle lies on the air solid `duct/out/dN_parts/air.stl`, within 0.3 mm) and OUTSIDE. Agrees with Orca on the six lean-to test cases. Results (mm2):

| design | 30 passage | 30 outside | 45 passage | 45 outside |
|---|---|---|---|---|
| d0 | 244.5 | 375.7 | 345.3 | 375.7 |
| d1 | 309.5 | 255.5 | 393.8 | 382.7 |
| d2 | 279.9 | 361.2 | 346.4 | 373.9 |
| d3 | 281.2 | 429.6 | 317.3 | 429.6 |
| d4 | 339.7 | 335.8 | 411.7 | 441.4 |
Stock Hybrid mount in the same orientation (no air solid used, all counted as outside): 721 / 943 mm2 at 30 / 45. Pro outlet at up = +X: 0 / 0. Fixed mount base alone: 0 / 0.
Reading: every candidate has 245 to 340 mm2 of passage ceiling shallower than 30 degrees (and more at 45). Support inside an air passage cannot be removed. That means the earlier "22 to 25 % support" slices very likely put support inside the passages, and today's tree + critical-only result of 0 support means the slicer simply does not treat those ceilings as critical, so they would print as bridges or sagging overhangs, which has NOT been verified by a print.

## 6. Known weak points and doubts the reviewer should confirm or reject
1. `detect_overhang_wall = 0` is set in our profile (default 1). Does this disable overhang detection that affects support generation or speed/fan on overhangs? Is that intended for PETG shrouds?
2. `support_critical_regions_only` has no effect with normal supports and removes all duct support with tree supports. Is that how Orca 2.4.2 defines "critical"? Is it a safe setting for a part whose overhangs are internal passage ceilings?
3. Tree supports (`tree(auto)`) on parts with internal passages: can supports form inside passages and be unremovable? Does 0.6 nozzle / 0.3 mm layer / support line width 0.6 / `support_interface_spacing = 0` look sane?
4. Layer height 0.3 with 0.66 line widths on a 0.6 nozzle: 0.3/0.6 = 50 % layer height is at the top of the usual range; effect on small duct features, bridges and overhang quality.
5. Fan / cooling: filament fan 30 to 60 % with PETG; no overhang or bridge fan boost checked. Speeds: outer wall 30, bridge 25, bridge flow 0.95, filament flow ratio 0.9 (why 0.9?), 240 C nozzle, 80 C bed.
6. Wall loops 2, top 3, bottom 3, infill 20 % on a 0.6 nozzle part with 1.2 to 2 mm duct walls: is two walls enough for the thin duct walls (printable and airtight)?
7. Profile provenance: values were adapted from 0.4 mm S3D profiles by hand, filament assumed generic PETG (the owner's real filament is unknown). The layering `inherits` default chain (Orca "MyKlipper" Custom presets) might carry irrelevant defaults (e.g. speeds, acceleration, retraction).
8. Orientation choice for the Pro outlet (up = +X of its file frame) is only a sweep winner.
9. The mount base (fused into d0 to d4) is the stock fixed part that prints with 0 support in this orientation.
10. The comparison of support volume across parts is only meaningful if the same profile (now tree + critical + 45) is used for all; the stock mount and ours are in the same profile in the last two columns of the table above, but the Pro outlet orientation, and the BB Dual shroud, were only done with the old profile.

## 7. Files
- Profile source: `orca/bigbox_params.json`, `orca/make_profiles.py`, generated `orca/profiles/{machine,process,filament}.json`; slice driver `orca/slice.py` (supports `--up`, `--support-angle`), `orca/orient_sweep.py`.
- Slice outputs (G-code, part.stl, result.json): `orca/out/<label>/`: `ref_*` and `duct_*` = 30 degree normal; `t45_*` = 45 normal; `crit_*` = 45 normal + critical; `tree_*` = tree + critical + 45; `treenc_*` = tree, critical off (made with a temp profile).
- Geometry tools: `duct/overhang_check.py`, `duct/overhang_tests.py`, `duct/render_orient.py`, `duct/render_supports.py`. Renders: `designs/split_duct_v0/results/orientation/`.
- Earlier write-up: `designs/split_duct_v0/results/STEPS_1_2.md`, `designs/HANDOFF.md`, `designs/split_duct_v0/DESIGN.md`.
- S3D source profiles: `/home/claude/workspace/third_party/bigbox-profiles/*.fff`. Orca install: `/home/claude/workspace/third_party/orca-2.4.2/squashfs-root` (bundled presets under `resources/profiles/Custom`).
