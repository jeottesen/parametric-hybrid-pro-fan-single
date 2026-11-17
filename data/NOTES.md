# Notes

## Third-party model kept out of the repository: the semicircular alternative duct
- **Model:** "BB Dual with original Z Stop Position Part Fan Shroud" by SpoonUnit, <https://www.thingiverse.com/thing:1869814>, licensed under the Creative Commons Attribution licence (CC BY). The downloaded file is `BB_Dual_with_original_Z_Stop_Position_Part_Fan_Shroud.stl`; the working folder calls it `data/alt/BB_Dual_original_Z_Stop_Part_Fan_Shroud.stl`.
- **Used for:** the comparison of the project's duct with a semicircular alternative (design names `bbdual_*`, `sim/designs.py`; `docs/analysis/06_airflow_comparison.md`). The markdown calls it "the semicircular alternative duct".
- **Changes made by this project:** the shroud was placed on the Hybrid mount holes, cut and shifted (the copies `data/alt/assembly*/shroud*.stl`, `data/alt/linkage/s*/shroud.stl`, `data/alt/split/base_bbdual.stl` and `data/alt/split/duct_bbdual_original.stl` are derived from it). All airflow results are this project's own simulations, not the author's.
- **Not committed:** the file and all its derived copies were purged from the git history (2026-11-17) so that no licence question arises, and `.gitignore` keeps them out. They stay in the owner's working folders because the `bbdual_*` designs and `duct/check_duct.py` read them. To use them elsewhere, download the model from the link above, keep the attribution, and place the derived copies from the owner's folder (the placement scripts are in `archive/`; there is no single command that regenerates them).
- Pictures and result files that show or were made from the shroud (`runs/*bbdual*`, `designs/single_exit_v1/results/images/flow_*_vs_pro_bbdual.png`) remain in the history; they show this project's simulations of it.

- Fan seating (Hybrid v2): the file's fan and the mount's ear holes share axis (0, 0.91, -0.42) but the fan sits 4.5 mm off along it. Fan ear holes (3 mm): (284.4,-207.1,507.2) (319.8,-207.1,507.2) (284.4,-222.0,475.1);
  mount holes: (284.4,-203.3,504.7) (319.1,-203.3,504.7) (284.4,-217.9,473.2). Least-squares translation (-0.23, 3.9, -2.3), residuals <= 0.5 mm (the hole pitch differs by 0.7 mm). `*_seat` designs use it.
