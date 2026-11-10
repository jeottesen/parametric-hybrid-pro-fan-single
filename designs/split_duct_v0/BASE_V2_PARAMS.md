# Base v2 builder: parameter reference (`duct/base_v2_cq.py`)

Param file = a pro_like file (see `duct/params/d0.json`) with `"builder": "base_v2"` and the optional keys below. Every key is optional; the defaults reproduce d0 exactly (`duct/check_v2.py v2_d0_flat --ref d0`).
Check a file: `duct/check_v2.py <name>`; all features at once: `duct/check_v2.py --variants`. Whole geometry loop: `duct/quick_v2.sh <name>` (check, mesh, boolean + invariants, fit, overhang; `NO_SIM=1`). Every key below is validated by `duct/geom/spec.py` (unknown keys, name = file name, invalid combinations stop the run). The frozen pro_like designs use `duct/quick_stock.sh`.

| key | meaning | default |
|---|---|---|
| `path.mode` | `legacy` (pro_like: Bezier in y-z, x blended; the d0 reference) or `bezier3d` (3D cubic, sections perpendicular to the true tangent, level floor, u = world down projected into the section plane) | legacy |
| `exit.y` | exit distance from the nozzle axis (mm); mutually exclusive with `exit.place` | required unless `exit.place` |
| `path.lead_in`, `lead_out`, `shrink_start` | tangent lengths at entry / exit, where the contraction starts (t) | as d0 |
| `path.yaw_rate_k` | bezier3d: limit on the section's yaw rate, k x ds / half-width (0.08: keeps the wide flange from folding) | 0.08 |
| `path.floor_blend` | bezier3d only, 0 to 1 (default 0 = unchanged, reproduces every earlier design). The passage floor is raised, never lowered, toward the straight line from the flange's lower edge to the mouth: the section is shortened from below by the cut, the roof stays where it was. 1 = straight floor. The cut is smoothed and zero at both ends, so the flange section and the mouth are exactly as specified. Without it the floor bows down (6 mm below the line for trial 35) because the narrowing is centred on a path that sags | 0 |
| `path.shrink_exp` | contraction shape exponent (smoothstep^exp; >1 = later, steeper) | 1 |
| `path.aim` | `{elev, az}` exit direction in deg: elevation below horizontal, azimuth from -Y toward +X (bezier3d, also legacy exit tangent only in bezier3d) | -Y, 0 |
| `path.waypoint` | `{on, pos:[x,y,z] nozzle frame, tangent}` bezier3d: two cubics joined at pos (C1) | off |
| `section.n` | superellipse exponent (2 round ... 8 squareish); flat roof only | rectangle |
| `section.r_floor`, `nf` | floor corner radius (mm), arc segments | 0, 4 |
| `section.roll_deg` | roll of the section about the flow axis | 0 |
| `section.roof` | `style` flat / gable / teardrop (EXPERIMENTAL, see below), `min_slope_deg` 45, `margin_deg` 2, `flat_top` 1, `ramp` [0.18, 0.40], `max_rise` 12, `shoulder_r` 5, `apex_r` 0, `taper` 0.35, `rise` (fixed) | flat |
| `wall`, `wall_profile` | wall thickness; `[entry, mid, exit]` overrides it (quadratic through the three) | `wall` |
| `exit.floor_wall` | floor lip thickness at the exit | = wall |
| `exit.place` | `{clearance_mm, y_lo, y_hi}`: instead of `exit.y`, the exit distance is SOLVED: the smallest y whose duct-to-heater-block clearance reaches the target (`base_v2_cq.clearance_to_block`, matches the mesh measurement to 0.01 mm; scan then bisect, cached in the design directory as `placement.json`; `PLACE_INFEASIBLE` if even y_hi is not enough). bezier3d only; exit.y and exit.place are mutually exclusive | give exit.y |
| `exit.lip_r` | exit lip fillet radius (air passage flares as a quarter circle at the mouth) | 0 |
| `flange` | `hold`, `end`, bounds as in d0; add `smooth: true` (smoothstep blend) and `stations: n` (extra stations) for a rounded transition where the duct leaves the base flange | linear |
| `flange.plate_clip` | `true`: a section whose outline would reach below the base plate in the print frame is moved up along print-up by the overrun, as a rigid whole (the flange face stays planar; a per-vertex clip made the CadQuery solid invalid). Needed once the tip-clearance lift stops hiding the 0.13 mm overrun of trial 35's flange edge. Off by default | off |
| `flange.ears` | `{height, side_lo, side_hi}`: footprint flange (two floor-side ears at the base contact pads instead of the slab): -458 mm3 on c20x at equal overhang | slab |
| `flange.gusset` | `{slope_deg 40-70}`: EXPERIMENTAL print-frame ramp under the bend, bezier3d only; costs 600-740 mm3 for about 70 mm2 less overhang, not recommended (`reports/FLANGE_AUDIT.md`) | off |
| `smooth_loft` | non-ruled (B-spline) loft instead of ruled facets | false |
| `z_min_above_tip` | every section stays this far above the tip; how is set by `path.lift` | as d0 |
| `path.lift` | `"floor_cut"` (bezier3d): the path is not moved; where a section would come under `z_min_above_tip` its floor is raised by the shortfall (roof kept), held at zero over the first 3 mm so the entry sits on the blower; a shortfall that cannot be met raises `LIFT`. Absent: the frozen whole-path lift, which raises the entire duct, entry and mouth included, by the largest shortfall (up to 1.5 mm in t33, t56, t35, c20x). Every searched design carries `floor_cut` | absent (frozen) |
| `floor_ramp` | `{deg, hold}`: the tip-clearance limit rises by tan(deg) per mm of y upstream of the exit (after `hold` mm), so the floor and the underside slope down into the mouth instead of running flat on the limit | none |

Roof styles: the roof is always on the -u side; print-up is projected into each section and the roof facets are tilted so their slope in the print frame is at least `min_slope_deg + margin_deg`. In the d0 geometry the gable/teardrop roofs do NOT yet reduce passage overhang (345 flat / 365 / 369 mm2 at 45 deg), because the flat entry roof and the contracting walls dominate, and they enlarge the exit; leave them off until the optimizer tunes them.

Known limits: bezier3d is a different sweep from the legacy path and is not a d0 reproduction (at equal clearance its cooling power is about 10 % lower than legacy d0, `REFOLD_BATCH.md`); roof direction other than -u is not supported (warning); the fillet where the duct meets the fixed base is only the smoothed flange blend, not a true B-rep fillet (the base is an STL).

## Hard limits (enforced by the pipeline)
Heater-block clearance >= 3.0 mm (BigBox Pro stock 0.9 mm), whole duct >= 0.5 mm above the nozzle tip, no clash with any part other than the base, one watertight solid fused to the base with a real bond, no duct vertex under the base plate in the print frame, no folded loft, true 3D wall p1 >= 0.8 mm (bezier3d).

## Checks that apply to every base v2 design (2026-11-08)
`check_v2.py` (and the quick_v2 loop): spec validation (`geom/spec.py`), fold predictor (negative station advance = folded loft, rejected), 3D wall (`base_v2_cq.wall_report`: passage-surface to outer-surface distance; bezier3d needs p1 >= 0.8 mm and min >= 0.5 mm, legacy is reported only because the legacy shear makes it thin), exit area, 2D wall and inner dimension.
Boolean stage (`build_stock_like.py`): even-odd vs signed volume of the lofted shells, duct = outer - air balance, fuse balance, minimum bond to the base (5 mm3), honest sliver drops, material audit (duct volume, thick material). Sim stage (`post_v2.py`): duct present in the solver grid, unloaded-fan flag. Scoring refuses a result whose design id differs from the geometry's.
bezier3d path: stations uniform in arc length (de-duplicated), tip-clearance lift as a smooth envelope on the curve, yaw-rate-limited level-floor frames (`path.yaw_rate_k`, default 0.08).

## Search space (`duct/search_space.py`)
Searched: clearance target 3.4-6.0 mm (exit distance solved), exit height 3-7, width 14-26, z of the mouth bottom 1.7-3.0, x offset, leads, contraction start / exponent, wall, floor wall, lip fraction (lip = fraction x (floor wall - 1.0), so no knife edge), aim 0-30 degrees, roof (flat / gable / teardrop with taper, ramp, flat top, slope), flange (slab / ears), flange smooth, `floor_blend` (0 to 1) and a mouth height up to 5 mm (the 2026-11-09 space; 7 % of draws are fold-free, `duct/fold_census.py`); flange plate_clip is always on in searched designs; the superellipse section only with a flat roof and the slab flange. The four known fold-free designs are enqueued first (`WARM`). Ranges were narrowed after a fold census (12 % of the solved-placement space is fold-free); a random draw rarely lands on an aimed, thin-mouthed design, hence the warm start.
