# Split duct v0: working copy to build the next design from

Starting point: the single-exit low duct family (see `PARENT_SUMMARY.md`, full archive in `../single_exit_v1/`). Default base = **d0** (best first-layer speed); d1 (best uniformity), d2 (most clearance), d3 (with splitter) and d4 (baseline s1) are alongside in `duct/params/`.

## Layout
- `duct/` is a full copy of the code and params. The scripts find the repo through their own location, so they work from here unchanged and write into `duct/out/` of THIS folder.
- `data`, `sim`, `orca`, `openlb_case`, `runs`, `.venv-lbm`, `.venv-opt` are symlinks to the shared repo directories (same inputs, same solver, same Python environments).
- Shared outputs: `runs/` and `openlb_case/` are shared with the parent design. Give new designs distinct names (for example `sd0`, `sd1`, ...) so nothing in the parent is overwritten. Delete finished OpenLB run folders (`openlb_case/stock_fan/duct_<name>`) when you no longer need their VTK files (about 300 MB each).

## Run from this folder (examples)
```
cd designs/split_duct_v0
duct/quick_stock.sh sd0 0,1,2,3 4            # build, fit + clearance check, Orca slice, quick OpenLB run, metrics (params: duct/params/sd0.json)
NO_SLICE=1 PHYS_T=0.06 duct/quick_stock.sh sd0 0,1,2,3 4
```
Heavy jobs run under `/home/claude/workspace/bin/guard` (see the workspace CLAUDE.md); start long jobs with the Bash tool's run_in_background.

## Hard limits baked into the pipeline
Heater-block clearance >= 3.0 mm (BigBox Pro stock bracket is 0.9 mm; never go below that), whole duct >= 0.5 mm above the nozzle tip (`z_min_above_tip` 0.6 in the params lifts any section that dips), no clash with any part other than the base, valid single watertight solid fused to the base.

## Next
Plan the split design (two or more exits, splitter) in a new `duct/params/sd0.json` and, if the geometry needs it, a new builder next to `duct/pro_like_cq.py` (the exit/path/walls/lift logic can be reused).

See also `../single_exit_v1/geometry/step/` for STEP files of d0, d1, d2.
