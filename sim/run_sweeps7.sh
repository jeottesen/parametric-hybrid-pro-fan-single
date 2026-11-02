#!/bin/bash
# corrected fan pose (back face on the clamp ledge, +7.0 mm): BB Dual shroud then stock mount, slot travel 0/2/4/6, four runs at a time with 2 threads each
cd "$(dirname "$0")/.."
for prefix in bbdual_owner7_s stock_owner7_s; do
  for s in 0 2 4 6; do DESIGN_PREFIX=$prefix sim/run_height.sh 2 $s & done; wait; echo "$prefix sweep done"
done; echo ALL DONE
