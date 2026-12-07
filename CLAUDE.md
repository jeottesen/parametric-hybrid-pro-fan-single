# CLAUDE.md: guide for agents working in this repo

Parametric print-cooling duct for a single E3D V6 nozzle on a BigBox Hybrid printhead, evaluated with OpenLB airflow sims and print-frame overhang checks; the long-term goal is a split (two-arm) duct. Plans and open questions live in the GitHub issues, the words in `docs/GLOSSARY.md`. This file is the rules and the map; the how-tos are skills that load on demand.

## Start here
Run `mise run doctor --fix` once per clone, after tool or requirement changes, and whenever a tool or interpreter is missing (a rebuilt container keeps only the workspace and `~/.claude`). It also installs the git hook (local CI: `check` and `audit` before every commit; no GitHub Actions minutes to spend). `mise tasks` lists everything else and `mise run <task> --help` documents it. To find a function or module, search `docs/api/llms-full.txt` before grepping the source.

## Rules
- **Ask before starting sims or searches** (`duct/run_search.sh`, `quick_v2.sh` with a sim, the `run_*_check.sh` batch scripts, `sim`, `crop`, `fine`, `search:start`), because they take hours and cost the owner's credits. An approved plan counts. Geometry-only runs (`NO_SIM=1`) and the tests are fine.
- **Heavy jobs** (CAD builds, solver runs, anything with unmeasured memory) run in a container with limits, because the machine is small and a runaway job takes the session with it. Limits and the run gate: `/etc/claude-code/CLAUDE.md` and `/home/claude/workspace/CLAUDE.md`; `scripts/py`, `cpu:run` and `gpu:run` apply them.
- **Run Python as `scripts/py -I ...`**, because it uses the pinned environment (container `hybrid-fan-py`, or `.pixi/envs/default` without podman) with no stray site-packages. Dependencies come from `pixi.toml` and `pixi.lock`: change them with `pixi add --pypi` or by editing the file, commit the lock, and run pixi through mise (`mise exec -- pixi ...`) so the shared cache (`PIXI_CACHE_DIR`) hardlinks instead of copying. Optuna and its tests use the `opt` environment, the docs the `docs` one.
- **A hook runs `fmt` and `lint` after each edit; run `mise run check` before you finish**, because it is the same gate the pre-commit hook runs (there is no remote CI). Import ORDER matters in `tests/` (`from helpers import *` first: it sets the paths), which is why the import sorter is off there.
- **Edit Python with the Edit tool or a script that asserts its match**, never a quick `sed`, because a `sed` that matches nothing fails silently.
- **Do not commit outputs.** Results live in the artifact root (`mise run artifacts root` prints it), outside the tree and shared by every worktree, because they are large and reproducible. Commit code, specs (`duct/params/*.json`), tests, write-ups and small result JSON. Details: the `sim-runs` skill.
- **Delete only paths you created** (a run's own scratch), never by pattern, because a pattern-based clean-up once deleted the reference designs' grids. The artifact root is cleared only with the owner's OK.
- **Write-ups** in `designs/split_duct_v0/reports/` start with front-matter (status, date, designs, data, supersedes). After adding or editing one run `python -I duct/docs_index.py write` and `verify`, because `designs/INDEX.md` is generated from them.
- **State and plans go in the issues, reasons in comments and commit messages**, not in a notes file, because notes files go stale. Keep the test count in `tests/README.md` current. Report outcomes as they are: a failed check, a skipped step and a known mistake are stated, not smoothed over.
- **Write real docstrings** (what, not how) in code you touch, because `mise run docs` turns them into the API docs agents search first.
- **Do not add scripts that nothing calls.** A file named `<name>.py.suspected.dead` has no caller but may be a rarely-run picture or overhang tool: rename it back if you need it (it is then linted and type-checked), `git rm` it once you confirm it is not needed (`duct/LEGACY.md` says how to recover one). Vulture does not scan them.
- **Before work outside your role, when stuck, or before handing a coding task to a stronger model, ask the member who owns the topic** (the `consulting` skill), because one short answer beats a rework.

## Warning-first checks
`check` enforces format, lint (ruff incl. security), shell lint, tests and the doc picture check. The checks the standards want but the code does not yet meet run as warnings only: `mise run debt:lint` (complexity, naming, annotations, magic values), `debt:shell`, `debt:types`, `debt:types-strict`, `debt:dead`, and `coverage` (warns below its target). Fix the findings in code you touch and move a rule into the enforced set when its findings reach zero. Never raise a threshold or add a blanket suppression to make a number go down; thresholds change only with the owner's OK.

## Map
| path | what |
|---|---|
| `duct/` | live code: `base_v2_cq.py` builder, `geom/` (spec, paths, invariants, mesher, `limits.py`, `duct3d.py` the supported builder surface), `quick_v2.sh`, `score_v2.py`, `search_v2.py`, `docs_index.py`; `duct/LEGACY.md` says what is live, frozen or retired |
| `duct/params/<name>.json` | design specs (validated by `geom/spec.py`; reference `designs/split_duct_v0/BASE_V2_PARAMS.md`) |
| `<artifact root>/d/<design id>/` | everything of one design: meshes, checks, `sim/<scenario>_<fidelity>/` runs, `slice/` results (layout in `geom/paths.py`) |
| `sim/` | metrics (`post_v2.py`, `duct_flow.py`), `blower.py` (spout, base cut plane, fan models), `v6_grabcad.py` (hot end), `models.py` (third-party parts, `data/models.lock.json`), picture scripts; `openlb_case/` solver and fluid-domain build |
| `cfd/`, `orca/` | second solver for cross-checks (`cfd/README.md`); headless OrcaSlicer printability check (`orca/README.md`) |
| `figures/` | doc pictures: registry, tagged PNG writer, one module per doc page, `evolution.py` (the evolution page and its GIFs); `mise run figure --list` |
| `tests/` | unit and pipeline tests (`tests/README.md`); `test_layers.py`, `test_sections_golden.py` guard the builder |
| `designs/` | `INDEX.md` (generated), `split_duct_v0/{reports,images,evidence}`, `single_exit_v1/` (frozen first family) |
| `docs/` | `GLOSSARY.md` (use its words with the owner, define new ones there), `BUILDER_WALKTHROUGH.md`, `SEARCH_WALKTHROUGH.md`, `FINDINGS_0.1.0.md`, `HOT_END.md`, generated `api/`; also: `HISTORY.md` (how the project got to v0: a one-time story, it links out to the other docs, none links back) and `DESIGN_EVOLUTION.md` (the v0 duct step by step, with GIFs) |
| `data/`, `runs/`, `archive/` | model files (`data/NOTES.md`); early numba solver runs; earlier phases kept for provenance (`archive/ARCHIVE.md`, do not extend) |

## Where it is explained
- Editing `duct/`: skill `builder`, then `docs/BUILDER_WALKTHROUGH.md`. Search: `docs/SEARCH_WALKTHROUGH.md`. What v0 achieved: `docs/FINDINGS_0.1.0.md`.
- Running sims, solver precision, fan model, binaries: skill `sim-runs`.
- Version families, stages, tags, docs layout: skill `versioning`; releases: `releasing`.
- Commits and pushes: `committing`. Prose docs: `writing-docs`. Pictures: `doc-figures`. Asking a teammate: `consulting`.
