#!/bin/bash
# Post-process every VTK snapshot of a run on its own, to see how much the metrics swing between snapshots (the stored result averages them).
# usage: openlb_case/gpu/snapshot_spread.sh <design name> <run dir duct/out/d/<id>/sim/<run>> [solver subdir, default solver]   -> <run dir>/snaps/<iT>/res.metrics_v2.json
# env: HERO_PY (python with vtk), FAN_MODEL (default 1, as the run), SHIFT (default slot 0)
set -e; cd "$(dirname "$0")/../.."; n=$1; R=$(cd "$2" && pwd); SV=${3:-solver}; G=/home/claude/workspace/bin/guard; LP=.venv-lbm/bin/python; HP=${HERO_PY:-/home/claude/workspace/herome-analysis/.venv/bin/python}
D=$($LP -I duct/geom/paths.py $n); BASE=runs/stock_owner7_s0_cone12_0.5
for f in $R/$SV/tmp/vtkData/data/stock_iT*iC*.vti; do
  it=$(basename $f | sed 's/stock_iT0*\([0-9]*\)iC.*/\1/'); S=$R/snaps/$it; mkdir -p $S/tmp/vtkData/data; ln -sf $f $S/tmp/vtkData/data/
  $G -q --mem 3000 --time 600 --cpus 0,1 -- env SOLID_FROM_VTK=1 $HP -I openlb_case/stock/postprocess.py $S $BASE $S/res > $S/post.log 2>&1
  $G -q --mem 3000 --time 600 --cpus 0,1 -- $LP -I sim/post_v2.py $S/res --fan $R/$SV/fan_state.txt --design-id $(basename $D) --duct-mesh $D/duct_mesh.npz \
    --air-mesh $D/parts/air_mesh.npz --spec $D/spec.json --nu 3e-4 --fan-model ${FAN_MODEL:-1} --shift ${SHIFT:-0,0.00000,0.00000} > $S/post3.log 2>&1
  rm -f $S/res_res.npz $S/res.npz; echo "snapshot $it done"
done
