#!/bin/bash
# usage: sim/run_design.sh <design> <dx> <gap> <steps> [nu]   builds the scene, runs the solver, post-processes
set -e; cd "$(dirname "$0")/.."; PY=${PY:-/home/claude/workspace/herome-analysis/.venv/bin/python}; export SIM_MEM_GB=${SIM_MEM_GB:-7.5}; export NUMBA_NUM_THREADS=${NUMBA_NUM_THREADS:-6}
D=$1; DX=$2; G=$3; N=${4:-8000}; NU=${5:-0.010}; B=runs/${D}_${DX}_g${G}
$PY -I sim/build_scene.py $D $DX $G > $B.build.log
read UX UY UZ < <($PY -I -c "import json;m=json.load(open('$B.json'));u=m['uin_lat'];n=m['fan_dir'];print(u*n[0],u*n[1],u*n[2])")
$PY -I sim/lbm2.py $B.npz $N $NU 0.03 ${B}_res.npz 1000 $UX $UY $UZ > $B.solve.log
$PY -I sim/post.py $B > $B.post.txt
