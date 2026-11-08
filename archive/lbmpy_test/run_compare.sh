#!/bin/bash
# aneurysm3d STL example: lbmpy then OpenLB, both 12000 steps (0.5 s physical), 4 threads, one after the other
cd "$(dirname "$0")/.."; export OMP_NUM_THREADS=4 MPLCONFIGDIR=${TMPDIR:-/tmp}/mpl
echo "== lbmpy (cumulant), 4 threads"; s=$(date +%s); .venv-lbm/bin/python -I lbmpy_test/aneurysm.py 12000 cumulant 1 > lbmpy_test/run_cumulant.log 2>&1; echo "lbmpy wall time $(( $(date +%s)-s )) s"
echo "== OpenLB aneurysm3d, 4 threads"; cd /home/claude/workspace/third_party/openlb-1.9.0/examples/laminar/aneurysm3d; s=$(date +%s); ./aneurysm3d --MAX_PHYS_T 0.5 > ../../../../openlb_aneurysm_4threads.log 2>&1; echo "OpenLB wall time $(( $(date +%s)-s )) s"
echo ALL DONE
