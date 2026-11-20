#!/bin/bash
# Screening check: the same four designs as REFOLD_BATCH.md at the SEARCH fidelity (0.036 s) instead of the settled 0.06 s, flat bed (cores 2,3) and cone (cores 0,1). The 0.06 s metrics are backed up in designs/split_duct_v0/evidence/refold_t006/.
cd "$(dirname "$0")/.." || exit 1
L="v2_d0_b3d_c36 v2_aim_a10t v2_cmb_c15 v2_cmb_c20x"
(for n in $L; do
  SCENARIO=cone PHYS_T=0.036 duct/quick_v2.sh $n 0,1 2 >/dev/null 2>&1
  echo "cone $n exit $? $(date +%H:%M)"
done) &
(
  sleep 60
  for n in $L; do
    SCENARIO=flat PHYS_T=0.036 duct/quick_v2.sh $n 2,3 2 >/dev/null 2>&1
    echo "flat $n exit $? $(date +%H:%M)"
  done
) &
wait
