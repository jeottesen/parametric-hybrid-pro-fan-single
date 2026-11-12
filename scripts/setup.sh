#!/bin/bash
# Sets up everything that is not in git, from a fresh clone: Python tools (mise), the three virtual environments, OpenLB 1.9.0 from source (pinned, checksummed) and the solver cases.
# usage: scripts/setup.sh [--no-openlb]        idempotent: finished steps are skipped. Needs: mise (or python 3.13 and uv on the PATH), g++ >= 12 with OpenMP, make, curl, network access to PyPI and gitlab.com.
# Not set up here: the memory/time watchdog (/home/claude/workspace/bin/guard, provided by the workspace; the pipeline scripts call it) and OrcaSlicer for the printability check (orca/README.md, optional, by hand).
set -eu; cd "$(dirname "$0")/.."; ROOT=$PWD
OLB_VERSION=1.9.0; OLB_URL="https://gitlab.com/openlb/release/-/archive/$OLB_VERSION/release-$OLB_VERSION.tar.gz"; OLB_SHA256=93d1b2eb9262c399ee893ea2e0a218b128cbaecc60eed1acb381495c0a9f5f38
OLB_ROOT=${OLB_ROOT:-$ROOT/third_party/openlb-$OLB_VERSION}; JOBS=${JOBS:-2}      # g++ on OpenLB's templates takes about 1.5 GB per job: JOBS=2 fits a 6 GB machine
say() { echo "== $*"; }
if command -v mise >/dev/null 2>&1; then say "mise install"; mise trust -q .mise.toml 2>/dev/null || true; mise install python uv; eval "$(mise env -s bash)"; fi
command -v uv >/dev/null || { echo "uv not found: install mise (https://mise.jdx.dev) and rerun"; exit 1; }
for v in lbm opt cq docs; do
  if [ -x .venv-$v/bin/python ]; then say ".venv-$v exists"; else say "creating .venv-$v"; uv venv -q --python 3.13 .venv-$v; fi
  uv pip install -q --python .venv-$v/bin/python -r requirements/$v.txt
done
[ "${1:-}" = "--no-openlb" ] && { say "skipping OpenLB"; exit 0; }
if [ ! -f "$OLB_ROOT/Makefile" ]; then
  say "downloading OpenLB $OLB_VERSION"; mkdir -p "$(dirname "$OLB_ROOT")"; T=$(mktemp -d); curl -fsSL -o $T/olb.tgz "$OLB_URL"
  echo "$OLB_SHA256  $T/olb.tgz" | sha256sum -c - || { echo "checksum mismatch: the release archive changed"; exit 1; }
  tar xzf $T/olb.tgz -C $T && mv $T/release-$OLB_VERSION "$OLB_ROOT"; rm -rf $T
fi
cp third_party_config/openlb-config.mk "$OLB_ROOT/config.mk"                                    # g++ -O3, OpenMP, CPU_SISD + CPU_SIMD, double precision, embedded dependencies
if [ ! -f "$OLB_ROOT/build/lib/libolbcore.a" ]; then say "building OpenLB core (about 10 minutes)"; make -C "$OLB_ROOT" -j$JOBS; fi
for c in stock stock_fan stock_stl stock_crop; do
  [ -x openlb_case/$c/$c ] || { say "building solver case $c"; OLB_ROOT="$OLB_ROOT" make -C openlb_case/$c -j$JOBS; }
done
say "done. Check: tests/run_all.sh"
