# Picture cleanup: review list

One-time review list for the owner, reviewed in PR #2 next to the docs. This file is deleted in the last commit before merge.

The rule: keep only the pictures the docs use. Doc pictures are redrawn by the new `figures/` package, one module per doc page. Pictures that cannot be redrawn are kept and tagged frozen. Everything else goes.

Everything removed stays reachable at git tag `v0-pictures-before-cleanup`, set on the commit before the deletion.

Totals: 20 pictures kept and redrawn, 11 kept as frozen, 176 pictures to delete, 22 scripts to delete.

## Kept and redrawn (20)

| Picture | Doc page | Figure module |
|---|---|---|
| `docs/images/airflow/01_plane_yz_nozzle.png` | HISTORY, V0_FINDINGS | `figures/findings.py` |
| `docs/images/airflow/02_plane_xz_nozzle.png` | V0_FINDINGS | `figures/findings.py` |
| `docs/images/airflow/03_bed_level_speed.png` | V0_FINDINGS | `figures/findings.py` |
| `docs/images/builder/01_path.png` | BUILDER_WALKTHROUGH | `figures/builder.py` |
| `docs/images/builder/02_frames.png` | BUILDER_WALKTHROUGH | `figures/builder.py` |
| `docs/images/builder/04_sections.png` | BUILDER_WALKTHROUGH | `figures/builder.py` |
| `docs/images/builder/05_stations.png` | BUILDER_WALKTHROUGH | `figures/builder.py` |
| `docs/images/builder/06_solid.png` | BUILDER_WALKTHROUGH | `figures/builder.py` |
| `docs/images/findings/aim_directions.png` | V0_FINDINGS | `figures/findings.py` |
| `docs/images/findings/mouth_cannot_turn_left.png` | V0_FINDINGS | `figures/findings.py` |
| `docs/images/glossary/g1_assembly.png` | GLOSSARY, HISTORY | `figures/glossary.py` |
| `docs/images/glossary/g2_duct_parts.png` | GLOSSARY | `figures/glossary.py` |
| `docs/images/glossary/g3_section.png` | GLOSSARY | `figures/glossary.py` |
| `docs/images/glossary/g4_loft.png` | GLOSSARY | `figures/glossary.py` |
| `docs/images/paths/p3_folded_and_not.png` | HISTORY, V0_FINDINGS | `figures/findings.py` |
| `docs/images/search/s1_one_trial.png` | SEARCH_WALKTHROUGH | `figures/search.py` |
| `docs/images/search/s2_search_space.png` | SEARCH_WALKTHROUGH | `figures/search.py` |
| `docs/images/search/s3_constraints.png` | SEARCH_WALKTHROUGH | `figures/search.py` |
| `docs/images/search/s4_objectives.png` | SEARCH_WALKTHROUGH | `figures/search.py` |
| `docs/images/search/s5_progress.png` | SEARCH_WALKTHROUGH, HISTORY | `figures/search.py` |

## Kept as frozen pictures (11)

These cannot be redrawn by the current scripts. They are tagged `frozen: yes` and their pixels stay as they are. The "made by" column is the script that drew the picture, as far as it could be traced.

| Picture | Linked from | Made by | Shows |
|---|---|---|---|
| `designs/single_exit_v1/history/stock_and_pro_analysis/stock_cross_sections.png` | `docs/HISTORY.md:21` | `designs/single_exit_v1/history/stock_and_pro_analysis/draw_stock.py@4cc5c5f` | Slices of the stock duct from the blower end to the mouth. |
| `designs/split_duct_v0/images/aim_a10t_vs_control_flat.png` | `designs/split_duct_v0/reports/AIM_BATCH.md:45` | likely `sim/render_cone_vs_flat.py.suspected.dead`, not confirmed | Flat bed: control and a 10 degree aim. The control is the superseded folded geometry. |
| `designs/split_duct_v0/images/aim_a20_vs_control_cone.png` | `designs/split_duct_v0/reports/AIM_BATCH.md:45` | likely `sim/render_cone_vs_flat.py.suspected.dead`, not confirmed | 45 degree cone: control and a 20 degree aim. Same superseded control. |
| `designs/split_duct_v0/images/cmb_c20x_vs_control_cone.png` | `designs/split_duct_v0/reports/COMBINED_BATCH.md:49` | likely `sim/render_cone_vs_flat.py.suspected.dead`, not confirmed | Cone: control and the combined aim and thin mouth variant. Same superseded control. |
| `designs/split_duct_v0/images/cmb_c20x_vs_control_flat.png` | `designs/split_duct_v0/reports/COMBINED_BATCH.md:49` | likely `sim/render_cone_vs_flat.py.suspected.dead`, not confirmed | Flat-bed twin of the cone picture above. |
| `designs/split_duct_v0/images/d0_cone_vs_flat.png` | `designs/split_duct_v0/reports/CONE_VS_FLAT.md:6,35` | `sim/render_cone_vs_flat.py.suspected.dead@9149967` | Flat bed and 45 degree cone: a section, a top view and eight sector bars. |
| `designs/split_duct_v0/images/d0_spire_vs_flat.png` | `designs/split_duct_v0/reports/CONE_VS_FLAT.md:38` | `sim/render_cone_vs_flat.py.suspected.dead@464d8a3` | Flat bed and a thin 75 degree spire, same layout as the picture above. |
| `designs/split_duct_v0/images/fs_t35_vs_fl10_parts.png` | `designs/split_duct_v0/reports/FLOOR_BLEND.md:31` | likely `duct/render_compare.py`, not confirmed | Two ducts from five views on the fixed mount base. |
| `designs/split_duct_v0/images/fs_t35_vs_fl10_silhouettes.png` | `designs/split_duct_v0/reports/FLOOR_BLEND.md:6,31` | likely `duct/render_compare.py`, not confirmed | The two ducts projected onto the side, top and front planes. |
| `designs/split_duct_v0/images/geo_w138_flat_vs_cone.png` | `designs/split_duct_v0/reports/CANDIDATE_SIMS.md:35` | likely `sim/render_cone_vs_flat.py.suspected.dead`, not confirmed | Flat bed and 45 degree cone for geometry candidate w138. The top view is poor on steep slopes. |
| `designs/split_duct_v0/images/geo_w55_flat_vs_cone.png` | `designs/split_duct_v0/reports/CANDIDATE_SIMS.md:35` | likely `sim/render_cone_vs_flat.py.suspected.dead`, not confirmed | Flat bed and 45 degree cone for geometry candidate w55. |

## Picture scripts to delete (22)

### Replaced by figures/ (7)

Each one's doc pictures are redrawn by the named module.

| Script | Class | Last change | Why |
|---|---|---|---|
| `duct/render_design.py` | DOCS | 2026-11-19 | replaced by `figures/builder.py`; its test `tests/test_render_design.py` goes with it |
| `duct/render_glossary.py` | DOCS | 2026-11-17 | replaced by `figures/glossary.py` |
| `duct/render_search.py` | DOCS | 2026-11-19 | replaced by `figures/search.py` |
| `duct/render_aim_views.py` | DOCS | 2026-11-19 | replaced by `figures/findings.py`; still imported by `duct/mouth_yaw_grid.py`, see decisions |
| `duct/render_mouth_study.py` | DOCS | 2026-11-19 | replaced by `figures/findings.py` |
| `duct/compare_airflow.py` | DOCS | 2026-11-19 | replaced by `figures/findings.py` |
| `duct/render_paths.py` | DOCS | 2026-11-16 | replaced by `figures/findings.py`; only the p3 picture is in a doc |

### Removed, no doc or task uses it (15)

| Script | Class | Last change | Why |
|---|---|---|---|
| `duct/render_flow_joint.py` | DOCS (html only) | 2026-11-14 | only copies in the candidates index, which goes with its folder |
| `duct/render_solid_blocks.py` | ORPHAN | 2026-11-16 | no task, no doc |
| `duct/render_assembly_flow.py` | ORPHAN | 2026-11-16 | no task, no doc, no callers |
| `duct/mouth_jet.py` | ORPHAN | 2026-11-16 | no task, no doc |
| `duct/mouth_contact.py` | ORPHAN | 2026-11-16 | geometry helper that only the three scripts above import |
| `duct/render_exit_region.py` | DEBUG | 2026-11-15 | debug pictures; its `--docs` target is untracked. `duct/exit_region.py` stays |
| `sim/render_v6.py` | DEBUG | 2026-11-18 | writes an untracked picture; see decisions |
| `designs/single_exit_v1/history/stock_and_pro_analysis/draw_branch.py` | not in inventory | 2026-11-08 | history script; no task, no doc |
| `designs/single_exit_v1/history/stock_and_pro_analysis/draw_pro.py` | not in inventory | 2026-11-08 | history script; no task, no doc |
| `designs/single_exit_v1/history/stock_and_pro_analysis/draw_stock2.py` | not in inventory | 2026-11-08 | history script; no task, no doc |
| `duct/render_all.py.suspected.dead` | DEAD | 2026-11-14 | suspected dead; the tests use a different function |
| `duct/render_orient.py.suspected.dead` | DEAD | 2026-11-14 | suspected dead |
| `duct/render_supports.py.suspected.dead` | DEAD | 2026-11-14 | suspected dead |
| `duct/render_airflow.py.suspected.dead` | DEAD | 2026-11-14 | suspected dead |
| `sim/render_flow.py.suspected.dead` | DEAD | 2026-11-14 | suspected dead |

Also deleted (see decisions): `sim/render_cone_vs_flat.py.suspected.dead`, `duct/render_compare.py` and `designs/single_exit_v1/history/stock_and_pro_analysis/draw_stock.py`. `duct/overhang_tests.py.suspected.dead` is also dead but writes no picture, so it is not in this list.

### Kept tools that also draw pictures

Only their picture code may go, and only if nothing uses it.

- `sim/post.py`: metrics tool, called by `duct/quick_stock.sh`. It also writes `<base>.png` beside each run. Remove that picture code if the shell script does not read the PNG.
- `sim/flow_diff.py`: `mise run flow-diff` tool. It writes `flow_diff_<a>_to_<b>.png`. No doc or test reads that picture. Remove the picture code.
- `duct/mouth_yaw_grid.py`: not a picture script, but imports `render_aim_views`. Check what it uses before that module goes.

## Pictures to delete (176)

Every folder below is tracked PNGs only. The frozen pictures above are excluded.

### runs/ (122)

Guess: flow, section and fan, inlet and outlet close-ups of simulation runs, named after each run's json, plus a few sweep and comparison pictures. The folder has no README.

<details><summary>122 files</summary>

- alt_assembly2_bb_dual_shroud.png
- alt_assembly3_v6_rotated.png
- alt_assembly_bb_dual_shroud.png
- alt_shroud_alone.png
- alt_shroud_lug_sections.png
- alt_shroud_with_carriage_v6.png
- bbdual_duct_plan_sections.png
- bbdual_owner7_s0_0.5_g0.3.flow.png
- bbdual_owner7_s0_0.5_g0.3.png
- bbdual_owner7_s2_0.5_g0.3.flow.png
- bbdual_owner7_s2_0.5_g0.3.png
- bbdual_owner7_s3_0.5_g0.3.flow.png
- bbdual_owner7_s3_0.5_g0.3.png
- bbdual_owner7_s4_0.5_g0.3.flow.png
- bbdual_owner7_s4_0.5_g0.3.png
- bbdual_owner7_s6_0.5_g0.3.flow.png
- bbdual_owner7_s6_0.5_g0.3.png
- bbdual_owner_s0_0.5_g0.3.flow.png
- bbdual_owner_s0_0.5_g0.3.png
- bbdual_owner_s2_0.5_g0.3.flow.png
- bbdual_owner_s2_0.5_g0.3.png
- bbdual_owner_s4_0.5_g0.3.flow.png
- bbdual_owner_s4_0.5_g0.3.png
- bbdual_owner_s6_0.5_g0.3.flow.png
- bbdual_owner_s6_0.5_g0.3.png
- clamp_fan_closeup.png
- clamp_fan_sections.png
- clamp_fan_shroud_closeup.png
- clamp_fan_views.png
- cutaway_seated.png
- fan_and_mount.png
- fan_compare_slices.png
- fan_fit_slices.png
- fan_models_sections.png
- flow_bbdual7_s3.png
- flow_bbdual7_sweep.png
- flow_bbdual_height_sweep.png
- flow_compare_3x3.png
- flow_fan_isolated_compare.png
- flow_fan_variants.png
- flow_fanmodel_compare.png
- flow_height_sweep.png
- flow_openlb_vs_numba_stock.png
- flow_openlb_walls_compare.png
- flow_stock7_sweep.png
- hybrid_1v6_left_0.5_g0.3.png
- hybrid_1v6_left_seat_0.5_g0.3.png
- hybrid_1v6_right_0.5_g0.3.png
- hybrid_1v6_right_0.5_g3.0.png
- hybrid_1v6_right_1.0_g0.3.png
- hybrid_1v6_right_file_0.5_g0.3.flow.png
- hybrid_1v6_right_file_0.5_g0.3.png
- hybrid_1v6_right_file_owner_0.5_g0.3.flow.png
- hybrid_1v6_right_file_owner_0.5_g0.3.png
- hybrid_1v6_right_seat_0.5_g0.3.flow.png
- hybrid_1v6_right_seat_0.5_g0.3.png
- hybrid_1v6_right_seat_0.5_g3.0.png
- hybrid_1v6_right_snug_0.5_g0.3.flow.png
- hybrid_1v6_right_snug_0.5_g0.3.png
- hybrid_2v6_0.5_g0.3.png
- hybrid_2v6_seat_0.5_g0.3.png
- inlet_views_bbdual7_s2.png
- inlet_views_bbdual_s2.png
- inlet_views_bbdual_s2_zoom.png
- inlet_views_hybrid_1v6_right_seat.png
- inlet_views_hybrid_1v6_right_snug.png
- inlet_views_hybrid_1v6_right_snug_zoom.png
- inlet_views_pro_stock.png
- inlet_views_seated.png
- linkage_views.png
- openlb_fan_actuator_0.5_g0.3.flow.png
- openlb_fan_actuator_0.5_g0.3.png
- openlb_fan_bbdual_0.5_g0.3.flow.png
- openlb_fan_bbdual_0.5_g0.3.png
- openlb_fan_hollow_capped_0.5_g0.3.flow.png
- openlb_fan_hollow_capped_0.5_g0.3.png
- openlb_fan_hollow_open_0.5_g0.3.flow.png
- openlb_fan_hollow_open_0.5_g0.3.png
- openlb_stl_bounceback_0.5_g0.3.flow.png
- openlb_stl_bounceback_0.5_g0.3.png
- openlb_stl_bouzidi_0.5_g0.3.flow.png
- openlb_stl_bouzidi_0.5_g0.3.png
- openlb_stock_owner7_s0.png
- openlb_stock_owner7_s0_0.5_g0.3.flow.png
- openlb_stock_owner7_s0_0.5_g0.3.png
- openlb_voxel_solidfan_0.5_g0.3.flow.png
- openlb_voxel_solidfan_0.5_g0.3.png
- outlet_closeup_bbdual7_s2.png
- outlet_closeup_bbdual_s2.png
- outlet_closeup_seated.png
- outlet_closeup_snug.png
- pro_stock_0.5_g0.3.flow.png
- pro_stock_0.5_g0.3.png
- pro_stock_0.5_g3.0.png
- render_hybrid_1v6_left.png
- render_hybrid_1v6_left_seat.png
- render_hybrid_1v6_right.png
- render_hybrid_1v6_right_seat.png
- render_hybrid_2v6.png
- render_hybrid_2v6_seat.png
- render_pro_stock.png
- sec_pro.png
- sections.png
- sections2.png
- split_proposal_views.png
- split_sections.png
- stack_sections_bbdual.png
- stack_sections_stock.png
- stock_owner7_s0_0.5_g0.3.flow.png
- stock_owner7_s0_0.5_g0.3.png
- stock_owner7_s2_0.5_g0.3.flow.png
- stock_owner7_s2_0.5_g0.3.png
- stock_owner7_s4_0.5_g0.3.flow.png
- stock_owner7_s4_0.5_g0.3.png
- stock_owner7_s6_0.5_g0.3.flow.png
- stock_owner7_s6_0.5_g0.3.png
- stock_owner_s2_0.5_g0.3.flow.png
- stock_owner_s2_0.5_g0.3.png
- stock_owner_s4_0.5_g0.3.flow.png
- stock_owner_s4_0.5_g0.3.png
- stock_owner_s6_0.5_g0.3.flow.png
- stock_owner_s6_0.5_g0.3.png

</details>

### designs/single_exit_v1/results/images/ (19)

Guess: part and assembly views of candidates d0 to d4, airflow comparisons with the Pro and BB Dual, and layer slices. The folder has no README. `designs/single_exit_v1/results/TRIALS_VALIDITY.md` and `designs/single_exit_v1/results/candidate_summaries/` sit beside it.

<details><summary>19 files</summary>

- airflow_sections_compare.png
- airflow_streamlines_compare.png
- d0_assembly_views.png
- d0_part_views.png
- d1_assembly_views.png
- d1_part_views.png
- d2_assembly_views.png
- d2_part_views.png
- d3_assembly_views.png
- d3_part_views.png
- d4_assembly_views.png
- d4_part_views.png
- flow_all_compare.png
- flow_d0_vs_pro_bbdual.png
- flow_d1_vs_pro_bbdual.png
- flow_d2_vs_pro_bbdual.png
- flow_d3_vs_pro_bbdual.png
- flow_d4_vs_pro_bbdual.png
- layer_slices_compare.png

</details>

### designs/split_duct_v0/images/ top level (11)

Guess: comparison pictures from the refold, floor-blend and fan-side batches, and two duct side profiles. No tracked text file names these eleven.

<details><summary>11 files</summary>

- b3d_control_vs_legacy.png
- d0_vs_fs_t35_parts.png
- d0_vs_fs_t35_silhouettes.png
- duct_side_profile.png
- duct_side_profile_ramp.png
- fs_t35_assembly_views.png
- fs_t35_cone_vs_flat.png
- fs_t35_part_views.png
- fs_t35_vs_c20x_layer_slices.png
- refold_c20x_vs_control_cone.png
- refold_c20x_vs_control_flat.png

</details>

### designs/split_duct_v0/images/candidates_2026-11-11/ (12)

Guess: part, assembly, airflow and joint pictures of three single-duct candidates (v2_h05, v2_fs_t35_fl05, v2_h13) from the 2026-11-11 review. `designs/split_duct_v0/images/candidates_2026-11-11/index.html` goes with its folder: it is the only link to these twelve.

<details><summary>12 files</summary>

- v2_fs_t35_fl05_airflow.png
- v2_fs_t35_fl05_assembly_views.png
- v2_fs_t35_fl05_joint.png
- v2_fs_t35_fl05_part_views.png
- v2_h05_airflow.png
- v2_h05_assembly_views.png
- v2_h05_joint.png
- v2_h05_part_views.png
- v2_h13_airflow.png
- v2_h13_assembly_views.png
- v2_h13_joint.png
- v2_h13_part_views.png

</details>

### designs/split_duct_v0/evidence/orientation/ (6)

Guess: print-frame pictures (`d0.png`, `pro_outlet.png`, `stock_hybrid_mount.png`) and support renders at 45 degrees (`supports45_*`), matching the overhang check in `designs/split_duct_v0/reports/OVERHANG_CHECK.md`.

<details><summary>6 files</summary>

- d0.png
- pro_outlet.png
- stock_hybrid_mount.png
- supports45_d0.png
- supports45_pro_outlet.png
- supports45_stock_hybrid_mount.png

</details>

### designs/single_exit_v1/history/stock_and_pro_analysis/ (6)

Guess: 3D and section views of the stock duct, and the branch and Pro sheets. The folder also holds `designs/single_exit_v1/history/stock_and_pro_analysis/review_brief.md` and the draw scripts. The frozen `stock_cross_sections.png` stays here.

<details><summary>6 files</summary>

- branch_sheet.png
- pro_sheet.png
- stock_3d_views.png
- stock_long_sections.png
- stock_slices_nozzle_frame.png
- stock_vertical_sections.png

</details>

## Decisions for the owner

Recommendations first; say if you want otherwise.

- **Scripts that made frozen pictures: delete them too.** `sim/render_cone_vs_flat.py.suspected.dead` (likely maker of nine frozen pictures), `duct/render_compare.py` with its task `render-compare` (likely maker of the two `fs_t35` pictures) and the four `draw_*.py` history scripts. A frozen picture is never redrawn: its tags record the script and commit, and tag `v0-pictures-before-cleanup` keeps the code. Anything needed again is written fresh against today's models.
- **Superseded reports could take their frozen pictures with them.** `AIM_BATCH.md` and `COMBINED_BATCH.md` are errata superseded by `REFOLD_BATCH.md` (folded control), and `CANDIDATE_SIMS.md` is historical. Removing those three reports would cut the frozen pictures from 11 to 5. Not proposed in this PR unless you want it.
- **Code that imports a deleted script** is fixed in this PR: `duct/mouth_yaw_grid.py` gets what it uses from `figures/findings.py` or keeps a small helper of its own; the `mise run render-v6` line and the untracked `hot_end.png` in `docs/HOT_END.md` are removed; task files and doc command lines that name a deleted script are updated.
- **`archive/`** holds 20 more old picture scripts. It is frozen provenance by its own rules and is left alone.
