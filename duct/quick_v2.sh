#!/bin/bash
# v2 loop for one duct design: build -> checks (self-check, fit/clearance, print-frame overhang) -> fluid STL for SCENARIO (flat | cone) -> OpenLB -> v2 metrics -> score.
# usage: duct/quick_v2.sh <name> [cores=0,1] [threads=2]    env: REUSE_GEOMETRY=1 (skip build/checks when duct/out/<name>_overhang.json and the summary exist: the search calls the loop twice per design), SCENARIO=flat|cone (default cone), CONE_TAG (default cone12; files are named by it) with CONE_SLOPE / CONE_TOP_R / BED_DROP (defaults 45 / 2.5 / 12; e.g. CONE_TAG=spire12 CONE_SLOPE=75 CONE_TOP_R=1.0), PHYS_T (default 0.036; 0.06 = settled), NO_SIM=1 (stop after the geometry checks and overhang numbers)
# params in duct/params/<name>.json (base_v2 or pro_like builder); results in duct/out/<name>_<scenario>_summary.txt and runs/..metrics_v2.json; everything heavy runs under bin/guard.
set -u; cd "$(dirname "$0")/.."; n=$1; C=${2:-0,1}; T=${3:-2}; SC=${SCENARIO:-cone}; G=/home/claude/workspace/bin/guard; HP=/home/claude/workspace/herome-analysis/.venv/bin/python; LP=.venv-lbm/bin/python
export MPLCONFIGDIR=${TMPDIR:-/tmp}/mpl; S=duct/out/${n}_${SC}_summary.txt; REUSE=""; [ -n "${REUSE_GEOMETRY:-}" ] && [ -f duct/out/${n}_overhang.json ] && [ -f $S ] && REUSE=1; [ -z "$REUSE" ] && : > $S; log() { echo "$*" | tee -a $S; }
step() { local what=$1; shift; "$@" > duct/out/${n}_${what}.log 2>&1 || { log "FAILED at $what (see duct/out/${n}_${what}.log): $(tail -n1 duct/out/${n}_${what}.log)"; exit 1; }; }
if [ -z "$REUSE" ]; then
CQ=duct/stock_like_cq.py; grep -q '"builder": "pro_like"' duct/params/$n.json && CQ=duct/pro_like_cq.py; grep -q '"builder": "base_v2"' duct/params/$n.json && CQ=duct/base_v2_cq.py
[ $CQ = duct/base_v2_cq.py ] && { step check $G -q --mem 2500 --time 300 --cpus $C --threads $T -- $HP -I duct/check_v2.py $n || exit 1; log "check: $(grep -a "^$n" duct/out/${n}_check.log | cut -c1-200)"; }
step cq   $G -q --mem 2500 --time 300 --cpus $C --threads $T -- $HP -I $CQ duct/params/$n.json
step bool $G -q --mem 2500 --time 300 --cpus $C --threads $T -- $LP -I duct/build_stock_like.py $n
log "build: $(grep -a 'duct:\|base+duct' duct/out/${n}_bool.log | tr '\n' ' ')"
step fit  env FIT_JSON=duct/out/${n}_fit.json DESIGN=stock_owner7_s0 BASE=duct/out/base_stock.stl $G -q --mem 2500 --time 300 --cpus $C --threads $T -- $LP -I duct/check_duct.py duct/out/$n.stl
log "fit: $(grep -a 'overlap' duct/out/${n}_fit.log | awk '$NF=="mm3" && $(NF-1)>0.5 {print $1, $(NF-1)}' | tr '\n' ';') | $(grep -a clearance duct/out/${n}_fit.log)"
grep -aq "TOO LOW" duct/out/${n}_fit.log && { log "STOPPED: duct lowest point is under 0.5 mm above the tip"; exit 1; }
if awk '/overlap/ && $NF=="mm3" && $(NF-1)>0.5 && $1!="base"' duct/out/${n}_fit.log | grep -q .; then log "STOPPED: clash with another part"; exit 1; fi
grep -aq "TOO CLOSE" duct/out/${n}_fit.log && { log "STOPPED: clearance to the heater block is below the 3.0 mm limit"; exit 1; }
step overhang $G -q --mem 2500 --time 300 --cpus $C --threads $T -- $LP -I duct/overhang_check.py $n --json duct/out/${n}_overhang.json
log "overhang: $(tail -n2 duct/out/${n}_overhang.log | head -n1)"
fi
[ -n "${NO_SIM:-}" ] && { log "sim: skipped (NO_SIM)"; exit 0; }
TAG=${CONE_TAG:-cone12}
if [ $SC = cone ]; then SUF=_$TAG; BASE=runs/stock_owner7_s0_${TAG}_0.5; OUTB=runs/duct_${n}_${TAG}_0.5; [ -f $BASE.npz ] || $LP -I openlb_case/stock_stl/make_cone_base.py stock_owner7_s0 ${BED_DROP:-12} ${CONE_SLOPE:-45} ${CONE_TOP_R:-2.5} $TAG > /dev/null
else SUF=""; BASE=runs/stock_owner7_s0_0.5_g0.3; OUTB=runs/duct_${n}_0.5_g0.3; fi
step fluid env SCENARIO=$SC DUCT_STL=$PWD/duct/out/${n}_print.stl $G -q --mem 3000 --time 900 --cpus $C --threads $T -- $LP -I openlb_case/stock_stl/build_fluid_stl.py openlb_case/stock_stl/run_duct_$n$SUF housing stock_owner7_s0
FV=$(grep -a "param_duct" duct/out/${n}_fluid.log | grep -o "volume [0-9]*" | grep -o "[0-9]*"); BV=$(grep -a "base+duct" duct/out/${n}_bool.log | grep -o "volume [0-9]*" | grep -o "[0-9]*")
if ! awk -v a="${FV:-0}" -v b="${BV:-1}" 'BEGIN{exit !(a>0.98*b && a<1.02*b)}'; then log "FAILED at fluid: the duct lost volume in the fluid-domain build (param_duct ${FV:-?} mm3 vs fused ${BV:-?} mm3)"; exit 1; fi
d=openlb_case/stock_fan/duct_$n$SUF; rm -rf $d; mkdir -p $d/tmp; cp openlb_case/stock_fan/stock_fan $d/
( cd $d && FAN_QMAX_LS=1.65 FAN_PMAX_PA=82 FAN_EXP=2 LATTICE_U=0.06 $G -q --mem 2500 --time 3600 --stall 600 --cpus $C --threads $T --status status.txt -- ./stock_fan --GEOM_DIR ../../stock_stl/run_duct_$n$SUF --MAX_PHYS_T ${PHYS_T:-0.036} --PHYS_CHAR_VISCOSITY 3e-4 > run.log 2>&1 ) || { log "FAILED at sim: $(cat $d/status.txt 2>/dev/null)"; exit 1; }
step post $G -q --mem 3000 --time 600 --cpus $C -- env SOLID_FROM_VTK=1 $HP -I openlb_case/stock/postprocess.py $d $BASE $OUTB
DM=duct/out/${n}_print_mesh.npz; [ -f $DM ] && DMA="--duct-mesh $DM" || DMA=""
DID=$($LP -I -c "import sys,json; sys.path.insert(0,'duct'); from geom import spec; print(spec.design_id(json.load(open('duct/params/$n.json'))))")
step post3 $G -q --mem 3000 --time 600 --cpus $C -- $LP -I sim/post_v2.py $OUTB --fan $d/fan_state.txt --design-id $DID $DMA
grep -a "INVALID RESULT" duct/out/${n}_post3.log | while read -r l; do log "$l"; done
log "metrics: $(head -n1 duct/out/${n}_post3.log | cut -c1-300)"
$LP -I duct/score_v2.py $n $SC | tee -a $S
$LP -I duct/manifest.py $n $SC | tee -a $S
