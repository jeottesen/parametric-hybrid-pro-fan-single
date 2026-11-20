---
status: current
date: 2026-11-08
scope: single-duct reference results on fold-free geometry, 0.06 s settled, flat and cone
designs: v2_d0_b3d_c36, v2_aim_a10t, v2_cmb_c15, v2_cmb_c20x
data: evidence/refold_t006
supersedes: AIM_BATCH, COMBINED_BATCH
superseded_by: 
---
# Aim / combined designs re-run on fold-free geometry (2026-11-08)

The aim batch (`AIM_BATCH.md`) and the combined batch (`COMBINED_BATCH.md`) were simulated on folded bezier3d geometry (a fold of about 280 mm3 at the flange, found by the design review). This is the re-run on the corrected geometry: new path layer (lift inside the curve, yaw-limited frames, arc-length stations), exact meshes from the direct mesher, design directories, settled 0.06 s, flat bed and 45 degree cone, through `duct/quick_v2.sh`. Every run: fluid-domain duct volume equals the fused part volume (10,605 / 10,467 / 10,354 / 10,241 mm3), no INVALID RESULT, design ids stamped.
The old hand-set control (exit y 11.54) is 2.8 mm from the heater block on the corrected path (under the 3.0 mm limit), so the control is now `v2_d0_b3d_c36`: bezier3d d0 with the exit distance SOLVED for 3.6 mm of clearance, the same as legacy d0. a10, a20, c20 and c30 fold (tight aimed bends) and are rejected by the checks.

| design | scen | Q (L/s) | net | cooling 0.6 | uniformity8 | hot-end wash | heat sink (m/s) | low share | flux height (mm) | ring inward flow (L/s) | ring low share | weakest-3 / mean |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| legacy d0 | flat | 0.87 | 0.97 | 1.148 | 0.14 | 0.24 | 0.06 | 19 % | 4.9 | 0.22 | 24 % | 0.75 |
| legacy d0 | cone | 0.87 | 0.96 | 1.127 | 0.11 | 0.26 | 0.05 | 32 % | 4.1 | | | |
| control (placed, 3.6 mm) | flat | 0.85 | 0.81 | 1.038 | 0.19 | 0.38 | 0.11 | 10 % | 6.2 | 0.20 | 20 % | 0.80 |
| control | cone | 0.85 | 0.74 | 0.961 | 0.14 | 0.50 | 0.10 | 20 % | 5.4 | 0.28 | 35 % | 0.70 |
| a10t | flat | 0.73 | 1.01 | 1.166 | 0.21 | 0.20 | 0.04 | 13 % | 4.8 | 0.23 | 17 % | 0.83 |
| a10t | cone | 0.73 | 0.96 | 1.111 | 0.14 | 0.24 | 0.04 | 25 % | 4.2 | 0.31 | 34 % | 0.68 |
| c15 | flat | 0.73 | 1.05 | 1.183 | 0.18 | 0.16 | 0.02 | 18 % | 4.5 | 0.23 | 20 % | 0.80 |
| c15 | cone | 0.73 | 1.01 | 1.140 | 0.14 | 0.19 | 0.02 | 30 % | 3.9 | 0.32 | 38 % | 0.67 |
| c20x | flat | 0.65 | 1.02 | 1.127 | 0.11 | 0.13 | 0.01 | 38 % | 3.5 | 0.22 | 39 % | 0.66 |
| c20x | cone | 0.65 | 1.18 | 1.264 | 0.14 | 0.09 | 0.01 | 58 % | 2.3 | 0.31 | 64 % | 0.63 |

Net score before (folded geometry) against now: control 0.94 / 1.01 -> 0.81 / 0.74 (flat / cone, and the control moved); a10t 1.06 / 1.20 -> 1.01 / 0.96; c15 1.05 / 1.24 -> 1.05 / 1.01; c20x 1.11 / 1.46 -> 1.02 / 1.18.

## What survived and what did not
- **Survived: aiming down and thinning the mouth still help, clearly.** Against the fold-free control the net score rises by 0.20 to 0.24 on the flat bed (a10t, c15) and by 0.22 to 0.44 on the cone (c15 +0.27, c20x +0.44); hot-end wash falls from 0.38 / 0.50 to 0.13-0.20 / 0.09-0.24; the share of the flow reaching low rises (flat 10 % -> 13-38 %, cone 20 % -> 25-58 %); heat-sink air falls from 0.10-0.11 to 0.01-0.04 m/s. The picture (`images/refold_c20x_vs_control_*.png`) shows why: the control's jet splits and a branch climbs the heater-block side; c20x leaves its thin aimed mouth as one low jet.
- **Changed: the numbers are smaller and the ranking moved.** Absolute net scores are lower than reported: 0 to 8 % on the flat bed (a10t 1.06 -> 1.01, c15 unchanged, c20x 1.11 -> 1.02) and about 20 % on the cone (a10t 1.20 -> 0.96, c15 1.24 -> 1.01, c20x 1.46 -> 1.18), the advantage over legacy d0 is smaller (c20x on the cone +0.22 over d0, was +0.50; c15 flat +0.08, cone +0.05), and on the flat bed c15 (1.05) now beats c20x (1.02) while c20x stays best on the cone (1.18). The earlier statement that c20x is best in both scenarios is withdrawn.
- **The bezier3d control no longer matches legacy d0.** At the same 3.6 mm clearance it has 10 % less cooling power on the flat bed (1.04 against 1.148) and more hot-end wash (0.38 against 0.24): the old match (1.13 against 1.148) was partly the fold. Aimed designs recover it (c15 flat 1.183 against d0 1.148).
- **Flow is lower than before and c20x is close to its guard.** Q is 0.65 to 0.85 L/s (was 0.79 to 0.97); c20x at 0.65 L/s is near the 0.6 L/s guard, so a thinner mouth or a steeper aim has no room left without more exit area.
- **The front is still the weak side.** Uniformity8 is 0.11 to 0.21 and the weakest three adjacent sectors carry only 0.63 to 0.83 of the mean; the ring measure shows the inward flow arrives through the fan-side sectors in every design. c20x is the least even (0.11 flat, weakest-3 0.66). Aim does not fix the front; the split duct has to.

## Consequences
- Use c15 (flat bed) and c20x (cone) as the reference single-duct designs, with the new control and legacy d0 as baselines; the old COMBINED_BATCH.md and AIM_BATCH.md tables are historical.
- The search space (clearance target, aim 0-30 degrees, mouth 3-6 mm) is the right one; the optimizer can now trade flow (guard 0.6 L/s) against aim and mouth height on honest geometry.
- Open: the 8 sims used 0.06 s settled runs; whether 0.036 s screening ranks these designs the same is still unchecked.
