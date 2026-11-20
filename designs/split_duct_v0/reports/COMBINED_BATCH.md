---
status: erratum
date: 2026-11-07
scope: combined aim and thin mouth batch on folded geometry
designs: v2_cmb_c15, v2_cmb_c20, v2_cmb_c20x
data: 
supersedes: 
superseded_by: REFOLD_BATCH
---
# Combined batch: steeper aim with a thinner mouth (2026-11-07)


> **Erratum (2026-11-08, updated):** the bezier3d ducts in this write-up were self-intersecting solids (a fold of about 280 mm3 at the flange) and the CFD numbers below were produced on that geometry. The fold is fixed and the designs that fold-free (the control, a10t, c15, c20x) were re-run: **see `REFOLD_BATCH.md`**. Result: aiming down and a thinner mouth still help clearly against a fold-free control, but absolute net scores are 0 to 8 % lower on the flat bed and about 20 % lower on the cone, the advantage over legacy d0 is smaller, c20x is no longer best on the flat bed (c15 is) and the old control had to be replaced. The overhang numbers below are also from the folded geometry; the low passage overhang under 30 degrees for bezier3d was an artifact. a10, a20, c20 and c30 fold and are rejected, they have no valid numbers.

Follows `AIM_BATCH.md`. All variants are the `bezier3d` d0 base with the mouth bottom kept where it was and the exit moved back so the clearance to the heater block stays well above 3 mm. Settled 0.06 s, flat bed and 45 degree cone; metrics as in `AIM_BATCH.md` (net = cooling power(0.6) - 0.5 x the same measure on the nozzle/heat break/heater block/heat sink shell).
- **c15**: 15 degrees, exit +2.25 mm, mouth 4.5 mm high (exit area 75 mm2, clearance 4.7 mm).
- **c20**: 20 degrees, +3.0 mm, 4.5 mm (75 mm2, 5.1 mm).
- **c20x**: 20 degrees, +3.0 mm, 3.5 mm (58 mm2, 5.3 mm).
- **c30**: 30 degrees, +5.0 mm, 4.5 mm (75 mm2, 6.2 mm).

**Two more lost-duct failures were found and fixed on the way.** The guard added after the first batch stopped c20, c20x and c30 (duct volume in the fluid geometry 4,826 / 747 / 731 mm3 instead of about 10,000, no sim was run). The STL round trip merges coincident vertices that the boolean library keeps apart, which breaks the mesh topology, and the mesh repair then drops most of the duct. Fix: `duct/build_stock_like.py` now writes the exact mesh arrays (`*_print_mesh.npz`) beside the STL and `build_fluid_stl.py` loads them directly, no repair. Every run below has the duct in full (fluid-domain volume equals the fused volume: 10,325 / 10,248 / 10,238 / 10,043 mm3). c15 had run validly before the fix and was kept.

| design | scen | Q (L/s) | net | cooling 0.6 | uniformity8 | hot-end wash | heat sink (m/s) | low share | flux height (mm) |
|---|---|---|---|---|---|---|---|---|---|
| legacy d0 | flat | 0.87 | 0.97 | 1.148 | 0.14 | 0.24 | 0.06 | 19 % | 4.9 |
| legacy d0 | cone | 0.87 | 0.96 | 1.127 | 0.11 | 0.26 | 0.05 | 32 % | 4.1 |
| control (bezier3d d0) | flat | 0.92 | 0.94 | 1.130 | 0.13 | 0.26 | 0.06 | 17 % | 5.6 |
| control | cone | 0.92 | 1.01 | 1.184 | 0.08 | 0.25 | 0.05 | 30 % | 4.5 |
| a10t (previous best, flat) | flat | 0.85 | 1.06 | 1.219 | 0.16 | 0.17 | 0.03 | 25 % | 4.7 |
| a20 (previous best, cone) | cone | 0.97 | 1.21 | 1.353 | 0.06 | 0.15 | 0.03 | 49 % | 2.9 |
| c15 | flat | 0.86 | 1.05 | 1.210 | 0.15 | 0.18 | 0.03 | 27 % | 4.7 |
| c15 | cone | 0.87 | 1.24 | 1.368 | 0.07 | 0.13 | 0.02 | 47 % | 3.3 |
| c20 | flat | 0.87 | 1.08 | 1.238 | 0.10 | 0.16 | 0.03 | 32 % | 4.3 |
| c20 | cone | 0.88 | 1.32 | 1.441 | 0.06 | 0.10 | 0.02 | 58 % | 2.4 |
| **c20x** | flat | 0.79 | **1.11** | 1.253 | 0.08 | 0.14 | 0.03 | 40 % | 4.2 |
| **c20x** | cone | 0.80 | **1.46** | 1.555 | 0.05 | 0.07 | 0.01 | 70 % | 1.7 |
| c30 | flat | 0.84 | 1.08 | 1.230 | 0.06 | 0.16 | 0.02 | 37 % | 3.9 |
| c30 | cone | 0.86 | 1.38 | 1.487 | 0.04 | 0.08 | 0.01 | 71 % | 1.0 |

## Reading
- Both levers keep paying: c20x (20 degrees, 3.5 mm mouth) is the best on net score in both scenarios (flat 1.11 against 0.94 for the control and 0.97 for legacy d0; cone 1.46 against 1.01 and 0.96), with 40 % (flat) and 70 % (cone) of the flow low, the lowest hot-end wash (0.14 / 0.07) and heat sink air at 0.01 to 0.03 m/s.
- The gains saturate on the flat bed (net 1.05 to 1.11 for every combined variant) and keep growing on the cone, because the cone rewards a jet that falls onto the slope; a flat bed only sees the part of the jet that lands within the band.
- The cost: fan flow falls with the mouth (0.79 L/s for 3.5 mm against 0.86 to 0.97) and the exit area is 58 mm2 (guard 40 mm2, flow guard 0.6 L/s); the inner height is 3.5 mm against the 3.0 mm minimum.
- The front is still the weak side and gets relatively weaker: uniformity8 falls from 0.14 (legacy d0) to 0.05 to 0.08 for the steep variants, because the strong sectors grow (up to 5 m/s on the cone) while -Y and +X-Y stay at 0.2 to 0.6 m/s. A steeper aim does not reach the front; that needs a second jet (the split duct).
- Steeper is not clearly better than 20 degrees: c30 matches c20 on the flat bed and is a little higher on the cone, with worse uniformity (0.06 / 0.04). Moving the exit back by 3 to 5 mm to keep the clearance is the price.
- All of these keep about 20 mm2 of passage overhang under 30 degrees and 250 to 345 mm2 under 45 (bezier3d frames); the roof question is unchanged.
- Caveat: the band metric rewards a jet that lands low near the nozzle; it does not say how the real print is cooled farther out or at the sides.

Pictures: `images/cmb_c20x_vs_control_flat.png` and `images/cmb_c20x_vs_control_cone.png` (control left, c20x right; the sector bars are clipped at 3.6 m/s, -X of c20x on the cone is 5.2).

## What to put in the full search
- Switch the path mode to `bezier3d`; add `aim.elev` 10 to 30 degrees (20 is the middle), and `exit_y` from 11.5 to 18 mm (about +1.5 mm per 10 degrees is the clearance-safe offset seen here, let the search decide).
- Mouth height 3.0 to 5.0 mm (3.5 is the best so far; 3.0 is the self-check minimum), keeping the mouth bottom range 1.7 to 3.2 mm; the exit area guard (40 mm2) and Q >= 0.6 L/s stay as constraints.
- Keep hot-end wash and the 0.5 net-score weight as they are; add uniformity8 as an objective (it is the one that falls with aim); run on both scenarios, the cone for ranking and the flat bed to confirm.
