#!/bin/bash
# Sets up everything that is not in git, from a fresh clone: Python tools (mise), the pinned virtual environments (OpenLB and CadQuery have their own container images: mise run cpu:image, cq:image).
# usage: scripts/setup.sh        idempotent: finished steps are skipped. Needs: mise (or python 3.13 and uv on the PATH) and network access to PyPI.
# Not set up here: OrcaSlicer for the printability check (orca/README.md, optional, by hand).
set -eu; cd "$(dirname "$0")/.."; ROOT=$PWD
say() { echo "== $*"; }
if command -v mise >/dev/null 2>&1; then say "mise install"; mise trust -q .mise.toml 2>/dev/null || true; mise install python uv; eval "$(mise env -s bash)"; fi
command -v uv >/dev/null || { echo "uv not found: install mise (https://mise.jdx.dev) and rerun"; exit 1; }
for v in lbm opt cq docs; do
  if [ -x .venv-$v/bin/python ]; then say ".venv-$v exists"; else say "creating .venv-$v"; uv venv -q --python 3.13 .venv-$v; fi
  uv pip install -q --python .venv-$v/bin/python -r requirements/$v.txt
done
say "done. Check: mise run check. The solver and CadQuery run in containers: mise run cpu:image, cpu:build, cq:image (podman needed; nothing else is installed on the host)"
