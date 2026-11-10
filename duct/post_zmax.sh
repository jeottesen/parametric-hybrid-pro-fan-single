#!/bin/bash
# Hot-end metrics of an existing run restricted below a height (for comparing a cropped run with a full one): duct/post_zmax.sh <name> <flat|cone> <zmax mm> [<run dir suffix ...>]  e.g. duct/post_zmax.sh v2_fs_t35 cone 22 cone12_t060 cone12_cwxyz_t060
# Runs sim/post_v2.py with --shell-zmax on each run directory (<design dir>/sim/<suffix>/res); the result is <run>/res.metrics_v2_zmax<h>.json
cd "$(dirname "$0")/.."; n=$1; sc=$2; z=$3; shift 3; D=$(.venv-lbm/bin/python -I duct/geom/paths.py $n); DID=$(basename $D)
for r in "$@"; do .venv-lbm/bin/python -I sim/post_v2.py $D/sim/$r/res --fan $D/sim/$r/solver/fan_state.txt --design-id $DID --duct-mesh $D/duct_mesh.npz --air-mesh $D/parts/air_mesh.npz --spec $D/spec.json --shell-zmax $z | head -n1 | cut -c1-200; done
