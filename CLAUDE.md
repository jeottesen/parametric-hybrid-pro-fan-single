# CLAUDE.md: guide for agents working in this repo

Parametric print-cooling duct for a single E3D V6 nozzle on a BigBox Hybrid printhead, evaluated with OpenLB airflow sims and print-frame overhang checks. Long-term goal: a split (two-arm) duct. **Read `designs/HANDOFF.md` first**: current state, next steps, how to run, lessons that each cost real time, open owner questions. This file is only the map and the rules.

## Start here
Run `mise run doctor --fix` first (once per clone, and after pulling changes to tools or requirements). It checks the pinned tools, Python environments, git hook (`mise run check` and `audit` before every commit), the OpenLB and CadQuery container images and the solver binaries, and fixes what is missing; add `--gpu` for the GPU image. `mise tasks` lists everything else; `mise run check` must pass before you finish.

## Rules
- **Ask before starting sims or searches** (`duct/run_search.sh`, `quick_v2.sh` with a sim, `run_screen_check.sh`): they take hours and cost the owner's credits. Geometry-only runs (`NO_SIM=1`) and the tests are fine.
- **Run `mise run check` after every edit** to code in `duct/`, `sim/` or `tests/` (it runs the ruff format check, `scripts/lint.sh`-style lint and `tests/run_all.sh --fast`: no sims, `--fast` skips the pipeline file). Formatting is ruff's (`mise run fmt`, or `scripts/lint.sh --fix`, line length 120, config in `ruff.toml`); write one statement per line, no `a; b` chains, and keep functions short enough to read. CI runs the same check on pull requests. Import ORDER matters in `tests/` (`from helpers import *` first: it sets the paths), which is why the import sorter is off there. Never do quick `sed` edits on Python: use the Edit tool or a script that asserts its match.
- **Interpreters:** always `python -I`. `.venv-lbm` (mesh, boolean, score, spec, tests), `.venv-cq` (CadQuery, shapely, matplotlib, vtk: `base_v2_cq.py`, renders, post-processing), `.venv-opt` (Optuna); all from `requirements/*.txt` by `scripts/setup.sh` (OpenLB is not built on the host: it lives in the container images above). `tests/run_all.sh` shows which file uses which.
- **Heavy jobs** (CAD builds, solver runs, anything with unmeasured memory use) go through a memory/time watchdog (`scripts/guard`, in the repo; the pipeline scripts already use it) or a sibling container. This machine has 4 cores and 6 GB (a cropped 0.25 mm run, about 5 GB, no longer fits): at most two solver jobs at once, on separate core pairs. Start long jobs as background tasks, never `( cmd & )`.
- **Do not commit outputs.** Results live in the artifact root, outside the working tree (`mise run artifacts root`: `<git dir>/artifacts`, shared by every worktree; `ARTIFACT_ROOT` overrides it, the tests use their own); base grids are rebuilt there from `data/` when missing. Do not create results folders in the tree. Commit code, specs (`duct/params/*.json`), tests, write-ups and small result JSON.
- **Do not mix results from different builds.** A design is identified by `design_id` (sha1 of its validated spec). Results carry it and `score_v2` refuses a mismatch (`STALE_RESULT`). Never copy metrics between designs.
- **Deleting files:** only through `duct/artifacts.py` (`gc`, `prune`; dry run by default). It acts on file classes (keep / regenerable / scratch), never on filename patterns. A pattern-based clean-up once deleted the reference designs' grids.
- **Write-ups:** every file in `designs/split_duct_v0/reports/` starts with front-matter (status, date, designs, data, supersedes). After adding or editing one: `python -I duct/docs_index.py write` (rebuilds `designs/INDEX.md`) and `verify`. Report outcomes as they are: a failed check, a skipped step and a known mistake are stated, not smoothed over.
- Keep `designs/HANDOFF.md` current when state changes, and the test count in `tests/README.md`.

## Checks we want to enforce, and do not yet (ENABLE THESE ASAP)
The owner's engineering standards ask for more than `mise run check` enforces today. The missing checks run as **warnings only** so they are visible, and every one of them is meant to become a failing check. **When you touch a file, fix the findings in the code you touch, and move a rule into the enforced set as soon as its count reaches zero.** Never raise a threshold or add a blanket suppression to make a count go down; thresholds change only with the owner's OK.

| check | where | now |
|---|---|---|
| complexity, function length, nesting, naming, annotations, magic values (ruff; security `S` is enforced since 2026-11-12) | `mise run debt:lint`, config `ruff.debt.toml` (to be merged into `ruff.toml`'s `select`) | about 1800 findings, mostly annotations and naming |
| pyright basic, then strict | `mise run debt:types`, `debt:types-strict` (`pyrightconfig*.json`) | about 200 basic, about 6500 strict |
| test coverage (`mise run coverage`, `.coveragerc`) | warns below 70 % (`COV_TARGET`), then fail `check` once reached | 37 % of `duct/` + `sim/` (4418 statements); render, post-processing and the numba solver scripts are at 0 %. |

CadQuery runs in a sibling container on this machine (`mise run cq:image` builds `tools/cadquery/Containerfile`; `tests/run_all.sh` uses `tools/cadquery/python` when there is no `.venv-cq`). Geometry stages (`quick_v2.sh`) use it too when there is no `.venv-cq`.

**Local CI, no GitHub Actions** (the owner has no CI minutes to spend): `mise run hooks` makes git run `.githooks/pre-commit` (`mise run check`, then `mise run audit`) before every commit. Run it once per clone. `SKIP_HOOKS=1` skips it for one commit; say why in the commit message. The old `.github/workflows/lint.yml` is not part of this.

**API docs for agents:** `mise run docs` writes `docs/api/llms-full.txt` (every module's signatures and docstrings as one Markdown file, static analysis, nothing imported), `llms.txt` (index with relative links) and `docs/api/reference/<folder>/<module>/index.md` (one file per module); `HTML=1 mise run docs` adds an HTML site in `docs/api/html`. Mkdocs, mkdocstrings and mkdocs-llmstxt live in `.venv-docs` (`requirements/docs.txt`); the page generator is `tools/docs/gen_ref_pages.py`. Docs quality is only as good as the docstrings: many modules have one line, so write real docstrings (what, not how) in code you touch. Not part of `check`.

Enforced today: `mise run fmt`, `lint` (ruff), `test`, `check` (format check, lint, fast tests, then the warnings above). `mise run audit` (pip-audit on `requirements/*.txt`, gitleaks) needs the network and is not part of `check`. Tools are pinned in `.mise.toml` (node only runs pyright).

## Map
| path | what |
|---|---|
| `duct/` | live code. `base_v2_cq.py` builder, `geom/` (spec, paths, invariants, mesher, `limits.py` fit limits, `duct3d.py` the supported builder surface), `quick_v2.sh` one-design loop, `score_v2.py`, `search_v2.py` + `search_space.py`, `artifacts.py`, `docs_index.py`. `duct/LEGACY.md` says what is live, frozen or retired |
| `duct/params/<name>.json` | design specs (validated by `geom/spec.py`; parameter reference `designs/split_duct_v0/BASE_V2_PARAMS.md`) |
| `<artifact root>/d/<design id>/` | everything of one design: meshes, checks, `sim/<scenario>_<fidelity>/` runs, `slice/` OrcaSlicer results (layout in `geom/paths.py`) |
| `sim/` | metrics (`post_v2.py`, `duct_flow.py`), `blower.py` (measured spout, base cut plane, fan models: `FAN_MODEL` 2 is the default, results before 2026-11-10 are model 1 and need `FAN_MODEL=1` to be read) and picture scripts; `openlb_case/` OpenLB solver and fluid-domain build |
| `orca/` | headless OrcaSlicer printability check (`orca/README.md`) |
| `tests/` | unit and pipeline tests (`tests/README.md`) |
| `designs/` | `HANDOFF.md` (state, plan, lessons), `INDEX.md` (generated list of the write-ups), `split_duct_v0/{reports,images,evidence}`, `single_exit_v1/` (frozen first family) |
| `data/`, `runs/` | model files (`data/NOTES.md`) and the first numba solver runs: inputs and earlier results, not part of the current loop |
| `archive/` | earlier phases kept for provenance (`archive/ARCHIVE.md`); do not extend |

## Commands
Everything is a mise task, and the documentation lives in the task file itself: `mise tasks` lists them, `mise run <task> --help` shows the arguments, flags, env knobs and warnings (which ones are long-running and need the owner's OK). The design loop is `design`, `sim`, `score`, `crop`, `fine`, `search:start|status|stop`, `artifacts` and `reports`; the checks are `check`, `test`, `fmt`, `lint`, `coverage`, `docs` and `audit`. The scripts under `duct/` and `tests/` are what the tasks call; prefer the tasks. Batch scripts (`duct/run_slot_check.sh`, `run_shortlist.sh`, `run_refold_sims.sh`, `run_screen_check.sh`) have no task: ask first.
