---
status: current
date: 2026-11-06
scope: Orca slicer profile and support results
designs: 
data: evidence/orientation
supersedes: 
superseded_by: 
---
# Slicer profile and support results (OrcaSlicer 2.4.2, headless)

## Profile
`orca/bigbox_params.json` is the source of truth; `python orca/make_profiles.py` writes `orca/profiles/{machine,process,filament}.json`. Base presets and their whole inherits chain come from one vendor folder (machine/process `Custom`: MyKlipper 0.6 nozzle and 0.28mm Extra Draft @MyKlipper; filament `OrcaFilamentLibrary`: Generic PETG), then the overrides in the JSON are applied. Printer facts come from `repos/bigbox-hybrid-pro-klipper` (300 x 200 x 250 mm, 150 mm/s, 2000 mm/s2, glass bed, 0.6 mm brass nozzle); print habits from the Simplify3D Hybrid-Pro profiles in `third_party/bigbox-profiles/`, adapted to 0.6 mm.
- Layers 0.25 (first 0.3), line width 0.66, 3 walls, 4 top and bottom layers, gyroid 25 %, seam aligned, no brim, overhang detection on with overhang speeds 0 / 20 / 15 / 10, bridge speed 20 and flow 1.0.
- Supports: normal(auto) snug, build plate only, critical regions only off, threshold 45 degrees, top and bottom Z gap 0.25, XY gap 0.6, interface 2 layers at spacing 0.5.
- PETG: 240 C (245 first layer), every plate type 75 C (glass bed), flow 0.95 (to calibrate), fan 40 to 70 %, overhang fan 100 %, max volumetric 9 mm3/s, retraction 1.5 mm at 45 mm/s (Klipper caps it at 50).
- Not verified: flow and pressure advance for the real filament (assumed PETG), any real print.

## Tools
`orca/slice.py <label> <stl> [--up x,y,z] [--air air.stl] [--support-angle N]` counts only X/Y extrusion moves; `--air` splits support into inside the air passages and outside. `orca/orient_sweep.py` ranks the 12 candidate orientations. Check the effective settings in the G-code header of any result you quote.

## Results (one orientation, the one in `orientation/`; slices in `orca/out/v2_*`)
| part | support | % of part | inside passages | time | filament |
|---|---|---|---|---|---|
| d0 | 230 mm3 | 2.4 % | 0 | 49m 46s | 12.3 g |
| d1 | 286 | 3.0 % | 0 | 52m 01s | 12.6 g |
| d2 | 578 | 6.1 % | 0 | 52m 11s | 12.7 g |
| d3 | 267 | 2.8 % | 0 | 51m 16s | 12.6 g |
| d4 | 297 | 3.1 % | 0 | 50m 57s | 12.4 g |
| stock Hybrid mount | 621 | 6.1 % | not split | 58m 50s | 13.8 g |
| semicircular alternative duct | 3082 | 27.3 % | not split | 1h 22m | 18.3 g |
| Pro outlet (up = +X) | 0 | 0 % | n/a | 35m 52s | 10.5 g |

## Reading the numbers
- Build-plate-only support keeps all support out of the passages. It does not make the passage ceilings printable: the 150 to 330 mm2 of ceiling at 5 to 35 degrees per design (see `OVERHANG_CHECK.md`) gets no support and prints as bridges or sags. The fix is in the CAD (teardrop or diamond roofs at 45 to 50 degrees, or flat spans of 12 mm or less). The support volume is not a printability verdict.
- Critical-regions-only supports only islands and long cantilevers, so it removes passage-ceiling support without making the ceilings printable; keep it off. Tree supports can start on passage floors even with build-plate-only; keep normal supports.
- Next check: print a passage cross-section coupon (teardrop and flat roofs, 10 and 15 mm spans, 0.25 mm layers), then calibrate flow and pressure advance.
