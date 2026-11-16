# Split duct: design doc (idea on paper, nothing built yet)

**STATUS (2026-11-08): the plan below is largely executed up to the split.** Current state and next steps: the GitHub issues (the split duct plan is #17). What became of each part:
| part | status |
|---|---|
| R1 cone scenario (and a thin spire variant) | done: `CONE_VS_FLAT.md`; the flat-bed and cone numbers are both used, the search runs on the cone |
| R2 cooling-power objective (speed^0.6) + 8-sector uniformity + nozzle wash | done in `sim/post_v2.py` / `duct/score_v2.py`; nozzle wash became hot-end wash (nozzle, break, block, heat sink) and feeds `net_score`; ring and front-coverage metrics added for two jets |
| R3 order (single duct first, then dual) | followed: base v2 built, re-baselined (`REFOLD_BATCH.md`); the dual version is the next big step |
| R4 symmetry about x = 0 with a trunk | NOT built; requirements and risks in `DESIGN_REVIEW_opus.md` section F and issue #17 |
| R5 smoothing, new parameters, printability | done (fillets, superellipse, roofs experimental, flange ears, aim, placement); **R5.2 "no support inside passages" could not be met by a single duct** (best 190 mm2 under 30 degrees): the criterion is now an objective with a cap of 350 mm2 (`GEOMETRY_SEARCH_V2.md`, owner decision 2026-11-08); outside support is reported only |
| R6 slicer profile and roofs | profile done (`SLICER_PROFILE.md`); the printed passage coupon is still open |
| "Plan 0-4" (builder, baseline, search, refine, robustness) | done for the single duct except the full search itself (next step N1); robustness (fan curve +-30 %, grid refinement) still open |
Everything said below about "nothing built yet", `duct/split_like_cq.py`, `sd0` names and the old file layout is the original idea of 2026-11-04 and has not been updated line by line.

Written 2026-11-04 so the idea is captured before any credits are spent on it. Parent: the single-exit low duct, see `PARENT_SUMMARY.md` (full archive in `../single_exit_v1/`). Default starting design: **d0**.

## The idea (owner's)
Take the root single-exit duct and split it down the middle into two branches. Start squarish and somewhat aerodynamic, then let the optimizer evolve it. The theory: it will slowly turn into two small, focused ducts that curve around the nozzle and point straight at the bed from both sides. The parametrization has to allow that whole path, from "one duct with a wall down the middle" to "two separate arms wrapping the nozzle", without us having to change the code in between.

## Why this could work, and what to watch
- Today's weak spot is the front side (-Y): in all five candidates the weakest quadrant is -Y, uniformity 0.28 to 0.56. A single jet from the fan side has to travel past the nozzle to reach the front. Two jets from both sides each have a short, direct path to the front-facing quadrants.
- The Pro bracket already uses converging side arms with a V splitter, but it is far from the nozzle's front and weak in our metrics, so geometry alone is not enough: aim (down toward the first layer, not above it) matters as much as the side arrangement.
- Risk: splitting halves the area of each exit. If the total exit area drops under about 60 mm2 the fan runs at high pressure and low flow (the stock Hybrid's two 31 mm2 exits gave 0.68 L/s at 68 Pa). The objective has to see both speed and flow, not speed alone.
- Risk: wrapping brings material toward the heater block. Hard limit stays: clearance >= 3.0 mm (Pro stock 0.9 mm, never below that), nothing below 0.6 mm above the tip.
- Risk: the optimizer can exploit the metric (jets that miss the sampled layer region, or near-zero airflow with a noisy "uniform" ratio, as seen 6 times in the last search). Keep the guards from the last study and add the ones below.

## Geometry: how it is parametrised
Reuse the proven pieces of `duct/pro_like_cq.py` (rectangular sections along a path, wall thickness, floor lip, the lift that keeps every section above the tip, base overlap and end extension so the booleans open the ends) and generalise the path.

1. **Entry (fixed).** The fan outlet at the fixed base: 27.3 x 16.8 mm, centre at about (x -18.4, y 32.9, z 15.3) in the nozzle frame, flow direction (0, -0.42, -0.91). Split into two half-entries of about 13.3 x 16.8 mm either side of a splitter wall (thickness parameter, start 1.5 mm). The flange over the base lugs stays as in d0.
2. **Two branches, A and B**, each a lofted channel along its own 3D Bezier path from its half-entry. The path generalises from "in the y-z plane" to a full 3D curve with a parallel-transport frame (keep the section's up axis near world Z so the floor stays flat). Per-branch parameters:
   - exit position around the nozzle in polar form: radius r_exit (start 12 mm; lower bound set by the clearance), azimuth phi_exit (0 deg = the fan side +Y, 90 deg = +X, -90 deg = -X, 180 deg = the front -Y), height z_exit of the exit centre above the tip;
   - exit aim: elevation below horizontal alpha (0 to 90 deg) and azimuth of the aim relative to the radial direction (so a jet can point at the nozzle axis, past it, or tangentially);
   - one waypoint (r_mid, phi_mid, z_mid) that the path passes near, so the arm can swing around the heater block before reaching the exit; a flag turns it off for the simple "squareish" start;
   - lead-in and lead-out lengths (tangent strength at the entry and at the exit);
   - exit width and height, and where along the path the contraction starts and how fast it goes;
   - section shape: a superellipse exponent n from 2 (rounded) to about 8 (squareish) so the section can start rectangular and round over; wall thickness (1.2 to 2.0 mm), floor lip.
3. **Symmetry switch.** Start with each branch free (about 12 parameters each). Optional tie: branch B = branch A mirrored about a plane at x = x_m (a parameter), to halve the search space when we want a symmetric result. The fan outlet centre is NOT on the nozzle's x = 0 plane, so the mirror plane is a free parameter, not a given.
4. **Splitter.** Splitter wall between the two half-entries, thickness 1.0 to 2.0 mm, running a length s_split from the entry before the branches separate (0 mm = they separate at once, large = one duct for a while then split). This is the knob that moves the design from "one duct with a wall" to "two arms".

### Start point (baseline, trial 0)
Exactly d0 split in the middle: both branches follow d0's path with half the entry and half the exit width each, adjacent, a 1.5 mm wall between, no waypoint, squareish sections (n = 8). It should behave like d0 (first-layer about 1.05 m/s, uniformity about 0.32). If it does not, the builder is wrong, not the idea; fix before searching.

### Starting ranges (suggestions, to revise at the start of the work)
exit radius 10 to 22 mm; phi_exit -150 to 150 deg; z_exit (bottom of the exit) 1.7 to 3.5 mm; alpha 0 to 60 deg; exit w 3 to 14 mm; exit h 3 to 8 mm; per-branch exit area 15 to 80 mm2; wall 1.2 to 2.0 mm; n 2 to 8; waypoint radius 12 to 25 mm and phi in the range of its branch's side.

## Checks every candidate must pass before a sim (all cheap)
Clearance to the heater block >= 3.0 mm and to the nozzle part and heat break (add: to the heat sink fins too); whole duct >= 0.6 mm above the tip; no clash with the V6, carriage, bearing traps, IR mount, fan; branches must not intersect each other (manifold intersection volume zero) beyond the splitter; single watertight solid fused to the base; minimum wall >= 1.2 mm and minimum inner dimension >= 3 mm (printability and clogging); path bend radius at least 0.6 x the local section height (a tighter bend folds the loft; the single-exit builder survived because its bends were mild); total exit area >= 40 mm2 (anti-choke guard).

## Objectives (maximise) and how they change
Keep: first-layer speed (0 to 1 mm above the bed, r 3 to 12 mm), heater-block clearance (capped at 8).
Change: uniformity from 4 quadrants to **8 sectors** (two jets need a finer ring; weakest/strongest of 8). Add: **delivered momentum in the layer** or mass flux through the first-layer disc (so a design cannot win by throwing a tiny fast jet at a small area) and the **fan operating point** as a soft guard (Q >= 0.6 L/s). Print metrics (support %, time) computed for finalists, as before; optional later as a fourth objective.
Selection rule at the end: Pareto front, then drop designs under 40 % of the best layer speed, then pick by the owner's priorities.

## Plan
0. **Builder (the real work, about one session).** `duct/split_like_cq.py`: 3D path with parallel-transport frames, two branches, splitter, superellipse sections, exit aim, lift, per-branch constraints, plus a fast geometry self-check (watertight, bodies, clearance, branch separation). Unit-test on d0 reproduction (volume within 2 %).
1. **Baseline.** Run the split-d0 trial through `quick_stock.sh`-style pipeline; compare with d0.
2. **Search.** Latin hypercube for the first 20 trials, then TPE for 40 to 60 more; chunked runs of about 100 minutes (background tasks die at 2 hours). Each trial about 5 to 6 minutes on 4 cores, so 60 trials is about 6 hours. To save credits: one chunk-restart turn per chunk and no hourly monitoring (the completion notice is enough), or one cheap scheduled restart.
3. **Refine.** Narrow the ranges around the front-runners and run 20 to 30 more trials; settle the top 5 at 0.06 s with slicing.
4. **Robustness.** Fan curve +-30 %, grid refinement on the best two, a print-ready STL and STEP of the winner.

## Cost-saving options to test first (cheap)
Screening at 0.024 s (about 3.5 min per trial) and a coarser grid (0.75 mm, roughly 3 times faster), keeping the settled 0.06 s run for finalists only. Check on one known design that rankings hold before trusting the shortcut. Reduce parameters by tying the branches with the symmetry switch for the first 30 trials.

## Open questions for the owner
1. Should the final design be symmetric about a plane, or is a free asymmetric result fine (the fan is off to one side)?
2. Smallest acceptable exit (for printing and clogging), and whether a 0.4 mm nozzle printer must be able to print the thin parts.
3. Does a wrap-around reach more than the first layer? (Should we also score air at 2 to 5 mm above the bed, or only the layer under the nozzle?)
4. Any keep-out volumes we do not know about yet (wiring, a probe or sensor near the nozzle, the filament sensor)?
5. Which filament is it for? (Heat creep near the heater block is the main risk of a wrap; the owner's 0.9 mm Pro limit is already respected with a 3.0 mm floor.)

## Files here
`duct/` (code and params copied from the parent; run from this folder, see `README.md`), `PARENT_SUMMARY.md`, this file. New designs should be named `sd0`, `sd1`, ... in `duct/params/`.

---
# Revisions of 2026-11-05 (these supersede the parts of the text above that they touch)

## R1. Two test surfaces: flat top and a cone under the nozzle
Owner's point: a flat bed tells us the air reaches a plate, not that it cools a print. A print under the nozzle is often a small, steep shape, and a flat bed under-reports how much air washes over the nozzle itself.
- **Scenario A (what we have):** flat top 0.3 mm under the tip = the top of a large print.
- **Scenario B (new): lowered bed + cone.** Lower the bed to about 12 mm below the tip. Put a truncated cone on it whose flat top (radius about 2.5 mm, big enough for a 0.5 mm grid to resolve) sits 0.3 mm under the tip, with a 45 deg slope (parameter; try 60 deg as a harder case). The apex can also be raised into the nozzle's orifice level if we want the extreme case. Air then has to wrap over a curved, falling surface, the way it does on a spire or the top of a dome.
- **Where it lands in the code:** `openlb_case/stock_stl/build_fluid_stl.py` (bed slab becomes a lowered slab plus a cone solid, domain extended down about 12 mm, about +25 % cells so about +25 % run time) and `sim/post.py` (bands defined by distance from the surface instead of height above the bed).
- **Metrics on the cone:** sample the air 0.25 to 1.25 mm from the cone surface within 10 mm of the apex, in 8 azimuth sectors. Same objectives as before, just measured on that surface. Add a **nozzle-wash** number: mean speed in a 1.5 mm shell around the nozzle tip, heat break and heater block. We want the part cooled, not the nozzle, so this is reported and used as a penalty or a constraint (limit to be set from the baseline).
- **Recommended use:** search on B (the demanding case), confirm finalists on both A and B. First cheap step, before any redesign: re-run the five existing candidates (d0 to d4) in scenario B (about 30 to 35 minutes in total) to see whether the flat-bed ranking misleads us.

## R2. How speed and flow are weighted
Today: the first objective is **speed only** (area-mean speed in the layer band). Flow enters only indirectly, through the fan curve (smaller exits give faster jets and less flow).
What matters for part cooling: heat removed per unit area scales like the local air speed to a power of about 0.5 to 0.8 (impinging and wall jets), times the area covered, as long as fresh, cool air keeps replacing the warm air. So local speed at the surface and coverage matter, with diminishing returns for speed; flow rate matters only through coverage and through keeping the warm air out. Too fast is also bad (it can push the bead around and over-cool the nozzle).
Proposed single speed-and-coverage objective: **cooling power = sum over the sampled surface points of (speed)^0.6, times the surface area each represents** (equivalently the area-mean of speed^0.6 over the target region), plus the 8-sector uniformity and the nozzle-wash penalty. The exponent 0.6 is a parameter; we can check that rankings do not flip between 0.5 and 0.8. Total flow stays a soft guard (Q >= 0.6 L/s) so tiny jets cannot win.

## R3. Order of work: first upgrade the single duct, then make it dual
1. **Base v2 (still a single duct).** Apply the proposed upgrades to the root design: the 3D path with parallel-transport frames, superellipse sections (squareish to round), fillets and fewer facets, bend-radius and minimum-wall checks, the new scenario B and metrics, and a re-baseline of d0 to d4 in the new scenario. Validate: the rebuilt d0 must reproduce d0's volume within 2 % and its scenario-A numbers.
2. **Dual (split) version** built on base v2 as described above, with the symmetry rule below.
3. Search, refine and robustness as in the plan above, with the new objectives.

## R4. Symmetry about the nozzle's centre plane (default on, parameter)
Mirror plane = the vertical plane through the nozzle axis that contains the fan-side direction (nozzle frame x = 0). The two branches are mirror images about it. This fixes the earlier "free mirror plane" idea.
Consequence: the fan outlet is centred at about x = -18.4 mm, not on that plane, so the duct needs a **trunk** that carries the air across to x = 0 first (like d0's path, which already ends within a few mm of x = 0) and then splits into the two mirrored arms. New parameters: trunk length and the position along it where the split starts, the splitter length and thickness, then per-arm parameters for branch A only (branch B follows). A flag turns symmetry off so the optimizer can break it if that helps (then both arms are free, about 12 parameters each). Roughly half the search space when symmetric.
Starting point: d0's trunk ending at x = 0, split at its exit into two half-width, side-by-side exits; the arms then drift apart and curve if the optimizer wants.

## Open points that need the owner (defaults in brackets)
Cone slope [45 deg, also try 60 deg]; cone top radius [2.5 mm]; nozzle-wash limit [set from the baseline]; exponent in the cooling power [0.6]; search on scenario B and confirm on A and B [yes].

---
# Revision R5 (2026-11-05): smoothing and parameters move into base v2; printability becomes a constraint

## R5.1 Order change (supersedes R3 where they differ)
Fillets, smoothing and the extra parameters are done **during base v2** (the single-duct rebuild), because that is the cheapest moment to change the section and path definitions; the dual version then inherits them. Base v2 therefore includes: smooth paths, rounded or teardrop sections, fillets, the new parameters below, the cone scenario and metrics (R1, R2), and the printability checks of R5.2. Only after d0 is reproduced and re-baselined do we split it.

New or extended parameters for base v2 (the dual version reuses all of them per arm):
- section shape: superellipse exponent (squareish to round) **and a roof apex angle** (a pointed "teardrop" or diamond roof so the passage is self-supporting, see R5.3); corner radius for rectangular sections;
- wall thickness at the entry, in the middle and at the exit (three values), floor lip thickness, exit lip fillet radius, fillet where the duct meets the base;
- path: lead-in and lead-out lengths, one 3D waypoint (position around the nozzle plus height) with an on/off flag, exit aim (elevation below horizontal and azimuth), contraction start and a contraction shape exponent (how quickly the area falls);
- exit shape aspect (width to height) as well as the exit area, entry transition length from the flange to the first section, section roll along the path (kept as a parameter, default zero).

## R5.2 Support constraints
Facts measured today (2026-11-05):
- The slicer profile in `orca/bigbox_params.json` has normal(auto) supports, build plate only, **threshold angle 45** (see R6 and `reports/SLICER_PROFILE.md`).
- The fixed mount base printed alone, ring plate flat on the bed (the "- ear axis" orientation), needs **0 mm3 of support**, so all support of the candidates comes from the duct. With the current profile d0 to d4 need 230 to 578 mm3 (2.4 to 6.1 %), none inside the passages.

Rules for base v2 and the dual design:
1. **Hard constraint: no support inside the air passages.** Support inside a channel cannot be removed after printing, so a design that needs it is rejected.
2. **Objective (minimise): support outside the duct**, target zero in the chosen print orientation. Lower is better, zero is the goal, and it is weighed with the other objectives (it can also become a hard constraint later, once we know what is achievable).
3. **Check at 45 degrees.** Design checks use an overhang limit of 45 degrees (the usual accepted number) instead of the profile's 30. Careful with the sign convention: in Orca the threshold is the slope angle measured from the horizontal below which supports are generated, so raising it from 30 to 45 makes the check stricter (more surfaces get support), which is what we want for a "no supports" constraint. We should confirm this on two small test pieces (a 40 and a 50 degree slope) before relying on it. The profile uses 45 for the real print slices too.

How to check it cheaply (no slicing, seconds per design): in the print orientation, take every duct triangle whose normal points downward, compute its overhang slope from horizontal, and sum the area of facets that are shallower than 45 degrees, split into passage surfaces (touching the air solid) and outside surfaces. The passage sum must be zero (constraint), the outside sum is the objective. Slice only the finalists to confirm, and parse the G-code support moves for any support point that lies inside a passage (a point-in-air-solid test).

## R5.3 What this means for the shapes
- The check must be done in the **print frame** (build direction = the ring-plate-flat orientation, about 25 degrees off world Z for this mount), not in world coordinates. A passage that looks level in the assembly is not level in the printer. So the section roof apex direction is not "world up" but "print up", expressed in each section's own axes by the builder.
- Flat roofs (a horizontal wide channel) are the usual source of supports and bridges. A teardrop or diamond roof with sides at 45 degrees or steeper is self-supporting; this is why the roof apex angle is a parameter.
- The exit lip, the floor lip and the entry transition are the other likely overhangs; their fillet radii are parameters so the optimizer can round them out.
- Expect a small cost in section area and in aerodynamics from pointed roofs; the search will show the trade-off.

## R5.4 Updated start sequence (all unstarted)
1. Print-frame overhang checker (passage vs outside, 30 and 45 degrees) and the two test slices to confirm the angle convention.
2. Run it on d0 to d4 to see where their supports actually are (inside or outside).
3. Base v2 builder with the new parameters and fillets; reproduce d0 within 2 %.
4. Cone scenario and the new metrics; re-baseline d0 to d4.
5. Dual version (trunk to x = 0, mirrored arms) on base v2.

---
# Revision R6 (2026-11-06): slicer profile and passage roofs
Profile and results: `reports/SLICER_PROFILE.md`; overhang tool and areas: `reports/OVERHANG_CHECK.md`.
- Supports are normal(auto), build plate only, threshold 45: nothing is supported inside a passage (rule 1), and d0 to d4 need 230 to 578 mm3 of outside support (stock Hybrid mount 621, Pro outlet 0).
- The passage ceilings (150 to 330 mm2 at 5 to 35 degrees per design) therefore print unsupported. Base v2 must make them self-supporting in CAD: teardrop or diamond roofs at 45 to 50 degrees from horizontal, or flat spans of 12 mm or less. Check with `duct/overhang_check.py` (area) and `orca/slice.py --air` (support inside versus outside the passages).
- Before trusting a support number: same profile for all parts, effective settings read from the G-code header, a printed passage cross-section coupon (teardrop and flat roofs, 10 and 15 mm spans, 0.25 mm layers), and flow and pressure-advance calibration for the real filament.
