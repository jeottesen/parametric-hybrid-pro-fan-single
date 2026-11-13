#!/bin/bash
# Simulate a shortlist of designs on the flat bed (cores 2,3) and the cone (cores 0,1) side by side, at one fidelity.
# usage: duct/run_shortlist.sh <PHYS_T> <name> [<name> ...]     env: SLOT_MM (mount height, default 0), QUICK (pipeline script, default duct/quick_v2.sh)
# Results land in the design directories (duct/out/d/<id>/sim/); compare with duct/score_v2.py <name> flat|cone. Start it as a background task (steps run under scripts/guard); two solver jobs at once is the machine's limit.
cd "$(dirname "$0")/.." || exit 1
PT=${1:?PHYS_T}
shift
Q=${QUICK:-duct/quick_v2.sh}
(for n in "$@"; do
  SCENARIO=cone PHYS_T=$PT $Q $n 0,1 2 >/dev/null 2>&1
  echo "cone $n exit $? $(date +%H:%M)"
done) &
(
  sleep 60
  for n in "$@"; do
    SCENARIO=flat PHYS_T=$PT $Q $n 2,3 2 >/dev/null 2>&1
    echo "flat $n exit $? $(date +%H:%M)"
  done
) &
wait
