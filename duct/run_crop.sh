#!/bin/bash
# Cropped simulation of one design (window of the domain, blower replaced by the inlet profile of a full run): see duct/geom/crop.py and openlb_case/stock_crop.
# usage: duct/run_crop.sh <name> <flat|cone> <window tag> [cores=0,1,2,3] [threads=4]     env: DX (grid spacing mm, default 0.5), PHYS_T (default 0.06), NU, SOLVER_MEM ...
# Windows (nozzle frame mm 'x0,x1,y0,y1,z0,z1', after the cut at the blower outlet): w0 -58,20,-39,64,-14,38 (the whole box, only the cut: isolates the effect of the inlet plane) | w1 -44,20,-39,46,-14,26 (48 % of the full grid's fluid cells) | w2 -44,14,-30,46,-13,24 (36 %) | w3 -42,12,-26,46,-13,22 (30 %)
# FULL_DX (default 0.5): grid spacing of the full run that provides the inlet profile (a finer run gives a finer profile). The inlet profile and flow come from the FULL run of the same design and scenario at the same PHYS_T (it must exist: duct/run_shortlist.sh or quick_v2.sh). Results: <design dir>/sim/<scenario>[_d<DX>]_c<tag>[_i<FULL_DX>]_<fidelity>/ (_i only when FULL_DX is not 0.5). Compare with the full run: python -I duct/compare_crop.py <name> <scenario> <tag>
cd "$(dirname "$0")/.."; n=${1:?name}; sc=${2:?flat|cone}; tag=${3:?window tag w1|w2|w3}; C=${4:-0,1,2,3}; T=${5:-4}; PT=${PHYS_T:-0.06}
case $tag in w0) W="-58,20,-39,64,-14,38";; wz) W="-58,20,-39,64,-14,26";; wx) W="-44,20,-39,64,-14,38";; wy) W="-58,20,-30,64,-14,38";; wb) W="-58,20,-39,46,-14,38";; wxyz) W="-44,20,-30,56,-14,30";; w1) W="-44,20,-39,46,-14,26";; w2) W="-44,14,-30,46,-13,24";; w3) W="-42,12,-26,46,-13,22";; *) echo "unknown window tag $tag"; exit 1;; esac
export FULL_DX=${FULL_DX:-0.5}   # recorded in the metrics and, when it is not 0.5, in the run directory name (_i<dx>)
FULL=$(env -u CROP_TAG DX=$FULL_DX SCENARIO=$sc PHYS_T=$PT .venv-lbm/bin/python -I -c "import sys; sys.path.insert(0,'duct'); from geom import paths as P; print(P.run_base('$n', '$sc', $PT))") || exit 1
[ -f $FULL.json ] || { echo "no full 0.5 mm run of $n ($sc, $PT s) at $FULL"; exit 1; }
export INLET_FULL=1 INLET_SHIFT=${INLET_SHIFT:--1.3}   # the inlet plane: 1.3 mm downstream of the actuator slab, where the full run has its undisturbed pressure (61 Pa; mid-slab it is 25 Pa, upstream about -5)
[ -n "${CLOSE_YMAX:-}" ] && export CLOSE_YMAX || unset CLOSE_YMAX                                       # CLOSE_YMAX=1 closes the window's back face (the solver tests only whether the variable exists)
export CUT_OFFSET=${CUT_OFFSET:-0.8} INLET_PAD=${INLET_PAD:-0.6}   # the cut wall lies 0.8 mm upstream of the slab and the 0.6 mm in between are inlet cells too: every slab cell exists (a node within a fraction of a cell of the cut wall is classed solid by the STL test)
export CROP=$W CROP_TAG=$tag CROP_FROM=$FULL SCENARIO=$sc PHYS_T=$PT REUSE_GEOMETRY=1 BUILD_MEM=${BUILD_MEM:-4000} SOLVER_MEM=${SOLVER_MEM:-4000} SOLVER_STALL=${SOLVER_STALL:-3600} POST_MEM=${POST_MEM:-4000}
exec duct/quick_v2.sh $n $C $T
