#!/bin/bash
# usage: sim/run_height.sh <threads> <s1> [s2 ...]   runs stock_owner_s<s> at 0.5 mm, bed 0.3 mm under the tip, one after the other with the given thread count
cd "$(dirname "$0")/.."; export MPLCONFIGDIR=${TMPDIR:-/tmp}/mpl; export NUMBA_NUM_THREADS=$1; shift
for s in "$@"; do t=$(date +%s); NUMBA_NUM_THREADS=$NUMBA_NUM_THREADS sim/run_design.sh ${DESIGN_PREFIX:-stock_owner_s}$s 0.5 0.3 5000 0.010 && echo "s=$s done in $(( $(date +%s)-t )) s"; done
