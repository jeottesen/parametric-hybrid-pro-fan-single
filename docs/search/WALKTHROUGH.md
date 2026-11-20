# How the automatic design search (v0) works

This page describes search-0.1.0, the v0 search.

The search proposes duct designs, checks each one, simulates the airflow of the designs that pass the checks, scores the simulated air, and uses the scores to choose the next design. Its first full run found no design clearly better than the reference designs it started from, and it showed which requirements one single duct could not meet.

Contents: 1 What the search is for · 2 The pieces · 3 One trial, step by step · 4 The search space · 5 The requirements · 6 What the search found · 7 What the later analysis found · 8 Limits · 9 Where the data comes from

## 1. What the search is for

The duct carries cooling air from a small fan (the blower) to the spot under the nozzle, where the freshly printed plastic must be cooled. The project's requirements for the duct are in `designs/split_duct_v0/DESIGN.md`. The search is the first step of that plan: it looks for the best single duct (one air passage, one mouth) in a defined space of designs, so that the later split duct (two arms, one on each side of the nozzle) can start from a good single duct.

The requirements that the single duct was supposed to satisfy are the six revisions R1 to R6 in `DESIGN.md`. The status of each, as the document itself records it on 2026-11-08:

| requirement | what it asked for | status for the single duct (v0) |
|---|---|---|
| R1 | a cone-shaped test surface under the nozzle, as well as a flat bed | done: the cone scenario exists and the search runs on it |
| R2 | a cooling-power objective (air speed to the power 0.6), uniformity over 8 sectors, and a nozzle-wash measure | done in `sim/post_v2.py` and `duct/score_v2.py`; the nozzle wash became the hot-end wash |
| R3 | the single duct first, then the dual one | followed: the single duct was built and re-baselined; the dual version is the next step |
| R4 | symmetry about the nozzle's centre plane, with a trunk that carries the air across | not built |
| R5 | smoothing, new parameters and printability | done for the parameters. R5.2 (no support inside any air passage) could not be met by a single duct: the lowest passage ceiling under 30 degrees was 190 mm2. It became a search objective with a cap, and support outside the duct is only reported |
| R6 | a slicer profile, and roofs that print without support | the slicer profile is done; roofs that print without support were not viable in the search space (below) |

Roofs shaped as a gable or a teardrop instead of flat did not work in this search space: 13 of the 14 roof trials were rejected before the solver, so the search fixes the roof to flat.

## 2. The pieces

- **Design file.** A design is a small JSON file in `duct/params/` with numbers that say where the air leaves, how wide the mouth is, and which curve the passage follows. `duct/geom/spec.py` validates it. The parameter reference is `designs/split_duct_v0/BASE_V2_PARAMS.md`.
- **Builder.** `duct/base_v2_cq.py` turns a design file into a solid: the passage (the inside of the duct) and the outer shell. It builds the passage as a loft, which is a surface drawn through a series of cross-sections. A **loft** is like a skin stretched over a stack of rings. A **section** is one of those cross-sections, a slice across the duct, and a **station** is one place along the path at which a section is drawn. A **superellipse** is a rounded rectangle whose shape is set by an exponent: an exponent of 2 gives an ellipse, and larger values give a squarer shape. The **flange** is the wide flat plate where the duct meets the mount.
- **Checks.** A **fold** is a place where the loft doubles back on itself, like a strip of paper folded over. A folded loft is an invalid solid, so the search rejects it. The other checks are the wall thickness, the inner size of the passage, the clash with other parts, and the clearance to the heater block. The fit limits are stated once, in `duct/geom/limits.py`: the clearance to the heater block must be at least 3.0 mm, and the lowest point of the duct must be at least 0.9 mm above the nozzle tip.
- **Simulation.** The air is simulated with OpenLB, a lattice-Boltzmann solver. The lattice-Boltzmann method models the air on a grid of small cubes, called **grid cells**, which are 0.3 to 0.5 mm wide, and computes the movement of the air cell by cube. The search uses the cone scenario: a 12 mm tall cone under the nozzle with a 45 degree slope and a 2.5 mm tip radius. The screening runs use a short simulated time (0.036 s).
- **Score.** `duct/score_v2.py` turns a simulation into the objectives and constraints (section 5). **Cooling power** is the average, over the band of the print under and around the nozzle, of the air speed raised to the power 0.6. **Front coverage** is how evenly the cooling reaches the front of the print. **Net score** is one number that rewards cooling and penalises air that hits the hot end.
- **Sampler.** The sampler is Optuna's TPE sampler, which is a library component. It proposes designs, learns from the results of the earlier trials, and proposes the next design from what it has learned. Search runs are chunked and each chunk resumes the same study, which is stored in `duct/out/search_v2.db`.

## 3. One trial, step by step

![One trial of the search, step by step](../images/search/s1_one_trial.png)

*The seven steps of one trial, left to right: draw, repair, build, fit, simulate, score, learn. Steps 3 and 4 are the ones that can stop a design early, and the picture shows the loop back from learning to the next draw.*

1. **Draw.** The sampler picks a value for each parameter from the search space (section 4).
2. **Repair.** A draw whose passage would fold is moved toward the nearest design that does not fold (section 4). The design is not discarded.
3. **Build.** The geometry is built and checked: fold, inner size, wall thickness, clash, and clearance to the heater block.
4. **Fit.** The tip clearance, the print overhang areas, and where the duct meets the mount are measured.
5. **Simulate.** The airflow is simulated on the GPU. This step is the expensive one.
6. **Score.** The three objectives and the five constraints are computed from the simulated air.
7. **Learn.** The sampler reads the result and chooses the next draw.

A design that fails step 3 or 4 is not simulated. The trial still ends, with worst-case values and a reason code, so that the sampler learns where the feasible region is. The reason codes are `WALL`, `FOLD`, `CLEARANCE`, `CLASH`, `LOW`, `BOOLEAN` and `PIPELINE`. Steps 1 to 4 take seconds; step 5, the simulation, takes 10 to 15 minutes.

## 4. The search space

![Every parameter's range, with the reference design marked](../images/search/s2_search_space.png)

*Each bar is one parameter's range, from its low end to its high end. The dot on each bar is the value of the v0 duct; a red dot would mean the reference lies outside the range.*

The continuous parameters are drawn uniformly within the ranges the picture shows (the ranges are those of `duct/search_space.py`). Two things the picture cannot show: the clearance to the heater block is checked after the draw and is not solved into the mouth distance, and the lip radius is a fraction of the floor wall minus 1 mm, so a knife edge cannot be sampled. The mouth bottom runs from 1.7 to 5.0 mm above the tip and the mouth height from 3.0 to 7.0 mm; the builder raises the mouth if it would sit below the tip limit plus the wall.

Three more parameters act only in some designs. The superellipse exponent is drawn only when the section is `super`, which needs a flat roof and the slab flange. The section (`rect` or `super`) and `flange_smooth` (off or on) are categorical choices. The roof is fixed to flat and the flange to the slab, and the mouth's aim azimuth is fixed at 0 and is not a parameter (section 7).

**Repair.** Only about 2 to 5 % of random draws of this space have a loft that does not fold. The search therefore moves each draw that would fold toward one of the two nearest fold-free designs (the anchors in `duct/fold_anchors.json`), in steps of 10 % to 100 % of the way, and builds the first step that does not fold. In the census of 2026-11-16, 82 % of the draws came out fold-free after this repair. The repaired value is stored with the trial. The repair changes the design that is simulated, not the result of a simulation, so it affects which designs are explored, not how a simulated design is scored.

**Warm start.** A random draw almost never lands on an aimed, thin-mouthed design that does not fold. The search therefore starts with known fold-free designs, which are enqueued as the first trials.

## 5. The requirements

The search reads three objectives (it tries to make them as good as it can) and five constraints (each must be met). A constraint is written as the amount by which a design misses its limit: a value of zero or less means the limit is met.

**Objectives.**

| objective | direction | what it measures | why it was chosen |
|---|---|---|---|
| net score | higher is better | cooling power minus half the hot-end wash, where the wash is the air speed on the hot-end shell below 22 mm above the tip, raised to the power 0.6 | one number that rewards cooling of the print and penalises air hitting the nozzle and heat sink |
| front coverage | higher is better | the weakest three adjacent sectors divided by the mean of all sectors | replaced uniformity over 8 sectors on 2026-11-10, after the external review: the front sectors are the weak part, and a split duct has to lift them |
| passage ceiling under 30 degrees, mm2 | lower is better | area of the passage ceiling that is shallower than 30 degrees in the print frame | chosen as the third objective. A hard limit of 150 mm2 cannot be met, since the lowest built design had 190 mm2 |

Outside overhang (the support area outside the duct) and the duct's volume are reported but are not objectives.

**Constraints.**

| constraint | limit | why |
|---|---|---|
| passage ceiling under 30 degrees | at most 350 mm2 | the soft overhang limit: a cap, not a target. The geometry-only study found that 350 mm2 admits 136 of its 138 built designs |
| flow through the fan slab (Q) | at least 0.6 L/s | a floor on the flow |
| clearance to the heater block | at least 3.0 mm | never closer than the stock bracket's 0.9 mm; the build enforces 3.0 mm |
| lowest point above the nozzle tip | at least 0.9 mm | set after the external review: the searched designs sat at 0.62 to 0.70 mm, where a curled overhang or a blob could reach the duct |
| exit area | at least 40 mm2 | an anti-choke guard: a small total exit area makes the fan work at high pressure and deliver less flow (`DESIGN.md`, R-idea section) |

Two overhang limits are in play. A surface leaning more than 45 degrees from the vertical cannot print without support: that is the hard limit. A passage ceiling shallower than 30 degrees from horizontal is a softer concern: the search minimises its area and caps it. Support inside an air passage cannot be removed after printing, which is why the passage ceiling is measured.

![The five constraints of the first full search, one panel each](../images/search/s3_constraints.png)

*One panel per constraint, one dot per simulated trial. A dot below the line at zero meets the requirement; the title of each panel gives the limit. The panel counts show how many trials met each constraint.*

![The three objectives plotted against each other](../images/search/s4_objectives.png)

*Each dot is a simulated trial, coloured by its passage ceiling under 30 degrees (darker is lower). Grey crosses are trials that broke a constraint. Ringed dots are trials that no other feasible trial beats on all three objectives.*

## 6. What the search found

The first full search had 55 trials. Of those, 23 were rejected before any simulation (mostly walls too thin, a few folded lofts) and 30 were simulated; two were lost by mistake. Of the 30 simulated trials, 25 met every constraint, and the flow floor was the one most often missed.

![The best net score found as the search went on](../images/search/s5_progress.png)

*Each dot is a simulated trial, by trial number. Blue dots met every constraint; grey crosses did not. The black line is the best net score among the feasible trials so far.*

The best feasible trials were close to the reference designs. The top three, two search trials and one hand-tuned starting design, were within 0.02 in net score of each other, inside the noise of the short screening run. Trial 35 was re-run at a longer simulated time, where it beat the hand-tuned design, and it became the reference design for the split-duct work.

Three things stand out. The aim angle drove the net score: the best designs aimed 20 degrees or more below horizontal, and below 12 degrees the net score stayed low. The front sectors stayed weak in every design. No design in the space fixed the weak front, which the report calls a limit of a single exit.

The geometry-only study built 200 designs without simulating them. About a third folded. It showed that 150 mm2 of passage ceiling under 30 degrees was not reachable in this space, and it was biased toward low aim, because the objective rewarded low aim.

## 7. What the later analysis found

The later analysis found that the search's fold test is blind at 12 stations, that the mouth cannot turn left, and that part of the mouth-position range is aimed away from the nozzle. These are summarised, with pictures, in [the v0 findings](../single-duct/FINDINGS_0.1.0.md).

## 8. Limits

- **Short runs.** The scores come from short screening simulations, so near-ties should be re-run longer.
- **Cone only.** The search runs on the cone scenario only.
- **Small sample.** About 30 simulated points in 13 dimensions only sketch the front; more trials would mostly add designs of similar quality.
- **Fixed choices.** The roofs are not searched, the aim azimuth is fixed at 0, and the flange is always the slab.
- **Time.** A search run takes hours, so each one is started deliberately.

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
- `figures/search.py`: draws the pictures from the stored study and the search space. It is run with `mise run figure --page search`, which writes into `docs/images/search/`.
- [the glossary](../GLOSSARY.md) and [the v0 findings](../single-duct/FINDINGS_0.1.0.md): the terms and the later findings.
