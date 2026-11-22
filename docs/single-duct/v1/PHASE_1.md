# Single-duct v1, Phase 1: what v1 must reach

Phase 1 states what v1, the second generation of the print-cooling duct, is for, the space it must cover and how its success is measured. It is a statement of goals, problems and requirements. It does not say how v1 should be built: the research and design teams of the later phases are left free to find that out.

## v1 must build a valid part in as much of the search space as possible

The goal of v1 is reach. v1 is a generator that attempts a valid part at every point of its [search space](#the-search-space-is-the-region-around-the-nozzle) and reaches as much of that space as it can. Reach comes first. The best airflow is then searched for within what can be built.

A part is valid when it is one solid, has no [fold](../../GLOSSARY.md) or self-intersection, keeps its clearances and fits the printhead. A part that fails any of these is a failure of the generator, not a result. Printability is not a validity test: the search favours printable designs, so it steers the search and does not limit the shape.

The search space is set. v1 does not narrow it to what is easy to build, and it breaks down artificial limits, meaning any limit that comes from how v0 happened to be built rather than from the printer or the physics.

## The search space is the region around the nozzle

The space is the exit region of the v0 path study, and it is a set of mouth positions. A mouth centre is allowed where all of these hold:

- it is near the aim point, which lies on the nozzle axis 1.25 mm below the tip (the 20 mm cap on the distance is removed, see below);
- it is clear of the parts of the printhead, and at least 5 mm from the heater block;
- it is at least 3 mm above the tip;
- it has a clear line to the aim point, at 15 to 45 degrees below horizontal.

On a 0.5 mm grid about 17,600 points remain. With the hot end turned 270 degrees they form a horseshoe: two large side lobes and a thin arch on the fan side, open away from the fan. Each mouth faces the aim point. The shape of the mouth ranges from a circle to a rectangle.

## Six assumptions of the space are still to be tested

Several numbers in the space are assumptions, not limits, and Phase 1 records them as such.

- **The aim point's depth.** Anywhere from 0.5 to 2 mm below the tip is plausible; 1.25 mm is the middle.
- **The aim band.** 15 to 45 degrees is not settled. A jet can bend along a curved surface (the [Coanda effect](../../GLOSSARY.md)), so the real jet angle may differ from the geometric one. v0 found no such effect in either solver, but only for v0's own shape, so the question stays open for v1's shapes.
- **The 3 mm minimum height** above the tip. It is the duct's underside clearance plus half a mouth height, and it is to be confirmed.
- **The 5 mm distance from the heater block.** It stays, for a real reason: it keeps mouths from sitting directly under the heater block and from getting too close to it. A PETG semicircular duct, mounted for years, has drooped near the heat block and no longer aims air at the part. Distance from the block is a question of heat survival for the duct material, not only of airflow, so it depends on the material and how far is still open. The v0 clearance limit is 3 mm, and the 5 mm removes more points than the aim band does.
- **The mouth's size and shape** along the horseshoe. They are not constrained yet.
- **The 45 degree overhang.** A steeper overhang needs support, so printability favours designs that stay under it. The limit is an assumption, to be tested.

The 20 mm cap on the distance from the aim point is removed. The region is bounded by the printhead, and where validity fails far from the aim point is recorded. The 17,600 points were counted with the cap, so they are a lower bound.

Only the true constants are fixed: the printer, the parts that do not move, the clearances, the risk of heat creep (heat rising into the cold end of the hot end and jamming the filament), and the limits of the simulation.

## Validity belongs to the continuous shape

Reach is the share of the region, and of the mouth shapes, for which the generator builds a valid part. Every point that fails is listed with its reason, so the failures can be read as a map of what blocks reach.

Validity is a property of the continuous shape. It never depends on how many sections, mesh cells or simulation cells were used to look at it. A mesh or a simulation grid is an export of a shape and has no say in whether the shape is valid.

The same care applies to the region. The 0.5 mm grid is how the region was counted, not part of its definition. Its edge comes from a table of lines drawn in coarse angular steps, which is cautious at the edges of a lobe, so it too is a raster. Which mouth shapes and sizes reach is counted over is fixed in the plan of Phase 3, with the validity test. A raster hides its own error: the v0 duct was described by a set of [stations](../../GLOSSARY.md), a raster drawn inside a vector design that does not scale to finer detail. v1 works with shape definitions that have no resolution, and does not assume that stations survive.

## v0 leaves six problems

The [v0 findings](../FINDINGS_0.1.0.md) name the limits that v1 starts from. They are stated here as problems.

- **The mouth cannot face left.** It always faces 9 to 12 degrees to the right. This probably means it cannot aim from most of the region, and a duct with two arms cannot be built.
- **The outer shell folds where the air passage does not.** More than half of the random draws (52 %) fold in the shell alone, with a sound passage.
- **Validity depended on how many sections were checked.** A duct that passed at 12 stations could fold at 60.
- **The mouth's size moved the mouth's position.** A taller mouth lifted the exit point and folded the shell; with the exit point held, all 324 mouth sizes tested built without a fold.
- **The net score hides front coverage.** A steeper aim raises the net score while the weakest front sector gets worse.
- **The search ranges stopped short of what is wanted.** The exponent that sets how square the mouth is (2 is an ellipse) was drawn only up to 6, and the spec stops at 20. A true rectangle needs an exponent far beyond both. The widths started at 14 mm.

v0 also proposed fixes: build the passage first, build the shell as an offset of the passage, check at 60 stations, widen the ranges. These are v0's guess. They are recorded here only so that nobody mistakes them for the v1 plan.

## v1 is measured against v0

**Reach.** v1 must beat v0's reach. How reach is counted (which points, which mouth set, which validity test) and v0's baseline on the same points (what v0 is given at each point) are defined in the plan of Phase 3, before the coverage proof (Phase 4). Reach must beat that baseline once it is measured.

The numbers v0 published are context, not targets. They count fold-free designs only, with no clearance test and with v0's own walls; the half-circle figures also used a hot end at 0 degrees. Of 4,000 random draws, 5 % were fold-free. On a half circle of exits behind and beside the nozzle, 29 % had a fold-free shell and 80 % a fold-free passage.

**Folds.** The v0 check at 60 stations catches folds that the 12-station check missed, and a v1 validity check must catch at least those.

**Airflow.** Airflow is a comparison once reach stands, not a gate. The v0 scores were re-run on 2026-11-21 with the current hot end, and they supersede the older table in the v0 findings.

| duct | net score | front coverage | hot-end wash |
|---|---|---|---|
| the v0 duct | 1.235 | 0.547 | 0.260 |
| the stock duct | 0.805 | 0.261 | 0.150 |
| the semicircular alternative | 0.927 | 0.278 | 0.176 |

A squarer mouth still passes more air. A steeper aim still raises the net score, but the runs at 25 and 30 degrees needed a different exterior and are not directly comparable with the rest, so that evidence comes from v0's guessed exterior. These numbers are a baseline for comparison, not a design to copy.

## Phase 2 asks five open questions that serve v1

Phase 2 is research only: no generator code and no simulations. Each track is one task issue with its own brief.

- **A, geometry** (pangolin): which continuous definitions of the whole part build a valid part across the region, and how is validity proven without sampling? Also tests the mouth set and records how far validity reaches without the cap.
- **B, target** (Arctic fox): where and at what angle should the air hit the print? Tests the aim point's depth, the aim band, the 3 mm height and the 5 mm block distance.
- **C, search** (bloodhound): what did v0's search really optimise, and what must a search over an open space do differently? Says how to sample the open assumptions.
- **D, fast tests** (raccoon): which cheap tests answer validity and aim questions in seconds, validated against the Phase 0 reruns, with Testudo (a tortoise, the test engineer) consulted?
- **E, simulation** (stoat): what can the v0 simulation be trusted for, and what should change for v1?

Two waves: A, B and D first, then C and E. Tracks A and B get sections 1 to 4 and the constants, and read nothing of v0 until their answer stands; C and E judge v0 and read it, and D reads the reruns. The reviewer (great horned owl) reads the five briefs before each wave, then each result against its evidence. The scribe (porcupine) writes the Phase 2 report.

The budget is about 26 of the 48 hours: two waves of 8 to 10 hours, 1 hour of brief review per wave, and 6 for the final review and report. No simulations, no GPU, well under 1 GB of disk. If time runs short, cut in this order: the simulation review narrows to reach and run cost; the search review narrows to its verdict; the reviewer reads only the verdict of track E.
