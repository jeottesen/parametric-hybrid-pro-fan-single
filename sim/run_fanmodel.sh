#!/bin/bash
# solid fan block vs the owner's hollow blower on the stock Hybrid mount (file fan pose), 0.5 mm, bed 0.3 mm under the tip
cd "$(dirname "$0")/.."; export MPLCONFIGDIR=${TMPDIR:-/tmp}/mpl
for d in hybrid_1v6_right_file hybrid_1v6_right_file_owner; do s=$(date +%s); sim/run_design.sh $d 0.5 0.3 5000 0.010 && echo "$d done in $(( $(date +%s)-s )) s"; done; echo ALL DONE
