#!/bin/bash
# One design in the fine-grid simulation (0.3 mm cells instead of 0.5 mm, 12x air viscosity instead of 20x, 0.06 s): the most detailed run that fits this machine (0.25 mm would need about 9 GB).
# usage: duct/run_fine.sh <name> <flat|cone> [cores=0,1,2,3] [threads=4]     env: DX (0.3), NU (1.8e-4: keeps the lattice relaxation of the 0.5 mm runs), PHYS_T (0.06)
# Needs the whole machine (about 5 GB: stop the search first) and about 1 to 2 hours. Needs runs/stock_owner7_s0_<DX>_g0.3.{json,npz} (python -I sim/build_scene.py stock_owner7_s0 <DX> 0.3). Results go to <design dir>/sim/<scenario>_d<DX>_t<fidelity>/.
cd "$(dirname "$0")/.." || exit 1
n=${1:?name}
sc=${2:?flat|cone}
C=${3:-0,1,2,3}
T=${4:-4}
export DX=${DX:-0.3} NU=${NU:-1.8e-4} PHYS_T=${PHYS_T:-0.06} SCENARIO=$sc BUILD_MEM=5000 SOLVER_MEM=6200 SOLVER_TIME=26000 SOLVER_STALL=3600 POST_MEM=6200 POST_TIME=3600 REUSE_GEOMETRY=1
exec duct/quick_v2.sh $n $C $T
