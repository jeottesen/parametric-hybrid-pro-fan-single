#!/bin/bash
cd /home/claude/workspace/worktrees/hybrid-fan-airflow-hybrid-v2; G=/home/claude/workspace/bin/guard
run() { d=openlb_case/stock_fan/$1; stl=$2; C=$3; rm -rf $d; mkdir -p $d/tmp; cp openlb_case/stock_fan/stock_fan $d/
  ( cd $d && FAN_QMAX_LS=1.65 FAN_PMAX_PA=82 FAN_EXP=2 LATTICE_U=0.06 $G -q --mem 2500 --time 3600 --stall 600 --cpus $C --threads 2 --status status.txt -- ./stock_fan --GEOM_DIR ../../stock_stl/$stl --MAX_PHYS_T 0.06 --PHYS_CHAR_VISCOSITY 3e-4 > run.log 2>&1 ); echo "$1 exit $?"; }
run duct_d0_cone run_duct_d0_cone 0,1 &
run duct_d0_flatB run_duct_d0 2,3 &
wait
