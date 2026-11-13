#!/bin/bash
# Does the mount height (slot travel) matter for a design? Simulates it at several slot positions, flat and cone, at one fidelity.
# usage: duct/run_slot_check.sh <PHYS_T> <name> <slot_mm> [<slot_mm> ...]     slots with a base grid in runs/: 0 2 4 6 (stock_owner7_s<k>); compare with duct/score_v2.py (SLOT_MM=<k> duct/score_v2.py <name> cone)
# Start it as a background task (steps run under scripts/guard). Slot 0 is the lowest (stock) position every other result in the repo uses.
cd "$(dirname "$0")/.." || exit 1
PT=${1:?PHYS_T}
n=${2:?name}
shift 2
for s in "$@"; do
  SLOT_MM=$s duct/run_shortlist.sh $PT $n
  echo "slot $s done $(date +%H:%M)"
done
