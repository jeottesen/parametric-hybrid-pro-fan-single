# How this started and how it got to v0

This is the story of how a hobby cooling duct turned into a design program and a search. The author is not a CAD designer and taught themselves airflow simulation along the way, so the story includes the wrong turns. The words are explained in the [glossary](GLOSSARY.md).

## A printhead with the wrong duct

The printer is a BigBox with a Hybrid printhead. It carries one E3D V6 nozzle, and a 4020 blower fan pushes air through a printed duct onto the plastic the nozzle has just laid down. That air keeps fresh plastic from sagging.

![the printhead around the duct](images/glossary/g1_assembly.png)

*The printhead as it is drawn today: blower on the right, nozzle at the left, and the duct (orange) joining them.*

The stock duct was made for a printhead with two hot ends, and this one has a single hot end. Half of it serves the nozzle and the other half serves nothing. A third-party fan shroud that wraps half way round the nozzle, the [semicircular alternative duct](GLOSSARY.md), was the obvious thing to compare against. The question was whether a home-made duct could beat both of them, and how to find out without printing a dozen versions.

## Measuring what already existed (early November 2026)

The author started by rebuilding the printhead on the computer: the fan on its mount holes, the mount, the stock duct and the shroud. Getting the fan in the right place took several tries, because the fan model sat a few millimetres off the holes it screws into. Each part was then checked for clashes with the hot end and the bed.

The stock duct was also taken apart on paper, slice by slice, to see how it divides the air.

![cross-sections of the stock duct](../designs/single_exit_v1/history/stock_and_pro_analysis/stock_cross_sections.png)

*Slices of the stock duct, from the blower end (top left) to the mouth: one passage splits into several, and the exit is small.*

To compare ducts, an airflow simulation was needed. The first solver was home-made and only good for relative numbers. A second library diverged on the first real duct and nobody found out why, so it was dropped. Then a proper solver was chosen, OpenLB, which models the air as a grid of small cubes (a lattice-Boltzmann solver). It agreed with the home-made solver to within about 20 per cent on the stock mount, which was enough to trust it for ranking designs.

## Getting the fan right

The fan was the first real mistake. Air had been pushed in at the duct entry at the fan's nominal flow, and the simulation never delivered that flow, because a real fan pushes less when the duct pushes back. The fix was to model the fan as a disc in the flow that follows a pressure and flow curve, as a real blower does. Later the blower's own outlet tube (the spout) was measured and modelled too, which changed the numbers again. Any result from before 10 November used the first fan model, and is out of date.

The viscosity of the simulated air also had to be raised, because real air made the solver unstable on the coarse grid. That was never checked on a finer grid until later.

## The first ducts, and trials that tested nothing (3 to 8 November)

The first hand-drawn ducts copied the shroud's C shape. They moved as much air as the shroud but only half as fast near the nozzle, and one clashed with the hot end. Next came a low, wide, one-sided duct with a mouth in front of the nozzle, and that was a large step forward. It had a bug of its own: its belly dipped about a millimetre below the nozzle tip, which would drag through the print. After that fix, every part of the duct had to stay clear of the tip. A rule was also set that the duct never comes closer to the heater block than 3.0 mm; the stock bracket of a sister printer comes within 0.9 mm.

An overnight search of 60 trials then looked for better shapes, and five designs came out of it. Four days later it turned out that 30 of the 56 completed trials had run without the duct in the simulation. The solver had happily simulated an empty box and reported poor cooling. The five best designs were rerun properly and held up, but the statistics of that search were worthless. A guard added later stops a run whose duct has gone missing.

## A builder that draws the duct, and a fold found by review (6 to 8 November)

Searching needs a way to draw many ducts from a few numbers, so the author wrote the builder. A curve runs from the blower to the mouth, the passage is sliced across, and a surface is stretched over the slices. Around it grew a test surface, a 45 degree cone under the nozzle, because a flat bed is a poor stand-in for a print that rises.

Two batches of results then went bad. Both tested ducts that pointed the air downward and used a thin mouth, and both showed gains. A design review found that the drawn surface folded over itself at the flange, a fold of about 280 cubic millimetres, so the simulated duct was not the duct it was meant to be. Everything was rerun on fold-free ducts. The gains from aiming down and thinning the mouth were still there, but smaller.

![paths that fold and paths that do not](images/paths/p3_folded_and_not.png)

*Four thousand randomly drawn paths: the green ones are fold-free and the red ones fold, and most random paths fold.*

## The first full search, and the reference duct (8 to 11 November)

After the fix the search was rewritten so that a trial that folds, clashes or fails a fit check is thrown out before any simulation is spent on it. The first full search ran 55 trials. Its best score came early, from one of the hand-tuned starting designs, and nothing later beat it by more than the noise: the search confirmed the direction rather than finding a new one.

![the best score as the search went on](images/search/s5_progress.png)

*The best score so far (the black line) climbs in the first few trials and then stays put.*

That design was then tested more closely: how high to mount it, a floor that bows down, and a finer grid. The finer grid showed a gain from a straighter floor that the coarse grid had hidden. Because of that, the design that came out of this stretch, a floor-trimmed duct, became the reference for everything that followed.

## Making it trustworthy (11 to 15 November)

The author wanted the program to be more than a pile of scripts. Tests, a formatter and linter, one pinned software environment, and checks that run before every commit were added. Along the way a handoff note went stale and was retired, and the lesson was to keep state in one place.

The solver moved to the graphics card, which ran the reference duct about 5 times faster with totals within about 1 per cent. Per-sector speeds were another matter: in single precision they scattered by up to 15 per cent between the computer's processor and the card. The scatter came from the processor's vector code, not the card. Double precision removed it, so double is now the default.

## What the analysis found, and where v0 stands (15 to 19 November)

With the tools in place, the duct itself came under study: where the air should leave, how the mouth is shaped, which paths fold, and whether the air clings to the curved roof (it did not, noticeably). The finding that matters most is that aim beats almost everything else. Most folds are in the outer shell, not the air passage. The mouth cannot face left in the current setup. And the fold test samples the passage at only a dozen stations.

![speed in the plane through the nozzle for three ducts](images/airflow/01_plane_yz_nozzle.png)

*The v0 duct (left) sends a strong jet down to the nozzle; the stock duct (middle) and the semicircular alternative (right) do not reach it as well.*

In an airflow comparison, the best v0 duct puts more air under the nozzle than the stock duct and the semicircular alternative duct, which answers the question the project started with. It is a first attempt, and its weak points are known.

## What comes next

The next design, v1, will be built more carefully, with those limits as its starting rules: the exit point and aim first, then the path, then the passage, and checks that fail rather than quietly correct a number. The list of what v0 got wrong, with evidence, is in [V0_FINDINGS.md](V0_FINDINGS.md).
