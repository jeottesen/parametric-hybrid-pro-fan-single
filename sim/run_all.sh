#!/bin/bash
# all designs at 0.5 mm, bed 0.3 mm under the tip
cd "$(dirname "$0")/.."; export MPLCONFIGDIR=${TMPDIR:-/tmp}/mpl
for d in hybrid_1v6_right hybrid_1v6_left hybrid_2v6 pro_stock; do
  s=$(date +%s); sim/run_design.sh $d 0.5 0.3 5000 0.010 && echo "$d done in $(( $(date +%s)-s )) s"
done
echo ALL DONE
