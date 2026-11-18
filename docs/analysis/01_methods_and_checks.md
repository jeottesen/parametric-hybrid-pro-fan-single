# Methods and checks: how the designs are measured and how far to trust the numbers

Each duct design is turned into a solid shape, its airflow is simulated on a grid of small cubes with a lattice-Boltzmann solver, and the result is scored for cooling. This document explains that chain, the controls and finer-grid runs used to test it, a second solver used as a cross-check, a defect that put two blocks of solid cells into some 0.3 mm runs and its cause, and which of the numbers can be trusted.

**Contents:** (1) the measuring chain from design file to score; (2) the simulations and the grids; (3) the controls without exterior walls; (4) the second solver and how it is set up; (5) the stray solid blocks: how they showed up, what was ruled out, the cause, and the guard; (6) how far the numbers can be trusted.

Words used here are defined in [GLOSSARY.md](../GLOSSARY.md) and in [BUILDER_WALKTHROUGH.md](../BUILDER_WALKTHROUGH.md), which shows how the builder works stage by stage.

## 1. The measuring chain: from design file to score

The question for each design is how much cooling air reaches the freshly printed plastic, how evenly it arrives, and how much of it washes over the hot end (the metal part that melts the plastic). The answer comes from a chain of steps, and each step takes the output of the one before.

1. **Design file.** A design is a small file of numbers, `duct/params/<name>.json`. It says where the air leaves (the mouth), how wide the passage is, which curve the passage follows, and how square its cross-section is. `duct/geom/spec.py` checks the file. The design id is the first 12 hex digits (a short fingerprint of the digits and letters) of the hash of the checked file, so any change to the file is a new design.
2. **Builder.** `duct/base_v2_cq.py` turns the file into two closed surfaces, called shells: the outer shell (the outside of the duct) and the air passage (the inside the air flows through). The passage is drawn as a series of cross-section outlines (sections) at fixed positions along the path (stations), and a loft (the surface through a series of section outlines) joins them. The curve of the path is a Bezier curve, a smooth curve set by a few control points. The cross-section shape is a superellipse, a rounded rectangle whose exponent sets how square it is.
3. **Boolean with the printhead base.** The duct is fused with the fixed base it sits on, so the printed part is one piece.
4. **Checks.** The fit check rejects a duct that collides with the hot end, the base, the blower housing or the bed. The overhang check counts surfaces that lean out more than 45 degrees from vertical, which would need printed support underneath.
5. **Fluid domain.** The air around the parts is cut into the grid of grid cells that the solver computes on.
6. **Solve.** The lattice-Boltzmann solver (LBM, a method that models the air on a grid of small cubes and steps the flow forward in time) runs the airflow for a set time. The runs below use 0.06 s of flow.
7. **Post-processing.** The flow fields are reduced to the quantities the score needs (`sim/post_v2.py`). This stage also marks which cells are solid; see section 5.
8. **Score.** `duct/score_v2.py` turns the quantities into the scores in the tables below.

The scores in the tables, in plain words (the full entries are in the "Score words" part of [GLOSSARY.md](../GLOSSARY.md#score-words)):

- **Cooling power** (`cooling_power`, higher is better): the average, over the band of the print bed under and around the nozzle, of the air speed raised to the power 0.6. Convective cooling grows roughly with speed to that power, so this is a cooling proxy, not a speed.
- **Uniformity** (`uniformity8`, higher is better): the weakest of 8 sectors around the nozzle divided by the strongest. The number suffix is the name in the code.
- **Front coverage** (`front_coverage`, higher is better): the weakest three adjacent sectors divided by the mean of all sectors. It replaced uniformity as a search objective on 2026-11-10. The tables that say "weakest front" show this same quantity.
- **Hot-end wash** (`hotend_wash`, lower is better): how fast the air moves over the hot parts (nozzle, heat break, heater block and heat sink) compared with the speed in the band. Air that hits them cools the hot end, which is unwanted.
- **Duct Q and fan Q:** the air flow through the duct and out of the fan, in litres per second (L/s). **Fan dP** is the pressure rise across the fan, in pascals (Pa).
- **Net score** (`net_score`, higher is better): cooling power minus 0.5 times the average of the air speed raised to the power 0.6 on the hot-end shell below 22 mm above the tip. The tables are sorted by it. It rewards cooling of the print and penalises air hitting the nozzle and heat sink.

## 2. The simulations and the grids

**What 0.5 mm and 0.3 mm mean.** The solver divides the air into grid cells, small cubes whose edge is the number given. A 0.5 mm grid has cells 0.5 mm on each side; a 0.3 mm grid has cells 0.3 mm on each side. The smaller the cell, the more cells there are and the finer the picture of the jet, but the run takes longer and needs more memory. The 0.3 mm grid used here has about 16 million cells.

**What double and float precision are.** Precision is the number format the solver uses for its calculations. Double is the default. Float is an opt-in choice (`SOLVER_PRECISION=float`). Double precision did not fit the 8 GB graphics card at 16 million cells; float did, and took 11 minutes. In float, per-sector results scatter by up to 15 % between the CPU and the GPU runs; in double they agree. The 0.3 mm results below are float runs.

**Finer-grid runs.** The table gives the three designs that were run on the 0.3 mm grid and passed the clean-run check (section 5 explains which runs were excluded).

| design (0.3 mm, float) | net | cooling power | weakest front | hot-end wash | low share | duct Q (L/s) |
| --- | --- | --- | --- | --- | --- | --- |
| `m_n_2p5` (exponent 2.5) | 1.579 | 1.724 | 1.028 | 0.290 | 0.76 | 0.371 |
| `m_n_10` (exponent 10) | 1.597 | 1.753 | 1.067 | 0.312 | 0.74 | 0.431 |
| `mo_aim_30` (aim 30, no walls) | 1.670 | 1.812 | 0.854 | 0.285 | 0.77 | 0.400 |

The order of the 0.5 mm runs holds: exponent 10 scores above exponent 2.5, and aim 30 has the highest net score. Every number is higher than at 0.5 mm, where the net values were 1.209, 1.307 and 1.367 for the same three designs in the same order. Absolute numbers keep rising as the grid gets finer, so designs are compared only at the same grid.

**Where the jet points.** The jet direction against the walls was measured in planes 0.5 to 8 mm from the mouth. The exponent 2.5 design has 19.4 degrees at every plane (its aim is 20.3); exponent 10 is 19.1 to 19.4 degrees; aim 30 is 23.4 to 24.9 degrees. The walls point at 23 degrees, not at 30, as in the section on the mouth shape. **No lift toward the roof or the nozzle is seen.** (The Coanda effect, a jet that clings to and bends along a curved surface, is searched for in [02_air_contact_and_coanda.md](02_air_contact_and_coanda.md).)

![The speed in the plane through the mouth centre for three finer-grid runs.](../images/mouth/j4_slices_hires.png)

*Look at the three panels for the jet's path past the mouth; none of them bends up toward the nozzle or the roof.*

**The reference design at 0.3 mm is not usable.** The fl05 design and its no-walls twin show two extra solid blocks beside the nozzle tip (section 5). There is therefore no clean fl05 baseline at 0.3 mm yet. The two runs that include the blocks (net 1.232; the jet turns up 10 degrees at 8 mm) show what the blocks do to the jet and are not results for the design.

## 3. Controls without exterior walls

The exterior is the outer shell of the duct, the plastic outside the air passage. The flange is the wide flat rectangle where the duct leaves the base; the blend between the flange and the tight outline around the passage is where the outer shell can fold (a fold is a loft that doubles back on itself where the section turns too fast, an invalid shape the checks reject).

The control asks whether the exterior matters for the airflow. The fl05 design was rebuilt with its exterior replaced by the air passage grown by the wall thickness, with no flange. The airflow stayed the same: within 0.4 % of net score and 0.3 % of duct flow, and the same held at an aim of 15 degrees.

`exterior.mode offset` (`duct/base_v2_cq.py`, `tests/test_exterior_offset.py`) builds the outer shell as the air shell grown by the wall everywhere, and drops the flange stations. The exterior therefore cannot fold where the flange blend folds. The air passage is identical to the one from the vertex (a test checks this). The duct then touches the base along the entry face only, with no shared volume, so these runs set `MIN_BOND_MM3=0`. The bond check is for the printed part, not for the simulation.

| design (0.5 mm grid, 0.06 s) | net | cooling power | uniformity8 | weakest front | hot-end wash | duct Q (L/s) | fan Q (L/s) | fan dP (Pa) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fl05 (flange exterior) | 1.273 | 1.395 | 0.089 | 0.803 | 0.245 | 0.385 | 0.550 | 72.9 |
| fl05, offset exterior (`v2_fs_t35_fl05_off`) | 1.269 (-0.3 %) | 1.392 | 0.089 | 0.800 | 0.246 | 0.384 | 0.565 (+3 %) | 72.4 |
| aim 15, flange (`m_aim_15`) | 1.131 | 1.267 | 0.120 | 0.819 | 0.273 | 0.378 | 0.544 | 73.1 |
| aim 15, offset (`mo_aim_15`) | 1.126 (-0.4 %) | 1.263 | 0.119 | 0.816 | 0.274 | 0.376 | 0.559 (+2 %) | 72.6 |

- **The jet side does not change, to a few tenths of a percent**: cooling, uniformity, front coverage, hot-end wash, duct flow and jet position. Only the fan flow differs, by 2 to 3 %. The flange seals the entry against the base and the offset duct does not, which leaves a small leak path around the entry face. That leak does not reach the jet.
- This is the evidence for moving the exterior into `outer_wall` (issue #5: a wall-only redesign keeps the stored airflow result). It is not done here, because the offset mode changes the printed part. For now the key is `exterior.mode`, and it is part of the design id.
- **Higher resolution and Coanda.** The pipeline accepts a finer grid (`--dx`, `--stage-mem`, `--solver-mem`, `--solver-time`). The finer-grid controls with and without walls, and the Coanda check, have not been run yet.

## 4. The second solver and how it is set up

The second solver is OpenFOAM, an independent open-source flow program. It runs a conventional steady-state RANS model (RANS: Reynolds-averaged Navier-Stokes, a model that averages out the turbulent motion of the air and models its effect instead of resolving each swirl), with the k-omega SST turbulence model (SST is the variant of the k-omega model that the project uses). Its purpose is to check whether the jet bends or attaches to the nozzle, which the lattice-Boltzmann runs also test. It is steady, so it gives one picture of the flow, not a flow that evolves in time.

**Setup.** The case is made in FreeCAD (a CAD program) by CfdOF, an add-on that writes the OpenFOAM case, run headless (without a window). The geometry comes from the STEP files (an exact CAD file format): the fl05 duct, the V6 hot end turned 270 degrees, the bed cone, and a box around them. The duct's entry end is closed by a slab, and the opening in that slab is the inlet of 420 mm2 with 0.40 L/s, the same duct flow as the lattice-Boltzmann runs. The box faces are open at total pressure 0. The air is incompressible and the model is steady k-omega SST. The box spans x -42 to 30 mm, y -22 to 46 mm and z -12.3 to 30 mm, in the nozzle frame with the tip at the origin.

The case is written as `jet.FCStd`, which opens in FreeCAD with the CfdOF workbench, plus the OpenFOAM case folders. Meshing (cfMesh, 259,000 cells at 0.8 mm) and solving run in the OpenFOAM image. The solver converged in 157 iterations, 4.5 minutes on 4 cores, 5 minutes with the mesh. The same folders can run on any machine; the 32 GB PC is named as the place for a finer mesh (`--memory 20g` and a finer `--cell-mm`). Neither CfdOF nor the image uses the GPU; the standard solvers run on the CPU.

The commands are `mise run cfd:setup`, `cfd:case`, `cfd:run` and `cfd:reconstruct`, pinned in `cfd/pins.env`. `cfd/README.md` lists the options and the memory logging (`metrics.csv`, `memory_peak.txt`).

**The height of the fastest air above the tip.** The table compares the height of the fastest air above the nozzle tip along the jet, in the plane through the mouth centre, at four positions y (mm). The mouth is at y 14.8. Each cell gives the height and the speed.

| y (mm) | OpenFOAM k-omega SST, 0.8 mm | LBM 0.5 mm, fl05 | LBM 0.3 mm, exponent 2.5 |
| --- | --- | --- | --- |
| 12 | 3.2 mm, 8.1 m/s | 2.8 mm, 10.5 m/s | 3.2 mm, 10.8 m/s |
| 8 | 1.6, 7.9 | 1.6, 9.8 | 2.0, 10.6 |
| 4 | 0.8, 6.8 | 0.4, 7.6 | 0.8, 9.0 |
| 0 (over the nozzle) | -0.4, 7.4 | 0.0, 8.2 | -0.4, 9.5 |
| -4 | -2.0, 6.3 | 0.4, 7.2 | -0.8, 8.3 |

![Speed in the plane through the mouth centre: OpenFOAM RANS against two LBM runs.](../images/mouth/f1_foam_vs_lbm.png)

*Compare the path of the bright band in the three panels: the jet runs down to the nozzle tip level and below it, in all three.*

- **Same jet path.** Within about 0.5 mm over 16 mm of travel, the three methods agree that the jet runs down to the nozzle tip level and under it, with no climb onto the nozzle or the heater block.
- **The RANS jet is weaker and wider.** Its peak is 8 m/s against 10.5 to 10.8 m/s in the lattice-Boltzmann runs. This is expected from a coarse 0.8 mm mesh with k-omega SST, which diffuses more than the lattice-Boltzmann model's LES (LES: large-eddy simulation, which resolves the large turbulent swirls). The speed values should not be compared between the two solvers; the path can be.
- **What is not shown.** This RANS case is the first mesh only: 0.8 mm, with no refinement near the jet or the walls. The walls use wall functions (simplified wall rules). The domain ends 22 mm in front of the nozzle. A finer mesh with refinement along the jet is the next step for a quantitative check, on the 32 GB PC.

**The 2026-11-17 overnight check of the aim ranking and of a Coanda search.** This second set of OpenFOAM runs used the same toolset with a 0.6 mm base cell size and a 0.3 mm cylinder (radius 6 mm) along the jet, 0.40 L/s at the inlet, about 0.8 million cells on 2 ranks. The runs were 1,000 iterations, and 2,000 for aim 30 and for the fl05 walled reference. The residuals (the measures of how far the solution is from balance) for velocity U stall at 3e-3 to 5e-3 from about iteration 300. These runs are therefore steady snapshots of a jet that is slightly unsteady, not converged results. The height is quantised at 0.4 mm, the reading resolution of `cfd/jet_slice.py`.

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

The table gives the ridge (the height of the fastest air above the tip) at four positions along the jet, with the lattice-Boltzmann value at the same stations for comparison. A "lip" is a rounded floor flare at the mouth, with the radius given; the Coanda check looks for the jet following it.

- **Coanda: not seen.** The shallow aims (co_e10) and the rounded floor lips (co_lip1, co_lip1_e10; lip radius 1.0 mm, against 0.005 mm for fl05) do not lift the ridge. It sits 0.4 mm above the reference at y = 12 and falls on the same slope as the aim. The CFD ridge drops 2.4 mm over 12 mm for aim 10 and 4.0 mm for aim 20.3 with the lip. Within the 0.4 mm resolution, nothing bends toward a lip.
- **The aim ranking cannot be checked this way.** The ridge of aim 30 differs from aim 20.3 by at most 0.4 mm at each station, which is one cell, while the lattice-Boltzmann net score differs by 7 %. The ridge height is not what the score measures: the score measures the air reaching the part and the hot-end wash. A RANS check of the ranking would need the same field-based score computed on the OpenFOAM field, which is not written.
- **CFD and LBM agree on the path** for the two designs that have both and are usable, within 0.8 mm. CFD speeds are 20 % lower near the mouth: 8.2 against 10.5 m/s.
- **Two runs are not usable** (mo_aim_15 and co_lip2_e5): peak speeds of 2 to 5 m/s, and a ridge that jumps to the bed side. The mesh and residuals look like the others (mo_aim_15: 774 k cells, Ux residual 4e-3). The co_lip2_e5 run stopped at iteration 223, when its residual first passed 1e-3, long before the jet could have developed. The cause is not found. These runs need a rerun with a longer minimum and a look at the field; no conclusions should be drawn from them.
- **Bookkeeping.** The two floor-lip runs and the shallow co_lip2_e5 ended with a shell error from `cfd:run` after the solve (the script was edited while the queue was running). Their results were reconstructed by hand with `cfd:reconstruct`. The lattice-Boltzmann artifact of the no-walls fl05 at 0.5 mm was overwritten by a float-precision run that is invalid (it fails the mass balance check, MASS_BALANCE). It needs a rerun in double after `mise run gpu:build stock_fan_gpu`. The walled fl05's lattice-Boltzmann numbers are the ones used above.

**A finer OpenFOAM run on a 6-core machine (2026-11-17 to 18).** The reference design `v2_fs_t35_fl05` (with its walls) was meshed at 0.3 mm everywhere (no refinement region) and solved with 6 parallel processes on a Ryzen 5 5600 with 24 GB of memory for the container. The 0.8 mm and 0.6 mm runs above could not go this fine on the 6 GB analysis machine. Numbers from its logs and fields:

| quantity | value |
| --- | --- |
| cells | 6,161,311 |
| meshing | 121 s of wall-clock time |
| solving | 2000 iterations, 30,145 s (8.4 hours), about 15 s per iteration |
| peak memory of the container (meshing included, no out-of-memory kills) | 9,473 MB, about 1.5 GB per million cells |
| final residuals of Ux, Uy, Uz | 3.2e-3, 1.6e-3, 3.3e-3 |
| final residuals of p, k, omega | 4.6e-8, 3.8e-3, 1.7e-4 |
| fastest air in the domain at iteration 1600 and 2000 | 9.94 m/s and 9.95 m/s |

The velocity residuals reached about 3e-3 by iteration 500 and stayed there, so the run never met the 1e-3 stop criterion and ran to its limit, as the coarser runs did. The saved fields of iteration 1600 and 2000 show how much that matters: the cells faster than 5 m/s number 75,989 at iteration 1600 and 76,311 at 2000 (0.4 % more), and the largest speed is the same to 0.01 m/s, but the velocity of an individual cell still changes: the relative difference between the two fields (the root-mean-square change over the root-mean-square speed) is 6.2 % over the cells faster than half the peak and 10.5 % over all cells. So the extent and strength of the jet are steady and its detail jitters, which is what a steady solver gives for a slightly unsteady jet; it is a snapshot, not a converged mean.

**The jet in the plane through the mouth centre, three runs.** With the mesh files added, the speed was sampled in the plane through the centre of the mouth (the same plane as the table of the 0.8 mm run above) and the height above the nozzle tip of the fastest air was read at five stations along the jet (`cfd/jet_slice.py`; nearest-cell values, 0.4 mm sample spacing):

| y (mm) | OpenFOAM 0.3 mm everywhere | OpenFOAM 0.6 mm, 0.3 mm round the jet | LBM 0.5 mm |
| --- | --- | --- | --- |
| 12 | z 2.0 mm, 8.31 m/s | z 2.4 mm, 8.19 m/s | z 2.8 mm, 10.45 m/s |
| 8 | z 0.8 mm, 8.28 m/s | z 1.2 mm, 8.15 m/s | z 1.6 mm, 9.84 m/s |
| 4 | z 0.8 mm, 7.30 m/s | z 0.8 mm, 7.07 m/s | z 0.4 mm, 7.60 m/s |
| 0 | z -1.2 mm, 9.02 m/s | z -0.8 mm, 8.66 m/s | z 0.0 mm, 8.18 m/s |
| -4 | z -2.4 mm, 8.07 m/s | z -2.4 mm, 7.91 m/s | z 0.4 mm, 7.19 m/s |

The two OpenFOAM runs put the jet within 0.4 mm of each other at every station (one cell of the coarser mesh), so refining the mesh by a factor of two moves the path by about one cell and the speeds by 1 to 4 %: the jet path is resolved to within a cell. Against the lattice-Boltzmann run the finer OpenFOAM run agrees within 0.8 mm at the first three stations (y from 12 to 4 mm) and differs by 1.2 and 2.8 mm at the last two, next to the nozzle tip; the cause was not examined (the plane through the mouth centre does not pass the nozzle axis there, and the two methods model the bed cone and the nozzle differently, which are candidates). OpenFOAM's speeds are about 20 % lower than the lattice-Boltzmann speeds near the mouth, as before.

## 5. The stray solid blocks at 0.3 mm

**How it showed up.** In the 0.3 mm runs of the fl05 design and of its no-walls twin, the post-processing found two solid regions beside the nozzle tip, in the path of the jet, that none of the other runs had. In the box next to the tip, the solid share is 0.23 for these runs against 0.00 for the others. The first rough description put each block at about 9 x 7 x 4.5 mm. The exact boxes measured later are 9.6 x 4.8 x 4.8 mm (32 x 16 x 16 cells at 0.3 mm), plus a stepped piece next to one of them; they are given below. A rerun reproduced the blocks. The fluid STL files (the mesh of the air) of the designs agree, at 403,202 mm3 against 403,255 mm3.

The blocks are two boxes beside the nozzle tip, at its height (z -1.7 to 2.8 mm), one on each side along y: +5.3 to +12.2 mm and -11.5 to -7.0 mm, with x from -4.5 to +4.8 mm. The one on the +y side is 9.6 x 4.8 x 4.8 mm (32 x 16 x 16 cells, completely filled). The source describes a stepped piece next to the +y box, and the two together are 17,100 cells (462 mm3). The picture of these solid blocks is produced by `duct/render_solid_blocks.py`.

![The stray solid blocks beside the nozzle tip, four views with the air hidden.](../images/mouth/a3_solid_blocks.png)

*Look at the two grey boxes on either side of the nozzle tip, which is the point where the jet starts.*

![The two blocks close up.](../images/mouth/a3_solid_blocks_closeup.png)

*Look at the edges of the two blocks: they are straight-sided boxes with full cells, not a shape that follows the duct.*

**What was ruled out.**

1. **The geometry.** A ray count through the fluid surface of the design finds those regions to be 100 % fluid.
2. **An exact alignment with the voxel grid** (the cube grid). Moving all the geometry by 0.01 mm changed nothing: the solid share next to the tip stayed at 0.23. Moving it by half a cell (0.15 mm) left it at 0.21 and moved the metrics (net 1.273, front coverage 0.76), but the blocks stayed.
3. **A stale base grid.** A rerun on the rebuilt grid gave the same blocks.
4. **The hot end's rotation.** A run at 0 degrees still has the blocks.
5. **The cuboid decomposition** (how the solver splits the domain into boxes). There is one cuboid, and no cells are dropped.
6. **A non-manifold edge in the fluid STL** (an edge shared by more than two faces). There is one, at 324.8, -259.5, 471.0. It was repaired with pymeshfix and the blocks stayed.

**What defines the blocks.** Post-processing marks a cell solid when its time-averaged velocity is exactly zero. The blocks are therefore boxes where the solver wrote or computed nothing, in a region that the design says is fluid. Only the fl05 family shows them (fl05 and its no-walls twin), not the exponent runs, the aim 30 run or the 0.5 mm runs. The blocks are far from the duct, so a global property of the mesh or of how the solver divides its domain is involved. <!-- unclear: the second thing to look at, the two builds of the 0.3 mm base grid that differed in the solid cells near the tip, is not explained in the source; it is noted here only as the source has it. -->

**The cause: the STL reader of OpenLB.** A dump of the material numbers of the grid (`DUMP_GEOMETRY=1` in `openlb_case/stock_fan`) shows the two boxes as wall in the solver's own geometry. The case reads the fluid STL with `RayMode::Robust`. This mode decides inside or outside once for each octree leaf (a block of the solver's internal subdivision), from three rays, and it gets two leaves of this mesh wrong: 32 x 16 x 16 and 32 x 24 x 16 cells.

The other modes (FastRayZ, X, Y, DoubleRay) classify the blocks as fluid, but each has errors of its own elsewhere. An independent test, VTK's enclosed-points check, was run on the 21,126 cells where any mode disagrees with Robust. Robust is wrong on 19,638 of them. A majority vote of Robust, FastRayZ and FastRayX is wrong on 595. The single fast modes are wrong on 668 to 1,043, all at the surface cells.

`DUMP_RAYMODE=0` selects the majority vote, which removes both blocks. The default is unchanged. The better fix, not yet built, is to classify the cells outside the solver and pass it a mask.

Ruled out on the way: the rotation of the hot end, the cuboid decomposition and the non-manifold edge (section above).

**The guard.** `duct/check_stray_solid.py` is now a stage of the post-processing, and it stops a run that has these blocks, so that such a run cannot be read as a result. The 0.5 mm fl05 run passes it, with the solid share beside the tip at 0.002 and 0.0. The defective 0.3 mm run fails it, at 0.27 and 0.40.

**The assembly with the air.** The next picture draws the duct, the hot end and the bed cone with streamlines of the stored velocity field, for the two no-walls runs at 0.3 mm. `duct/render_assembly_flow.py` makes it. On the left, `v2_fs_t35_fl05_off` carries the extra solid blocks beside the nozzle tip; the vertical streamline that falls from the mouth is their effect. On the right, `mo_aim_30` is the no-walls aim 30 run on a clean grid.

![The assembly with streamlines, two no-walls runs at 0.3 mm.](../images/mouth/r1_assembly_flow.png)

*Compare the left and right panels: the falling streamline below the mouth appears only on the left, where the blocks are.*

## 6. How far the numbers can be trusted

| check | what it shows | limit |
| --- | --- | --- |
| Exterior removed (section 3) | net within 0.4 % and duct flow within 0.3 % of the flange version, at aim 20.3 and 15 | fl05 family only, at 0.5 mm; the fan flow changes by 2 to 3 % |
| Fluid STL volumes of the designs | 403,202 against 403,255 mm3 for the defective and the clean design | equal volume does not show a misread region, which is what the blocks are |
| Rerun of the defective 0.3 mm run | the blocks reproduce | the same code and the same reader, so it does not test the cause |
| Solid share beside the tip (guard) | 0.002 and 0.0 for the 0.5 mm fl05 run; 0.27 and 0.40 for the defective 0.3 mm run | it detects this signature only, not every possible error |
| Ray-mode test, VTK enclosed-points | Robust is wrong on 19,638 of 21,126 disputed cells; the majority vote on 595 | a third, independent classifier of the same cells, not an exact reference |
| Finer-grid numbers (section 2) | the order of the 0.5 mm designs holds at 0.3 mm | the 0.3 mm runs are float; the fl05 design at 0.3 mm has no clean baseline |
| OpenFOAM against LBM path (section 4) | jet path agrees within about 0.5 mm over 16 mm, and within 0.8 mm for the two usable designs | the RANS mesh is 0.8 mm with no refinement; the speeds differ; no field-based score |
| OpenFOAM aim ranking (section 4) | the ridge differs by at most 0.4 mm between aim 30 and aim 20.3 | the ridge is not the score, so the ranking is not tested |
| Coanda search (sections 2 and 4) | no lift toward a lip or the nozzle in the clean runs | resolution is 0.4 mm in the RANS check; the finer-grid Coanda check has not been run |
| Unusable runs (section 4) | mo_aim_15 and co_lip2_e5 are excluded | cause not found; they need a rerun |

## Limits of this analysis

- The lattice-Boltzmann results at 0.3 mm are float runs, and float results can differ by up to 15 % between CPU and GPU in some sectors. The 0.5 mm results with the same design are the reference for comparison.
- Only the clean 0.3 mm runs are listed. There is no clean fl05 baseline at 0.3 mm, so the blocks cannot be separated from the design's own effect at that grid.
- The no-walls controls are at 0.5 mm, and the finer-grid controls with and without walls have not been run.
- The OpenFOAM runs are steady snapshots at 0.8 mm or 0.6 mm base cells, with wall functions, and their speeds are not compared with the lattice-Boltzmann speeds. The check of the aim ranking is not valid, because the score is not computed on the OpenFOAM field.
- The defect's better fix (a cell mask from outside the solver) is not built; the default ray mode is unchanged.

## Where the data comes from

- Designs and builder: `duct/params/v2_fs_t35_fl05.json`, `duct/geom/spec.py`, `duct/base_v2_cq.py`, `tests/test_exterior_offset.py`; the stages are described in `docs/BUILDER_WALKTHROUGH.md`.
- Scores: `sim/post_v2.py`, `duct/score_v2.py`, `designs/split_duct_v0/DESIGN.md`.
- Finer-grid runs: `duct/pipeline.py --dx 0.3 --precision float`; jet direction: `duct/mouth_jet.py --scenario cone12_d0.3_f2_gpu_t060`; viscosity setting from `FINE_GRID_AND_CROP.md`.
- Second solver: `cfd/README.md`, `cfd/pins.env`, `cfd/jet_slice.py`; `mise run cfd:setup`, `cfd:case`, `cfd:run`, `cfd:reconstruct`; the case files written by `build_case.py` and `headless.py` (`cfd/`).
- Stray blocks: `openlb_case/stock_fan` (`DUMP_GEOMETRY=1`, `DUMP_RAYMODE=0`), `duct/render_solid_blocks.py`, `duct/check_stray_solid.py`, `duct/render_assembly_flow.py`; figures `images/mouth/j4_slices_hires.png`, `a3_solid_blocks.png`, `a3_solid_blocks_closeup.png`, `f1_foam_vs_lbm.png`, `r1_assembly_flow.png`.
- Full text of the analysis: `docs/MOUTH_ANALYSIS.md` (sections 10, 11, 11.1 and 13).
