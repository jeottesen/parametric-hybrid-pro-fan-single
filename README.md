# Parametric hybrid pro fan, single duct

A parametric part-cooling duct for an E3D BigBox Hybrid Pro printhead, searched with airflow simulations instead of drawn by hand. This repository holds the first design, the single duct 0.1.0 (the "v0 duct"). It has been printed, and this repository is now read-only.

## Where to start

Read the documents in `docs/` in this order.

- [History](docs/HISTORY.md): the story of the project, for anyone who wants to know why it exists.
- [How the design changed](docs/DESIGN_EVOLUTION.md): the steps from the stock parts to the v0 duct, in pictures.
- [Findings](docs/single-duct/FINDINGS_0.1.0.md): what the v0 duct achieved in simulation and what limits it.
- [Builder walkthrough](docs/single-duct/BUILDER_WALKTHROUGH.md): for someone who wants to change the duct, how a parameter file becomes a solid.
- [Search walkthrough](docs/search/WALKTHROUGH.md): for someone who wants to change the search, how candidate ducts are generated and scored.
- [Glossary](docs/GLOSSARY.md): the words used everywhere else, with pictures.

## Print it

The printable STEP file (the duct joined to its mounting base) is on the [single-duct-v0.1.0 release page](https://github.com/jeottesen/parametric-hybrid-pro-fan-single/releases/tag/single-duct-v0.1.0).

The full analysis behind the findings is kept at the tag [single-duct-v0.1.0-beta-analysis-full](https://github.com/jeottesen/parametric-hybrid-pro-fan-single/tree/single-duct-v0.1.0-beta-analysis-full/docs/analysis).

## Run it yourself

You need `mise` and `podman`. `mise run doctor --fix` sets up the tools, environments and container images, and `mise tasks` lists what you can run. `CLAUDE.md` holds the rules and a map of the code for coding agents, and is useful to people too.

## Licence

- **Code, tests, documentation and everything not named below: MIT** (`LICENSE`).
- **The fan mount** (`duct/mount_cq.py`, `docs/MOUNT.md` and the files generated from them): **Creative Commons Attribution-ShareAlike 4.0** (`LICENSES/CC-BY-SA-4.0.txt`, SPDX `CC-BY-SA-4.0`). It is drawn to fit the E3D BigBox Hybrid printhead, whose printed parts are CC BY-SA 3.0 (Bigbox3DP / E3D, Thingiverse thing 1521722); a CC BY-SA 3.0 work may be adapted under a later version of the same licence.
- **Released print parts** (the STEP files attached to design releases: the duct joined to a mounting base cut from the fetched E3D fan mount): **CC BY-SA 4.0**, adapted from the BigBox printed parts by Bigbox3DP / E3D (Thingiverse thing 1521722, CC BY-SA 3.0); sources in `data/NOTES.md`. They are generated for a release, not committed.
- **Third-party material is not covered by either licence** and is credited in [`data/NOTES.md`](data/NOTES.md): the printed parts fetched from the manual rebuild repository (CC BY-SA 3.0), the semicircular alternative duct (CC BY, SpoonUnit) and the manufacturers' models. Their files are not part of this repository's licence grant.
