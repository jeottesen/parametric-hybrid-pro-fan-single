---
status: current
date: 2026-11-08
scope: first full search (option B objectives) on real sims, 0.036 s, 45 degree cone: results and what they mean
designs: v2_d0_b3d_c36, v2_aim_a10t, v2_cmb_c15, v2_cmb_c20x
data: evidence/full_search_v1.db, evidence/full_search_v1.log, evidence/full_search_v1_specs
supersedes: 
superseded_by: 
---
# First full search of the single duct (2026-11-08)

Setup: `duct/run_search.sh 60` (study `full_cone` in `evidence/full_search_v1.db`; specs of every trial in `evidence/full_search_v1_specs/`). Objectives: net score (max), 8-sector uniformity (max), passage overhang under 30 degrees (min, hard cap 350 mm2); constraints: Q >= 0.6 L/s, clearance >= 3 mm, exit area, tip height. Cone scenario, 0.036 s screening, two workers, warm start with the four reference designs (trials 0-3). Two trials (30, 31) are marked FAIL: they were running when this session marked them failed by mistake, so their results never reached the study; the log in `evidence/` contains a few lines written by a test, not by the search (20:32 and 20:57 "total of 7 trials").

## Outcome
| | trials |
|---|---|
| total | 55: 53 complete, 2 failed (above) |
| rejected before any sim (geometry) | 22: 16 wall too thin (WALL), 5 folded loft (FOLD), 1 boolean (BOOLEAN) |
| over the 350 mm2 cap before any sim | 1 (not simulated) |
| simulated | 30 (flat roof 29, gable 1; no teardrop reached the solver); 25 feasible, 5 violated the flow limit (Q < 0.6 L/s) |

The sampler spent 40 % of its trials on designs the geometry stage rejects, and 13 of the 14 roof trials (7 gable, 7 teardrop) never reached the solver: **roofs are not viable in this space as set up**; every feasible Pareto design has a flat roof.

## Feasible Pareto set (best net score first)
| trial | net | uniformity8 | passage30 mm2 | Q L/s | hot-end wash | aim elev | clearance mm | mouth w x h | flange |
|---|---|---|---|---|---|---|---|---|---|
| 32 | 1.216 | 0.095 | 254 | 0.71 | 0.080 | 26.3 | 4.2 | 18 x 4.3 | slab |
| 3 (c20x, reference) | 1.212 | 0.132 | 306 | 0.66 | 0.078 | 20.0 | 4.5 | 17 x 3.5 | slab |
| 35 | 1.203 | 0.145 | 294 | 0.61 | 0.092 | 20.3 | 4.8 | 16 x 3.7 | slab |
| 2 (c15, reference) | 1.030 | 0.136 | 268 | 0.70 | 0.171 | 15.0 | 4.0 | 17 x 4.5 | slab |
| 45 | 0.965 | 0.144 | 269 | 0.69 | 0.137 | 19.1 | 4.0 | 17 x 4.2 | slab |
| 1 (a10t, reference) | 0.947 | 0.145 | 280 | 0.73 | 0.242 | 10.0 | 3.6 | 17 x 4.5 | slab |
| 51 | 0.923 | 0.119 | 242 | 0.70 | 0.210 | 9.1 | 3.9 | 15 x 4.6 | slab |
| 29, 36, 49, 44, 43, 40, 50, 47 | 0.71 - 0.84 | 0.13 - 0.17 | 218 - 271 | 0.65 | 0.19 - 0.27 | 3 - 12 | 3.6 - 4.2 | 14 - 17 x 4 - 4.6 | slab (47: ears) |

## What it says
- **Nothing found beats c20x clearly.** Trial 35 matches its net score within 1 % (1.203 vs 1.212), has better uniformity (0.145 vs 0.132) and 12 mm2 less passage overhang: a small, real step in two of three objectives, not a new design. Trial 32 gains 0.004 net and 52 mm2 of overhang for much worse uniformity (0.095).
- **The aim angle drives the net score.** The three best designs have an aim elevation of 20 degrees or more; below 12 degrees net stays under 0.97. Hot-end wash falls from about 0.2 to 0.08 over the same range.
- **Overhang and cooling pull apart only weakly:** lower passage overhang (218-245 mm2) comes with low aim (under 12 degrees) and a net score under 0.93. The cap of 350 mm2 never binds; the Pareto front sits at 218-306.
- Uniformity8 stays within 0.095-0.173 for all designs: the front sectors remain weak, as in the reference batch. No design in this space fixes that; it is a limit of a single exit.
- Fidelity caveat: scores are 0.036 s screening values. Differences under about 0.02 in net score (c15 vs c20x was 0.017 on the flat bed) should not be trusted; trials 3, 35 and 32 should be re-run at 0.06 s before one is chosen.

## Next
Done 2026-11-09 (`MOUNT_HEIGHT_AND_RERUNS.md`): at 0.06 s trial 35 beats c20x on net score, uniformity and overhang, so trial 35 is the single-duct reference for the split-duct work; trial 32 is weaker on cone uniformity. The mount height was also checked there (lowest slot is best). The search could be run longer (the sampler had about 30 simulated points in 13 dimensions) but the front is flat near c20x, so more trials mostly add designs of similar quality; widening the aim range above 30 degrees and removing the roof parameters (they only cost rejections) would make better use of them.
