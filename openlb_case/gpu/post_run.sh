#!/bin/bash
# Post-process a finished solver directory of a crop run into metrics, under another name, without touching the run's own result:
# usage: openlb_case/gpu/post_run.sh <run dir duct/out/d/<id>/sim/<run>> <solver subdir> <out name> <cpu|gpu> [design name, default v2_fs_t35_fl05]
# writes <run dir>/<out name>.metrics_v2.json (+ grids). The run dir must hold base_crop.{json,npz} (made by quick_v2.sh with CROP) and the solver dir fan_state.txt and tmp/vtkData.
set -e; cd "$(dirname "$0")/../.."; R=$(cd "$1" && pwd); SV=$2; O=$R/$3; PL=$4; n=${5:-v2_fs_t35_fl05}; G=/home/claude/workspace/bin/guard
HP=${HERO_PY:-/home/claude/workspace/herome-analysis/.venv/bin/python}; LP=.venv-lbm/bin/python; D=$($LP -I duct/geom/paths.py $n)
$G -q --mem 3000 --time 600 --cpus 0,1 -- env SOLID_FROM_VTK=1 $HP -I openlb_case/stock/postprocess.py $R/$SV $R/base_crop $O > $O.post.log 2>&1
$G -q --mem 3000 --time 600 --cpus 0,1 -- $LP -I sim/post_v2.py $O --fan $R/$SV/fan_state.txt --design-id $(basename $D) --duct-mesh $D/duct_mesh.npz \
  --air-mesh $D/parts/air_mesh.npz --spec $D/spec.json --nu ${NU:-3e-4} --fan-model ${FAN_MODEL:-1} --platform $PL --shift ${SHIFT:-0,0.00000,0.00000} > $O.post3.log 2>&1
head -n1 $O.post3.log
