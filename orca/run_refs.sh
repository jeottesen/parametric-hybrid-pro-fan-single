#!/bin/bash
# orientation sweeps on the two printed reference parts
cd "$(dirname "$0")/.."; PY=/home/claude/workspace/herome-analysis/.venv/bin/python
$PY -I orca/orient_sweep.py ref_bbdual_shroud data/alt/assembly3/shroud_zs-1.stl
$PY -I orca/orient_sweep.py ref_stock_mount data/hybrid_v2/08_Hybrid_v1_1_0_Fan_Mount_v1.stl
