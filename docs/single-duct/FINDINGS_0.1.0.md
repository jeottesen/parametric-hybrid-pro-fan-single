# single-duct 0.1.0-beta (v0): what the first duct achieved and what limits it

v0 (formally single-duct-0.1.0-beta) is the design program and the automatic search that produced the first duct for this printer: a printed cooling duct that guides the air of a 4020 blower to the spot under the nozzle of a BigBox Hybrid printhead. A design is a small set of numbers, the program turns it into a solid, the airflow around it is simulated and scored, and the search looks for better numbers. It was a first attempt, a minimum viable product, and it worked. This page says what it achieved and what limits it, and so what the next design should do differently.

The words are defined in [GLOSSARY.md](../GLOSSARY.md). [the builder walkthrough](./BUILDER_WALKTHROUGH.md) shows how the program builds a duct, and [the search walkthrough](../search/WALKTHROUGH.md) shows how the search works.

## How the ducts are measured

Each duct is placed on the printhead and the air around it is simulated on a grid of small cubes (cells, 0.5 mm wide) with a lattice-Boltzmann solver, which models the air cell by cell. A truncated cone stands under the nozzle in place of the printed plastic, and the air blows onto it. The fan is not a fixed flow: it is modelled from its pressure-flow curve, so the air it delivers depends on how much resistance the duct adds.

Four scores come out of each run (the full entries are in the [score words](../GLOSSARY.md#score-words)).

- **Cooling power** is how much air speed reaches the band of the bed under and around the nozzle. Higher is better.
- **Front coverage** is how evenly that cooling reaches the front of the print: the weakest three neighbouring sectors around the nozzle compared with the average. Higher is better.
- **Hot-end wash** is the air that hits the nozzle and heat sink instead of the print. Lower is better.
- **Net score** is cooling power minus half the hot-end wash. It is the single number the search ranks by.

How far to trust this: the numbers compare ducts against each other in one setup, not against a real print, and a second solver (OpenFOAM) agrees with the lattice-Boltzmann runs on where the jet goes. Each duct was simulated once. This is a hobby part, not an aircraft, and the comparison is good enough to choose a direction.

## The v0 duct puts the most air where the print is

![The v0 part, the duct joined to its mounting base, from six sides](../images/findings/part_views.png)

*The printed v0 part standing as it prints: the duct (orange) is a short horn on the end of the mounting base (tan), and its mouth is the small opening at the tip of the horn.*

The v0 duct was compared with the stock duct that comes with the printhead and with a semicircular alternative duct that wraps half way around the nozzle. It is "BB Dual with original Z Stop Position Part Fan Shroud" by SpoonUnit (<https://www.thingiverse.com/thing:1869814>), licensed under the Creative Commons Attribution licence (CC BY). All three ran in the same simulation setup.

| duct | net score | front coverage | hot-end wash |
|---|---|---|---|
| the v0 duct | 1.27 | 0.56 | 0.25 |
| the stock duct | 0.81 | 0.26 | 0.15 |
| the semicircular alternative duct | 0.94 | 0.28 | 0.18 |

The v0 duct has the highest net score and by far the best front coverage. It also washes the hot end most: the price of putting more air near the nozzle. The score still counts that as a good trade.

![Speed of the air just above the bed, seen from above, for the three ducts](../images/airflow/03_bed_level_speed.png)

*Look at where the bright (fast) air lands: one large patch beside the nozzle with a tail around both sides for the v0 duct, a strip at the back only for the stock duct, and an arch that is weak at its centre for the semicircular duct.*

![Speed of the air in a side section through the nozzle, from the blower side to the mouth](../images/airflow/01_plane_yz_nozzle.png)

*Look at the jet from the mouth: it crosses straight under the nozzle tip for the v0 duct, but arrives low and weak for the stock duct and hits the side of the cone for the semicircular duct.*

![Speed of the air in a side section through the nozzle, across the printhead](../images/airflow/02_plane_xz_nozzle.png)

*Look at both sides of the nozzle tip: the v0 duct has fast air on both, the stock duct only a thin film, and the semicircular duct mostly on one side.*

![Speed and streamlines of the air of the v0 duct in two side sections and a section just above the bed](../images/findings/airflow_streamlines.png)

*Follow the white streamlines of the v0 duct: the air leaves the mouth as a fast jet, passes under the nozzle tip and splits around the cone, leaving a slow swirl behind it.*

The stock and semicircular ducts were not designed for this cone setup and the v0 duct was searched for it, so the comparison favours it. Even so, v0 was a good direction and a solid first attempt. The rest of this page is about what held it back.

## What limits v0

### The aim matters most

The aim is the direction the air leaves the mouth in. Between 10 and 20 degrees, each degree of steeper aim raises the net score by about 2.4 %, while moving the mouth closer to the nozzle gains only about 1.5 % per mm. A steeper aim keeps winning: at 30 degrees the net score is about 7 % higher.

There is a trade-off. A steeper jet lands lower on the cone, so the cooling is spread less evenly over the front: at 30 degrees the weakest front sector is about 5 % worse. The net score hides this loss, so a v1 score should weigh front coverage on its own.

### The mouth cannot face left

Asking the program to turn the mouth to the left, straight on or well to the right changes nothing: the mouth faces 9 to 12 degrees to the right every time. The reason is that the sections along the passage inherit their turn from the blower's entry. A section stays valid only while the path bends no tighter than the half width of the passage, and the passage is widest exactly where the path has room to turn. The mouth therefore cannot turn fast enough to leave the direction it started in.

The v0 duct works because its mouth sits where that fixed direction happens to point at the nozzle. A mouth moved to the other side of the range, 4 mm to the right of centre, would aim its jet 7.5 mm away from the nozzle tip. A split duct with one arm on each side of the nozzle cannot be built this way at all.

![Three views from above of the duct, asked to face 60 degrees left, straight ahead and 90 degrees right](../images/findings/mouth_cannot_turn_left.png)

*Seen from above, with the blower at the top and the mouth at the bottom of each panel, so left and right are as they appear on the page. The blue arrow is the direction asked for, the red one where the mouth really faces: red stays 9 to 12 degrees to the right while blue swings from left to right.*

### Most folds are in the outer shell, not the air passage

A fold is a place where the surface of the duct doubles back on itself, which makes the solid invalid. Of 4,000 paths drawn from the search space, only 5 % built without a fold. More than half (52 %) folded only in the outer shell, with a perfectly good air passage, and 44 % folded the passage as well.

The passage on its own can reach almost any exit point around the nozzle: about 80 % of 6,000 exits on the half circle behind and beside the nozzle had a passage without a fold. The current exterior manages 29 %, and about 0.5 % on the right side. The shell folds because it is built by sweeping a wide outline along the path, with the flange blending into it. The path was not at fault.

![Paths drawn from the search space, all, fold-free and folded, from the side and from above](../images/paths/p3_folded_and_not.png)

*Look at the green fan of fold-free paths: it is a thin subset at the low end of everything the search can draw.*

The directions the mouth can face show the same pattern. Facing the way v0 does is allowed, in a wedge that opens from straight ahead toward the right. Most of the other directions fold the exterior only. The passage folds only for directions toward the blower, behind the mouth's own start.

![Map of the directions the mouth can face, marked ok, exterior fold or passage fold](../images/findings/aim_directions.png)

*Look at the green wedge of directions that build: orange (exterior folds) covers most of the rest, and pink (passage folds) appears only toward the blower.*

### The fold test checks too few sections

The fold test compares neighbouring sections, and the default loft has only 12 stations. With 60 stations the verdict changed for 8 of 16 designs checked, always from "ok" to a fold of the outer shell. A pass at 12 stations is a statement about a 12-section loft, not about the smooth shape the numbers describe. The test results converge at 60 stations, which costs about half a second per design.

The folds of the passage found for left-turning aims were real at every station count tried. The coarse test does not explain them; it hides smaller folds in the exterior.

### The mouth's shape sets how much air gets through

The mouth is a rounded rectangle whose exponent sets how square it is. A squarer mouth with the same width and height has more area, and the flow through the duct follows that area almost one to one: going from an exponent of 2.5 to 10 takes the duct flow from 10 % below the v0 duct's to 6 % above it, and the net score from 5 % below to 3 % above. The mouth, not the entry, is the narrowest point. Replacing the rounded entry with a true rectangle made no difference to flow or score.

The search drew the exponent only from 2.5 to 6, although the design rules allow up to 20, so its range stopped before the gain did. The mouth's size sets the flow the same way, and the size range the search used was also narrow.

### No Coanda effect was found

The Coanda effect is a jet that clings to a curved surface and bends along it. None was found for v0 in either solver: the jet follows the aim set by the last few millimetres of the passage walls and does not climb toward the nozzle. The outside of the mouth does no work on the jet.

### Other limits

The search space was one-sided in places. The mouth's centre could move from 4 mm left to 4 mm right, but with the mouth unable to turn, the right half of that range aims away from the nozzle. In the search a taller mouth also lifted the exit point, which folded the shell: with the exit point held, all 324 buildable mouths built without a fold.

## What v1 should do differently

- Build the air passage first and on its own, and build the exterior around it, for example as the passage grown by the wall thickness plus the flange as a separate body, so the shell cannot fold where the passage does not.
- Define the mouth by its centre (the exit point), so a taller or wider mouth does not move it.
- Derive the aim direction from the mouth centre toward the nozzle, and fail a check, instead of silently lagging, when the mouth faces more than 2 to 3 degrees off.
- Let the passage turn, so that a mouth can face left and a split duct becomes possible.
- Search steeper aims (at least 30 degrees) and squarer mouths (exponent up to 20), and weigh front coverage in the score.
- Run the fold test at 60 stations instead of 12.

The full analysis, with every run, table and method, is preserved at git tag `single-duct-v0.1.0-beta-analysis-full` (folder docs/analysis/).
