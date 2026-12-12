# Parametric Part Cooling Fan for a Single-Nozzle E3D BigBox Hybrid Pro

An AI-built, parametric part-cooling fan duct, selected by a hyperparameter search over lattice Boltzmann airflow simulations.

> **Status: Archived (v0).** Due to design limitations, this repository will no longer be updated. A v2 based on a "claw" duct geometry is currently in development and will be linked here once complete.

I could not find the stock print cooling fan duct for my E3D BigBox Hybrid Pro. While a dual-nozzle version exists, there was no single-nozzle version or satisfactory community alternative. This project uses AI-assisted parametric CAD to generate a replacement duct, evaluated via computational fluid dynamics (CFD) using lattice Boltzmann methods in [OpenLB](https://www.openlb.net/). Parameters were optimized with [Optuna](https://optuna.org/), a hyperparameter optimizer typically used for machine learning models.

This repository holds the first iteration: single duct `0.1.0` (v0). Because it was vibe-coded across multiple sessions over several weeks, the codebase is unorganized, though the findings and methodology are documented below.

## Print it

The printable STEP file is on the [single-duct-v0.1.0 release page](https://github.com/jeottesen/parametric-hybrid-pro-part-fan/releases/tag/single-duct-v0.1.0).

![The printable part from six angles](https://github.com/jeottesen/parametric-hybrid-pro-part-fan/blob/single-duct-v0.1.0/docs/images/findings/part_views.png?raw=true)

## What v0 achieved

In OpenLB simulation, the v0 duct scored **1.27** against **0.81** for the stock duct, with roughly twice the front coverage at the cost of more airflow near the hot end (evaluated on the configuration v0 was searched for).

![Airflow of the v0 duct over the cone, with streamlines](https://github.com/jeottesen/parametric-hybrid-pro-part-fan/blob/single-duct-v0.1.0/docs/images/findings/airflow_streamlines.png?raw=true)

Practical checks on the E3D BigBox matched the intended aim (~1.25 mm below the nozzle tip):
- **Fan-speed tower (PLA bridging and overhangs, stepped by 10%):** Bridged cleanly except at the lowest fan steps, whereas a semicircular shroud sagged across all of its height. However, some bridges still break where the air cannot hit.
- **Water dimple test:** Created a visible dimple slightly toward the duct side of the nozzle, compared to mostly straight-down airflow from the semicircular shroud.

**Known limits:**
- The duct mouth stays angled ~10 degrees to the right regardless of requested direction and cannot aim left.
- Outer-shell folding restricts much of the parameter search space.
- Steeper aim improves simulation score at the expense of even cooling spread.
- The upper air-passage roof forms a shallow overhang in print orientation and requires supports.

See the [single-duct-v0.1.0 release notes](https://github.com/jeottesen/parametric-hybrid-pro-part-fan/releases/tag/single-duct-v0.1.0) for full details, print settings, and archive tags.

## More Information

More information is available in the following documents:

- [History](docs/HISTORY.md): the story of the project, where it landed, and complications along the way.
- [How the design changed](docs/DESIGN_EVOLUTION.md): the progression from stock parts to the v0 duct, in pictures.
- [Findings](docs/FINDINGS_0.1.0.md): what the v0 duct achieved in simulation and what limits it. The full analysis is archived under the tag [single-duct-v0.1.0-beta-analysis-full](https://github.com/jeottesen/parametric-hybrid-pro-part-fan/tree/single-duct-v0.1.0-beta-analysis-full/docs/analysis).
- [Builder walkthrough](docs/BUILDER_WALKTHROUGH.md): how the duct was built and how parameters become a solid.
- [Search walkthrough](docs/SEARCH_WALKTHROUGH.md): how the Optuna search worked, and how candidate ducts were generated and scored.
- [Glossary](docs/GLOSSARY.md): terms and definitions.


## Run it yourself

You need `mise` and `podman` installed. Run the following to set up the tools, environments, and container images, and view available tasks:

```bash
mise run doctor --fix
mise tasks
```

`CLAUDE.md` contains the project rules and a map of the codebase for coding agents, which is useful for human navigation as well.

## License
- **Code, tests, documentation, and everything not named below**: MIT (`LICENSE`).

- **Released print parts** (the STEP files attached to releases, consisting of the duct joined to a mounting base cut from the fetched E3D fan mount): CC BY-SA 4.0, adapted from the BigBox printed parts by Bigbox3DP / E3D (Thingiverse thing 1521722, CC BY-SA 3.0); sources in `data/NOTES.md`. These files are generated per release and not committed to the repo.

- **Third-party material is not covered by either license and is credited in [`data/NOTES.md`](data/NOTES.md)**: the printed parts fetched from the [manual rebuild repository](https://github.com/jeottesen/e3d-big-box-manual-rebuild) (CC BY-SA 3.0), the semicircular alternative duct (CC BY, SpoonUnit), and the manufacturers' models. Their files are not part of this repository's license grant.
