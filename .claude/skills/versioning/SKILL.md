---
name: versioning
description: Use when naming, bumping, tagging or citing a version of a design, the sim or the search; when choosing an -alpha/-beta stage; when a spec or tag message needs build metadata; or when placing a doc in the per-version docs layout.
---

# Versions

## Families
- A design belongs to a family with its own version line: `single-duct` (today), later `split-duct` and `wrap-duct` (semicircular opening). The mount is separate from the duct. Printer-specific inputs (fan opening, nozzle, exit position) are inputs, not versions.
- The current reference design, the "v0 duct", is `single-duct-0.1.0-beta`. Old design names (`v2_fs_t35_fl05` etc.) are not renamed.

## Semver per family
- MAJOR = generator generation (the spec format and how a design is built from it). 0 is the sections-and-loft builder; 1 is the planned curve-based builder that derives the path from the exit, so its designs start at 1.0.0.
- MINOR = a new design from the same generator (new search result, mouth, aim).
- PATCH = a small fix to a design (clearance, wall, a print-test fix).

## Stage and identity
- Pre-release = stage: `-alpha` designed, not yet simulated or searched; `-beta` simulated and analysed, not printed; no suffix = printed and confirmed. Iterations: `-alpha.2`, `-beta.3`.
- Build metadata = exact identity: `+<design_id>` (optionally `.b<BUILDER_REV>`), in the spec and the tag message.
- A tagged version is frozen: its spec is never edited, because a change is a new version.

## Tags
`<family>-v<version>` for a design (`single-duct-v0.1.0-beta`); `<family>-v<version>-<what>` for archive tags (`single-duct-v0.1.0-beta-analysis-full`). Tags go on the merge commit, annotated (see `releasing`).

## Sim and search
- `sim` (solver setup, fan model, grid, scoring) has its own semver: MAJOR = existing results are no longer comparable (fan model 1 to 2, float to double, a new score formula); MINOR = additions that change no existing number (a new metric, a scenario); PATCH = fixes that change no numbers. It starts at 0.1.0 and earlier history is not renumbered.
- `search` (driver, objectives, constraints, sampler; the search space comes from the duct generator) likewise: MAJOR = studies no longer comparable or resumable; MINOR = compatible options; PATCH = fixes. Tags `sim-v0.1.0` and `search-v0.1.0` go with `single-duct-v0.1.0-beta`; check `git tag` for what exists.
- Recording the sim and search version in every result and study is not done yet.

## Docs layout
One folder per versioned part (`docs/single-duct/`, `docs/search/`, later `docs/sim/`); `docs/GLOSSARY.md` is shared. Walkthroughs describe the current version, and older versions are read at their tags. Findings are per design version (`FINDINGS_<version>.md`).
