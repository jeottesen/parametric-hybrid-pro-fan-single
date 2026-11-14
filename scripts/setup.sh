#!/bin/bash
# Sets up everything that is not in git, from a fresh clone: Python tools (mise), the pixi environment (Python, libGL and every pinned package from pixi.lock) and the small virtual environments (the container images are separate: mise run py:image, cpu:image).
# usage: scripts/setup.sh        idempotent: finished steps are skipped. Needs: mise (or python 3.13, uv and pixi on the PATH) and network access to PyPI and conda-forge.
# Not set up here: OrcaSlicer for the printability check (orca/README.md, optional, by hand).
set -eu
cd "$(dirname "$0")/.."
say() { echo "== $*"; }
if command -v mise >/dev/null 2>&1; then
  say "mise install"
  mise trust -q .mise.toml 2>/dev/null || true
  mise install python uv pixi
  eval "$(mise env -s bash)"
fi
command -v uv >/dev/null || {
  echo "uv not found: install mise (https://mise.jdx.dev) and rerun"
  exit 1
}
command -v pixi >/dev/null || {
  echo "pixi not found: install mise (https://mise.jdx.dev) and rerun"
  exit 1
}
say "pixi environment (.pixi/envs/default)"
pixi install --locked
for v in opt docs; do
  if [ -x .venv-$v/bin/python ]; then say ".venv-$v exists"; else
    say "creating .venv-$v"
    uv venv -q --python 3.13 .venv-$v
  fi
  uv pip install -q --python .venv-$v/bin/python -r requirements/$v.txt
done
say "done. Check: mise run check. The solver and CadQuery run in containers: mise run py:image, cpu:image, cpu:build (podman needed; nothing else is installed on the host)"
