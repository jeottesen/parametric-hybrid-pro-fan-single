# How the automatic design search (v0) works

The search proposes duct designs, checks each one, simulates the airflow of the designs that pass the checks, scores the simulated air, and uses the scores to choose the next design. Its first full run, of 55 trials, found no design clearly better than the reference designs it started from, and it showed which requirements one single duct could not meet.

Contents: 1 What the search is for · 2 The pieces · 3 One trial, step by step · 4 The search space · 5 The requirements · 6 What the search found · 7 What the later analysis found about the search · 8 Limits · 9 Where the data comes from

## 1. What the search is for

The duct carries cooling air from a small fan (the blower) to the spot under the nozzle, where the freshly printed plastic must be cooled. The project's requirements for the duct are in `designs/split_duct_v0/DESIGN.md`. The search is the first step of that plan: it looks for the best single duct (one air passage, one mouth) in a defined space of designs, so that the later split duct (two arms, one on each side of the nozzle) can start from a good single duct.

The requirements that the single duct was supposed to satisfy are the six revisions R1 to R6 in `DESIGN.md`. The status of each, as the document itself records it on 2026-11-08:

| requirement | what it asked for | status for the single duct (v0) |
|---|---|---|
| R1 | a cone-shaped test surface under the nozzle, as well as a flat bed | done: the cone scenario exists and the search runs on it |
| R2 | a cooling-power objective (air speed to the power 0.6), uniformity over 8 sectors, and a nozzle-wash measure | done in `sim/post_v2.py` and `duct/score_v2.py`; the nozzle wash became the hot-end wash |
| R3 | the single duct first, then the dual one | followed: the single duct was built and re-baselined; the dual version is the next step |
| R4 | symmetry about the nozzle's centre plane, with a trunk that carries the air across | not built |
| R5 | smoothing, new parameters and printability | done for the parameters. R5.2 (no support inside any air passage) could not be met by a single duct: the best value was 190 mm2 of passage ceiling under 30 degrees. It became a search objective with a cap, and support outside the duct is only reported |
| R6 | a slicer profile, and roofs that print without support | the slicer profile is done; a printed test coupon of the passage is still open |

The first full search's report also records that roofs (the top of the passage, shaped as a gable or a teardrop instead of flat) were not viable in the search space as set up: 13 of the 14 roof trials never reached the solver. The search space therefore fixes the roof to flat (`duct/search_space.py`, where the comment says that in the study full_cone_v2 all 13 gable and teardrop trials were rejected before simulation).

## 2. The pieces

- **Design file.** A design is a small JSON file in `duct/params/` with numbers that say where the air leaves, how wide the mouth is, and which curve the passage follows. `duct/geom/spec.py` validates it. The parameter reference is `designs/split_duct_v0/BASE_V2_PARAMS.md`.
- **Builder.** `duct/base_v2_cq.py` turns a design file into a solid: the passage (the inside of the duct) and the outer shell. It builds the passage as a loft, which is a surface drawn through a series of cross-sections. A **loft** is like a skin stretched over a stack of rings. A **section** is one of those cross-sections, a slice across the duct, and a **station** is one place along the path at which a section is drawn. A **superellipse** is a rounded rectangle whose shape is set by an exponent: an exponent of 2 gives an ellipse, and larger values give a squarer shape. The **flange** is the wide flat plate where the duct meets the mount.
- **Checks.** A **fold** is a place where the loft doubles back on itself, like a strip of paper folded over. A folded loft is an invalid solid, so the search rejects it. The other checks are the wall thickness, the inner size of the passage, the clash with other parts, and the clearance to the heater block. The fit limits are stated once, in `duct/geom/limits.py`: the clearance to the heater block must be at least 3.0 mm, and the lowest point of the duct must be at least 0.9 mm above the nozzle tip.
- **Simulation.** The air is simulated with OpenLB, a lattice-Boltzmann solver. The lattice-Boltzmann method models the air on a grid of small cubes, called **grid cells**, which are 0.3 to 0.5 mm wide, and computes the movement of the air cell by cube. The search uses the cone scenario: a 12 mm tall cone under the nozzle with a 45 degree slope and a 2.5 mm tip radius. The screening runs use a simulated time of 0.036 s.
- **Score.** `duct/score_v2.py` turns a simulation into the objectives and constraints (section 5). **Cooling power** is the average, over the band of the print under and around the nozzle, of the air speed raised to the power 0.6. **Front coverage** is how evenly the cooling reaches the front of the print. **Net score** is one number that rewards cooling and penalises air that hits the hot end.
- **Sampler.** The sampler is Optuna's TPE sampler, which is a library component. It proposes designs, learns from the results of the earlier trials, and proposes the next design from what it has learned. Search runs are chunked and each chunk resumes the same study, which is stored in `duct/out/search_v2.db`.

## 3. One trial, step by step

![One trial of the search, step by step](images/search/s1_one_trial.png)

*The seven steps of one trial, left to right: draw, repair, build, fit, simulate, score, learn. Steps 2 and 3 are the ones that can stop a design early, and the picture shows the loop back from learning to the next draw.*

1. **Draw.** The sampler picks a value for each parameter from the search space (section 4).
2. **Repair.** A draw whose passage would fold is moved toward the nearest design that does not fold (section 4). The design is not discarded.
3. **Build.** The geometry is built and checked: fold, inner size, wall thickness, clash, and clearance to the heater block.
4. **Fit.** The tip clearance, the print overhang areas, and where the duct meets the mount are measured.
5. **Simulate.** The airflow is simulated on the GPU. This step is the expensive one.
6. **Score.** The three objectives and the five constraints are computed from the simulated air.
7. **Learn.** The sampler reads the result and chooses the next draw.

A design that fails step 3 or 4 is not simulated. The trial still ends, with worst-case values and a reason code, so that the sampler learns where the feasible region is. The reason codes are `WALL`, `FOLD`, `CLEARANCE`, `CLASH`, `LOW`, `BOOLEAN` and `PIPELINE`. Steps 1 to 4 take about 15 s (from the picture's source); step 5 takes minutes.

## 4. The search space

![Every parameter's range, with the reference design marked](images/search/s2_search_space.png)

*Each bar is one parameter's range, from its low end to its high end. The dot on each bar is the value of the reference design `v2_fs_t35_fl05_rect`; a red dot would mean the reference lies outside the range.*

The continuous parameters are drawn uniformly within their ranges. The ranges are those of `duct/search_space.py`.

| parameter | range | meaning |
|---|---|---|
| `exit_y` | 12.0 to 16.2 mm | distance of the mouth from the nozzle axis. The clearance to the heater block is then checked (limit 3.0 mm); it is not solved into the distance |
| `exit_z_bottom` | 1.7 to 5.0 mm | height of the bottom of the mouth above the nozzle tip. The builder raises it if it is lower than the tip limit plus the wall |
| `floor_blend` | 0 to 1 | how far the passage floor is raised toward the straight line from the flange to the mouth (1 is a straight floor) |
| `exit_w` | 14.0 to 26.0 mm | width of the mouth |
| `exit_h` | 3.0 to 7.0 mm | height of the mouth |
| `exit_x_center` | -4.0 to 4.0 mm | sideways position of the mouth |
| `lead_in` | 10.0 to 16.0 | length of the curve's end handle at the blower outlet (path units) |
| `lead_out` | 5.0 to 9.0 | length of the curve's end handle at the mouth |
| `shrink_start` | 0 to 0.5 | where along the path the passage starts to narrow |
| `shrink_exp` | 0.7 to 2.0 | shape of the narrowing: above 1 it is later and steeper |
| `wall` | 1.6 to 2.4 mm | wall thickness |
| `floor_wall` | 1.2 to 2.0 mm | thickness of the floor lip at the mouth |
| `lip_frac` | 0 to 1 | rounding of the mouth edge. The lip radius is this fraction of (floor wall minus 1.0 mm), so a knife edge cannot be sampled |
| `aim_elev` | 0 to 30 degrees | angle of the air leaving the mouth, below horizontal |

Three more parameters act only in some designs. The superellipse exponent `n` (2.5 to 6.0) is drawn only when the section is `super`, which needs a flat roof and the slab flange. The section (`rect` or `super`) and `flange_smooth` (off or on) are categorical choices. The roof is fixed to flat and the flange to the slab. The roof parameters (taper, ramp end, flat top, minimum slope) exist in the code for gable and teardrop roofs, but the search does not draw them. The mouth's aim azimuth is fixed at 0 and is not a parameter (section 7).

**Repair.** Only about 2 to 5 % of random draws of this space have a loft that does not fold. The search therefore moves each draw that would fold toward one of the two nearest fold-free designs (the anchors in `duct/fold_anchors.json`), in steps of 10 % to 100 % of the way, and builds the first step that does not fold. In the census of 2026-11-16, 82 % of the draws came out fold-free after this repair. The repaired value is stored with the trial. The repair changes the design that is simulated, not the result of a simulation, so it affects which designs are explored, not how a simulated design is scored.

**Warm start.** A random draw almost never lands on an aimed, thin-mouthed design that does not fold. The search therefore starts with known fold-free designs, which are enqueued as the first trials. `duct/search_space.py` lists six of them (`WARM`). The first full study's report lists four reference designs as its warm start (trials 0 to 3).

<!-- unclear: the code (duct/search_space.py, WARM) lists six warm-start designs; FULL_SEARCH_V1.md says the first full study started from four. Which list the stored study used is not stated. -->

## 5. The requirements

The search reads three objectives (it tries to make them as good as it can) and five constraints (each must be met). A constraint is written as the amount by which a design misses its limit: a value of zero or less means the limit is met.

**Objectives.**

| objective | direction | what it measures | why it was chosen |
|---|---|---|---|
| net score | higher is better | cooling power minus half the hot-end wash, where the wash is the air speed on the hot-end shell below 22 mm above the tip, raised to the power 0.6 | one number that rewards cooling of the print and penalises air hitting the nozzle and heat sink |
| front coverage | higher is better | the weakest three adjacent sectors divided by the mean of all sectors | replaced uniformity over 8 sectors on 2026-11-10, after the external review: the front sectors are the weak part, and a split duct has to lift them |
| passage ceiling under 30 degrees, mm2 | lower is better | area of the passage ceiling that is shallower than 30 degrees in the print frame | chosen as the third objective (option B of `GEOMETRY_SEARCH_V2.md`). A hard limit of 150 mm2 cannot be met, since the lowest built design had 190 mm2 |

Outside overhang (the support area outside the duct) and the duct's volume are reported but are not objectives.

**Constraints.**

| constraint | limit | why |
|---|---|---|
| passage ceiling under 30 degrees | at most 350 mm2 | a cap, not a target. The geometry-only study found that 350 mm2 admits 136 of its 138 built designs |
| flow through the fan slab (Q) | at least 0.6 L/s | a floor on the flow. For fan model 2, `score_v2.py` instead sets a floor of 0.33 L/s on the flow the duct itself carries (see the limits) |
| clearance to the heater block | at least 3.0 mm | the owner's rule: never closer than the stock bracket's 0.9 mm; the build enforces 3.0 mm |
| lowest point above the nozzle tip | at least 0.9 mm | set after the external review: the searched designs sat at 0.62 to 0.70 mm, where a curled overhang or a blob could reach the duct |
| exit area | at least 40 mm2 | an anti-choke guard: a small total exit area makes the fan work at high pressure and deliver less flow (`DESIGN.md`, R-idea section) |

Why a passage ceiling is a problem for printing: a surface that is shallower than the threshold angle, measured from horizontal, is printed with support material underneath. Support inside an air passage cannot be removed after printing, which is why the passage ceiling is measured.

![The five constraints of the first full search, one panel each](images/search/s3_constraints.png)

*One panel per constraint, one dot per simulated trial. A dot below the line at zero meets the requirement; the title of each panel gives the limit. The panel counts show how many trials met each constraint.*

![The three objectives plotted against each other](images/search/s4_objectives.png)

*Each dot is a simulated trial, coloured by its passage ceiling under 30 degrees (darker is lower). Grey crosses are trials that broke a constraint. Ringed dots are trials that no other feasible trial beats on all three objectives.*

## 6. What the search found

**The first full search** (`duct/run_search.sh`, study `full_cone`) had 55 trials: 53 complete and 2 failed. Two trials (30 and 31) were marked FAIL by mistake while they were running, so their results never reached the study.

| outcome | trials |
|---|---|
| rejected before any simulation | 22: 16 wall too thin (WALL), 5 folded loft (FOLD), 1 boolean (BOOLEAN) |
| over the 350 mm2 cap before any simulation | 1 |
| simulated | 30 |

Of the 30 simulated trials, 25 met every constraint. Each of four constraints (the passage ceiling, the clearance, the lowest point and the exit area) was met by all 30. The flow constraint was met by 25 of 30. One further simulated trial stored only four of the five constraint values and is left out of the pictures. Among the 25 feasible trials, the best net score was 1.216, the median 0.821, and the best front coverage 0.173.

![The best net score found as the search went on](images/search/s5_progress.png)

*Each dot is a simulated trial, by trial number. Blue dots met every constraint; grey crosses did not. The black line is the best net score among the feasible trials so far.*

The best feasible trials were close to the reference designs. The report's top three rows were:

| trial | net score | passage ceiling under 30 degrees, mm2 | flow, L/s | clearance, mm | aim, degrees below horizontal |
|---|---|---|---|---|---|
| 32 | 1.216 | 254 | 0.71 | 4.2 | 26.3 |
| 3 (reference c20x) | 1.212 | 306 | 0.66 | 4.5 | 20.0 |
| 35 | 1.203 | 294 | 0.61 | 4.8 | 20.3 |

These values are from the 0.036 s screening run. The report states that differences of about 0.02 in net score should not be trusted at that fidelity. Trial 35 was then re-run at 0.06 s on 2026-11-09, where it beat the reference c20x on net score, uniformity and passage overhang. The report names trial 35 as the single-duct reference for the split-duct work.

<!-- unclear: the sources name trial 35 as the single-duct reference, and the warm-start list contains the design names v2_fs_t35 and v2_fs_t35_fl05, but no source states that trial 35 is design v2_fs_t35. -->

The report's findings on the search:

- The aim angle drove the net score. The three best designs had an aim of 20 degrees or more; below 12 degrees the net score stayed under 0.97.
- The front sectors stayed weak in every design: uniformity over 8 sectors stayed between 0.095 and 0.173.
- No design in the space fixed the weak front. The report calls this a limit of a single exit.

**The geometry-only study** (`duct/search_v2.py geometry 200`, no simulation) had 200 trials. The geometry trials were built or rejected as follows.

![What became of the 200 geometry-only trials](images/search/s6_geometry_trials.png)

*A bar for the built designs and one bar for each rejection reason. The built bar is the largest, the fold bar is the second largest, and the single pipeline failure is the smallest.*

Of the 200 trials, 61 were rejected as FOLD and 1 as PIPELINE; the rest were built. The geometry study found that 150 mm2 of passage ceiling under 30 degrees was not reachable in this space. Its built designs had a minimum of 190 mm2, and the ten lowest were all flat-roofed designs with ear flanges, aims of 0 to 8 degrees, and mouths 5.5 to 6 mm high. The report notes a bias in the sampler: the built designs concentrated at low aim (120 of 143 draws with aim under 8 degrees built, against 1 of 21 with aim of 15 degrees or more), because the objective rewarded low aim.

## 7. What the later analysis found about the search

The analysis documents checked several choices the search made. Three of them bear on the search's results.

- **The fold test is blind at 12 stations.** The default loft has 12 stations, and the fold test compares consecutive stations. At 60 stations, 8 of 16 checked designs changed their verdict, all from ok to a fold of the outer shell. The test is therefore a statement about a 12-section loft, not about the smooth shape the parameters describe. The analysis found folds of the air passage itself at every station count it tried, for left-turning aims. Details are in `analysis/04_turning_the_aim.md`, section 7.
- **The aim azimuth is fixed at 0, and the mouth does not turn left.** The aim azimuth is fixed in `duct/search_space.py`. The builder turns the path to the asked azimuth, but the mouth plane faces about 12 degrees to the right whatever azimuth is asked, because the rotation of the cross-sections is inherited from the blower's entry. Passage folds appear only at azimuths of 120 degrees and beyond (toward the blower). The analysis proposes deriving the aim azimuth from the mouth centre, which is not built. Details are in `analysis/04_turning_the_aim.md`, sections 3 to 6.
- **The exit centre range is one-sided in effect.** `exit_x_center` runs from -4 to 4 mm. With the fixed aim, a mouth centre at +4 mm needs an azimuth of -15 degrees and gets +13 degrees, so the jet crosses the nozzle's plane 7.5 mm to the side of the tip. The analysis states that the right half of the range is aimed away from the nozzle by construction. Its proposal, not built, is to restrict `exit_x_center` to about -6 to 0 mm until the passage can turn. Details are in `analysis/04_turning_the_aim.md`, section 5.
- **The exponent range stops before the gain does.** The search draws the superellipse exponent from 2.5 to 6, while the spec allows 2 to 20. On the reference design, exponents 2.5, 3.76, 6 and 10 gave duct flow of -10, 0, +4 and +6 % and net score of -5, 0, +2 and +3 %. The analysis proposes searching up to 20. Details are in `analysis/03_mouth_shape_and_position.md`, sections 5 and "What the opening needs".

## 8. Limits

- **Fidelity.** The full search's scores are from 0.036 s screening runs. Differences under about 0.02 in net score are not reliable at that fidelity, and the near-ties should be re-run at 0.06 s.
- **Cone only.** The search runs on the cone scenario only. The flat-bed numbers are not part of the search.
- **Sample size.** The report says the sampler had about 30 simulated points in 13 dimensions, so the front is only sketched. Its front was flat near the reference designs, so more trials would mostly add designs of similar quality.
- **Repair.** A repaired draw is simulated as moved, so the sampler learns about the moved design. The repair does not change any simulated result.
- **Fixed choices.** The roofs are not searched, the aim azimuth is fixed at 0, and the flange is always the slab.
- **Objectives.** Outside support is not a constraint, and the passage ceiling is an objective with a cap, not a hard limit at the printing threshold.
- **Failed trials.** Two trials of the first full search were marked FAIL by mistake, as recorded in `FULL_SEARCH_V1.md`.
- **Analysis.** The fold test and the aim findings are from the analysis documents in `docs/analysis/`. The search's cap on passage ceiling is not checked against a printed coupon, which the R6 status records as still open.
- **Owner's decision to run.** `duct/search_v2.py` is not started by itself. Each search run is the owner's decision, because it takes hours and uses the owner's credits.

<!-- unclear: duct/search_space.py gives exit_z_bottom 1.7 to 5.0 mm and exit_h 3.0 to 7.0 mm, while designs/split_duct_v0/BASE_V2_PARAMS.md gives the mouth bottom 1.7 to 3.0 mm and the mouth height up to 5 mm. This page uses the code. -->

<!-- unclear: the flow constraint is 0.6 L/s on the fan slab in the score's scale table, but for fan model 2 score_v2.py replaces it with a 0.33 L/s floor on the duct's own flow. Which applies to the stored full-search trials is not stated in the sources. -->

<!-- unclear: the time of one simulated trial is about 15 min in the docstring of duct/search_v2.py and about 10 min in GEOMETRY_SEARCH_V2.md (solver about 9 min). This page does not state a single figure. -->

<!-- unclear: docs/GLOSSARY.md defines an overhang as a surface leaning more than 45 degrees from the vertical, while the passage constraint measures shallower than 30 degrees from horizontal (score_v2.py). The two conventions are not reconciled in the sources. -->

## 9. Where the data comes from

- `duct/search_v2.py`: the two-stage search (geometry and full), the chunked runs and the study names. Its module docstring gives the usage.
- `duct/search_space.py`: the search space (`SPACE`, `COND`, `CATEGORIES`, `FIXED`), `suggest`, `build_spec` and the warm start (`WARM`).
- `duct/repair_spec.py`: the repair of folded draws and the anchors in `duct/fold_anchors.json`.
- `duct/score_v2.py`: the objectives, the constraints, the scales and the net score.
- `duct/geom/limits.py`: the fit limits (tip height, heater-block clearance).
- `designs/split_duct_v0/BASE_V2_PARAMS.md`: the parameter reference, the checks and the hard limits.
- `designs/split_duct_v0/DESIGN.md`: the requirements R1 to R6 and their status.
- `designs/split_duct_v0/reports/GEOMETRY_SEARCH_V2.md` and `FULL_SEARCH_V1.md`: the results and the reasons for the objectives.
- `designs/split_duct_v0/evidence/geometry_search_v2.db` and `full_search_v1.db`: the stored Optuna studies behind the pictures.
- `duct/render_search.py`: draws the six pictures from the two studies and the search space. It is run with `mise run render-search --docs`, which writes into `docs/images/search/`.
- `docs/GLOSSARY.md` and `docs/analysis/03_mouth_shape_and_position.md`, `04_turning_the_aim.md` and `05_path_study.md`: the terms and the later findings.
