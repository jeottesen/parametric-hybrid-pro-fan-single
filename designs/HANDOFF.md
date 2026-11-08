# Handoff: duct design, where it stands (2026-11-06)

State: the single-exit low duct for the single-V6 Hybrid head is finished and archived; the next design (split, two-arm duct) is planned on paper only. No new simulation, build or search has been started since the overnight run. Everything is in the local repo worktree `worktrees/hybrid-fan-airflow-hybrid-v2`, uncommitted (`designs/` and `duct/` are untracked).

## Done
- Five candidates from a 60-trial Optuna search and settled 0.06 s OpenLB runs: d0 (best first-layer speed 1.05 m/s), d1 (best uniformity 0.56), d2 (most clearance 6.1 mm), d3 (runner-up with splitter), d4 (baseline s1, lifted).
- All beat the stock Hybrid near the nozzle; first-layer speed 0.74 to 1.05 m/s, uniformity 0.28 to 0.56, clearance to the heater block 3.0 to 6.1 mm (Pro stock 0.9 mm; our hard limit 3.0 mm). Slices (fixed profile, 2026-11-06): 2.4 to 6.1 % support, none inside the passages, about 50 min, 12.3 to 12.7 g.
- STEP: `designs/single_exit_v1/geometry/step/{d0,d1,d2}_duct_only.step`. Archive, trial table, renders, history and next steps: `designs/single_exit_v1/` (start with `SUMMARY.md`).

## Planned, not started
`designs/split_duct_v0/DESIGN.md` (revisions R1 to R5):
- cone-under-the-nozzle test surface (bed lowered about 12 mm, 45 degree truncated cone) and a nozzle-wash metric;
- cooling-power objective (area-mean speed^0.6) plus 8-sector uniformity; total flow as a soft guard;
- fillets, smoothing and extra parameters first, in a rebuilt single duct (base v2); then the dual version: a trunk from the fan outlet to the nozzle's centre plane (x = 0), then two arms mirrored about it (symmetry is a switch);
- printability: no supports inside the passages (hard), minimise outside support, checked at a 45 degree overhang in the print frame (the profile threshold is 30; raising it is stricter, confirm with two test slopes). Measured 2026-11-05: the fixed mount base alone needs 0 mm3 of support ring-plate-flat, so all candidate support comes from the duct.

## Next steps, in order
1. Print-frame overhang checker (inside-passage vs outside, at 30 and 45 degrees) and the two test slices (40 and 50 degree slopes).
2. Run it on d0 to d4 to see where their supports are.
3. Base v2 builder with the new parameters and fillets; reproduce d0 within 2 %.
4. Cone scenario and new metrics; re-baseline d0 to d4.
5. Dual version on base v2.
Items 1 and 2 done 2026-11-06, see `designs/split_duct_v0/results/OVERHANG_CHECK.md`: `duct/overhang_check.py`, angle convention confirmed (higher threshold = stricter); all of d0 to d4 have 245 to 340 mm2 of passage ceiling under 30 degrees. Next: item 3.

## Working rules
- Heavy jobs through `/home/claude/workspace/bin/guard`; long jobs with Bash `run_in_background` (tasks end after 2 hours, so searches run in about 100 minute chunks).
- Venvs: `.venv-lbm` (trimesh, manifold3d), `/home/claude/workspace/herome-analysis/.venv` (cadquery, matplotlib), `.venv-opt` (optuna, scipy).
- The front of the printer is assumed to be -Y; the fan is on +Y.
- Do not start sims or searches without the owner's go-ahead (credits are low).

## Slicer
Profile, tools and support results: `designs/split_duct_v0/results/SLICER_PROFILE.md` (normal supports, build plate only, 45 degrees, 0.25 mm layers). Open: print a passage coupon; passage roofs must be self-supporting in base v2 (DESIGN.md R5.2, R6).

## Base v2 status (2026-11-06, later)
Step 3 groundwork is in `duct/base_v2_cq.py` (check with `duct/check_v2.py <name> [--ref d0]`; params `duct/params/v2_d0_*.json`). `legacy` + flat roof reproduces d0 exactly. The gable/teardrop roof toggle (`section.roof.style`) works but is experimental and does not yet cut passage overhang; tuning it is deferred to the optimizer. `bezier3d` (level-floor frames, waypoint, exit aim) builds valid solids and is the base for the split arms, but is not a d0 reproduction and not yet simulated. Step 4 (cone scenario, 8-sector/cooling-power/nozzle-wash metrics, support terms in the optimizer score, re-baseline d0 to d4) is NOT started; needs the owner's go-ahead for sims.

Update (2026-11-07): base v2 is complete as groundwork: superellipse sections, smoothed flange blend (stands in for the base fillet), exit lip, wall profile, contraction exponent, waypoint, exit aim and roll are all implemented and pass `duct/check_v2.py --variants`; reference in `designs/split_duct_v0/BASE_V2_PARAMS.md`. `build_stock_like.py` now drops zero-volume sliver shells (seen on bezier3d meshes). Roof tuning is deferred to the optimizer (end of the work). Next: step 4 (cone scenario, metrics, optimizer scoring incl. support terms, re-baseline d0 to d4), which needs sims and the owner's go-ahead.

Update (2026-11-07, step 4): done: cone scenario (`SCENARIO=cone` in `openlb_case/stock_stl/build_fluid_stl.py`, `make_cone_base.py`), v2 metrics `sim/post_v2.py` (cooling power, 8-sector uniformity, nozzle wash), scoring `duct/score_v2.py` (5 objectives, hard constraints incl. passage overhang), loop `duct/quick_v2.sh` (SCENARIO flat|cone, NO_SIM=1 for geometry only), search `duct/search_v2.py` (stages geometry / full; not run beyond a 3-trial smoke). d0 run in both scenarios: `designs/split_duct_v0/results/CONE_VS_FLAT.md`. Not done: d1 to d4 in the cone (needed to see whether the flat-bed ranking misleads us), WASH_LIMIT from the baseline, a finer-grid check of the cone, the roof search itself (suggested first call: `search_v2.py geometry 60`, no sims, about 10 s per trial).

Update (2026-11-07, geometry search): `designs/split_duct_v0/results/GEOMETRY_SEARCH.md`. 146 trials, no sims: passage overhang at 45 deg falls from 345 (d0) to about 190 (30 deg: 245 to 123) and plateaus; zero is not reachable for the single duct. Optimizer chose a rounded superellipse (n = 3) flat-roof section; gable/teardrop roofs did not help. Candidates `duct/params/v2_geo_w138/w126/w55.json` (not simulated). Recommended criterion: graded constraint on the 30 deg passage area (e.g. <= 150 mm2), 45 deg area as an objective, coupon print to confirm; hard zero for the split phase. Next: simulate the three candidates in the cone/spire and flat, then decide.

Update (2026-11-07, candidate sims): `designs/split_duct_v0/results/CANDIDATE_SIMS.md`. w55/w138/w126 simulated in flat and cone: w55 loses 11 to 17 % cooling power against d0 for -26 % passage overhang; w138 and w126 lose 40 to 60 %. So the geometry-only front is not a selection tool; the full search (airflow + overhang, 30 deg passage constraint, `search_v2.py full`) is the next step. `score_v2` exit area now comes from `check_v2`.

Update (2026-11-07, aim batch): `designs/split_duct_v0/results/AIM_BATCH.md`. The first bezier3d sims were invalid (duct lost in the fluid-domain mesh repair; fixed, guard added in quick_v2.sh); rerun valid. Aiming the mouth down (10 to 20 deg, exit moved back for clearance) and a thinner mouth raise net score (cooling power minus 0.5 x hot-end shell air) from 0.94/1.01 (control flat/cone) to 1.06 (a10t flat) and 1.21 (a20 cone); the front sectors stay weak. Next: combine tilt and thin mouth, add aim + mouth height to the full search in bezier3d mode, then the split duct for the front.

Update (2026-11-07, combined batch): `designs/split_duct_v0/results/COMBINED_BATCH.md`. c20x (aim 20 deg, exit +3 mm, mouth 3.5 mm) is the best so far: net 1.11 flat / 1.46 cone (legacy d0 0.97 / 0.96), low-flow share 40 % / 70 %, hot-end wash 0.14 / 0.07; fan 0.79 L/s, exit 58 mm2. The front sectors stay weak (uniformity8 falls to 0.05 to 0.08), which needs the split duct. A second lost-duct failure (STL round trip breaking mesh topology) was fixed by an exact mesh npz next to the print STL; quick_v2.sh stops a run whose duct volume does not match. Next: full search in bezier3d with aim, mouth height, uniformity8 as an objective; then the dual version.

Update (2026-11-08, review follow-up, items 1-2): `duct/geom/invariants.py` now stops runs at stage boundaries: fold predictor (check_v2: negative station advance = folded loft; reproduced the reviewer's numbers, e.g. c20x -2.45 mm; legacy w55 -0.45 mm; d0 clean), even-odd vs signed volume of the lofted shells (build_stock_like), boolean/fuse balance, minimum base bond (MIN_BOND_MM3 5), honest sliver drops, duct-in-solver-grid and unloaded-fan flag (post_v2/score_v2: result marked INVALID). Consequence: every bezier3d design (c20x, a20, ... ) and w55 now FAIL check_v2 (ALLOW_FOLD=1 / ALLOW_INVALID=1 override for old-result reproduction); the 12-variant suite shows 5 fold failures (shrink_exp and the four bezier3d ones). Old search: 30 of 56 complete trials ran without the duct (`designs/single_exit_v1/results/TRIALS_VALIDITY.md`). Next: path layer (true-tangent frames, lift inside the curve, arc-length stations) and the base-footprint flange.
