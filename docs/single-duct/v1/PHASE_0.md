# Single-duct v1, Phase 0: the work is set up

Phase 0 prepared the ground for v1, the second generation of the print-cooling duct. Nothing was designed, built or simulated. Phase 0 started on 2026-11-21 at 03:52 UTC and finished about 15 minutes later, well inside its 48-hour limit.

## What is in place

The v1 work runs on its own branch, made from the current main line, and every result it produces is kept apart from the v0 results. The v0 duct, its builder, its search and its airflow simulation are frozen. v1 reads them as reference data and never changes them. A change v1 needs in the simulation is tried on a copy first.

The disk had 65 GB free when the work started. A clean-up of the v0 results later the same day freed most of the 7.5 GB they took, leaving 71 GB free. The clean-up also removed most of v0's stored airflow simulations, which v1 meant to use as reference data; how v1 replaces them is part of the Phase 1 plan. The working limit is to keep at least 20 GB free, so there is room for the research phases and the first prototypes.

The project's checks pass on the v1 branch. The simulations run on the processor only: the graphics card is not used until it is confirmed to be working again.

## What v1 starts from

The [v0 findings](../FINDINGS_0.1.0.md) set the agenda. The v0 duct puts more air on the print than the stock duct and the semicircular alternative, but five things hold it back:

- **The aim matters most.** A steeper [aim](../../GLOSSARY.md) keeps raising the net score up to 30 degrees, but it lowers the weakest part of the front coverage, and the net score hides that loss.
- **The mouth cannot face left.** The sections inherit their turn from the blower's outlet, so the mouth always faces 9 to 12 degrees to the right, and a duct with two arms cannot be built this way.
- **Most folds are in the outer shell.** The air passage alone can reach about 80 % of the exits around the nozzle; the swept outer shell manages 29 %.
- **The fold test checks too few sections.** At 12 stations it passes ducts that fold at 60.
- **The mouth's shape sets the flow.** A squarer mouth passes more air, and the search stopped short of the squarest mouths the rules allow.

Phase 1 turns these into the v1 plan: what to keep, what to change and in what order.

## Next: Phase 1, the v1 plan

Phase 1 writes the v1 plan from the v0 findings, without repeating the v0 analysis. It uses no simulations and almost no disk, and should take about half a day of the 48 hours. If time runs short, the independent review of the plan is shortened first.
