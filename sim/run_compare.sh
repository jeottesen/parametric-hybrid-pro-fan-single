#!/bin/bash
# quick compare, corrected inlet: Hybrid (right V6) with the fan seated on the ear holes vs snug (outlet flush, clipping), and the Pro stock bracket. 0.5 mm, bed 0.3 mm under the tip.
cd "$(dirname "$0")/.."; export MPLCONFIGDIR=${TMPDIR:-/tmp}/mpl
for d in hybrid_1v6_right_seat hybrid_1v6_right_snug pro_stock; do s=$(date +%s); sim/run_design.sh $d 0.5 0.3 5000 0.010 && echo "$d done in $(( $(date +%s)-s )) s"; done; echo ALL DONE
