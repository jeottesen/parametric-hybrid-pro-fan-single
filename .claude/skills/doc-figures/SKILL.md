---
name: doc-figures
description: Use when adding, changing, redrawing or removing a picture (PNG) in a Markdown doc, when a doc picture looks stale or unreadable, when `mise run figure --check` fails, or when you need to know what a picture shows without opening it.
---

# Pictures in docs

Machinery: `figures/__init__.py` (rules), `figures/core.py` (registry, tagged PNG writer, checks), `figures/style.py` (look), one module per doc page (`builder`, `glossary`, `search`, `findings`), task `mise-tasks/figure`.

## Rules
- Only pictures a doc page links exist. No spare, debug or "maybe later" pictures in `figures/` or `docs/images/`.
- One module per doc page, `figures/<page>.py`. A new page is added to `PAGES` in `figures/__init__.py`.
- A picture is one small function decorated `@figure("<page>.<name>", "<folder>/<file>.png")` that returns a matplotlib `Figure`. Its docstring is the description for agents (3 to 6 plain lines: what is shown, panels, axes, colours, what to look at). It is stored in the PNG tags.
- Read designs and data only through `core.use_design(name)` and `core.use_file(path)`, so the tags record the inputs (design_id, BUILDER_REV, files). If data is missing, fail with a message naming the command that makes it; no silent fallback.
- Fonts, sizes, DPI and colours come from `figures/style.py`, never set locally. Text must be readable at the 800 px width the docs use. Keep the colours that carry a meaning (flow, floor, sideways, air, outer, ok, fold).
- Picture code has no unit tests. Instead: structural checks plus one look at the picture by whoever drew it.

## Add or change a picture
1. Write or edit the function in the page's module (short functions; ruff enforces the style).
2. `mise run figure <page>.<name>` (draws into `docs/images/`; `--page <page>` redraws a page; `--out <dir>` draws elsewhere).
3. Whoever drew the picture looks at it once (images cost many tokens); everyone else reads its tags with `figure-info` instead. Then link it in the doc with an italic caption (see `writing-docs`).
4. `mise run figure --check` (also part of `mise run check`).

## Learn what a picture shows without opening it
This is the default for everyone but the drawer, because an image costs far more tokens than its tags.
- `mise run figure-info docs/images/<folder>/<file>.png` prints the tags: figure, source, commit, date, description, inputs.
- `mise run figure --list` lists names, outputs and descriptions. `mise run figure --stale` reports pictures whose design id or builder revision changed since drawing; it never redraws.

## Frozen pictures
A picture that cannot be redrawn (its data or tool is gone) is tagged with `mise run figure freeze <png> --description TEXT --source TEXT --commit HASH` (`frozen: yes`, pixels unchanged). Do not freeze a picture that can be redrawn.

## Remove a picture
Remove all three: the link (and caption) in the doc, the function in `figures/<page>.py`, and the PNG. `figure --check` fails if any is left.

## Debug pictures
For exploring, draw from a scratch script (scratchpad, not the repo) into the artifact root (`mise run artifacts root`). Never commit them and never put them in `figures/` or `docs/images/`. If one proves useful for a doc, turn it into a registered function.

## What `figure --check` enforces
Every PNG under `docs/images` is linked from a tracked .md; every PNG linked outside `archive/` carries tags; every registered figure is linked and its output exists.
