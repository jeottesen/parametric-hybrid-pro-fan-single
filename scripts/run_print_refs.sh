#!/bin/bash
# calibrate the printability check on the two printed reference parts
cd "$(dirname "$0")/.."; export MPLCONFIGDIR=${TMPDIR:-/tmp}/mpl; PY=/home/claude/workspace/herome-analysis/.venv/bin/python; rm -f data/print_refs.json
$PY -I scripts/printability.py ref_bbdual_shroud data/alt/assembly3/shroud_zs-1.stl --save-ref
$PY -I scripts/printability.py ref_stock_mount data/hybrid_v2/08_Hybrid_v1_1_0_Fan_Mount_v1.stl --save-ref
