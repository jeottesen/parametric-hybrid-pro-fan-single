#!/bin/bash
# fan-model test on the stock mount, corrected pose, STL + Bouzidi walls: hollow blower with the intake open and with the intake bore capped (the solid-block baseline is stock_stl/full_bz)
cd "$(dirname "$0")"; export OMP_NUM_THREADS=4 LATTICE_U=0.06
for v in hollow hollow_capped; do
  mkdir -p stock_stl/full_$v; cp stock_stl/stock_stl stock_stl/full_$v/; ( cd stock_stl/full_$v && rm -rf tmp && mkdir tmp && ./stock_stl --GEOM_DIR ../run_stl_$v --MAX_PHYS_T 0.06 --PHYS_CHAR_VISCOSITY 3e-4 > run.log 2>&1; echo "exit $?" >> run.log )
done
echo ALL DONE
