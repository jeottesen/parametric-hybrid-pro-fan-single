# Slicer fixes and corrected results (2026-11-06, after the Opus review)

Supersedes the support tables in `STEPS_1_2.md` (support volumes) and `SLICER_REVIEW_REPORT.md` sections 2 to 4 and 6 (profile description, results). Review: `SLICER_REVIEW_opus.md` (its tools: `slicer_review_opus_tools/`).

## Fixes made
1. `orca/make_profiles.py`: base presets and their whole `inherits` chain now come from ONE vendor folder (machine/process: `Custom`, filament: `OrcaFilamentLibrary`), sorted for a reproducible result. Before, the first match across all vendors was used, which pulled Wanhao/DeltaMaker/Flashforge values (detect_overhang_wall 0, bridge flow 0.95, solid support interface, brim 5, jerk 0 ...) into our profile by accident.
2. `orca/bigbox_params.json`: recommended settings from the review applied: 0.25 mm layers (first 0.3), 3 walls, 4 top/bottom, gyroid 25 %, detect_overhang_wall 1 with overhang speeds 0/20/15/10, bridge flow 1.0 and speed 20, seam aligned, no brim, make_overhang_printable 0; support = normal(auto) snug, build plate only, critical regions only OFF, threshold 45 (the review suggests 40 to 45; 45 kept to match the owner's rule), top/bottom Z gap 0.25, XY 0.6, interface 2 layers at spacing 0.5; filament flow 0.95 (to calibrate), fan 40 to 70 %, overhang fan 100 % at threshold 25 %, nozzle 240 C (245 first layer), ALL plate temperatures 75 C (glass bed; the G-code now says BED_TEMP=75, it was 85), max volumetric 9; retraction 45 mm/s (Klipper caps at 50). Process is named "0.25mm BigBox Hybrid Pro".
3. `orca/slice.py`: support (and all) volumes count only extrusion moves that travel in X/Y (the old code also counted the filament pushed back after each retraction, inflating support 1.3x to 2.5x). New option `--air <air.stl>` reports support inside the air passages vs outside (winding-number test of each support extrusion midpoint against the air solid).

## Results with the fixed profile (single orientation, same as the verified renders; `orca/out/v2_*`)
| part | support | % of part | inside passages | outside | time | filament |
|---|---|---|---|---|---|---|
| d0 | 230 mm3 | 2.4 % | 0 | 230 | 49m 46s | 12.3 g |
| d1 | 286 | 3.0 % | 0 | 286 | 52m 01s | 12.6 g |
| d2 | 578 | 6.1 % | 0 | 578 | 52m 11s | 12.7 g |
| d3 | 267 | 2.8 % | 0 | 267 | 51m 16s | 12.6 g |
| d4 | 297 | 3.1 % | 0 | 297 | 50m 57s | 12.4 g |
| stock Hybrid mount | 621 | 6.1 % | not split (no air solid) | n/a | 58m 50s | 13.8 g |
| Pro outlet | 0 | 0 % | n/a | n/a | 35m 52s | 10.5 g |
Header check of `v2_d0`: layer 0.25, detect_overhang_wall 1, normal(auto), build plate only, no brim, bed 75 C.

## What this does and does not say
- Build-plate-only support keeps every support structure out of the passages (0 inside), and ours need about a half to a third of the stock mount's support. d0, d1, d3, d4 are about equal; d2 is worst (578).
- It does NOT make the passage ceilings printable: those 150 to 330 mm2 of ceiling at 5 to 35 degrees per design (see `STEPS_1_2.md`, `overhang_check.py`) now get no support at all, so they print as bridges or sag. The fix is in the CAD (teardrop/diamond roofs at 45 to 50 degrees, or flat spans of 12 mm or less), as planned for base v2. The support number is therefore not a printability verdict.
- Not done / still unverified: any real print (suggested first: a passage cross-section coupon with teardrop and flat roofs, 10 and 15 mm spans, at 0.25 mm), flow and pressure-advance calibration, the real filament (assumed PETG), the Pro outlet orientation, and a passage split for the stock mount.
- The older 30/45/critical/tree sweep results in `orca/out/{ref_,duct_,t45_,crit_,tree_,treenc_}*` used the old profile and the inflated counting; do not compare them with the `v2_*` numbers.
