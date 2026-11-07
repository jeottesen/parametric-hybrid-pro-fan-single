#!/bin/bash
# aim test batch: bezier3d d0 control + three downward-aimed variants, each on the flat bed (cores 2,3) and the 45 deg cone (cores 0,1), settled 0.06 s; the flat lane starts 60 s later (shared geometry files).
cd "$(dirname "$0")/.."
( for n in v2_d0_b3d v2_aim_a10 v2_aim_a20 v2_aim_a10t; do SCENARIO=cone PHYS_T=0.06 duct/quick_v2.sh $n 0,1 2 > duct/out/${n}_cone_run.txt 2>&1; done ) &
( sleep 60; for n in v2_d0_b3d v2_aim_a10 v2_aim_a20 v2_aim_a10t; do SCENARIO=flat PHYS_T=0.06 duct/quick_v2.sh $n 2,3 2 > duct/out/${n}_flat_run.txt 2>&1; done ) &
wait
