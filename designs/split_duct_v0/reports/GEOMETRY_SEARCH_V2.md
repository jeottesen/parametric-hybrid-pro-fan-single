---
status: current
date: 2026-11-08
scope: geometry-only search in the bezier3d space; why passage overhang is an objective (option B)
designs: v2_cmb_c20x
data: evidence/geometry_search_v2.db, evidence/geometry_search_v2.log
supersedes: GEOMETRY_SEARCH
superseded_by: 
---
# Geometry-only search in the bezier3d space (2026-11-08)

`duct/search_v2.py geometry 200` (database `geometry_search_v2.db`, log `geometry_search_v2.log`): 200 trials, no sims, 34 minutes in total (built design median 12 s, rejected design 5 s). Space: clearance target 3.4-6.0 mm (exit distance solved), exit height, width, leads, contraction, wall, lip, aim 0-30 degrees, roof style, flange slab / ears. Objectives: passage overhang under 30 degrees (min), outside overhang under 45 degrees (min), clearance (max); the first trial was c20x.

## Outcomes
| | trials |
|---|---|
| built | 138 |
| rejected: fold | 61 |
| rejected: other (one thin-wall check, then logged as PIPELINE; the reason map has since been fixed) | 1 |
The share of built designs went from 30 % in the first quarter to 78-86 % later: the sampler learned the feasible region quickly, because rejected designs complete as infeasible.

## Can the space reach the 150 mm2 limit on the 30 degree passage overhang? No.
Built designs (138): passage30 minimum 190, quartiles 223 / 244 / 265, maximum 381 mm2. At or under 150: **0**. At or under 200: 4; under 250: 78 (57 %); under 300: 125 (91 %). Outside overhang under 45 degrees: 576 to 790 (median 721); clearance 3.5 to 5.4 mm.
A direct check of the one remaining idea (superellipse section with the slab flange on the same c20x base): passage30 274 / 283 / 294 mm2 for n = 2.5 / 3 / 4 and 241 for a gentler variant; the earlier legacy-path result (123-190) does not transfer to this path.
Known designs on this scale: control (placed) 225, c15 269, a10t 280, c20x 306 mm2. Of the 138 built designs, 128 are at or below c20x's value, 109 at or below c15's, 37 at or below the control's.

## What the best designs share, and a bias to be aware of
The ten lowest (190-207 mm2) are all: flat roof, ear flange, aim 0 to 8 degrees, mouth height 5.5-6, clearance target 3.5-4.3. Gable and teardrop roofs: 11 trials, none built (all fold). The geometry-only objective rewards low aim (correlation between aim and passage30 among built designs: +0.26), so the built population is concentrated at low aim: 120 of 143 draws with aim under 8 degrees built, **1 of 21 with aim 15 degrees or more**, and 7 of 25 with a mouth under 5 mm. The aimed, thin-mouthed designs that CFD says are best (a10t, c15, c20x) exist and are fold-free, but a random draw of this space almost never lands on one.

## Problems found in the search space itself (fixed)
- **Inert dimension:** the superellipse section was only given an exponent with the slab flange (the spec forbids it with ears), but the section choice was asked anyway: 136 of 138 built designs say "super" and carry no exponent, so the option was never actually tested. The section choice is now asked only for a flat roof with the slab flange.
- **Aimed designs unreachable by luck:** the four known fold-free designs (control, a10t, c15, c20x) are now enqueued as the first trials (`WARM` in `duct/search_space.py`), so the sampler learns around them. The mouth-height range was widened to 3-7 mm (the control's mouth is 6.7 mm; a new test caught that the old range could not express it).
- The thin-wall rejection reason is now mapped (WALL) instead of falling into PIPELINE.

## The choice for the full search
The hard limit "passage overhang under 30 degrees at most 150 mm2" cannot be met, so it has to change. Options:
| option | what it does | admits | note |
|---|---|---|---|
| A. constraint at 320 mm2 | keeps a hard cap, drops the target | c20x (306), c15, a10t and 136 of the 138 built designs (the two above 320 are 350+) | simplest; says nothing about printing quality beyond the cap |
| B. passage30 becomes the 3rd objective (replacing outside overhang, which is removable support) with a cap at 350 | the front shows the trade between airflow and passage overhang | 136 of 138 built designs (the same two are above 350: max 381) | recommended: no number has to be guessed, the printed coupon can pick the point later |
| C. constraint at 250 mm2 | admits 78 of 138 | **excludes** c15 (269), a10t (280), c20x (306): it would reject the designs that CFD likes | not recommended |
Recommendation: B (objectives: net score, uniformity8, passage30; cap 350; outside overhang and duct volume reported).

## Plan for the full search (after you choose)
Two workers (cores 0,1 and 2,3), same study (`SEARCH_WORKER` 0 and 1, worker 0 started first so only it enqueues the warm start), scenario cone, 0.036 s (checked against 0.06 s: `FIDELITY_CHECK.md`). Measured costs: simulated trial about 10 min on the cone (solver 9 min), rejected trial 5 s, built-but-infeasible trial 12 s. About 12 simulated trials per hour; a first batch of 40 simulated trials about 3.5 hours, a fuller run of 80 about 7 hours, in chunks of at most 100 minutes. Near-ties on the final front (net score within 0.02) should be re-run at 0.06 s.
