#!/bin/bash
# LEGACY: old loop for pro_like designs (no invariants, no design ids); use duct/quick_v2.sh. See duct/LEGACY.md.
# Quick-and-dirty loop for one duct design: build -> watertight base+duct -> Orca sweep -> fluid STL -> short OpenLB run (0.036 s) -> metrics.
# usage: duct/quick.sh <name> [cores=0,1] [threads=2]    (params in duct/params/<name>.json; everything runs under bin/guard; results in duct/out/<name>_summary.txt)
set -u; cd "$(dirname "$0")/.."; n=$1; C=${2:-0,1}; T=${3:-2}; G=/home/claude/workspace/bin/guard; HP=/home/claude/workspace/herome-analysis/.venv/bin/python; LP=.venv-lbm/bin/python
export MPLCONFIGDIR=${TMPDIR:-/tmp}/mpl; S=duct/out/${n}_summary.txt; : > $S; log() { echo "$*" | tee -a $S; }
step() { local what=$1; shift; "$@" > duct/out/${n}_${what}.log 2>&1 || { log "FAILED at $what (see duct/out/${n}_${what}.log): $(tail -n1 duct/out/${n}_${what}.log)"; exit 1; }; }
step cq   $G -q --mem 2500 --time 300 --cpus $C --threads $T -- $HP -I duct/duct_cq.py duct/params/$n.json
step bool $G -q --mem 2500 --time 300 --cpus $C --threads $T -- $LP -I duct/build_duct.py $n
log "build: $(grep -a 'duct:\|base+duct' duct/out/${n}_bool.log | tr '\n' ' ')"
step fit  $G -q --mem 2500 --time 300 --cpus $C --threads $T -- $LP -I duct/check_duct.py duct/out/$n.stl
log "fit: $(grep -a 'overlap' duct/out/${n}_fit.log | awk '$NF=="mm3" && $(NF-1)>0.5 {print $1, $(NF-1)}' | tr '\n' ';') (overlaps >0.5 mm3 listed; none = clear)"
step slice $G -q --mem 3000 --time 600 --cpus $C --threads $T -- $HP -I orca/orient_sweep.py duct_$n duct/out/${n}_print.stl
log "slice (best orientation): $(grep -a -A1 'ranked by' duct/out/${n}_slice.log | tail -n1 | xargs) ; baselines: BB Dual 10296 mm3 support, 1h38m, 21.0 g"
step fluid env DUCT_STL=$PWD/duct/out/${n}_print.stl $G -q --mem 3000 --time 900 --cpus $C --threads $T -- $LP -I openlb_case/stock_stl/build_fluid_stl.py openlb_case/stock_stl/run_duct_$n housing bbdual_owner7_s3
d=openlb_case/stock_fan/duct_$n; rm -rf $d; mkdir -p $d/tmp; cp openlb_case/stock_fan/stock_fan $d/
( cd $d && FAN_QMAX_LS=1.65 FAN_PMAX_PA=82 FAN_EXP=2 LATTICE_U=0.06 $G -q --mem 2500 --time 1800 --stall 600 --cpus $C --threads $T --status status.txt -- ./stock_fan --GEOM_DIR ../../stock_stl/run_duct_$n --MAX_PHYS_T 0.036 --PHYS_CHAR_VISCOSITY 3e-4 > run.log 2>&1 ) || { log "FAILED at sim: $(cat $d/status.txt 2>/dev/null)"; exit 1; }
b=duct_${n}_0.5_g0.3
step post $G -q --mem 3000 --time 600 --cpus $C -- env SOLID_FROM_VTK=1 $HP -I openlb_case/stock/postprocess.py $d runs/bbdual_owner7_s3_0.5_g0.3 runs/$b
step post2 $G -q --mem 3000 --time 600 --cpus $C -- $HP -I sim/post.py runs/$b
$HP -I - >> $S <<PY
import json
m=json.load(open("runs/$b.metrics.json")); z=m["nozzles"][0]; q=open("$d/fan_state.txt").read().split("\n"); q=[x for x in q if x.strip()][-1].split()
print("sim: Q %.2f L/s @ %.0f Pa | ring %.2f tip8 %.2f probe %.2f | +X %.2f +Y %.2f -X %.2f -Y %.2f   (BB Dual slot 3: Q 1.11 @ 45 Pa | ring 2.60 tip8 1.64 probe 2.33)"%(float(q[0]),float(q[1]),z["ring"],z["tip8"],m["probe_box"]["mean_speed_ms"],z["+X"],z["+Y"],z["-X"],z["-Y"]))
PY
cat $S
