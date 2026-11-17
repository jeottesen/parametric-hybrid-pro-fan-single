# Air contact at the mouth and the Coanda search

This document shows which faces around the duct's mouth the air actually touches, and whether the jet leaving the mouth bends along a curved surface (the Coanda effect) in simulations made with two solvers. In the lattice-Boltzmann runs, no Coanda lift was seen in the reference design fl05. In the OpenFOAM runs, the variants that were tried (a shallower aim of 10 degrees and rounded floor lips) did not lift the jet either, and two runs could not be used.

**Contents:** 1. What the Coanda effect is and why it matters for this duct · 2. Where the air touches the faces around the mouth · 3. The Coanda search in the lattice-Boltzmann runs · 4. The Coanda search in OpenFOAM · 5. Conclusion · 6. Limits of this analysis · 7. Where the data comes from

Terms used here: the **mouth** is the opening where the air leaves the duct, beside the nozzle. The **aim** is the direction the air leaves in, in degrees. The **lattice-Boltzmann** method (LBM) is a fluid simulation in which the air is modelled on a grid of small cubes (grid cells). **OpenFOAM** is a second, independent solver that uses a conventional steady-state RANS (Reynolds-averaged, time-averaged turbulence) model, here k-omega SST. A **superellipse** is a rounded-rectangle shape with an exponent (see `section.n` in `docs/GLOSSARY.md`). A **lip** is the rounded flare at the very end of the mouth (`exit.lip_r`). The **floor** is the lower side of the mouth, the side that faces down at the exit. See `docs/GLOSSARY.md` for the other parts and words.

## 1. What the Coanda effect is and why it matters for this duct

The Coanda effect is the tendency of a jet of fluid to cling to and bend along a curved surface it passes. For this duct, the question is whether the jet leaving the mouth would bend along the roof and lift, so that the air does not follow the aim the walls set. The source says that a real Coanda test needs a curved roof at the mouth, and that the fl05 roof is flat for most of its width, so fl05 has no surface for the jet to cling to. The exponent variants change the corner curvature only.

The lip radius (the rounding at the very end of the mouth) has two values that answer different questions. The largest lip radius allowed for fl05 is 0.27 mm: its floor wall is 1.27 mm, and the lip may be at most the floor wall minus 1.0 mm. The lip radius fl05 actually has is 0.0055 mm, almost a sharp edge.

## 2. Where the air touches the faces around the mouth

Only the faces on the passage touch the air. Every face of the exterior sees less than 0.5 m/s next to it, so the outside of the mouth does no work for the jet.

The faces of the printed fl05 duct within 14 mm of the mouth centre are tagged: **inside** is the passage surface, **outside** is any other face of the duct (the exterior), and **rim** is the end face of the mouth. Each face is also sorted into floor, roof or side, and into the last 3 mm before the exit plane or the part behind it. The contact is the speed of the air 0.6, 1.0 and 1.6 mm from the face, on the air side, taken from the simulated field and averaged by area. Speeds are in m/s, using the project's scale of 75 m/s per lattice unit.

| tag | place | last 3 mm: area (mm2) | speed (m/s) | behind: area (mm2) | speed (m/s) | above 1 m/s |
| --- | --- | --- | --- | --- | --- | --- |
| inside | floor | 48.1 | 7.51 | 158.3 | 3.50 | 100 % |
| inside | roof | 48.0 | 8.41 | 159.2 | 3.88 | 100 % |
| inside | sides | 15.5 | 6.53 | 71.4 | 3.52 | 100 % |
| outside | floor (underside) | 61.3 | 0.41 | 170.0 | 0.14 | 0 % |
| outside | roof (top) | 61.0 | 0.16 | 166.7 | 0.04 | 0 % |
| outside | sides | 28.3 | 0.15 | 90.4 | 0.06 | 0 % |
| rim | end face | 75.0 | 0.67 | | | 7 % |

*Table 1. Area and air speed next to each group of faces. "Last 3 mm" is the part of the duct up to the exit plane; "behind" is the part upstream of it.*

![sections of the mouth region: passage wall and exterior coloured by the speed next to them, the mouth outline of the parameters in red](../images/mouth/c1_rings_fl05.png)

*Figure 1. Cross-sections of the mouth region of fl05, with the passage wall and the exterior coloured by the air speed next to them. The red outline is the mouth as set by the parameters; compare the inner ring, which lies on it at the exit plane, with the outer ring.*

- **Inside:** every inside face is touched, and the air runs along the wall (99 to 100 % of the speed is tangential, so nothing impinges). The last 3 mm carry about twice the speed of the part behind (7.5 on the floor, 8.4 on the roof and 6.5 on the sides, against 3.5 to 3.9). The roof sees the most, then the floor, then the sides.
- **Outside:** no face of the exterior is touched: the speeds are 0.04 to 0.41 m/s, and none is above 1 m/s. The underside is the highest (0.41) because the jet entrains air along it. The exterior therefore has no flow role at the mouth: it only has to hold the passage, which is what the plan to build it as an offset of the passage shell assumes.
- **Rim:** the end face sees 0.67 m/s on average, and 7 % of its area is above 1 m/s (the air at the lip edge).
- **What the parameters make:** the red outline is the mouth set by `exit.w`, `exit.h` and `section.n`; the inner ring lies on it at the exit plane. The thickness between the inner and outer rings is the wall: `exit.floor_wall` (1.27 mm) at the floor and `wall` (2.04 mm) on the roof and sides. 3 and 6 mm behind the exit plane the passage has drifted away from the mouth's centre, because the path is still curving. The faces there are shaped by the path, not by the mouth parameters.

![the faces around the mouth, inside and outside, coloured by the speed next to them](../images/mouth/c2_faces_fl05.png)

*Figure 2. The faces around the mouth of fl05, inside and outside, coloured by the air speed next to each face. Compare the inside faces, which carry the jet, with the outside faces, which see little air speed (Table 1).*

## 3. The Coanda search in the lattice-Boltzmann runs

The Coanda lift is not seen in fl05: the jet leaves exactly where the walls point and stays within 0.2 degrees of the aim for 8 mm.

For each design, planes perpendicular to the aim are placed 0.5 to 12 mm downstream of the mouth centre, and the velocity field is cut through them. The jet on a plane is the set of cells faster than half of that plane's peak speed. Its flux-weighted direction (the direction of the air carried through the plane, weighted by flow) is compared with the aim, which is the flow direction of the last section. Its centre is compared with the aim line.

| distance (mm) | fl05, aim 20.3: jet direction minus aim | centre toward the floor (mm) | sideways (mm) | aim 10 variant: jet minus aim | centre toward the floor (mm) | sideways (mm) |
| --- | --- | --- | --- | --- | --- | --- |
| 0.5 | -0.0 | -0.17 | -0.65 | +2.9 | -0.21 | -0.66 |
| 2.0 | -0.1 | -0.20 | -0.95 | +2.9 | -0.17 | -0.88 |
| 4.0 | +0.0 | -0.11 | -1.27 | +3.0 | +0.02 | -1.24 |
| 8.0 | +0.1 | -0.14 | -2.01 | +4.6 | +0.29 | -1.93 |
| 10.0 | -1.1 | -0.15 | -2.44 | +6.3 | +0.51 | -2.54 |

*Table 2. Direction and centre of the jet against distance from the mouth, for fl05 and the aim 10 variant. Positive direction means more downward than the aim. A negative floor offset means the centre sits toward the roof. Beyond 8 mm the jet nears the cone under the nozzle and is no longer free.*

![the jet direction and centre against distance, fl05 and the aim 10 variant](../images/mouth/j1_jet_fl05_aim10.png)

*Figure 3. The direction and centre of the jet against distance from the mouth, for fl05 and for the aim 10 variant. The aim 10 values are the ones that lie above the fl05 values (Table 2): the jet is steeper than its aim, not shallower.*

- **fl05:** the jet follows the aim to 0.1 degrees up to 8 mm. Its centre sits 0.1 to 0.2 mm toward the roof, and at the exit plane the flux centre lies 7 % of the half height toward the roof. Nothing bends upward.
- **Aim 10 variant:** the jet is 2.9 degrees steeper than the aim, not shallower, from the first plane on. The passage walls explain it. In the last 3 mm, the roof slopes down at 24 degrees (fl05) or 19 degrees (aim 10), and the floor at 14 or 11 degrees. The passage converges, so the jet takes the mean direction of the walls (about 19 and 15 degrees), not the nominal aim of the path's end tangent. The aim of a design is therefore a nominal number: the direction of the jet is set by the last 3 to 6 mm of the walls, and the roof pushes it down.
- **Sideways drift:** in both designs the jet centre moves sideways, about 0.2 mm per mm of distance (0.65 mm at 0.5 mm, 2.0 mm at 8 mm), in the way the path curves toward the nozzle. A split duct with its mouth off the symmetry plane should expect the same.

## 4. The Coanda search in OpenFOAM

The OpenFOAM check was a steady RANS run of the same mouth region. Its setup: 0.6 mm base cells with a 0.3 mm cylinder (radius 6 mm) along the jet, 0.40 L/s at the inlet, about 0.8 M cells, and 2 parallel ranks. Runs were 1,000 iterations, and 2,000 for aim 30 and for the fl05 walled reference. The residuals of the velocity (U) stall at 3e-3 to 5e-3 from about iteration 300. A residual is the size of the change between iterations, so these results are steady snapshots of a jet that is slightly unsteady, not converged means.

To locate the jet, `cfd/jet_slice.py` finds the height of the fastest air above the nozzle tip in the plane through the mouth centre. It does this at four stations downstream, at y = 12, 8, 4 and 0 mm. The mouth is at y 14.8 mm. The heights are quantised at 0.4 mm. This height is called the **ridge**.

| design (aim) | CFD ridge z at y = 12 / 8 / 4 / 0 (mm) | LBM 0.5 mm, same stations |
| --- | --- | --- |
| fl05 with walls (20.3) | 2.4 / 1.2 / 0.8 / -0.8 | 2.8 / 1.6 / 0.4 / 0.0 |
| fl05 no walls (20.3) | 2.4 / 1.2 / 0.8 / -0.8 | 2.8 / 1.6 / 0.4 / 0.0 (artifact overwritten, see below: the walled run's numbers) |
| mo_aim_30 | 2.0 / 0.8 / 0.0 / -0.8 | 2.8 / 0.8 / 0.0 / 0.0 |
| co_e10 (aim 10) | 2.8 / 2.0 / 0.8 / 0.4 | no LBM run |
| co_lip1 (aim 20.3, 1.0 mm floor lip) | 2.8 / 2.0 / 1.2 / -1.2 | no LBM run |
| co_lip1_e10 (aim 10, 1.0 mm lip) | 3.2 / 2.0 / 1.6 / -1.2 | no LBM run |
| mo_aim_15 | **-3.6 / -2.4 / -2.0 / 5.2, peak 4 m/s: not usable** | 3.6 / 2.4 / 1.2 / 0.4 |
| co_lip2_e5 (aim 5, 2.0 mm lip) | **4.0 / 3.2 / -2.8 / 5.6, peak 2 to 7 m/s: not usable** | no LBM run |

*Table 3. Height of the fastest air (ridge) above the nozzle tip at four stations, from the OpenFOAM runs, next to the lattice-Boltzmann values where a run exists. Negative values are below the nozzle tip. The "no walls" row repeats the walled numbers, see the bookkeeping note below.*

- **Coanda: not seen.** The shallow aim (co_e10) and the rounded floor lips (co_lip1 and co_lip1_e10; lip radius 1.0 mm against 0.0055 mm for fl05) do not lift the ridge. It sits 0.4 mm above the reference at y = 12 mm and falls on the same slope as the aim. The CFD ridge drops 2.4 mm over 12 mm for aim 10 and 4.0 mm for aim 20.3 with the lip. This is close to tan(aim) x 12, which gives 2.1 and 4.4 mm. Within the 0.4 mm resolution, nothing bends toward a lip.

- **The aim ranking cannot be checked this way.** The ridge of aim 30 differs from aim 20.3 by at most 0.4 mm at each station, which is one cell, while the lattice-Boltzmann net score differs by 7 %. The ridge height is not what the score measures: the score measures the air reaching the part, with the hot end wash. A RANS check of the ranking needs the same field-based score on the OpenFOAM field, which has not been written.
- **CFD and LBM agree on the path for the two designs that have both and are usable,** within 0.8 mm. The CFD speeds are 20 % lower near the mouth, 8.2 against 10.5 m/s.
- **Two runs are not usable** (mo_aim_15 and co_lip2_e5). Their peak speeds are 2 to 5 m/s and their ridge jumps to the bed side. The mesh and the residuals look like the other runs (mo_aim_15: 774 k cells, Ux residual 4e-3; co_lip2_e5 stopped at iteration 223, when its residual first passed 1e-3, long before the jet could have developed). The cause was not found. These runs need a rerun with a longer minimum and a look at the field. No conclusions should be drawn from them.
- **Bookkeeping:** the two floor-lip runs and the shallow co_lip2_e5 ended with a shell error from `cfd:run` after the solve, because the script was edited while the queue was running. Their results were reconstructed afterwards by hand with `cfd:reconstruct`. The lattice-Boltzmann result of the no-walls fl05 at 0.5 mm was overwritten by a float-precision run that is invalid (its mass balance check failed). It must be rerun in double precision after `mise run gpu:build stock_fan_gpu`. The numbers of the walled fl05 are used in Table 3.

<!-- unclear: the "fl05 no walls" row of Table 3 repeats the walled numbers because the no-walls lattice-Boltzmann output was overwritten. Confirm whether the OpenFOAM no-walls values were checked separately or copied from the walled run. -->

## 5. Conclusion

No Coanda lift was found in either solver for the designs that were tested.

- In the lattice-Boltzmann runs of fl05, the jet follows its aim to 0.1 degrees up to 8 mm and bends nowhere upward. The aim 10 variant is steeper than its aim by 2.9 degrees, which the passage walls explain.
- In the OpenFOAM runs, the aim 10 variant and the 1.0 mm floor lips do not lift the ridge within the 0.4 mm resolution. Two runs (mo_aim_15 and co_lip2_e5) gave unusable results and are unexplained.
- The aim ranking was not tested by the OpenFOAM runs, because the ridge height does not separate the aims.

The search did not test a curved roof at the mouth, because the fl05 roof is flat for most of its width and the lip radius is limited. A real Coanda test needs that curved roof.

## 6. Limits of this analysis

- All lattice-Boltzmann results are for fl05 conditions: the cone scenario, a 0.5 mm grid, 0.06 s of flow, fan model 2, GPU, double precision, and the hot end turned 270 degrees. The jet is measured only up to 8 mm for a free jet, and beyond that it nears the cone.
- The OpenFOAM runs are steady snapshots, not converged means. Their residuals stall, so the jet is slightly unsteady.
- The OpenFOAM ridge is quantised at 0.4 mm. Differences smaller than that, and the one-cell difference between aim 30 and aim 20.3, cannot be resolved.
- Several variants have no lattice-Boltzmann run (co_e10, co_lip1, co_lip1_e10, co_lip2_e5), so they can be compared only with the OpenFOAM reference.
- The aim ranking was not checked, because the ridge is not the quantity the score measures.
- The two unusable runs have no explanation yet.
- The no-walls fl05 lattice-Boltzmann result is not valid and is not reported here.

## 7. Where the data comes from

- Figures 1 and 2 and Table 1: `duct/mouth_contact.py <design> <sim folder> <out>`, pictures `c1_rings_*.png` and `c2_faces_*.png`.
- Figure 3 and Table 2: `duct/mouth_jet.py <out> <design>=<sim folder> ...`, picture `j1_jet_*.png`. The variant aims come from `duct/mouth_variants.py`, and the side-by-side metrics from `duct/mouth_compare.py`.
- Table 3: the OpenFOAM setup and `cfd/jet_slice.py`, with the `cfd:run` and `cfd:reconstruct` tasks. The no-walls rebuild uses `mise run gpu:build stock_fan_gpu`.
- The full analysis these figures and tables come from is `docs/MOUTH_ANALYSIS.md`, sections 1, 2 and 13.
