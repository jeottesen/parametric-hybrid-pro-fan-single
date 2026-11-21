#!/bin/bash
# v2 loop for one base_v2 duct design: spec + checks -> mesh (direct mesher, no CadQuery) -> boolean + invariants -> fit/clearance -> print-frame overhang -> fluid STL for SCENARIO (flat | cone) -> OpenLB -> v2 metrics -> score -> manifest.
# usage: duct/quick_v2.sh <name> [cores=0,1] [threads=2]    env: NO_SIM=1 (stop after the geometry stages), STOP_BEFORE_SOLVER=1 (also build the fluid domain and run the duct-volume guard, then stop: everything except the solver), REUSE_GEOMETRY=1 (skip the geometry stages when the design directory already has overhang.json and the summary: the search calls the loop twice per design),
#   SCENARIO=flat|cone (default cone), CONE_TAG (default cone12; names the cone files) with CONE_SLOPE / CONE_TOP_R / BED_DROP (defaults 45 / 2.5 / 12; e.g. CONE_TAG=spire12 CONE_SLOPE=75 CONE_TOP_R=1.0), PHYS_T (default 0.036; 0.06 = settled), USE_CQ=1 (build the shells with CadQuery instead of the direct mesher; always for smooth_loft designs).
# Every artifact of the design is in duct/out/d/<design id>/ (duct/geom/paths.py): changing the spec makes a new directory. Params in duct/params/<name>.json (builder base_v2; the frozen pro_like designs use duct/quick_stock.sh). Heavy steps run under bin/guard.
set -u
cd "$(dirname "$0")/.." || exit 1
MOUNT_BASE=$(scripts/py -I sim/mount_base.py ensure) || exit 1 # the fan mount's base: fetched, cut and cached once (sim/mount_base.py)
n=$1
C=${2:-0,1}
T=${3:-2}
SC=${SCENARIO:-cone}
export MPLCONFIGDIR=${TMPDIR:-/tmp}/mpl
grep -q '"builder": "base_v2"' duct/params/$n.json || {
  echo "quick_v2.sh handles builder base_v2 only (use duct/quick_stock.sh for the frozen pro_like designs)"
  exit 1
}
# a spec that asks for its exit distance to be solved (exit.place) gets it fixed first: the design id must include it (duct/place_exit.py)
PY_MEM=2500m PY_TIME=300 scripts/py -I duct/place_exit.py $n || {
  echo "FAILED at place: see above"
  exit 1
}
D=$(scripts/py -I duct/geom/paths.py $n) || {
  echo "spec error for $n: $(scripts/py -I -c "import sys; sys.path.insert(0,'duct'); from geom import spec; spec.load_spec('duct/params/$n.json')" 2>&1 | tail -n1)"
  exit 1
}
S=$D/summary_${SC}.txt
REUSE=""
[ -n "${REUSE_GEOMETRY:-}" ] && [ -f $D/overhang.json ] && [ -f $S ] && REUSE=1
[ -z "$REUSE" ] && : >$S
log() { echo "$*" | tee -a $S; }
L=$D
step() {
  local what=$1
  shift
  "$@" >$L/${what}.log 2>&1 || {
    log "FAILED at $what (see $L/${what}.log): $(tail -n1 $L/${what}.log)"
    exit 1
  }
}
if [ -n "${GPU:-}" ]; then SOLVER_PLATFORM=gpu; else SOLVER_PLATFORM=cpu; fi
SOLVER_PRECISION=${SOLVER_PRECISION:-double}
export STAGE_DIR=$D FAN_MODEL=${FAN_MODEL:-2} SOLVER_PLATFORM SOLVER_PRECISION # fan model (sim/designs.py): 2 = the slab over the whole spout section; 1 = the 27 x 18 mm rectangle of every result before 2026-11-10
# the fit verdict is the "violations" list duct/check_duct.py writes into fit.json (limits live there), not a search of its printed text
fitstop() {
  local v
  v=$(scripts/py -I -c "import json,sys; print(' '.join(json.load(open(sys.argv[1]))['violations']))" $1) || {
    log "FAILED at fit: no verdict in $1"
    return 1
  }
  case " $v " in *" LOW "*)
    log "STOPPED: $2duct lowest point is under the tip-clearance limit (duct/geom/limits.py)"
    return 1
    ;;
  esac
  case " $v " in *" CLASH"*)
    log "STOPPED: $2clash with another part ($v)"
    return 1
    ;;
  esac
  case " $v " in *" CLEARANCE "*)
    log "STOPPED: $2clearance to the heater block is below the 3.0 mm limit"
    return 1
    ;;
  esac
  return 0
}
if [ -z "$REUSE" ]; then
  step check env PY_MEM=2500m PY_TIME=300 PY_CPUS=$C PY_THREADS=$T scripts/py -I duct/check_v2.py $n || exit 1
  log "check: $(grep -a "^$n" $D/check.log | cut -c1-260)"
  if [ -n "${USE_CQ:-}" ] || grep -q '"smooth_loft": true' duct/params/$n.json; then
    step mesh env PY_MEM=2500m PY_TIME=300 PY_CPUS=$C PY_THREADS=$T scripts/py -I duct/base_v2_cq.py duct/params/$n.json
  else step mesh env PY_MEM=2500m PY_TIME=300 PY_CPUS=$C PY_THREADS=$T scripts/py -I duct/mesh_build.py $n; fi
  step bool env PY_MEM=2500m PY_TIME=300 PY_CPUS=$C PY_THREADS=$T scripts/py -I duct/build_stock_like.py $n --dir $D
  log "build: $(grep -a 'duct:\|base+duct' $D/bool.log | tr '\n' ' ')"
  step fit env FIT_JSON=$D/fit.json DESIGN=stock_owner7_s0 BASE=$MOUNT_BASE env PY_MEM=2500m PY_TIME=300 PY_CPUS=$C PY_THREADS=$T scripts/py -I duct/check_duct.py $D/duct.stl
  log "fit: $(grep -a 'overlap' $D/fit.log | awk '$NF=="mm3" && $(NF-1)>0.5 {print $1, $(NF-1)}' | tr '\n' ';') | $(grep -a clearance $D/fit.log)"
  fitstop $D/fit.json "" || exit 1
  step overhang env PY_MEM=2500m PY_TIME=300 PY_CPUS=$C PY_THREADS=$T scripts/py -I duct/overhang_check.py $n --print $D/print.stl --air $D/parts/air.stl --json $D/overhang.json
  log "overhang: $(tail -n2 $D/overhang.log | head -n1)"
fi
[ -n "${NO_SIM:-}" ] && {
  log "sim: skipped (NO_SIM)"
  exit 0
}
TAG=${CONE_TAG:-cone12}
PT=${PHYS_T:-0.036}
DXT=${DX:-0.5}
export DX=$DXT # DX: grid spacing in mm (default 0.5; a finer one needs its base grid from sim/build_scene.py <design> <DX> 0.3 and, for the memory, SOLVER_MEM / POST_MEM / SOLVER_TIME / NU)
SLOT=${SLOT_MM:-0}
DES=stock_owner7_s$SLOT
SHIFT=$(awk -v s=$SLOT 'BEGIN{printf "0,%.5f,%.5f", s*0.42262, s*0.90631}') # SLOT_MM: mount height, travel along the clamp slots (0 = lowest = stock); mount, fan and duct move together
# required inputs: the base grids (in the artifact root, not in git) are rebuilt from data/ in seconds; a missing one is built here, and a failure stops the run (it used to be swallowed)
BASEDIR=$(scripts/py -I duct/geom/paths.py base) || exit 1
STOCKBASE=$BASEDIR/${DES}_${DXT}_g0.3
[ -f $STOCKBASE.npz ] || scripts/py -I sim/build_scene.py $DES $DXT 0.3 >$D/inputs.log 2>&1 || {
  log "FAILED at inputs: the stock base grid $STOCKBASE could not be built (see $D/inputs.log)"
  exit 1
}
if [ $SC = cone ]; then
  BASE=$BASEDIR/${DES}_${TAG}_${DXT}
  [ -f $BASE.npz ] || scripts/py -I openlb_case/stock_stl/make_cone_base.py $DES ${BED_DROP:-12} ${CONE_SLOPE:-45} ${CONE_TOP_R:-2.5} $TAG >$D/inputs.log 2>&1 || {
    log "FAILED at inputs: the cone base $BASE could not be built (see $D/inputs.log)"
    exit 1
  }
else BASE=$STOCKBASE; fi
R=$(scripts/py -I duct/geom/paths.py $n run $SC) || exit 1
L=$R
OUTB=$R/res
mkdir -p $R
BIN=stock_fan
if [ -n "${CROP:-}" ]; then # CROP=x0,x1,y0,y1,z0,z1 (nozzle frame mm) + CROP_TAG + CROP_FROM (the res prefix of a full run of the same design and scenario): simulate only the window, inlet profile from that run (duct/geom/crop.py, openlb_case/stock_crop)
  BIN=stock_crop
  scripts/py -I duct/crop_base.py $BASE "$CROP" $R/base_crop >$R/crop_base.log 2>&1 || {
    log "FAILED at crop_base (see $R/crop_base.log)"
    exit 1
  }
  BASE=$R/base_crop
fi                          # the run directory duct/out/d/<id>/sim/<scenario>_<fidelity>/ (absolute path): grid, metrics, logs; fluid/ and solver/ in it are scratch
if [ "$SLOT" != "0" ]; then # fit and clearance at this mount height (the geometry stages above checked slot 0)
  step fitslot env FIT_JSON=$R/fit.json STAGE_DIR=$R DESIGN=$DES BASE=$MOUNT_BASE env PY_MEM=2500m PY_TIME=300 PY_CPUS=$C PY_THREADS=$T scripts/py -I duct/check_duct.py $D/duct.stl
  log "fit at slot $SLOT mm: $(grep -a clearance $R/fitslot.log)"
  fitstop $R/fit.json "at slot $SLOT mm: " || exit 1
fi
step fluid env SCENARIO=$SC DUCT_STL=$D/print.stl env PY_MEM=${BUILD_MEM:-3000}m PY_TIME=900 PY_CPUS=$C PY_THREADS=$T scripts/py -I openlb_case/stock_stl/build_fluid_stl.py $R/fluid housing $DES
FV=$(grep -a "param_duct" $R/fluid.log | grep -o "volume [0-9]*" | grep -o "[0-9]*")
BV=$(grep -a "base+duct" $D/bool.log | grep -o "volume [0-9]*" | grep -o "[0-9]*")
if ! awk -v a="${FV:-0}" -v b="${BV:-1}" 'BEGIN{exit !(a>0.98*b && a<1.02*b)}'; then
  log "FAILED at fluid: the duct lost volume in the fluid-domain build (param_duct ${FV:-?} mm3 vs fused ${BV:-?} mm3)"
  exit 1
fi
if [ -n "${CROP:-}" ]; then
  scripts/py -I duct/crop_profile.py ${CROP_FROM:?CROP_FROM: res prefix of a full run of this design} "$(dirname "${CROP_FROM}")"/solver/fan_state.txt $R/fluid/inlet_profile.txt >$R/profile.log 2>&1 || {
    log "FAILED at the inlet profile (see $R/profile.log)"
    exit 1
  }
  log "crop $CROP: $(tail -n1 $R/profile.log)"
fi
[ -n "${STOP_BEFORE_SOLVER:-}" ] && {
  log "solver: skipped (STOP_BEFORE_SOLVER); fluid domain built, duct volume in it matches ($FV vs $BV mm3)"
  exit 0
}
why=$(scripts/py -I duct/geom/paths.py same-run $R ${NU:-3e-4} "${CROP:+${FULL_DX:-0.5}}") || {
  log "FAILED at sim: $why (a different viscosity or inlet needs its own run directory; FORCE_RERUN=1 replaces the stored result)"
  [ -n "${FORCE_RERUN:-}" ] || exit 1
}
for f in $R/res.metrics_v2*.json; do [ -f "$f" ] && mv "$f" "$R/prev.$(basename $f)"; done # a failed re-run must not leave the previous run's metrics where the score reads them (they are kept, renamed)
d=$R/solver
rm -rf $d
mkdir -p $d/tmp
[ -n "${GPU:-}" ] || cp openlb_case/$BIN/$BIN $d/
if [ -n "${GPU:-}" ]; then # GPU=1: the same case on the GPU (openlb_case/gpu/README.md); host memory limit SOLVER_MEM MB, one GPU job at a time
  FAN_QMAX_LS=1.65 FAN_PMAX_PA=82 FAN_EXP=2 LATTICE_U=${LATTICE_U:-0.06} MEM=${SOLVER_MEM:-2500}m TIME=${SOLVER_TIME:-3600} CPUS=$C mise-tasks/gpu/run ${BIN}_gpu $d -- --GEOM_DIR $R/fluid --MAX_PHYS_T $PT --PHYS_CHAR_VISCOSITY ${NU:-3e-4} || {
    log "FAILED at GPU sim: see $d/run.log"
    exit 1
  }
else
  FAN_QMAX_LS=1.65 FAN_PMAX_PA=82 FAN_EXP=2 LATTICE_U=${LATTICE_U:-0.06} MEM=${SOLVER_MEM:-2500}m TIME=${SOLVER_TIME:-3600} CPUS=$C THREADS=$T mise-tasks/cpu/run $BIN $d -- --GEOM_DIR $R/fluid --MAX_PHYS_T $PT --PHYS_CHAR_VISCOSITY ${NU:-3e-4} || {
    log "FAILED at sim: $(cat $d/status.txt 2>/dev/null)"
    exit 1
  }
fi
step post env PY_MEM=${POST_MEM:-3000}m PY_TIME=${POST_TIME:-600} PY_CPUS=$C env SOLID_FROM_VTK=1 scripts/py -I openlb_case/stock/postprocess.py $d $BASE $OUTB
DID=$(basename $D)
step post3 env PY_MEM=${POST_MEM:-3000}m PY_TIME=${POST_TIME:-600} PY_CPUS=$C scripts/py -I sim/post_v2.py $OUTB --fan $d/fan_state.txt --design-id $DID --duct-mesh $D/duct_mesh.npz --air-mesh $D/parts/air_mesh.npz --spec $D/spec.json --nu ${NU:-3e-4} --fan-model $FAN_MODEL --platform $SOLVER_PLATFORM --precision $SOLVER_PRECISION ${FULL_DX:+--inlet-dx $FULL_DX} --shift $SHIFT
grep -a "INVALID RESULT" $R/post3.log | while read -r l; do log "$l"; done
log "metrics: $(head -n1 $R/post3.log | cut -c1-300)"
scripts/py -I duct/score_v2.py $n $SC | tee -a $S
scripts/py -I duct/manifest.py $n $SC | tee -a $S
# scratch (this run's fluid-domain STLs, solver VTK dumps, by explicit path) is deleted once the metrics exist; KEEP_SCRATCH=1 keeps it. The grid (res_res.npz) stays: pictures are drawn from it.
scripts/py -I duct/geom/paths.py run-json $n $SC >/dev/null
[ -f $R/res.metrics_v2.json ] && [ -z "${KEEP_SCRATCH:-}" ] && rm -rf $R/fluid $R/solver/tmp $R/solver/stock_fan $R/solver/stock_crop $R/solver/libolbcuda.so && scripts/py -I duct/geom/paths.py run-json $n $SC >/dev/null
exit 0
