#!/bin/bash
cd "$(dirname "$0")/.."; export MPLCONFIGDIR=${TMPDIR:-/tmp}/mpl
for j in "hybrid_1v6_right_seat 0.3" "hybrid_1v6_left_seat 0.3" "hybrid_2v6_seat 0.3" "hybrid_1v6_right_seat 3.0"; do set -- $j; sim/run_design.sh $1 0.5 $2 5000 0.010 && echo "$1 gap $2 done"; done; echo ALL DONE
