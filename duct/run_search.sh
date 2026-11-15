#!/bin/bash
# Full search (option B: objectives net score, 8-sector uniformity, passage overhang under 30 degrees; cap 350 mm2), two workers on the 4 cores, scenario cone, 0.036 s screening (checked against 0.06 s: designs/split_duct_v0/reports/FIDELITY_CHECK.md).
# usage: duct/run_search.sh <total_trials> [chunk_minutes=100]      TOTAL counts ALL trials of the study (built, rejected and running ones); a chunk ends after chunk_minutes, run the script again to continue the same study (duct/out/search_v2.db).
# Start it as a Bash background task (never with a trailing &: those are reaped). Stop cleanly with `touch duct/out/STOP` (remove the file before the next chunk). Watch: duct/out/search_v2.log. Analyse: see issue #19 and designs/split_duct_v0/reports/FULL_SEARCH_V1.md.
cd "$(dirname "$0")/.." || exit 1
TOTAL=${1:?total trials}
CHUNK=${2:-100}
OPT=.pixi/envs/opt/bin/python
OUT=$(scripts/py -I duct/geom/paths.py root)
mkdir -p $OUT
rm -f $OUT/STOP
(
  SEARCH_WORKER=0 SCENARIO=cone PHYS_T=0.036 $OPT -I duct/search_v2.py full $TOTAL $CHUNK 0,1 2 >$OUT/search_worker0.out 2>&1
  echo "worker 0 done $(date +%H:%M)"
) &
(
  sleep 90
  SEARCH_WORKER=1 SCENARIO=cone PHYS_T=0.036 $OPT -I duct/search_v2.py full $TOTAL $CHUNK 2,3 2 >$OUT/search_worker1.out 2>&1
  echo "worker 1 done $(date +%H:%M)"
) &
wait
