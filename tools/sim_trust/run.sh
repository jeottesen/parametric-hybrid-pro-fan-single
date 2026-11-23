#!/bin/bash
# Sim-trust runs (issue #29, Phase 2 round 2): one run of the list in docs/single-duct/v1/SIM_TRUST_RUNS.md, by its id.
#
# usage (from the worktree root, with the HOST's python3, like duct/pipeline.py):
#   tools/sim_trust/run.sh <run id>        e.g. tools/sim_trust/run.sh r3-ref-lu03
#   tools/sim_trust/run.sh --list          the run ids, one per line
#
# Each run gets its OWN artifact root, <artifact root>/v1-draft-horses/sim-trust/<run id>/, because several runs simulate the same design
# (same design id, same run directory) with different solver settings; one root per run keeps every result and never touches v0's results.
# The steps are the ones of `duct/pipeline.py run`, split so the solver case and its environment can differ from the real sim:
#   1. pipeline.py prepare  (geometry, base grids, fluid domain; the model cache and base grids are copied in from the shared root first)
#   2. R5 only: the fluid grid's origin is moved by a fraction of a cell (geom_stl.txt), so the same geometry sits differently on the grid
#   3. mise-tasks/gpu/run <case>  with the run's environment (FAN_*, LATTICE_U, SOLVER_PRECISION) and viscosity
#   4. pipeline.py post     (metrics, score, manifest)
# Starts a GPU container: the supervisor runs it through the workspace run gate (rule 3: members never start solver jobs).
# Env: CORES (default 2,3), SOLVER_TIME (seconds, default 3300), SHARED_ROOT (default: the repository's artifact root).
set -euo pipefail
cd "$(dirname "$0")/../.."
SHARED_ROOT=${SHARED_ROOT:-$(git rev-parse --path-format=absolute --git-common-dir)/artifacts}
CORES=${CORES:-2,3}
SOLVER_TIME=${SOLVER_TIME:-3300}
PHYS_T=0.06

# id | design | solver case | viscosity (m2/s) | precision | LATTICE_U | fan Qmax (L/s) | fan Pmax (Pa) | grid shift (mm) | extra env (space separated)
# The real sim's values are: stock_fan_gpu, 3e-4, double, 0.06, 1.65, 82, 0. OFFSET marks the offset exterior (bond check off, CadQuery mesh, as the v0 reruns 12-13);
# LOWTIP lets a sim-only R7 mouth sit under the 0.9 mm tip limit (not printable as is; the cone top is 0.3 mm under the tip and far from the mouth).
RUNS='
r1-ref-kbc     v2_fs_t35_fl05 trust_kbc_gpu 1.5e-5 double 0.06 1.65 82 0
r1-aim10-kbc   m_aim_10       trust_kbc_gpu 1.5e-5 double 0.06 1.65 82 0
r1-n10-kbc     m_n_10         trust_kbc_gpu 1.5e-5 double 0.06 1.65 82 0
r1-ref-kbc30   v2_fs_t35_fl05 trust_kbc_gpu 3e-5   double 0.06 1.65 82 0
r1-aim10-kbc30 m_aim_10       trust_kbc_gpu 3e-5   double 0.06 1.65 82 0
r1-n10-kbc30   m_n_10         trust_kbc_gpu 3e-5   double 0.06 1.65 82 0
r1-ref-nu75    v2_fs_t35_fl05 stock_fan_gpu 7.5e-5 double 0.06 1.65 82 0
r1-aim10-nu75  m_aim_10       stock_fan_gpu 7.5e-5 double 0.06 1.65 82 0
r1-n10-nu75    m_n_10         stock_fan_gpu 7.5e-5 double 0.06 1.65 82 0
r2-ref-f32     v2_fs_t35_fl05 trust_f32_gpu 3e-4   float  0.06 1.65 82 0
r2-n2p5-f32    m_n_2p5        trust_f32_gpu 3e-4   float  0.06 1.65 82 0
r2-aim30-f32   mo_aim_30      trust_f32_gpu 3e-4   float  0.06 1.65 82 0 OFFSET
r2b-ref-f32dg  v2_fs_t35_fl05 trust_f32dg_gpu 3e-4 float 0.06 1.65 82 0
r2b-n2p5-f32dg m_n_2p5        trust_f32dg_gpu 3e-4 float 0.06 1.65 82 0
r2b-aim30-f32dg mo_aim_30     trust_f32dg_gpu 3e-4 float 0.06 1.65 82 0 OFFSET
r3-ref-lu03    v2_fs_t35_fl05 stock_fan_gpu 3e-4   double 0.03 1.65 82 0
r4-ref-fan70   v2_fs_t35_fl05 stock_fan_gpu 3e-4   double 0.06 1.155 57.4 0
r4-ref-fan130  v2_fs_t35_fl05 stock_fan_gpu 3e-4   double 0.06 2.145 106.6 0
r4-n10-fan70   m_n_10         stock_fan_gpu 3e-4   double 0.06 1.155 57.4 0
r4-n10-fan130  m_n_10         stock_fan_gpu 3e-4   double 0.06 2.145 106.6 0
r5-ref-sh125   v2_fs_t35_fl05 stock_fan_gpu 3e-4   double 0.06 1.65 82 0.125
r5-ref-sh250   v2_fs_t35_fl05 stock_fan_gpu 3e-4   double 0.06 1.65 82 0.25
r5b-ref-ey125  st_ref_ey125   stock_fan_gpu 3e-4   double 0.06 1.65 82 0
r5b-ref-ey250  st_ref_ey250   stock_fan_gpu 3e-4   double 0.06 1.65 82 0
r7-a15         st_px_a15      stock_fan_gpu 3e-4   double 0.06 1.65 82 0 OFFSET LOWTIP
r7-a17p5       st_px_a17p5    stock_fan_gpu 3e-4   double 0.06 1.65 82 0 OFFSET LOWTIP
r7-a20         st_px_a20      stock_fan_gpu 3e-4   double 0.06 1.65 82 0 OFFSET
r7-a22p5       st_px_a22p5    stock_fan_gpu 3e-4   double 0.06 1.65 82 0 OFFSET
'

if [ "${1:-}" = "--list" ]; then
  awk 'NF { print $1 }' <<<"$RUNS"
  exit 0
fi
[ $# -eq 1 ] || {
  echo "usage: $0 <run id> | --list" >&2
  exit 2
}
line=$(awk -v id="$1" '$1 == id' <<<"$RUNS")
[ -n "$line" ] || {
  echo "unknown run id $1 (tools/sim_trust/run.sh --list)" >&2
  exit 2
}
read -r id design case nu precision lattice_u qmax pmax shift extras <<<"$line"
extras=${extras:-}

[ -x "openlb_case/$case/${case%_gpu}" ] || {
  echo "no binary openlb_case/$case/${case%_gpu}: build it first (docs/single-duct/v1/SIM_TRUST_RUNS.md, Builds)" >&2
  exit 1
}

root=$SHARED_ROOT/v1-draft-horses/sim-trust/$id
mkdir -p "$root"
# the model cache (downloaded parts) and the base grids live in an artifact root: a fresh root has neither, and the build has no network
for cache in models base; do [ -e "$root/$cache" ] || cp -a "$SHARED_ROOT/$cache" "$root/$cache"; done

env_extra=()
[[ " $extras " == *" OFFSET "* ]] && env_extra+=(MIN_BOND_MM3=0 USE_CQ=1)
[[ " $extras " == *" LOWTIP "* ]] && env_extra+=(TIP_MIN_MM=-0.5)
options=(--artifact-root "$root" --platform gpu --phys-t "$PHYS_T" --cores "$CORES" --threads 2 --nu "$nu" --precision "$precision" --solver-time "$SOLVER_TIME")

echo "== $id: $design | case $case | nu $nu | $precision | LATTICE_U $lattice_u | fan $qmax L/s $pmax Pa | shift $shift mm | ${extras:-no extras} | root $root"
date -u +"prepare %FT%TZ"
env "${env_extra[@]}" python3 -I duct/pipeline.py prepare "$design" "${options[@]}"

run_dir=$(find "$root/d" -mindepth 3 -maxdepth 3 -type d -path "*/sim/cone12_f2_gpu_t060")
[ "$(wc -l <<<"$run_dir")" -eq 1 ] || {
  echo "expected one run directory under $root/d, found: $run_dir" >&2
  exit 1
}

if [ "$shift" != "0" ]; then # R5: move the grid origin (line 3 of geom_stl.txt, metres) by +shift mm on x, y and z; the STL stays, so the geometry moves against the cells
  python3 -I - "$run_dir/fluid/geom_stl.txt" "$shift" <<'EOF'
import sys
path, shift = sys.argv[1], float(sys.argv[2]) * 1e-3
lines = open(path).read().split("\n")
lines[2] = " ".join("%.9g" % (float(v) + shift) for v in lines[2].split())
open(path, "w").write("\n".join(lines))
print("grid origin moved by %g mm: %s" % (shift * 1e3, lines[2]))
EOF
fi

date -u +"solver %FT%TZ"
rm -rf "$run_dir/solver"
mkdir -p "$run_dir/solver/tmp"
env FAN_QMAX_LS="$qmax" FAN_PMAX_PA="$pmax" FAN_EXP=2 FAN_MODEL=2 LATTICE_U="$lattice_u" SOLVER_PRECISION="$precision" \
  MEM=2500m TIME="$SOLVER_TIME" CPUS="$CORES" \
  mise-tasks/gpu/run "$case" "$run_dir/solver" -- --GEOM_DIR "$run_dir/fluid" --MAX_PHYS_T "$PHYS_T" --PHYS_CHAR_VISCOSITY "$nu" || {
  echo "FAILED at solver: see $run_dir/solver/run.log" >&2
  tail -5 "$run_dir/solver/run.log" >&2 || true
  exit 1
}

date -u +"post %FT%TZ"
env "${env_extra[@]}" python3 -I duct/pipeline.py post "$design" "${options[@]}"
rm -f "$run_dir/solver/${case%_gpu}" # the copied binary (post removes only stock_fan and libolbcuda.so)
date -u +"done %FT%TZ"
echo "result: $run_dir/res.metrics_v2.json"
