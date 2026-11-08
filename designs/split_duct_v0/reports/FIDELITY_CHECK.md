---
status: current
date: 2026-11-08
scope: 0.036 s screening vs 0.06 s settled: same ranking
designs: v2_d0_b3d_c36, v2_aim_a10t, v2_cmb_c15, v2_cmb_c20x
data: evidence/refold_t006
supersedes: 
superseded_by: 
---
# Does 0.036 s screening rank designs like the settled 0.06 s run? (2026-11-08)

The four designs of `REFOLD_BATCH.md` (placed bezier3d control, a10t, c15, c20x), flat bed and 45 degree cone, simulated again at the search fidelity (0.036 s) through `duct/quick_v2.sh`, compared with the 0.06 s metrics (backed up in `refold_t006/`) by `duct/compare_fidelity.py`. All eight runs valid: fluid-domain duct volume equals the fused part (10,605 / 10,467 / 10,354 / 10,241 mm3), no INVALID RESULT.

| metric | flat: Kendall tau / mean bias | cone: Kendall tau / mean bias |
|---|---|---|
| net score | +1.00 / +0.6 % | +1.00 / +0.9 % |
| cooling power (speed^0.6) | +1.00 / +0.5 % | +1.00 / +0.1 % |
| hot-end wash | +1.00 / -0.5 % | +1.00 / -3.2 % |
| fan flow Q | +1.00 / +0.2 % | +1.00 / +0.1 % |
| uniformity8 | +1.00 / +3.5 % | +0.33 / -1.5 % |

Rank orders are identical for net, cooling power, hot-end wash and Q (flat: control < a10t < c20x < c15 on net; cone: control < a10t < c15 < c20x). The one disagreement is the cone uniformity8: the four values are 0.139 / 0.135 / 0.141 / 0.139 at 0.06 s and 0.135 / 0.135 / 0.139 / 0.137 at 0.036 s, i.e. they are tied to within 0.005, so the order is noise, not a ranking that screening gets wrong. Flat uniformity8 (spread 0.11 to 0.21) is ranked correctly.

Solver wall time at 0.036 s (2 cores, two runs side by side): flat 433 to 438 s (7.3 min), cone 525 to 545 s (9.0 min). With about 15 s of geometry and 30 s of post-processing a simulated trial costs about 8.5 min (flat) or 10 min (cone).

## Decision
Screening at 0.036 s is fine for the search: it reproduces the ranking and the bias is under 1 % on the headline numbers.
Limits of this check: four designs, whose net scores differ by at least 0.03; screening cannot be trusted to order designs closer than about 0.02 in net score (the flat gap between c15 and c20x is 0.027 at 0.06 s and 0.017 at 0.036 s, still the same order, but that is the margin). Designs on the Pareto front that are that close should be re-run at 0.06 s before one is chosen.
