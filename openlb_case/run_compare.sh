#!/bin/bash
# three OpenLB runs of the stock mount with the file's solid fan block: STL+Bouzidi, STL+bounce-back, voxel mask+bounce-back. 6000 steps, 4 threads.
cd "$(dirname "$0")"; export OMP_NUM_THREADS=4 LATTICE_U=0.06
mkdir -p stock_stl/full_bz stock_stl/full_bb stock/full_solid
for v in bz bb; do cp stock_stl/stock_stl stock_stl/full_$v/; done; cp stock/stock stock/full_solid/
( cd stock_stl/full_bz && rm -rf tmp && mkdir tmp && ./stock_stl --GEOM_DIR ../run_stl --MAX_PHYS_T 0.06 --PHYS_CHAR_VISCOSITY 3e-4 > run.log 2>&1; echo "exit $?" >> run.log )
( cd stock_stl/full_bb && rm -rf tmp && mkdir tmp && NO_BOUZIDI=1 ./stock_stl --GEOM_DIR ../run_stl --MAX_PHYS_T 0.06 --PHYS_CHAR_VISCOSITY 3e-4 > run.log 2>&1; echo "exit $?" >> run.log )
( cd stock/full_solid && rm -rf tmp && mkdir tmp && ./stock --GEOM_DIR ../run_solid --MAX_PHYS_T 0.06 --PHYS_CHAR_VISCOSITY 3e-4 > run.log 2>&1; echo "exit $?" >> run.log )
echo ALL DONE
