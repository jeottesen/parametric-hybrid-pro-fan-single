#!/bin/bash
# Re-run of the aim / combined designs on the FOLD-FREE geometry (2026-11-08): the bezier3d control (placed for the legacy 3.6 mm clearance), a10t, c15 and c20x, each on the flat bed (cores 2,3) and the 45 degree cone (cores 0,1), settled 0.06 s, through duct/quick_v2.sh (design directories,
# invariants, design-id stamped results). The flat lane starts 60 s later so the two lanes do not rebuild the same design directory at the same moment. a10 / a20 / c20 / c30 fold (tight aimed bends) and are rejected by the checks, so they are not here.
cd "$(dirname "$0")/.." || exit 1
L="v2_d0_b3d_c36 v2_aim_a10t v2_cmb_c15 v2_cmb_c20x"
(for n in $L; do
  SCENARIO=cone PHYS_T=0.06 duct/quick_v2.sh $n 0,1 2 >/dev/null 2>&1
  echo "cone $n exit $?"
done) &
(
  sleep 60
  for n in $L; do
    SCENARIO=flat PHYS_T=0.06 duct/quick_v2.sh $n 2,3 2 >/dev/null 2>&1
    echo "flat $n exit $?"
  done
) &
wait
