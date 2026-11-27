---
name: builder
description: Use before editing anything in duct/ (the builder, spec, geometry, paths or search space), when a change moves a design's geometry, when comparing results of different designs or builds, or before refactoring builder code.
---

# Working on the builder

Read `docs/single-duct/BUILDER_WALKTHROUGH.md` first: it shows how a spec becomes a solid, one picture per stage. Words: `docs/GLOSSARY.md`.

## Parameter layers
Order: constants > exit > path > passage > walls. A layer reads only the layers above it, and a lower layer never moves an upper one. A clearance that cannot be met is a failed check, never a silent correction, because a quiet fix hides that the design does not fit.
- `tests/test_layers.py` enforces this. Add every new wall-layer key to its list.
- A stored design has `exit.y`, never `exit.place`: `duct/place_exit.py` solves it once.

## Identity: design_id and BUILDER_REV
- A design is identified by `design_id` (sha1 of its validated spec). Results carry it and `score_v2` refuses a mismatch (`STALE_RESULT`).
- Never mix results from different builds and never copy metrics between designs, because the numbers belong to one geometry.
- Bump `BUILDER_REV` (`duct/geom/spec.py`) when a builder change moves the geometry an existing spec makes. Doc pictures record it, and `figure --stale` reports the ones to redraw.

## The hot end is turned 270 degrees
`sim/blower.py` `HOT_END_DEGREES` (owner decision 2026-11-16: the heater block's long part points away from the blower). `load_parts` applies it to the `stock_owner*` and `bbdual_*` assemblies, which every build, check and simulation uses. The hot end is the GrabCAD model (`sim/v6_grabcad.py`, `docs/HOT_END.md`) with its heat sink fan duct and fan. `hot_end_degrees` 0 means the long part toward +x. What it means for you: do not assume the old orientation in new code, and read any pre-rotation result as being for a different assembly. History for judging old results: results made before builder revision 3 are for the 0 degree assembly and are stale.

## Refactoring
Pin the behaviour first, because a refactor that moves geometry silently is the worst kind of bug here.
1. `tests/test_sections_golden.py` records every section outline of the reference designs. `UPDATE_GOLDEN=1` regenerates it, only when a change is meant to move geometry (then also bump `BUILDER_REV`).
2. Move code in small steps with `mise run refactor:extract` (rope works out parameters and return values; read its diff, it will happily extract half a class body), then `mise run fmt`, run the tests, commit.
