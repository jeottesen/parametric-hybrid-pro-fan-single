# Independent slicer review of SLICER_REVIEW_REPORT.md (2026-11-06)

Reviewer: Claude Opus 5.5, acting as an independent FDM reviewer (OrcaSlicer, Klipper, PETG, 0.6 mm nozzle, ducts). Nothing here has been printed. Paths are relative to the worktree root unless absolute.

**Bottom line**
1. The profile is not what the report says. `orca/make_profiles.py` resolves the base presets from the wrong vendors, so many "our" values were picked up by accident.
2. Every support volume in the report is inflated, because the volume counter in `orca/slice.py` also counts de-retraction (unretract) moves.
3. The "0 support with tree + critical only" result comes from the settings, not from the geometry. With any setting that actually supports overhangs, 53 to 75 % of the support on d0 to d4 lands inside the air passages, where it could never be removed. I measured this from the G-code.
4. Normal (auto) supports with "on build plate only" put no support in the passages. They leave only 230 to 360 mm³ of easily removed support under a low lip near the bed. That is the setting to use. The passage ceilings themselves have to be made self-supporting in CAD.

Review tools and variant overrides are saved in `designs/split_duct_v0/results/slicer_review_opus_tools/`. The extra slices are in `orca/out/rev_*`.

---

## 1. Profile provenance (report section 2): checked against the files

### 1.1 Base presets resolved from the wrong vendors (major bug)
`make_profiles.py` indexes every `*/process|machine|filament/*.json` under `resources/profiles` by `name` and keeps the first hit (`index.setdefault`, in unsorted `glob` order). The bases `fdm_process_common`, `fdm_process_klipper_common`, `fdm_machine_common`, `fdm_klipper_common`, `fdm_filament_pet` and `fdm_filament_common` exist in 3 to 61 vendor folders each, and their contents differ. Only the top preset of each chain actually came from `Custom` or `OrcaFilamentLibrary`. Reproducing the script's resolution gives these chains:

| chain | what the script used | what it should be |
|---|---|---|
| process | Custom `0.28mm Extra Draft @MyKlipper` -> **DeltaMaker** `fdm_process_klipper_common` -> **Wanhao** `fdm_process_common` | Custom -> Custom -> Custom |
| machine | Custom `MyKlipper 0.6 nozzle` -> **Flashforge** `fdm_klipper_common` -> **Wanhao** `fdm_machine_common` | Custom throughout |
| filament | OrcaFilamentLibrary `Generic PETG @System` -> **Flashforge** `fdm_filament_pet` -> **Flashforge** `fdm_filament_common` | OrcaFilamentLibrary/base throughout |

Evidence: the generated `machine.json` contains `default_print_profile = 0.20mm Standard @Flashforge AD5M` and `default_filament_profile = Flashforge Generic ABS`. The result also depends on the filesystem's directory order, so it is not reproducible on another machine.

**Consequence: the values listed in report section 2 as "where we differ from the Orca default" were not chosen. They are accidental Wanhao, DeltaMaker and Flashforge values.**

| setting (effective, from G-code header) | where it came from | the real Custom / OrcaLib value |
|---|---|---|
| detect_overhang_wall = 0 | Wanhao | 1 |
| bridge_flow = 0.95 | Wanhao | 1 |
| elefant_foot_compensation = 0.1 | Wanhao | 0 |
| seam_position = nearest | Wanhao | aligned |
| minimum_sparse_infill_area = 0 | Wanhao | 15 |
| reduce_infill_retraction = 0 | Wanhao | 1 |
| skirt_height = 2 | Wanhao | 3 |
| support_interface_spacing = 0 (solid interface) | Wanhao | 0.5 |
| support_top_z_distance = 0.15 | Wanhao | 0.2 |
| support_object_xy_distance = 0.5 | Wanhao | 0.35 |
| brim_width = 5 (with brim_type auto) | Wanhao | (Orca default) |
| inner_wall_acceleration 5000, top_surface_acceleration 3000 | DeltaMaker | (Custom has none; Orca clamps both to 2000 anyway) |
| machine jerk X/Y/Z/E = 0 | Wanhao | 9 / 9 / 0.2 / 2.5 |
| overhang_fan_speed = 50 % (lower than fan_max 60 %) | Flashforge PET | 100 % |
| cool_plate_temp = 85 °C (this is the bed temperature actually used, see 1.3) | Flashforge PET | 60 |
| fan_cooling_layer_time 15, max volumetric 8, nozzle range 235/240, Tg 80 | Flashforge | 20, 10, 220/260, 70 |

### 1.2 The `inherits` statement in the report is wrong
The report says keys we don't write fall back to the Orca preset through `inherits`. The header shows otherwise. Keys missing from the flattened file get Orca's built-in C++ defaults, not the Custom preset values. For example, `overhang_2_4/3_4/4_4_speed = 0` and `tree_support_branch_angle = 40`, where Custom has 50/30/10 and 30. In practice the generated JSON is the whole profile; `inherits` only matters for compatibility.

### 1.3 Bed temperature is not 80 °C
`curr_bed_type = Cool Plate` (the Orca project default), so Orca uses `cool_plate_temp`. The G-code issues `START_PRINT BED_TEMP=85 EXTRUDER_TEMP=240`. Only `hot_plate_temp` and `textured_plate_temp` were set to 80 in `bigbox_params.json`. With the vendor bug fixed, the bed would silently become 60 °C (I checked this in `rev_basefix_d0`). Fix: set all plate temperatures (cool, eng, hot, textured, supertack) to the same value. The real bed is borosilicate glass (`docs/printer-spec-sheet.md`).

### 1.4 Simplify3D source table (report section 2)
I checked both `.fff` files.
- **Overhang angle convention.** S3D's `maxOverhangAngle` is measured from **vertical**; Orca's `support_threshold_angle` is measured from **horizontal**. Alex9779's 50 therefore equals Orca 40, and BigBox3D's 25 equals Orca 65. The table shows them as if they were on the same scale as our 45. Both profiles have `generateSupport = 0` in any case.
- **Flow 0.9.** It comes from Alex9779's default (PLA) extruder block (210/60 °C, 0.4 nozzle, his own e-steps). His copolyester materials use 1.00 (ColorFabb HT) and 0.95 (nGen). BigBox3D uses 1.0. There is no PETG basis for 0.9, and doubt 5's "why 0.9?" has this answer: it was copied from a PLA setting.
- **Retraction.** 1.5 mm at 70 mm/s (4200 mm/min) and 0.25 mm z-lift match Alex9779. But Klipper has `max_extrude_only_velocity: 50`, which caps retractions at 50 mm/s, so the 70 is never reached.
- **Fan.** Both S3D profiles ramp to 100 % with 80 to 100 % bridging fan. Ours is 30 to 60 % with a 50 % overhang fan.
- **History.** Confirmed: the profile files only changed in `babcd7e` (2026-11-03). `bff131a` did not touch them. Today's support edits are uncommitted, as the report says (`git diff`: `support_type` normal->tree, angle 30->45, critical 0->1).

### 1.5 Printer facts
From `printer.cfg` and the spec sheet:
- max_velocity 150, max_accel 2000, square_corner_velocity 8, E3D V6 0.6 mm brass, PT100, 40x40x20 blower part fan, glass bed, `pressure_advance 0.02`.
- The machine profile matches these. Orca does clamp all accelerations to 2000 (`SET_VELOCITY_LIMIT ACCEL<=2000` in the G-code).
- Jerk = 0 (Wanhao base) makes Orca's time estimator pessimistic. `tree_duct_d0` is estimated at 54m37s; the same part on the corrected base is 39m29s. **The report's print times are not reliable**, though they are roughly comparable with each other.
- `accel_to_decel` emits `ACCEL_TO_DECEL=`, which recent Klipper has deprecated in favour of `minimum_cruise_ratio`. Disable it if your Klipper is current.

## 2. Results checks (report sections 3 to 5)

### 2.1 The support volumes are inflated (major bug in `orca/slice.py`)
`slice.py` adds every positive E move under the current `;TYPE:`. That includes de-retraction moves (`G1 E1.5`, no X/Y), each 1.5 mm of filament, or 3.6 mm³. The bug barely affects totals but strongly affects support, because support has many retractions, and tree supports far more than normal ones. Checks:
- Counting only XY extrusion reproduces Orca's own "filament used" exactly: 8768 mm³ against 8.77 cm³ for `tree_duct_d0`.
- The report's numbers are reproduced exactly by the buggy method, so no run labels were mixed up.

| run | report support | true support (XY moves) | true % of part* |
|---|---|---|---|
| stock, normal 30 | 8523 | 5153 | 59 % |
| stock, normal 45 (and +crit) | 10074 | 6398 | 72 % |
| stock, tree 45 crit | 8343 | **3375** | 38 % |
| stock, tree 45 no-crit | 10138 | **4463** | 50 % |
| d0, normal 30 | 2998 | 2273 | 29 % |
| d0, normal 45 | 3400 | 2531 | 32 % |
| d0, tree 45 no-crit | 3729 | **1586** | 20 % |
| d1/d2/d3/d4, normal 45 | 3606/4366/3871/3721 | 2715/3136/2652/2768 | 33/40/32/35 % |
| BB Dual, normal 30 | 10296 | 6424 | 65 % |

\*Part = the XY extrusion excluding support, brim and skirt. The report's percentages also included brim, skirt and de-retractions in the denominator.

Tree supports are inflated about 2.5x and normal supports about 1.3 to 1.6x, so **the tree-versus-normal comparison in the report is biased against tree**. For example, it implies tree saves 17 % on the stock mount; the real saving is 47 %.

### 2.2 Header settings for each run label
I read the CONFIG_BLOCK of every cited run. They match the claimed labels:
- `ref_*`/`duct_*`: normal, 30, crit 0.
- `t45_*`: normal, 45, crit 0.
- `crit_*`: normal, 45, crit 1.
- `tree_*`: tree, 45, crit 1.
- `treenc_*`: tree, 45, crit 0.

All runs share the accidental values listed in 1.1, for example `detect_overhang_wall=0`, `support_interface_spacing=0`, `support_top_z_distance=0.15` and bed 85 °C. The Pro outlet `tree_` and `ref_..._world_pX` G-codes are the same orientation, both with 0 support.

### 2.3 Orientation and placement
- The `part.stl` files are byte-identical (md5) across `duct_d0_m_ear_axis`, `t45_`, `tree_duct_d0`, `treenc_d0` and my `rev_*_d0`. The same holds for the stock mount and Pro outlet runs.
- The parts sit at Z = 0 and are centred on (150, 100) within the 300x200 bed. d0 spans x 112 to 183, y 61 to 130, h 27.9 mm; the stock mount is h 24.8 mm.
- I also validated the transform: 0 % of the wall extrusion falls inside the transformed air solid.
- Mesh notes: `08_Hybrid_v1_1_0_Fan_Mount_v1.stl` has 100 open boundary edges (Orca repairs them), and `d0_print.stl` has 4 non-manifold edges. This is harmless for slicing, but don't trust the trimesh volumes.
- **Layer counts.** The normal-support runs show about 2x layers (156 against 83 for the stock mount) because `support_top_z_distance` 0.15 is not a multiple of the 0.3 layer and `independent_support_layer_height=1`. That adds odd support-only layers and time.

### 2.4 `overhang_check.py` reproduced
d0 and d2 match the report: d0 30/45: passage 244.5/345.3, outside 375.7. Splitting by slope (`slopehist.py`) is more informative:
- **Passage ceilings** are all at z 19 to 25 mm (the top of the part). There are 43 to 142 mm² of near-flat ceiling (0 to 5°, which bridges) and **150 to 330 mm² of shallow 5 to 35° slopes**. Those slopes are the worst case: too shallow to self-support, and not flat enough to be treated as a bridge.
- **Outside overhang** is at z 0.1 to 3.3 mm only, a low lip next to the bed with 5 to 35° slopes. Support there is short and easy to remove.

### 2.5 Does support actually land inside the passages? Measured, not guessed
`sup_in_air.py` maps each support extrusion segment from the G-code into the part frame and tests it against `duct/out/dN_parts/air.stl` using an exact winding number.

| run | support mm³ (true) | inside air passage |
|---|---|---|
| d0 normal 30 / 45 | 2273 / 2531 | **69 % / 72 %** |
| d1 normal 30 / 45 | 2479 / 2715 | 71 % / 71 % |
| d2 normal 30 / 45 | 2248 / 3136 | 64 % / 53 % |
| d3 normal 30 / 45 | 2499 / 2652 | 70 % / 71 % |
| d4 normal 30 / 45 | 2428 / 2768 | 75 % / 70 % |
| d0 tree 45 no-crit (`treenc_d0`) | 1586 | 67 % |
| d0 tree 45 + on-build-plate-only (`rev_tncbp_d0`) | 1634 | **63 %, still inside** |
| d0 normal 45 + on-build-plate-only (`rev_nrmbp_d0`) | 357 | **0 %** (all at z <= 3.3 mm) |
| d0 my recommended profile (`rev_rec_d0`) | 230 | **0 %** (z <= 2.8 mm) |

The report's suspicion is confirmed: the earlier "22 to 25 %" slices were mostly unremovable support inside the passages. Also, tree supports in Orca 2.4.2 ignore "on build plate only" inside an enclosed passage in practice, while normal supports respect it.

### 2.6 Is "0 support with tree + critical only" real?
**No, it is a settings artefact.** Orca 2.4.2's own tooltip reads: "Only create support for critical regions including sharp tail, cantilever, etc." With that option on, ordinary overhangs below the threshold get nothing at all.
- The stock mount still gets support because it has sharp tails or cantilevers.
- d0 to d4 get none because their overhangs grow out of walls.
- The same zero would appear for a part with large flat ceilings that will plainly sag.
- It also removes the legitimate outside support under the low lip.
- Empirically the option does nothing with `normal(auto)` (`crit_` = `t45_`, identical volumes). It is only active in the tree generator.

So it is not a safe setting. It tells you nothing about whether the passage ceilings will print.

### 2.7 Is the stock-versus-ours comparison fair?
It is like-for-like in profile and orientation, but it is not a fair printability comparison:
- (a) All volumes carry the de-retraction bias, which differs by support type.
- (b) About 70 % of our support is inside passages and cannot be removed, while the stock mount's support is presumably external. More volume is not worse, and less volume is not better.
- (c) The tree + crit column compares "stock has sharp tails" with "ours has none". It does not measure support need.
- (d) The stock mount's own internal air paths were not classified (no air solid), so its overhangs are all counted as "outside".
- (e) The Pro outlet and BB Dual were only run on the old profile. The Pro outlet has 0 support either way, so that is moot.

A fair comparison has two metrics:
1. **Passage support = 0**, a hard rule measured with `sup_in_air.py` or `overhang_check.py`.
2. **External support volume** with normal + build-plate-only. On the same corrected profile I get d0 357 mm³ against stock 2406 mm³ (normal, 45, build-plate-only), or 230 against 587 with my recommended profile. Ours is still lower, but for the honest reason.

## 3. The numbered doubts in report section 6
1. **detect_overhang_wall = 0.** Accidental (Wanhao). It does not affect support generation; support uses `support_threshold_angle`. It does disable overhang-perimeter classification: there are no `;TYPE:Overhang wall` lines at all in `tree_duct_d0`. So no overhang slow-down and no overhang fan reach the passage ceilings, which are printed as ordinary outer wall at 30 mm/s and 30 to 60 % fan. For PETG ducts this is wrong. Set it to 1. With it on, `rev_basefix_d0` shows 78 mm³ of Overhang wall.
2. **support_critical_regions_only.** Yes, Orca defines "critical" as sharp tails and cantilevers only, and the option is effective only in the tree generator. It is **not safe** here; see 2.6. Turn it off.
3. **Tree supports on parts with passages.** Yes, they form inside the passages (63 to 67 %, even with build-plate-only), so do not use tree supports for these parts. Other support settings:
   - `support_interface_spacing 0` is a solid interface. PETG fuses to that; use 0.4 to 0.5.
   - Top Z 0.15 at 0.3 layers creates extra layers. Use one layer height (0.25 to 0.3); PETG needs the gap.
   - XY 0.5 is fine; 0.6 is better for PETG.
   - Line width 0.6 is fine.
4. **0.3 layer / 0.66 width on 0.6.** 50 % is within the normal range (up to about 66 %) and fine for walls. But the shallow ceiling slopes and short bridges come out better at 0.24 to 0.25. I recommend 0.25 for the ducts; about +25 % time is acceptable for about 50-minute parts. 0.66 width (110 %) is good.
5. **Cooling and flow.**
   - A 50 % overhang fan below a 60 % maximum is backwards; use 100 % on overhangs and bridges. 30 to 70 % general fan suits PETG. The overhang threshold of 95 % only triggers on near-bridges; use 25 to 50 %.
   - Flow 0.9 has no PETG basis (see 1.4). Calibrate it (Orca flow test). Expect 0.93 to 1.0 with calibrated rotation_distance. Under-extrusion hurts airtightness.
   - 240 °C is fine for V6 PETG (235 to 250). The bed should be 70 to 80 °C on glass, with glue stick or PVA as a release layer: PETG can pull chips out of bare borosilicate.
   - Outer wall 30 and bridge 25 are good; bridge 20 is better.
   - Bridge flow 0.95 is accidental. Use 1.0, or tune it on a bridge test.
6. **Wall loops.**
   - At 0.66 width, 2 loops cover about 1.25 mm. A 1.2 mm wall becomes 2 Arachne lines, which is fine.
   - A 2 mm wall becomes 2 loops plus a gap or solid strip. Set `wall_loops 3` and Arachne fills thin walls with what fits.
   - Use `top/bottom 4` at 0.25 (1.0 mm) for duct skins.
   - Infill 20 to 25 % only matters in the mount base. Gyroid or crosshatch are both fine.
   - Airtightness depends more on flow calibration than on loop count.
7. **Provenance.** Confirmed and worse than the report suspected; see 1.1 to 1.3. Retraction speed is capped at 50 by Klipper.
8. **Pro outlet orientation.** Not verified as a real-world orientation; it was only a sweep winner. It has 0 support either way, so this does not affect any conclusion. Treat it as unverified.
9. **The mount base needs no support in this orientation.** Confirmed: the base-only slice has 0 support and `overhang_check` gives 0/0 at 30 and 45. In my runs all of d0's support is under the low lip at z <= 3.3 mm, so it belongs to the duct, not the base.
10. **Comparison only valid with the same profile.** Agreed, plus the de-retraction bias (2.1) and the passage-versus-outside distinction (2.7). Any support number should be re-reported on the corrected profile with true volumes and a passage split.

## 4. Recommended settings (on a correctly flattened Custom/MyKlipper 0.6 base)
These are tested only as slices (`orca/out/rev_rec_d0`, `rev_rec_stock`). The override file is `slicer_review_opus_tools/variant_rec.json`, built by `mkprof.py`.

**Fix first**
- `make_profiles.py`: resolve `inherits` within the same vendor folder (Custom, OrcaFilamentLibrary/base).
- `slice.py`: count only E moves that have X/Y. Also report the support split by passage and outside.

**Process**

| key | value | why |
|---|---|---|
| layer_height / first layer | 0.25 / 0.3 | better shallow overhangs and bridges at a small time cost |
| line widths | 0.66 (top 0.62, support 0.6) | keep |
| wall_loops | 3 (Arachne) | fills 1.2 to 2 mm walls with perimeters |
| top / bottom shells | 4 / 4 | about 1 mm skins |
| sparse infill | 25 % gyroid | base only |
| detect_overhang_wall | 1 | turns on overhang speed and fan |
| overhang speeds 1/4..4/4 | 0 / 20 / 15 / 10 | slow down on steep overhang |
| bridge_speed / bridge_flow | 20 / 1.0 | thick_bridges 0 and thick_internal_bridges 1 are fine; test |
| seam_position | aligned (or back) | keep zits off the outer air surfaces |
| support_type | **normal(auto)**, style snug | respects build-plate-only; tree does not |
| support_on_build_plate_only | **1** | no support can start on the passage floors |
| support_critical_regions_only | **0** | |
| support_threshold_angle | 40 (45 is conservative) | PETG at 0.6/0.25 handles 45° reliably |
| support top / bottom Z | 0.25 / 0.25 (= layer) | no extra layers; PETG needs the gap |
| support XY distance | 0.6 | |
| interface | 2 top layers, spacing 0.5, rectilinear | not solid (spacing 0) |
| brim_type | no_brim, or outer-only 3 mm | ring plate has a large footprint; brim is 8 to 10 % of material now |
| max_bridge_length | keep 10 | reported support counts include support under longer bridges; fine with build-plate-only |
| make_overhang_printable | 0 | do not let the slicer reshape the air passages; do it in CAD |
| accelerations | inner 1500, top 1000, accel_to_decel off | match the 2000 machine limit; Klipper version |

**Filament (PETG, V6 0.6)**
- Nozzle 240 °C (245 on the first layer).
- Set every plate-type temperature to 75 °C (glass plus a release agent).
- Flow: start at 0.95, then calibrate.
- Fan 40 to 70 %, overhang/bridge fan 100 % with threshold 25 %, off for the first 3 layers.
- Max volumetric 9 mm³/s.
- Retraction 1.5 mm at 45 to 50 mm/s (within the Klipper cap), z-hop 0.25. Calibrate pressure advance for PETG.

**Results with this profile:** d0 has 230 mm³ of support, 0 % in the passages, all at z <= 2.8 mm, 12.3 g, ~50 min. The stock mount has 587 mm³.

**Internal passages: what to do**
- Passage ceilings must be self-supporting by geometry. Your own DESIGN.md R5.2 rule (passage area < 45° = 0) is right, and d0 to d4 currently fail it.
- Convert ceilings to a **teardrop or diamond** roof at 45 to 50° from horizontal; 50° gives margin with PETG's droop. Alternatively, use a **flat ceiling no wider than about 10 to 12 mm** that Orca prints as a true bridge.
- Avoid the 5 to 35° band entirely; it is where the 150 to 330 mm² per design sits now.
- A teardrop tip in a flow channel costs almost nothing aerodynamically, and less than sagged strands do.
- **No support is acceptable inside a passage.** Even "breakaway" PETG support cannot be reached in a curved duct, and it partly blocks flow. Use build-plate-only plus a support blocker over the passage region if a ceiling ever gets flagged.
- The low outside lip (z < 3.3 mm, 5 to 35°) is easiest to fix with a 45° chamfer in CAD; otherwise accept the ~0.3 cm³ of plate support.

**What is needed before trusting any support number**
1. Fix the profile resolution (1.1) and the bed-type temperature (1.3).
2. Fix the volume counter (2.1).
3. Always report the support split into inside-passage and outside.
4. Use one profile for all parts, and record its effective key settings from the G-code header in the result.
5. Validate with a print: one coupon with the passage cross-section (teardrop and flat versions, 10 and 15 mm spans) at 0.25 mm. Check the ceiling sag and the open area with a pin gauge or light, then print d0 and look into the passage.
6. Then calibrate flow and pressure advance for the actual PETG. The filament is still an assumption.

## 5. Things in the report that are wrong or unverified
**Wrong**
- "detect_overhang_wall / bridge flow / elephant foot / seam / min sparse area / reduce_infill_retraction / skirt height" are listed as our choices. They were inherited from Wanhao by accident, as were support_interface_spacing, top_z and xy.
- Keys not written fall back to Orca's C++ defaults, not to the Custom preset.
- Bed temperature is 85 °C, not 80.
- The overhang fan is 50 %, below the general maximum.
- All support mm³ and % figures are inflated (2.1).
- The tree-versus-normal savings are understated.
- The S3D overhang angles are on a different convention.

**Unverified**
- The Pro outlet orientation.
- The print times (jerk = 0 makes them pessimistic).
- Whether any passage ceiling prints acceptably: nothing has been printed.
- The stock mount's internal air paths are not classified.

**Confirmed**
- Run labels match their headers.
- Orientation and bed placement are identical across runs.
- The angle convention test (higher = stricter).
- The overhang_check numbers.
- That earlier support was mostly inside the passages; now measured at 53 to 75 %.
- That "0 support" means "not critical", not "printable".
