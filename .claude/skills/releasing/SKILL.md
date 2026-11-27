---
name: releasing
description: Use when making, updating or reviewing a GitHub release of a design version (tags, release notes, the attached STEP file), or when asked to attach or replace a release file.
---

# Releasing a design version

Load the `versioning` skill first for the scheme: tags, stages, build metadata. Here only the mechanics of a release.

## The file
- A release ships the **complete printable part** (the duct joined to its mounting base) in **print orientation** (base flat on the bed, the print frame of `duct/geom/printframe.py`). Never the duct alone: duct-only exports are for simulations.
- Make it with `mise run step <design> <outdir> --print-frame` and attach the print part renamed `<family>-v<version>.step` (e.g. `single-duct-v0.1.0-beta.step`). The mounting base is rebuilt from the fetched E3D fan mount (`sim/models.py`); never use a local copy.
- Check before attaching: one valid solid; volume against the design's print mesh (the exporter checks 1.5 %); lowest point at height 0 with nothing below; the design is the one the version names (its design_id matches the tag's build metadata).
- Do not commit the STEP file (CC BY-SA adaptation, `data/NOTES.md`); it lives on the release only.

## The notes
- Write them with the `writing-docs` rules (plain, no design IDs, percentages as "5 %").
- Every claim comes from the version's findings page (`docs/<family>/FINDINGS_<version>.md`); check each number and limit against it, and keep its caveats (simulation only, not printed; the setup the design was searched for favours it).
- Say what the file is (complete printable part, print orientation, units, volume).
- Pictures in the notes link to the release tag (`https://github.com/<owner>/<repo>/blob/<tag>/docs/images/...png?raw=true`), never to `main`, so the release page does not change when a figure is redrawn. The tag must point at a commit that holds the pictures: if they are added after the tag was set, move the tag to the merge commit that adds them (delete and re-push it) and re-publish the release (`gh release edit <tag> --tag <tag> --draft=false`; deleting a tag turns its release into a draft). Use registered doc figures (the `doc-figures` skill), e.g. the findings page's part views and airflow pictures.
- Licence: one paragraph, CC BY-SA 4.0 adapted from the BigBox printed parts (Bigbox3DP / E3D, Thingiverse thing 1521722, CC BY-SA 3.0), linking README "Licence" and `data/NOTES.md`.
- List the other tags of the release (sim, search, archive tags) with one line each.

## Mechanics
- Tags on the merge commit, annotated, message `<family> <version>+<design_id>.b<BUILDER_REV>`; mark pre-releases (-alpha/-beta) as pre-release.
- Replace a file with `gh release upload <tag> <file> --clobber`; edit notes with `gh release edit <tag> --notes-file <file>`.
