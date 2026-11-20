# PNG evolution inventory (tracked PNGs outside docs/images/ and archive/)

Repo: `/home/claude/workspace/worktrees/hybrid-fan-airflow-docs-rewrite` (HEAD `3c694eb`, read-only research).

Source list: `git ls-files '*.png'` minus `docs/images/` and `archive/` = 111 files.

Date rule: author date of the commit that first added the file (`git log --diff-filter=A`, earliest), lowered to the sibling run JSON or design folder when that is earlier. Families are from file names (`sim/designs.py` notes confirm the stock, BB Dual, Pro and hybrid_1v6/2v6 meanings).

| date | path | kind | design | family | pair | context doc |
|---|---|---|---|---|---|---|
| 2026-11-02 | `runs/alt_assembly2_bb_dual_shroud.png` | RENDER | BB Dual assembly (2) | BBDUAL | none | `docs/single-duct/FINDINGS_0.1.0.md` |
| 2026-11-02 | `runs/alt_assembly_bb_dual_shroud.png` | RENDER | BB Dual assembly | BBDUAL | none | `docs/single-duct/FINDINGS_0.1.0.md` |
| 2026-11-02 | `runs/bbdual_owner7_s6_0.5_g0.3.flow.png` | SIM | bbdual_owner7_s6 (BB Dual) | BBDUAL | none in tree (bbdual_owner7_s2 pictures deleted 3c694eb) | `docs/single-duct/FINDINGS_0.1.0.md` |
| 2026-11-02 | `runs/flow_compare_3x3.png` | SIM | run compare 3x3 (mixed) | OTHER | none | none found |
| 2026-11-02 | `runs/inlet_views_bbdual7_s2.png` | RENDER | bbdual_owner7_s2 | BBDUAL | bbdual_owner7_s2 SIM deleted 3c694eb (history only) | `docs/single-duct/FINDINGS_0.1.0.md` |
| 2026-11-02 | `runs/inlet_views_bbdual_s2.png` | RENDER | bbdual_owner_s2 | BBDUAL | bbdual_owner_s2 SIM deleted 3c694eb (history only) | `docs/single-duct/FINDINGS_0.1.0.md` |
| 2026-11-02 | `runs/inlet_views_bbdual_s2_zoom.png` | RENDER | bbdual_owner_s2 (zoom) | BBDUAL | bbdual_owner_s2 SIM deleted 3c694eb (history only) | `docs/single-duct/FINDINGS_0.1.0.md` |
| 2026-11-02 | `runs/inlet_views_hybrid_1v6_right_seat.png` | RENDER | hybrid_1v6_right_seat | STOCK | none (sim json only) | none found |
| 2026-11-02 | `runs/inlet_views_hybrid_1v6_right_snug.png` | RENDER | hybrid_1v6_right_snug | STOCK | none (sim json only) | none found |
| 2026-11-02 | `runs/inlet_views_hybrid_1v6_right_snug_zoom.png` | RENDER | hybrid_1v6_right_snug (zoom) | STOCK | none (sim json only) | none found |
| 2026-11-02 | `runs/inlet_views_pro_stock.png` | RENDER | pro_stock | PRO | pro_stock_0.5_g0.3.png | `docs/HOT_END.md` |
| 2026-11-02 | `runs/inlet_views_seated.png` | RENDER | seated (unresolved) | OTHER | none | none found |
| 2026-11-02 | `runs/linkage_views.png` | RENDER | BB Dual linkage (alt shroud) | BBDUAL | none | `data/NOTES.md` |
| 2026-11-02 | `runs/outlet_closeup_bbdual7_s2.png` | RENDER | bbdual_owner7_s2 | BBDUAL | bbdual_owner7_s2 SIM deleted 3c694eb (history only) | `docs/single-duct/FINDINGS_0.1.0.md` |
| 2026-11-02 | `runs/outlet_closeup_bbdual_s2.png` | RENDER | bbdual_owner_s2 | BBDUAL | bbdual_owner_s2 SIM deleted 3c694eb (history only) | `docs/single-duct/FINDINGS_0.1.0.md` |
| 2026-11-02 | `runs/outlet_closeup_seated.png` | RENDER | seated (unresolved) | OTHER | none | none found |
| 2026-11-02 | `runs/outlet_closeup_snug.png` | RENDER | hybrid_1v6_right_snug | STOCK | none (sim json only) | none found |
| 2026-11-02 | `runs/pro_stock_0.5_g0.3.flow.png` | SIM | pro_stock (g0.3 / g3.0 bed) | PRO | render_pro_stock.png, inlet_views_pro_stock.png | `docs/HOT_END.md` |
| 2026-11-02 | `runs/pro_stock_0.5_g0.3.png` | SIM | pro_stock (g0.3 / g3.0 bed) | PRO | render_pro_stock.png, inlet_views_pro_stock.png | `docs/HOT_END.md` |
| 2026-11-02 | `runs/pro_stock_0.5_g3.0.png` | SIM | pro_stock (g0.3 / g3.0 bed) | PRO | same design, other bed (g3.0) | `docs/HOT_END.md` |
| 2026-11-02 | `runs/render_hybrid_1v6_left.png` | RENDER | hybrid_1v6_left | STOCK | none (sim json only) | none found |
| 2026-11-02 | `runs/render_hybrid_1v6_left_seat.png` | RENDER | hybrid_1v6_left_seat | STOCK | none (sim json only) | none found |
| 2026-11-02 | `runs/render_hybrid_1v6_right.png` | RENDER | hybrid_1v6_right | STOCK | none (sim json only) | none found |
| 2026-11-02 | `runs/render_hybrid_1v6_right_seat.png` | RENDER | hybrid_1v6_right_seat | STOCK | none (sim json only) | none found |
| 2026-11-02 | `runs/render_hybrid_2v6.png` | RENDER | hybrid_2v6 | STOCK | none (sim json only) | none found |
| 2026-11-02 | `runs/render_hybrid_2v6_seat.png` | RENDER | hybrid_2v6_seat | STOCK | none (sim json only) | none found |
| 2026-11-02 | `runs/render_pro_stock.png` | RENDER | pro_stock | PRO | pro_stock_0.5_g0.3.png | `docs/HOT_END.md` |
| 2026-11-02 | `runs/sec_pro.png` | RENDER | pro_stock (section) | PRO | none | `docs/HOT_END.md` |
| 2026-11-02 | `runs/sections.png` | OTHER | unknown sections | OTHER | none | none found |
| 2026-11-02 | `runs/sections2.png` | OTHER | unknown sections (2) | OTHER | none | none found |
| 2026-11-02 | `runs/split_proposal_views.png` | RENDER | split proposal (v0) | SPLIT_V0 | none | `designs/split_duct_v0/DESIGN.md` |
| 2026-11-02 | `runs/split_sections.png` | RENDER | split proposal sections (v0) | SPLIT_V0 | none | `designs/split_duct_v0/DESIGN.md` |
| 2026-11-02 | `runs/stack_sections_bbdual.png` | RENDER | BB Dual stack sections | BBDUAL | none | `docs/single-duct/FINDINGS_0.1.0.md` |
| 2026-11-02 | `runs/stack_sections_stock.png` | RENDER | stock stack sections | STOCK | none | `designs/split_duct_v0/reports/MOUNT_HEIGHT_AND_RERUNS.md` |
| 2026-11-02 | `runs/stock_owner7_s0_0.5_g0.3.flow.png` | SIM | stock_owner7_s0 | STOCK | none | `designs/split_duct_v0/reports/MOUNT_HEIGHT_AND_RERUNS.md` |
| 2026-11-02 | `runs/stock_owner7_s0_0.5_g0.3.png` | SIM | stock_owner7_s0 | STOCK | none | `designs/split_duct_v0/reports/MOUNT_HEIGHT_AND_RERUNS.md` |
| 2026-11-02 | `runs/stock_owner7_s2_0.5_g0.3.flow.png` | SIM | stock_owner7_s2 | STOCK | none | `designs/split_duct_v0/reports/MOUNT_HEIGHT_AND_RERUNS.md` |
| 2026-11-02 | `runs/stock_owner7_s2_0.5_g0.3.png` | SIM | stock_owner7_s2 | STOCK | none | `designs/split_duct_v0/reports/MOUNT_HEIGHT_AND_RERUNS.md` |
| 2026-11-02 | `runs/stock_owner7_s4_0.5_g0.3.flow.png` | SIM | stock_owner7_s4 | STOCK | none | `designs/split_duct_v0/reports/MOUNT_HEIGHT_AND_RERUNS.md` |
| 2026-11-02 | `runs/stock_owner7_s4_0.5_g0.3.png` | SIM | stock_owner7_s4 | STOCK | none | `designs/split_duct_v0/reports/MOUNT_HEIGHT_AND_RERUNS.md` |
| 2026-11-02 | `runs/stock_owner7_s6_0.5_g0.3.flow.png` | SIM | stock_owner7_s6 | STOCK | none | `designs/split_duct_v0/reports/MOUNT_HEIGHT_AND_RERUNS.md` |
| 2026-11-02 | `runs/stock_owner7_s6_0.5_g0.3.png` | SIM | stock_owner7_s6 | STOCK | none | `designs/split_duct_v0/reports/MOUNT_HEIGHT_AND_RERUNS.md` |
| 2026-11-02 | `runs/stock_owner_s2_0.5_g0.3.flow.png` | SIM | stock_owner_s2 | STOCK | none | none found |
| 2026-11-02 | `runs/stock_owner_s2_0.5_g0.3.png` | SIM | stock_owner_s2 | STOCK | none | none found |
| 2026-11-02 | `runs/stock_owner_s4_0.5_g0.3.flow.png` | SIM | stock_owner_s4 | STOCK | none | none found |
| 2026-11-02 | `runs/stock_owner_s4_0.5_g0.3.png` | SIM | stock_owner_s4 | STOCK | none | none found |
| 2026-11-02 | `runs/stock_owner_s6_0.5_g0.3.flow.png` | SIM | stock_owner_s6 | STOCK | none | none found |
| 2026-11-03 | `runs/openlb_fan_actuator_0.5_g0.3.flow.png` | SIM | fan model: actuator | FAN | none | `openlb_case/README.md` |
| 2026-11-03 | `runs/openlb_fan_actuator_0.5_g0.3.png` | SIM | fan model: actuator | FAN | none | `openlb_case/README.md` |
| 2026-11-03 | `runs/openlb_fan_bbdual_0.5_g0.3.flow.png` | SIM | fan model: bbdual | FAN | none | `openlb_case/README.md` |
| 2026-11-03 | `runs/openlb_fan_bbdual_0.5_g0.3.png` | SIM | fan model: bbdual | FAN | none | `openlb_case/README.md` |
| 2026-11-03 | `runs/openlb_fan_hollow_capped_0.5_g0.3.flow.png` | SIM | fan model: hollow capped | FAN | none | `openlb_case/README.md` |
| 2026-11-03 | `runs/openlb_fan_hollow_capped_0.5_g0.3.png` | SIM | fan model: hollow capped | FAN | none | `openlb_case/README.md` |
| 2026-11-03 | `runs/openlb_fan_hollow_open_0.5_g0.3.flow.png` | SIM | fan model: hollow open | FAN | none | `openlb_case/README.md` |
| 2026-11-03 | `runs/openlb_fan_hollow_open_0.5_g0.3.png` | SIM | fan model: hollow open | FAN | none | `openlb_case/README.md` |
| 2026-11-03 | `runs/openlb_stl_bounceback_0.5_g0.3.flow.png` | SIM | openlb STL walls: bounceback | SOLVER | none | `openlb_case/README.md` |
| 2026-11-03 | `runs/openlb_stl_bounceback_0.5_g0.3.png` | SIM | openlb STL walls: bounceback | SOLVER | none | `openlb_case/README.md` |
| 2026-11-03 | `runs/openlb_stl_bouzidi_0.5_g0.3.flow.png` | SIM | openlb STL walls: bouzidi | SOLVER | none | `openlb_case/README.md` |
| 2026-11-03 | `runs/openlb_stl_bouzidi_0.5_g0.3.png` | SIM | openlb STL walls: bouzidi | SOLVER | none | `openlb_case/README.md` |
| 2026-11-03 | `runs/openlb_stock_owner7_s0.png` | SIM | stock_owner7_s0 (OpenLB) | STOCK | none (stock_owner7_s0 numba sim also here) | `openlb_case/README.md` |
| 2026-11-03 | `runs/openlb_stock_owner7_s0_0.5_g0.3.flow.png` | SIM | stock_owner7_s0 (OpenLB) | STOCK | none (stock_owner7_s0 numba sim also here) | `openlb_case/README.md` |
| 2026-11-03 | `runs/openlb_stock_owner7_s0_0.5_g0.3.png` | SIM | stock_owner7_s0 (OpenLB) | STOCK | none (stock_owner7_s0 numba sim also here) | `openlb_case/README.md` |
| 2026-11-03 | `runs/openlb_voxel_solidfan_0.5_g0.3.flow.png` | SIM | openlb voxel solid fan | FAN | none | `openlb_case/README.md` |
| 2026-11-03 | `runs/openlb_voxel_solidfan_0.5_g0.3.png` | SIM | openlb voxel solid fan | FAN | none | `openlb_case/README.md` |
| 2026-11-06 | `designs/single_exit_v1/results/images/airflow_sections_compare.png` | SIM | d0-d4 (multi-design compare) | SINGLE_EXIT | none (multi-design) | `designs/single_exit_v1/results/TRIALS_VALIDITY.md` |
| 2026-11-06 | `designs/single_exit_v1/results/images/airflow_streamlines_compare.png` | SIM | d0-d4 (multi-design compare) | SINGLE_EXIT | none (multi-design) | `designs/single_exit_v1/results/TRIALS_VALIDITY.md` |
| 2026-11-06 | `designs/single_exit_v1/results/images/d0_assembly_views.png` | RENDER | d0 (single exit) | SINGLE_EXIT | flow_d0_vs_pro_bbdual.png | `designs/single_exit_v1/results/TRIALS_VALIDITY.md` |
| 2026-11-06 | `designs/single_exit_v1/results/images/d0_part_views.png` | RENDER | d0 (single exit) | SINGLE_EXIT | flow_d0_vs_pro_bbdual.png | `designs/single_exit_v1/results/TRIALS_VALIDITY.md` |
| 2026-11-06 | `designs/single_exit_v1/results/images/d1_assembly_views.png` | RENDER | d1 (single exit) | SINGLE_EXIT | flow_d1_vs_pro_bbdual.png | `designs/single_exit_v1/results/TRIALS_VALIDITY.md` |
| 2026-11-06 | `designs/single_exit_v1/results/images/d1_part_views.png` | RENDER | d1 (single exit) | SINGLE_EXIT | flow_d1_vs_pro_bbdual.png | `designs/single_exit_v1/results/TRIALS_VALIDITY.md` |
| 2026-11-06 | `designs/single_exit_v1/results/images/d2_assembly_views.png` | RENDER | d2 (single exit) | SINGLE_EXIT | flow_d2_vs_pro_bbdual.png | `designs/single_exit_v1/results/TRIALS_VALIDITY.md` |
| 2026-11-06 | `designs/single_exit_v1/results/images/d2_part_views.png` | RENDER | d2 (single exit) | SINGLE_EXIT | flow_d2_vs_pro_bbdual.png | `designs/single_exit_v1/results/TRIALS_VALIDITY.md` |
| 2026-11-06 | `designs/single_exit_v1/results/images/d3_assembly_views.png` | RENDER | d3 (single exit) | SINGLE_EXIT | flow_d3_vs_pro_bbdual.png | `designs/single_exit_v1/results/TRIALS_VALIDITY.md` |
| 2026-11-06 | `designs/single_exit_v1/results/images/d3_part_views.png` | RENDER | d3 (single exit) | SINGLE_EXIT | flow_d3_vs_pro_bbdual.png | `designs/single_exit_v1/results/TRIALS_VALIDITY.md` |
| 2026-11-06 | `designs/single_exit_v1/results/images/d4_assembly_views.png` | RENDER | d4 (single exit) | SINGLE_EXIT | flow_d4_vs_pro_bbdual.png | `designs/single_exit_v1/results/TRIALS_VALIDITY.md` |
| 2026-11-06 | `designs/single_exit_v1/results/images/d4_part_views.png` | RENDER | d4 (single exit) | SINGLE_EXIT | flow_d4_vs_pro_bbdual.png | `designs/single_exit_v1/results/TRIALS_VALIDITY.md` |
| 2026-11-06 | `designs/single_exit_v1/results/images/flow_all_compare.png` | SIM | d0-d4 (multi-design compare) | SINGLE_EXIT | none (multi-design) | `designs/single_exit_v1/results/TRIALS_VALIDITY.md` |
| 2026-11-06 | `designs/single_exit_v1/results/images/flow_d0_vs_pro_bbdual.png` | SIM | d0 vs pro + bbdual | SINGLE_EXIT | d0_assembly_views.png, d0_part_views.png | `designs/single_exit_v1/results/TRIALS_VALIDITY.md` |
| 2026-11-06 | `designs/single_exit_v1/results/images/flow_d1_vs_pro_bbdual.png` | SIM | d1 vs pro + bbdual | SINGLE_EXIT | d1_assembly_views.png, d1_part_views.png | `designs/single_exit_v1/results/TRIALS_VALIDITY.md` |
| 2026-11-06 | `designs/single_exit_v1/results/images/flow_d2_vs_pro_bbdual.png` | SIM | d2 vs pro + bbdual | SINGLE_EXIT | d2_assembly_views.png, d2_part_views.png | `designs/single_exit_v1/results/TRIALS_VALIDITY.md` |
| 2026-11-06 | `designs/single_exit_v1/results/images/flow_d3_vs_pro_bbdual.png` | SIM | d3 vs pro + bbdual | SINGLE_EXIT | d3_assembly_views.png, d3_part_views.png | `designs/single_exit_v1/results/TRIALS_VALIDITY.md` |
| 2026-11-06 | `designs/single_exit_v1/results/images/flow_d4_vs_pro_bbdual.png` | SIM | d4 vs pro + bbdual | SINGLE_EXIT | d4_assembly_views.png, d4_part_views.png | `designs/single_exit_v1/results/TRIALS_VALIDITY.md` |
| 2026-11-06 | `designs/single_exit_v1/results/images/layer_slices_compare.png` | SIM | d0-d4 (multi-design compare) | SINGLE_EXIT | none (multi-design) | `designs/single_exit_v1/results/TRIALS_VALIDITY.md` |
| 2026-11-07 | `designs/split_duct_v0/images/aim_a10t_vs_control_flat.png` | SIM | v2_aim_a10t vs control (flat) | SPLIT_V0 | none | `designs/split_duct_v0/reports/AIM_BATCH.md` |
| 2026-11-07 | `designs/split_duct_v0/images/b3d_control_vs_legacy.png` | OTHER | v2_d0_b3d_c36 vs legacy (name only) | SPLIT_V0 | none | `designs/split_duct_v0/reports/FIDELITY_CHECK.md` |
| 2026-11-07 | `designs/split_duct_v0/images/cmb_c20x_vs_control_cone.png` | SIM | v2_cmb_c20x vs control (cone) | SPLIT_V0 | none | `designs/split_duct_v0/reports/COMBINED_BATCH.md` |
| 2026-11-07 | `designs/split_duct_v0/images/cmb_c20x_vs_control_flat.png` | SIM | v2_cmb_c20x vs control (flat) | SPLIT_V0 | none | `designs/split_duct_v0/reports/COMBINED_BATCH.md` |
| 2026-11-07 | `designs/split_duct_v0/images/d0_cone_vs_flat.png` | SIM | d0 legacy path, cone vs flat | SPLIT_V0 | none | `designs/split_duct_v0/reports/CONE_VS_FLAT.md` |
| 2026-11-07 | `designs/split_duct_v0/images/d0_spire_vs_flat.png` | SIM | d0 legacy path, spire vs flat | SPLIT_V0 | none | `designs/split_duct_v0/reports/CONE_VS_FLAT.md` |
| 2026-11-07 | `designs/split_duct_v0/images/geo_w138_flat_vs_cone.png` | SIM | geo w138 (legacy-path candidate) | SPLIT_V0 | none | `designs/split_duct_v0/reports/CANDIDATE_SIMS.md` |
| 2026-11-07 | `designs/split_duct_v0/images/geo_w55_flat_vs_cone.png` | SIM | geo w55 (legacy-path candidate) | SPLIT_V0 | none | `designs/split_duct_v0/reports/CANDIDATE_SIMS.md` |
| 2026-11-08 | `designs/split_duct_v0/images/duct_side_profile.png` | RENDER | v0 duct side profile | SPLIT_V0 | none | `designs/split_duct_v0/DESIGN.md` |
| 2026-11-08 | `designs/split_duct_v0/images/refold_c20x_vs_control_cone.png` | SIM | v2_cmb_c20x refold vs control (cone) | SPLIT_V0 | none | `designs/split_duct_v0/reports/REFOLD_BATCH.md` |
| 2026-11-08 | `designs/split_duct_v0/images/refold_c20x_vs_control_flat.png` | SIM | v2_cmb_c20x refold vs control (flat) | SPLIT_V0 | none | `designs/split_duct_v0/reports/REFOLD_BATCH.md` |
| 2026-11-09 | `designs/split_duct_v0/images/fs_t35_assembly_views.png` | RENDER | v2_fs_t35 (trial 35) | SPLIT_V0 | fs_t35_cone_vs_flat.png | `designs/split_duct_v0/reports/FLOOR_BLEND.md` |
| 2026-11-09 | `designs/split_duct_v0/images/fs_t35_cone_vs_flat.png` | SIM | v2_fs_t35 (trial 35) cone vs flat | SPLIT_V0 | fs_t35_assembly_views.png, fs_t35_part_views.png | `designs/split_duct_v0/reports/FLOOR_BLEND.md` |
| 2026-11-09 | `designs/split_duct_v0/images/fs_t35_part_views.png` | RENDER | v2_fs_t35 (trial 35) | SPLIT_V0 | fs_t35_cone_vs_flat.png | `designs/split_duct_v0/reports/FLOOR_BLEND.md` |
| 2026-11-09 | `designs/split_duct_v0/images/fs_t35_vs_c20x_layer_slices.png` | SIM | v2_fs_t35 vs v2_cmb_c20x (layer slices) | SPLIT_V0 | none | `designs/split_duct_v0/reports/FLOOR_BLEND.md` |
| 2026-11-09 | `designs/split_duct_v0/images/fs_t35_vs_fl10_parts.png` | RENDER | v2_fs_t35 vs v2_fs_t35_fl10 (parts) | SPLIT_V0 | none | `designs/split_duct_v0/reports/FLOOR_BLEND.md` |
| 2026-11-09 | `designs/split_duct_v0/images/fs_t35_vs_fl10_silhouettes.png` | RENDER | v2_fs_t35 vs v2_fs_t35_fl10 (silhouettes) | SPLIT_V0 | none | `designs/split_duct_v0/reports/FLOOR_BLEND.md` |
| 2026-11-11 | `designs/split_duct_v0/images/candidates_2026-11-11/v2_fs_t35_fl05_airflow.png` | SIM | v2_fs_t35_fl05 (trial 35, fl05) | SPLIT_V0 | v2_fs_t35_fl05_assembly_views.png, v2_fs_t35_fl05_part_views.png | `designs/split_duct_v0/images/candidates_2026-11-11/index.html` |
| 2026-11-11 | `designs/split_duct_v0/images/candidates_2026-11-11/v2_fs_t35_fl05_assembly_views.png` | RENDER | v2_fs_t35_fl05 (trial 35, fl05) | SPLIT_V0 | v2_fs_t35_fl05_airflow.png | `designs/split_duct_v0/images/candidates_2026-11-11/index.html` |
| 2026-11-11 | `designs/split_duct_v0/images/candidates_2026-11-11/v2_fs_t35_fl05_part_views.png` | RENDER | v2_fs_t35_fl05 (trial 35, fl05) | SPLIT_V0 | v2_fs_t35_fl05_airflow.png | `designs/split_duct_v0/images/candidates_2026-11-11/index.html` |
| 2026-11-11 | `designs/split_duct_v0/images/candidates_2026-11-11/v2_h05_airflow.png` | SIM | v2_h05 | SPLIT_V0 | v2_h05_assembly_views.png, v2_h05_part_views.png, v2_h05_joint.png | `designs/split_duct_v0/images/candidates_2026-11-11/index.html` |
| 2026-11-11 | `designs/split_duct_v0/images/candidates_2026-11-11/v2_h05_assembly_views.png` | RENDER | v2_h05 | SPLIT_V0 | v2_h05_airflow.png | `designs/split_duct_v0/images/candidates_2026-11-11/index.html` |
| 2026-11-11 | `designs/split_duct_v0/images/candidates_2026-11-11/v2_h05_joint.png` | RENDER | v2_h05 | SPLIT_V0 | v2_h05_airflow.png | `designs/split_duct_v0/images/candidates_2026-11-11/index.html` |
| 2026-11-11 | `designs/split_duct_v0/images/candidates_2026-11-11/v2_h05_part_views.png` | RENDER | v2_h05 | SPLIT_V0 | v2_h05_airflow.png | `designs/split_duct_v0/images/candidates_2026-11-11/index.html` |
| 2026-11-11 | `designs/split_duct_v0/images/candidates_2026-11-11/v2_h13_airflow.png` | SIM | v2_h13 | SPLIT_V0 | v2_h13_assembly_views.png, v2_h13_part_views.png, v2_h13_joint.png | `designs/split_duct_v0/images/candidates_2026-11-11/index.html` |
| 2026-11-11 | `designs/split_duct_v0/images/candidates_2026-11-11/v2_h13_assembly_views.png` | RENDER | v2_h13 | SPLIT_V0 | v2_h13_airflow.png | `designs/split_duct_v0/images/candidates_2026-11-11/index.html` |
| 2026-11-11 | `designs/split_duct_v0/images/candidates_2026-11-11/v2_h13_joint.png` | RENDER | v2_h13 | SPLIT_V0 | v2_h13_airflow.png | `designs/split_duct_v0/images/candidates_2026-11-11/index.html` |
| 2026-11-11 | `designs/split_duct_v0/images/candidates_2026-11-11/v2_h13_part_views.png` | RENDER | v2_h13 | SPLIT_V0 | v2_h13_airflow.png | `designs/split_duct_v0/images/candidates_2026-11-11/index.html` |

## Families and date ranges

| family | count | earliest | latest | what it is |
|---|---|---|---|---|
| STOCK | 27 | 2026-11-02 | 2026-11-03 | stock Hybrid mount with the owner's blower (stock_owner*, stock_owner7*), Hybrid v2 fan mount variants (hybrid_1v6/2v6), OpenLB run of stock_owner7_s0 |
| PRO | 6 | 2026-11-02 | 2026-11-02 | BigBox Pro single-head bracket (pro_stock) |
| BBDUAL | 10 | 2026-11-02 | 2026-11-02 | third-party semicircular BB Dual shroud (bbdual*, alt_* assemblies, linkage) |
| SINGLE_EXIT | 19 | 2026-11-06 | 2026-11-06 | frozen single-exit family d0-d4 vs pro_bbdual (designs/single_exit_v1) |
| SPLIT_V0 | 30 | 2026-11-02 | 2026-11-11 | split duct v0 search designs (fs_t35, c20x, h05, h13, fl05, aim, cmb, refold) and legacy-path d0/geo candidates in the split folder |
| FAN | 10 | 2026-11-03 | 2026-11-03 | OpenLB fan-model tests (actuator, bbdual shroud, hollow capped/open, voxel solid fan) |
| SOLVER | 4 | 2026-11-03 | 2026-11-03 | OpenLB wall-treatment comparison (bounceback vs bouzidi) |
| OTHER | 5 | 2026-11-02 | 2026-11-02 | compare or section pictures whose design cannot be read from the name |

Kind counts: RENDER 50, SIM 58, OTHER 3.

Design-level SIM/RENDER pairs in the tree: 10 (pro_stock 2 renders; d0 to d4 single-exit; v2_fs_t35_fl05, v2_h05, v2_h13 candidates; v2_fs_t35 trial 35 in split_duct_v0/images). Same-name d0 in single_exit_v1 and split_duct_v0 are different designs and are not paired.

## Not dated or not classified

- `runs/sections.png`, `runs/sections2.png`: no design or kind in the name (OTHER); no doc cites them.
- `runs/flow_compare_3x3.png`: SIM by name (compare), but mixed runs, so no single family (OTHER).
- `runs/inlet_views_seated.png`, `runs/outlet_closeup_seated.png`: the design is not in the name; likely the hybrid_1v6_right_seat run but unconfirmed (OTHER).
- `designs/split_duct_v0/images/b3d_control_vs_legacy.png`: SIM vs RENDER unclear from the name, design taken from `designs/split_duct_v0/reports/FIDELITY_CHECK.md` (v2_d0_b3d_c36); not dated beyond its commit.
- Context doc `none found` for the stock_owner_s* and hybrid_1v6/2v6 runs: only `sim/designs.py` notes describe them; no markdown cites them.
- Kind for `single_exit` `layer_slices_compare` and `airflow_*` is SIM by the sections-of-a-run rule; no other doc describes them.

## Notes on the count

- The brief said about 131 files; HEAD tracks 111. Commit `3c694eb` (2026-11-20) deletes 76 more pictures from the tree, and the 131 figure looks like the count before that deletion, so the deleted items are not in this table. Some sibling pictures (bbdual_owner7_s0/s2/s4, bbdual_owner_s2/s4/s6) are gone at HEAD, so their pairs exist only in history.
- The recent commits `fa0d03c`/`45dc98d` (2026-11-20) restore the tree after an empty commit and move picture review to issue #11, so the add dates above come from the first add, not the restore.
