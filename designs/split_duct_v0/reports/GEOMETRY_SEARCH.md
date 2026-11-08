---
status: historical
date: 2026-11-07
scope: geometry-only search in the legacy path space (150 mm2 target)
designs: 
data: evidence/geometry_search
supersedes: 
superseded_by: GEOMETRY_SEARCH_V2
---
# Geometry-only search for support-free passages (2026-11-07)

> **Historical:** this search ran in the LEGACY path space (legacy sweep, 150 mm2 target); its candidates w55 / w138 / w126 are legacy-path designs (w55 has a small fold, -0.45 mm). Superseded by `GEOMETRY_SEARCH_V2.md` (bezier3d space, fold-free, solved exit placement), which found that 150 mm2 is not reachable (minimum 190) and led to the passage-overhang objective.

`duct/search_v2.py geometry 150`: 146 complete trials, 4 rejected (clearance), about 10 s each, no sims. Study `geometry` in `geometry_search/search_v2.db`; params `geometry_search/params/w<N>.json`, overhang numbers `geometry_search/overhang/`, log `geometry_search/search_v2.log`.
Objectives: passage overhang area at 45 degrees (min), outside overhang at 45 degrees (min), heater-block clearance (max, capped 8). Space: exit position and size, leads, contraction start and exponent, wall, floor wall, exit lip, floor radius,
section exponent n (0 rect, 3, 4, 6; flat roof only), roof style (flat / gable / teardrop) with taper, ramp end, flat top, slope. Start: d0 as trial 0, then 20 random, then multivariate TPE.

## Result
| | d0 (trial 0) | best passage (w138) | balanced (w126) | lowest outside (w55) |
|---|---|---|---|---|
| passage overhang <45 deg (mm2) | 345 | 188 | 222 | 255 |
| passage overhang <30 deg (mm2) | 245 | 123 | 143 | 159 |
| outside overhang <45 deg (mm2) | 376 | 859 | 279 | 274 |
| clearance to the heater block (mm) | 3.6 | 7.0 | 6.8 | 5.1 |
| exit area (w x h, mm2) | 111 | 109 | about 103 | 133 |

- Zero passage overhang is not reachable in this parameterisation: the front plateaus at about 190 mm2 at 45 degrees (-45 % from d0) and 123 mm2 at 30 degrees (-50 %). The median of the second half of the trials is 237 against 312 in the first half.
- The optimizer converged on a flat roof with a rounded superellipse section (n = 3) of a narrower exit (about 14 x 7.5 mm), with long taper and a slow contraction. The gable and teardrop roofs were sampled 13 times and were worse (passage 341 to 460 mm2); with the current rise rule they add overhang at the end of the peak and they were abandoned. The roof code is the weak part; rounded sections do the work.
- The exit area stays about 100 to 110 mm2 (d0 111), so the cost in exit size is small; airflow cost is not known until these are simulated. The narrow exit (14 mm against d0's 17) is a design change that may cost sector coverage.
- Trade-off: the lowest passage overhang (188) comes with 859 mm2 of outside overhang, the lowest outside overhang (274) with 255 passage. Clearance is higher (5 to 7 mm) for all of them.
- Not in the search space, and where zero would have to come from: the entry section is fixed to the base outlet (a flat 27 mm ceiling at the interface), the path mode (legacy), the print orientation, and the splitter. A split duct halves the spans, which is the likely route to much lower overhang.

## Recommendation for the criterion
Do not keep passage overhang at exactly zero for the single duct. Use the 30 degree passage area (the truly flat ceilings) as the graded constraint and the 45 degree area as an objective; set the tolerance from the front, for example 30 degree passage area at most 150 mm2 (w126 and w55 pass, d0 does not), and confirm the real limit with a printed passage coupon. Hard zero belongs in the split-duct phase, where shorter spans can reach it.
