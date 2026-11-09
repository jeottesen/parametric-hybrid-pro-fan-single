---
status: current
date: 2026-11-09
scope: 0.06 s reruns of full-search trials 32 and 35 against c20x, and c20x at four mount heights (slot travel)
designs: v2_cmb_c20x, v2_fs_t32, v2_fs_t35
data: evidence/slot_check, evidence/rerun_t006
supersedes: 
superseded_by: 
---
# 0.06 s reruns of trials 32 and 35, and the mount height check (2026-11-09)

## Reruns at the settled fidelity (`duct/run_shortlist.sh 0.06 v2_fs_t35 v2_fs_t32`)
| design | net flat / cone | uniformity flat / cone | passage30 mm2 | Q L/s | clearance mm |
|---|---|---|---|---|---|
| c20x (0.06 s metrics from `evidence/refold_t006`) | 1.020 / 1.180 | 0.113 / 0.139 | 306 | 0.65 | 4.5 |
| trial 35 | 1.086 / 1.199 | 0.131 / 0.142 | 294 | 0.61 | 4.8 |
| trial 32 | 1.052 / 1.199 | 0.112 / 0.100 | 254 | 0.71 | 4.3 |

Trial 35 beats c20x on net score (both scenarios), uniformity (both) and passage overhang, with a flow close to the 0.6 L/s limit. Trial 32 matches it on the cone net score but has weak cone uniformity (0.10). Trial 35 is the better single-duct reference. Specs: `duct/params/v2_fs_t35.json`, `v2_fs_t32.json`.

## Mount height (`duct/run_slot_check.sh 0.036 v2_cmb_c20x 2 4 6`, `SLOT_MM`)
The clamp lets the fan, mount and duct slide up the slots as one unit (hot end and bed fixed): slot travel s lifts them 0.906 x s mm (`sim/designs.py`). The search and every earlier result use slot 0, the lowest position.

| slot | mount higher by | net flat / cone | uniformity flat / cone | hot-end ratio flat / cone | clearance mm | Q L/s |
|---|---|---|---|---|---|---|
| 0 | 0 | 1.035 / 1.195 | 0.122 / 0.137 | 0.127 / 0.081 | 4.51 | 0.65 |
| 2 | 1.8 mm | 0.991 / 0.982 | 0.170 / 0.159 | 0.155 / 0.163 | 5.36 | 0.64 |
| 4 | 3.6 mm | 0.836 / 0.867 | 0.079 / 0.116 | 0.238 / 0.245 | 6.20 | 0.63 |
| 6 | 5.4 mm | 0.786 / 0.846 | 0.033 / 0.044 | 0.272 / 0.264 | 7.02 | 0.64 |

Net score falls at every step (cone 1.195 to 0.846, flat 1.035 to 0.786); the air shifts onto the hot end and cone uniformity collapses. Clearance to the heater block grows, so the geometry limits relax but the air gets worse. The lowest slot is the right setting for c20x. Caveats: c20x was tuned at slot 0 (a design tuned for a higher slot, with a steeper aim, is untested); 0.036 s screening runs; the base grids of slots 2, 4 and 6 are the stock-mount ones from the earlier phase.

Implementation: `SLOT_MM` in `duct/quick_v2.sh` selects the design `stock_owner7_s<k>`, shifts the duct in the fluid build, re-runs the fit and clearance check at that height (`check_duct.py` shifts duct and base with the mount) and shifts the duct-in-grid check (`post_v2.py --shift`); runs live in `sim/<scenario>_s<k>_<fidelity>/`.
