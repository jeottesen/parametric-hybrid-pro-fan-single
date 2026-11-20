# Working files for the design-evolution page (delete before merge)

- `inventory.md`: every remaining picture outside docs/images, dated from git, sorted, classified render or simulation, paired, with its family.
- `descriptions.json`: one description per picture (each viewed once), its stage (S0-S6 or X, defined in `stages.md`), a readability score and a highlight flag. Stages corrected by review: trial 35 (`fs_t35`) is the bulge (S5); floor-blend `fl05`/`fl10` pictures are the final stage (S6).
- `stages.md`: the stages as the owner described the design's evolution.

Shortlist (proposed, not yet looked at by Claude; check each once before use):

| stage | picture |
|---|---|
| stock baseline | runs/stock_owner7_s0_0.5_g0.3.png, runs/pro_stock_0.5_g0.3.flow.png |
| duct split off the mount | runs/split_proposal_views.png |
| fin dropped, first search | designs/single_exit_v1/results/images/airflow_streamlines_compare.png |
| mouth longer, lower, narrower | designs/single_exit_v1/results/images/d1_part_views.png, designs/split_duct_v0/images/duct_side_profile.png |
| aim on the bed | designs/split_duct_v0/images/cmb_c20x_vs_control_cone.png |
| the bulge | designs/split_duct_v0/images/fs_t35_vs_fl10_silhouettes.png |
| final (single-duct 0.1.0-beta) | designs/split_duct_v0/images/candidates_2026-11-11/v2_fs_t35_fl05_airflow.png, .../v2_fs_t35_fl05_part_views.png |

Gaps: no picture of the square, stock-like start with the fin (its sheets were deleted; tag single-duct-v0.1.0-beta-pictures-before-cleanup keeps branch_sheet.png); the owner's photos of the melted original could fill it.
The page: docs/DESIGN_EVOLUTION.md, a technical doc (writing-docs skill). When the owner gives the go-ahead, pictures it does not use are removed; the page names the pictures tag.
