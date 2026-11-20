#!/bin/bash
# LEGACY: old loop for pro_like designs (no invariants, no design ids); use duct/quick_v2.sh. See duct/LEGACY.md.
# STOCK-STYLE variant of quick.sh (duct/stock_like_cq.py + build_stock_like.py, stock design pose, stock baselines).
# Quick-and-dirty loop for one duct design: build -> watertight base+duct -> Orca sweep -> fluid STL -> short OpenLB run (0.036 s) -> metrics.
# usage: duct/quick.sh <name> [cores=0,1] [threads=2]    (params in duct/params/<name>.json; everything runs under scripts/guard; results in duct/out/<name>_summary.txt)
set -u
cd "$(dirname "$0")/.." || exit 1
MOUNT_BASE=$(scripts/py -I sim/mount_base.py ensure) || exit 1 # the fan mount's base: fetched, cut and cached once (sim/mount_base.py)
OUT=$(scripts/py -I duct/geom/paths.py root)
mkdir -p $OUT
n=$1
C=${2:-0,1}
T=${3:-2}
export MPLCONFIGDIR=${TMPDIR:-/tmp}/mpl
S=$OUT/${n}_summary.txt
: >$S
log() { echo "$*" | tee -a $S; }
step() {
  local what=$1
  shift
  "$@" >$OUT/${n}_${what}.log 2>&1 || {
    log "FAILED at $what (see $OUT/${n}_${what}.log): $(tail -n1 $OUT/${n}_${what}.log)"
    exit 1
  }
}
CQ=duct/stock_like_cq.py
grep -q '"builder": "pro_like"' duct/params/$n.json && CQ=duct/pro_like_cq.py
grep -q '"builder": "base_v2"' duct/params/$n.json && CQ=duct/base_v2_cq.py
step cq env PY_MEM=2500m PY_TIME=300 PY_CPUS=$C PY_THREADS=$T scripts/py -I $CQ duct/params/$n.json
step bool env PY_MEM=2500m PY_TIME=300 PY_CPUS=$C PY_THREADS=$T scripts/py -I duct/build_stock_like.py $n
log "build: $(grep -a 'duct:\|base+duct' $OUT/${n}_bool.log | tr '\n' ' ')"
step fit env DESIGN=stock_owner7_s0 BASE=$MOUNT_BASE env PY_MEM=2500m PY_TIME=300 PY_CPUS=$C PY_THREADS=$T scripts/py -I duct/check_duct.py $OUT/$n.stl
log "fit: $(grep -a 'overlap' $OUT/${n}_fit.log | awk '$NF=="mm3" && $(NF-1)>0.5 {print $1, $(NF-1)}' | tr '\n' ';') (overlaps >0.5 mm3 listed; base overlap is the intended fuse) | $(grep -a clearance $OUT/${n}_fit.log)"
grep -aq "TOO LOW" $OUT/${n}_fit.log && {
  log "STOPPED: duct lowest point is under 0.5 mm above the tip (would hit prints): $(grep -a 'lowest point' $OUT/${n}_fit.log)"
  exit 1
}
if awk '/overlap/ && $NF=="mm3" && $(NF-1)>0.5 && $1!="base"' $OUT/${n}_fit.log | grep -q .; then
  log "STOPPED: clash with another part: $(awk '/overlap/ && $NF=="mm3" && $(NF-1)>0.5 && $1!="base"' $OUT/${n}_fit.log | tr '\n' ';')"
  exit 1
fi
grep -aq "TOO CLOSE" $OUT/${n}_fit.log && {
  log "STOPPED: clearance to the heater block is below the 3.0 mm limit"
  exit 1
}
if [ -z "${NO_SLICE:-}" ]; then
  step slice env PY_MEM=3000m PY_TIME=600 PY_CPUS=$C PY_THREADS=$T scripts/py -I orca/orient_sweep.py duct_$n $OUT/${n}_print.stl
  log "slice (best orientation): $(grep -a -A1 'ranked by' $OUT/${n}_slice.log | tail -n1 | xargs) ; baselines: stock mount 8523 mm3 support (60%), 1h22m, 18.5 g"
else log "slice: skipped (NO_SLICE)"; fi
step fluid env DUCT_STL=$OUT/${n}_print.stl env PY_MEM=3000m PY_TIME=900 PY_CPUS=$C PY_THREADS=$T scripts/py -I openlb_case/stock_stl/build_fluid_stl.py openlb_case/stock_stl/run_duct_$n housing stock_owner7_s0
d=openlb_case/stock_fan/duct_$n
rm -rf $d
mkdir -p $d/tmp
cp openlb_case/stock_fan/stock_fan $d/
FAN_QMAX_LS=1.65 FAN_PMAX_PA=82 FAN_EXP=2 LATTICE_U=0.06 MEM=2500m TIME=1800 CPUS=$C THREADS=$T mise-tasks/cpu/run stock_fan $d -- --GEOM_DIR ../../stock_stl/run_duct_$n --MAX_PHYS_T ${PHYS_T:-0.036} --PHYS_CHAR_VISCOSITY 3e-4 || {
  log "FAILED at sim: $(cat $d/status.txt 2>/dev/null)"
  exit 1
}
b=duct_${n}_0.5_g0.3
step post env PY_MEM=3000m PY_TIME=600 PY_CPUS=$C env SOLID_FROM_VTK=1 scripts/py -I openlb_case/stock/postprocess.py $d runs/stock_owner7_s0_0.5_g0.3 runs/$b
step post2 env PY_MEM=3000m PY_TIME=600 PY_CPUS=$C scripts/py -I sim/post.py runs/$b
scripts/py -I - >>$S <<PY
import json
m=json.load(open("runs/$b.metrics.json")); z=m["nozzles"][0]; q=open("$d/fan_state.txt").read().split("\n"); q=[x for x in q if x.strip()][-1].split()
print("sim: Q %.2f L/s @ %.0f Pa | ring %.2f tip8 %.2f probe %.2f | +X %.2f +Y %.2f -X %.2f -Y %.2f   (stock mount: Q 0.68 @ 68 Pa | ring 1.84 tip8 2.06 probe 2.22; BB Dual slot 3: Q 1.11 @ 45 Pa | ring 2.60 tip8 1.64 probe 2.33)"%(float(q[0]),float(q[1]),z["ring"],z["tip8"],m["probe_box"]["mean_speed_ms"],z["+X"],z["+Y"],z["-X"],z["-Y"]))
PY
cat $S
