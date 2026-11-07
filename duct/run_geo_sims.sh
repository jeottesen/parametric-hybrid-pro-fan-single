#!/bin/bash
# the three geometry-search candidates in both scenarios (settled 0.06 s): cone on cores 0,1, flat on cores 2,3, one design after the other; the flat lane starts 60 s later so the two lanes do not rebuild the same geometry files at the same time.
cd "$(dirname "$0")/.."
( for n in v2_geo_w138 v2_geo_w126 v2_geo_w55; do SCENARIO=cone PHYS_T=0.06 duct/quick_v2.sh $n 0,1 2 > duct/out/${n}_cone_run.txt 2>&1; done ) &
( sleep 60; for n in v2_geo_w138 v2_geo_w126 v2_geo_w55; do SCENARIO=flat PHYS_T=0.06 duct/quick_v2.sh $n 2,3 2 > duct/out/${n}_flat_run.txt 2>&1; done ) &
wait
