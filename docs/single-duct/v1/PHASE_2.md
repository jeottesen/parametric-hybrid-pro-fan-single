# Single-duct v1, Phase 2: what the research found

Phase 2 was research only. Five tracks looked at the questions [Phase 1](./PHASE_1.md) left open: how to describe the whole part so it builds anywhere in the exit region, where the air should land, which cheap tests can judge a design, what v0's search really did, and what the airflow simulation can be trusted for. Nothing was built and no simulation was run, so every finding is a proposal or a reading of existing data, and each section says how strong its evidence is.

## Geometry: one shape family and an exact fold condition, untested in code

The geometry researcher (pangolin) recommends one family: a swept duct. A centreline curve, a rounded-rectangle section that runs from circle to rectangle with a single ratio, and a twist-controlled frame along the curve describe the air space. The wall is a set offset of the air space, the points within the wall thickness of it. A set offset cannot fold; where a swept outer surface would fold, the set simply trims into a crease. A free-form deformation of a volume is the fallback.

The local fold condition is exact. A swept passage has no local fold where the bend's curvature times the section's reach in the bend direction stays below 1. The reviewer redid the derivation and it holds. It binds only on the concave side, so a thin mouth bending in its thin direction is barely restricted. The researcher's first claim that everything reduces to polynomial inequalities was overstated. The corrected route, still to be certified, is interval arithmetic (bounding a function over a range, with rounding made safe), with a cheap rational prefilter that is never a limit. A hard minimum bend radius was withdrawn after review, because it would be exactly the artificial limit v1 is meant to remove.

Several pieces are weak. The pair search for two distant stretches colliding has an unknown cost on the full region. The fallback's certificate rests on a degree argument with no source. No verified way to mesh a set offset exists yet: the implicit-solid library does not certify validity, the boolean library has no offset, and the CAD kernel's offset is unverified. Whether exterior creases matter is open.

How strong: the central derivation is the researcher's own, reviewed, and run on no curve. One aerospace report was read after the hosts opened; its centreline is a graph over one axis, so it is a precedent for the family, not for the reach v1 needs. Other papers stayed summaries. Aircraft-style section families (CST, class-shape transformation) and superellipse sections were rejected as whole-part definitions, because their offsets leave the family.

## Target: a wide, provisional window for the jet

The target researcher (Arctic fox) gives the aim as a line. It passes about 1.5 mm below the tip, within a range of 0.5 to 3 mm, and arrives at 20 to 45 degrees below horizontal, with 30 to 35 as the researcher's judgement. Hard validity stays geometric: a clear line, and no hit on the nozzle, block or sock.

The evidence is weak. No controlled study of aim point, angle or mouth height turned up. The researcher read maker pages, forum threads and two measurements. A peer-reviewed study measured the bed cooling by the part fan: a drop of 8.7 degrees Celsius at a 60 degree bed and 18.5 at 110. That supports guarding the bed against low-reaching jets and says nothing about aim. One tester measured the V6 melt zone unchanged with part cooling on, and makers state the block rule as "aim away from the block", not as a mouth distance. No source tied heat creep to duct position. The track proposed replacing the 5 mm block distance with 3 mm plus a jet-envelope test; that is corrected: the distance stays, because mouths must not sit under the heater block or too close to it, and a PETG duct mounted for years has drooped near the block and no longer aims air at the part. How far is material-dependent and open.

Many guides stayed search summaries, because scholarly sites refuse bots. A fan-reach paper was dropped as support for the 20 mm cap: it describes a distance along the print.

## Fast tests: four proposed, one dropped, none yet trusted

The fast-test developer (raccoon) proposes exact line of sight from the mouth to the aim point against the hot-end meshes, with no ray table; a jet direction check; a flow estimate from the mouth area; and the fold condition from the geometry track. A fifth, the miss distance of the mouth axis, was measured and fails, so it is not built.

The measured part is real but narrow. On the stored reruns the jet leaves within about 1 to 1.5 degrees of the mouth axis in elevation for aims of 15 to 21 degrees, depending on how it is estimated, and 2 to 5 degrees flatter at 25 and 30, which used the other exterior. In yaw it is about 10 degrees off in every run. The flow follows the mouth area at about 7 m/s exit speed within 3 %, for one fan, one entry and one operating point, so it is unvalidated for v1.

Validity cannot be checked against airflow runs: one rerun folds at 60 stations and simulated fine. The reference set (16 designs checked at 12 and 60 stations, and two fold censuses) exists only as prose, and the list of 16 was not found. Line of sight was never run.

The test engineer (Testudo, a tortoise) reviewed the design: hand-built input for the tests, rerun numbers as small committed fixtures, and no threshold without a source.

## Search: the surviving studies refined one duct, and the record cannot show more

The search analyst (bloodhound) queried the stored studies. The stored record cannot show how much of the space the search explored: its runs were poorly recorded, and leftover pictures show mounts from very short to very long mouths. The studies that survive refined one duct. Of 55 trials, 22 were rejected before simulation, and all 17 random start-up draws failed. Half the allowed range put the mouth on the right, yet only 11 trials drew one and none of 33 built designs had it there. The best design lies close to the hand-made one it started from, and its gain of 0.004 in net score is far inside the noise.

The fixed choices (azimuth, roof, flange, the aim and exponent caps) decided the answer before the search began. Front coverage moves against net score, but aim drives both, so the trade is largely one variable and a scoring choice. A repair toward fold-free designs never ran in a stored study; by its code it would pull a search toward its anchors.

For v1 the track proposes a reach stage with space-filling draws and every failure logged, then an airflow stage that keeps the best valid duct per region of the horseshoe (quality-diversity search). Validity is computed on the widest region, bounded only by the printhead envelope; the other assumptions are masks applied afterwards or scenarios crossed with designs, never variables the optimiser picks. Counts are exact; the repair claim is read from code; one study the code cites is missing; the proposals are untested.

## Simulation: trust the order of designs, not the sizes

The simulation expert (stoat) finds v0's simulation careful and good for comparing ducts at one fixed setup. The jet's ridge path agrees with a second solver to about 0.4 to 0.8 mm from 12 to 4 mm before the nozzle, but nothing within 4 mm of the nozzle agrees (1.2 to 2.8 mm off), and that is where the aim lands.

Three choices bend the numbers, and the reviewer confirmed the first two as proven; v0's own reports already record them. The air is 20 times too thick, so the jet runs at a Reynolds number (the ratio of inertial to viscous forces) of about 140 instead of about 2,800, and the exit profile is laminar. The grid is not converged: cooling power rises about 10 % with each refinement. The fan's flow meter reads high by about 44 % for the v0 duct, 24 % for the stock duct and 10 % for the semicircular alternative, so it is not neutral between them. The expert estimates that v0's lead is overstated by about 1 to 2 points. FINDINGS omits all three, so they are caveats on the Phase 1 yardsticks. The score also puts three quarters of its cells on the cone's lower flank.

Trust it for where the jet goes, flow following mouth area, big gaps between designs and which faces the air touches, compared like with like: same grid, same build, graphics card to graphics card. Do not trust it for absolute speeds, flows or pressures; net differences under about 5 % (the expert's judgement until repeat runs measure it); front coverage differences below about 0.05; fine features; or the fan's operating point. The method is lattice-Boltzmann, which follows distributions of particle speeds on a grid.

## The open assumptions of the space, as the tracks leave them

| assumption | before | verdict | strength |
|---|---|---|---|
| aim depth | 1.25 mm, 0.5 to 2 | widen to 0.5 to 3, soft; sample at a few depths | weak |
| aim band | 15 to 45 degrees | 20 to 45 preferred, soft; hard validity geometric | weak |
| 20 mm cap | a guess | removed; record where validity fails | reasoning only |
| 3 mm height | underside plus half a mouth | replace with that sum, underside at least about 1 mm | weak, a guess |
| 5 mm block distance | set to fit v0 | kept, for heat survival of the duct; material-dependent, how far open | real-world case, no measurement |
| 45 degree overhang | a limit | an assumption; printability steers the search | untested |
| mouth set | not constrained | per point: largest passing area and corner ratios | untested |

The envelope's half-angle (6 to 10 degrees) is a guess for the fast-test track to measure. The 45 degree overhang is an assumption: printability should steer the search, not limit the shape. The 0.8 mm minimum wall is open.

## Where the tracks meet and conflict

**Steep aim against the top layer.** The conflict is only apparent. The aim series moved the aim point from above the tip at 10 degrees to well under it at 30, so no v0 run holds the aim point and varies the angle. The data shows only that aiming lower cools lower. Whether a steep jet at a fixed aim point cools the newest layer worse is open; runs that hold the point and swing the mouth would test it at 0.5 mm, and confirmation on a finer grid waits.

**The path tangent against the mouth axis from the built walls.** Settled by aiming the jet, with the tangent as the generator's handle. The 10 degree yaw has three explanations that are one fact: v0's mouth plane lags the end tangent at 9 to 12 degrees, and one side wall narrows. In the geometry track's sweep the section is centred on the path, so the lag is gone by construction.

**A steeper jet may need a steeper mouth.** A 30 to 35 degree jet that leaves 2 to 5 degrees flatter than its axis may need a mouth aimed at 35 to 40 degrees. From the aim point, the steepest clear aim for 20 mm is 24 degrees in the worst direction and 43 in the best, so only part of the region can see such a mouth.

**The yardsticks keep their ordering, not their sizes.** The v0 duct still beats the stock and semicircular ducts by large gaps. The sizes carry the viscosity, the grid, the meter bias and a noise floor of about 5 % in net score, which supersedes the search track's 0.02.

## What this phase could not do

Every geometry certificate is on paper, the fast tests ran only on stored runs, and the search findings read stored studies. Research hosts were blocked in the first half of the phase and opened part-way through; the geometry and target tracks re-read their sources, and the others did not. The shape-family literature, the aim guides and the collision-model literature therefore rest partly on summaries.

## Phase 3 turns the research into two or three candidates and a way to measure reach

Phase 3 proposes the design candidates and fixes how reach will be measured, before anything is built.

**Candidates.** The geometry researcher (pangolin) writes up two or three candidates: for each, where the idea comes from, its parameters and their layers, how validity is guaranteed or checked, and why it should reach more of the region than v0. The swept section with a set-offset wall and the volume map are the starting points; a third may come from the research if one earns it. The supervisor hands the researcher the fixed constants as numbers: the fan pose, the heater block's extent and the carriage envelope, which the geometry track could not read.

**The reach protocol.** Promised in Phase 1 and needed before the coverage proof. The search analyst (bloodhound) and the fast-test developer (raccoon) define it together: which points of the region and which mouth set reach is counted over (the widest region, with the assumptions applied afterwards as masks), which validity checks decide a pass, how failures are mapped, and how v0's generator is measured on the same points. The raccoon also re-derives the validity reference set: the 16-design fold check and the fold censuses at the v0 tag, or a named replacement, reviewed by Testudo. Phase 4's first step needs it, and the protocol needs it to say "catch at least what 60 stations catches".

**The target, as an input.** The provisional target goes into the candidates as scenarios, not fixed values.

**How far to trust the simulation.** Before Phase 4 compares candidates, a set of short runs settles whether the ranking of designs survives the simulation's weaknesses: real-air viscosity with a stable collision model (6 runs; 7.5e-5 m²/s if the model is unstable at real air), float against double precision (3), a lower lattice speed (1), the aim angle with the aim point held still (4, at 0.5 mm), the fan curve 30 % up and down (4) and the spread of repeated runs (2). That is 20 runs. All run on a copy of the simulation case on the team's own branch, with new specs under the team's artifact folder; the real case and the v0 specs are never changed. The finer-grid question waits for a machine or setup where it fits. Float alone makes a run about twice as fast; more once the cropped domain holds the fan.

**Who.** The pangolin, bloodhound, raccoon and stoat each get one task issue; Testudo is consulted on the checks; the reviewer (great horned owl) reads the briefs first and every result after; the scribe (porcupine) writes the report. The supervisor runs the simulations.

**Budget.** About 24 hours of the 48: candidates and protocol about 10 hours, review and report about 8, and 4 to 6 GPU-hours of runs alongside, one at a time through the run gate, each well under an hour. Disk about 1.5 GB: the runs write about 0.8 GB.

**What the Phase 3 report hands to Phase 4 for approval:** the sims for Phase 4 (about three candidate runs and two coverage runs, with time and disk), which candidate gets the coverage proof, the agreement threshold for validating the fast tests, the pass distance for the coverage runs, and the cut order. Candidates are ranked by expected reach, estimated in Phase 3 on paper from the certificates or by a small geometry-only count with each candidate's own checks, because no fast test exists before Phase 4.

A search run without printability checks, to see how designs come out, is an option for Phase 3.

**If time runs short,** cut in this order: the fan-curve runs; the third candidate.
