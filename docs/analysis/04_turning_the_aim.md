# Turning the aim: how far the mouth can face, and why it faces about 12 degrees

The aim is the direction in which the air leaves the duct's mouth, the small opening beside the nozzle. Turning the aim up and down works as intended, but turning it left or right is limited by the outer surface of the duct and by the way the builder rotates the cross-sections, so the default mouth faces about 12 degrees to the right whatever azimuth is asked for.

Contents: 1 What turning the aim means · 2 How far the aim can turn · 3 How the aim is turned · 4 Why the mouth faces about 12 degrees · 5 What that does to the search · 6 Proposal (not built) · 7 The fold test and why 12 stations hide folds · Limits of this analysis · Where the data comes from

## 1. What turning the aim means

The passage (the inside of the duct, through which the air flows) follows a centre line from the blower outlet to the mouth. The centre line is one cubic Bezier curve, which is a smooth curve set by four points: a start point P0 at the blower outlet, an end point P3 at the centre of the mouth, and two handles P1 and P2 that set the direction of the curve at each end. The aim is the direction of the last handle, so it decides how the air arrives at the mouth. Two angles set it:

- **elevation** (`path.aim.elev`): degrees below horizontal.
- **azimuth** (`path.aim.az`): degrees around the vertical axis, measured from -y, which is the direction away from the blower. 0 is away from the blower, and positive values turn toward +x.

In plain words, the three ways a direction can turn are:

- **pitch**: tipping the nose up or down. In this analysis this is the elevation.
- **yaw**: turning left or right about the vertical axis. In this analysis this is the azimuth.
- **roll**: rotating about the direction of travel. The builder has no roll parameter. It keeps the floor of the duct level for printing by pointing a floor direction (**u**) down in the world and projecting it into each cross-section (see [BUILDER_WALKTHROUGH.md](../BUILDER_WALKTHROUGH.md), stage 2).

Three words from the builder are used throughout:

- A **section** is a flat outline of the duct cut across the passage, perpendicular to the centre line.
- A **station** is one position along the centre line at which a section is actually drawn. The surface (the **loft**) is built through the stations, and a loft is the surface that passes through a series of section outlines.
- A **frame** is the set of three directions at one point of the centre line (along the flow, the floor direction and the side). Sections are placed on the path using frames.

The **mouth plane** is the flat plane of the mouth opening. When this analysis says the mouth "faces" an angle, it means the direction of that plane. A **fold** is a loft that doubles back on itself where a section turns too fast. The builder counts a fold as an invalid shape.

The coordinates are the nozzle frame in millimetres, with z pointing up and the blower on the +y side (see [GLOSSARY.md](../GLOSSARY.md), section 1). The analysis uses the reference design `v2_fs_t35_fl05`, which is called fl05 below.

## 2. How far the aim can turn

The aim can turn freely toward the side the nozzle is on and not at all back toward the blower. With fl05's walls, the exterior (the outer surface of the duct) limits the aim to 20 degrees straight ahead and to 35 degrees toward +x. The passage itself only folds once the aim points back toward the blower.

The question was which aims build. The aim was set to every combination of 13 azimuths (-180 to 180 degrees in 30 degree steps) and 14 elevations (-5 to 60 degrees below horizontal). The spec allows -5 to 45 degrees, so the rest is rejected. The exit point, the path handles, the mouth and the walls stay as they are in fl05. Each combination is checked with the same gates as the path search in [03_mouth_shape_and_position.md](03_mouth_shape_and_position.md), and the passage fold (air loft) is kept apart from the exterior fold (outer loft). Three constructions were compared:

- fl05 with its **flange** (the wide flat plate where the duct leaves the printhead base) and a smooth blend from the plate into the tight outline around the passage;
- fl05 with the entry rectangle;
- fl05 with the **offset exterior** (`exterior.mode offset`): the air shell grown outward by the wall thickness, with no flange. Called "fl05 without walls" in the fold table of section 7; this is the design `v2_fs_t35_fl05_off`.

![the aim turned in every direction: ok, exterior-only fold, passage fold, other, for the flange exterior, the entry rectangle and the offset exterior](../images/mouth/m4_angle_maps.png)

*Each map shows one construction, with the asked azimuth across and the elevation up. Compare the three maps: the offset exterior opens the most cells, and the purple cells are the ones the builder refuses.*

The table gives, for each azimuth, the highest aim elevation that builds. Every lower elevation down to -5 also builds unless the table says otherwise. The last column names what stops the rest. Values are in degrees.

| azimuth | fl05 (flange) | with the entry rectangle | offset exterior | what stops the rest |
| --- | --- | --- | --- | --- |
| 0 (away from the blower) | 20 | 20 | 30 | exterior |
| +30 | 30 | 30 | 40 | exterior |
| +60 | 35 | 35 | 45 (the spec limit) | exterior |
| +90 (toward +x) | 35 | 30 | 45 (the spec limit) | exterior |
| -30 | 10 | 5 | 20 | exterior |
| -60 | 0 | -5 | 10 | exterior |
| -90 (toward -x) | none | none | 10 | exterior |
| -120 | none | none | none | exterior, and above 30 degrees the builder refuses the path (within 11 to 17 degrees of vertical, the level-floor frame is ill-defined) |
| +120 | none | none | none | exterior; the passage folds at elevations of 0 and below |
| +150, +180, -150, -180 | none | none | none | the passage folds at 9 to 10 of 11 elevations (the aim points back at the blower) |

- **Passage folds only in the back half.** All 37 passage folds in each construction are at azimuths of 120 degrees and beyond (toward the blower). In the front half-plane (-90 to +90 degrees) the air loft never folds at any elevation up to 45 degrees. The limits the aim has in front of the nozzle are therefore limits of the exterior, not of the passage.
- **The exterior sets everything else.** The flange blend limits the elevation at 0 degrees azimuth to 20 degrees. The offset exterior, which has no blend, gains 10 degrees there and at +30, gains 10 at +60 and +90 (up to the spec's 45), and opens the whole -90 side up to 10 degrees. Beyond that, the offset exterior still folds on the inside of tight bends (aim 35 and 40 at 0 degrees): the passage bend is tighter than the wall thickness there.
- **The entry rectangle costs a little.** 35 cells build against 38 for fl05 (the cells at azimuth +90 and elevation 35, at -30 and elevation 10, and at -60 and elevation 0). There is never a passage fold more or less.
- The other cells in the polar maps (purple) are the builder refusing the path near vertical, and the wall check failing at one to three cells.

## 3. How the aim is turned

The aim bends the path, but not the sections. Up and down, the approach works: the mouth follows the elevation exactly. Left and right, it does not. With the builder's default settings, the mouth plane faces about 12 degrees whatever azimuth is asked. The aim scan in section 2 therefore measured paths whose mouth did not turn.

**How the rotation is done.** Turning the aim swings the last handle about P3. P0, P3 and both handle lengths stay where they are, so the centre line bends differently and its end tangent points where asked. It does, to 0.2 degrees, at every azimuth from -90 to +90. The sections are then placed along the curve by frames (`_frames_from`). The pitch follows the tangent exactly. The yaw is rate limited: the change in yaw between two stations is at most `path.yaw_rate_k` times the step along the path divided by the half width of the passage there (default `k` = 0.08). This keeps the far edge of a wide outline from moving backwards between two stations, which would be a fold. Over the roughly 20 mm of path where the tangent turns, the rule lets the sections yaw only about 12 degrees.

![side view: the aim 0 to 40 degrees below horizontal, the passage cut through the mouth centre](../images/mouth/a1_side_view.png)

*The side view shows the passage cut through the mouth centre for aims from 0 to 40 degrees below horizontal. Check that the mouth plane follows the aim while the passage widens behind the mouth.*

![top view: the aim turned from -60 to +90 degrees, default frames above, a higher yaw-rate limit with the offset exterior below](../images/mouth/a2_top_view.png)

*The top view shows the aim turned from -60 to +90 degrees. In the upper panel (default frames) the dashed end tangent turns while the red mouth plane stays near 12 degrees; the lower panel (offset exterior, higher yaw-rate limit) is the one to compare for whether the mouth plane turns.*

- **Up and down (side view).** The mouth plane's elevation equals the asked elevation, within 0.0 to 0.1 degrees. The passage is a bowl that widens behind the mouth (y 18 to 30 mm) and narrows to the mouth. The exterior turns orange at 30 and 40 degrees because the outer shell folds against the flange blend. The passage itself does not fold.
- **Left and right (top view).** The path's end tangent turns to the asked azimuth, while the mouth plane stays at 9 to 12 degrees. The jet follows the walls, so it would not turn either. The aim-10 variant in [02_air_contact_and_coanda.md](02_air_contact_and_coanda.md) showed the jet following the walls, not the nominal aim.
- **Raising the yaw-rate limit lets the mouth turn, at a price.** The table gives the mouth plane azimuth reached and the verdict, at an elevation of 20.3 degrees. Each column is one value of `k`. Each cell reads "azimuth reached / verdict".

| asked azimuth | k = 0.08 | k = 0.15 | k = 0.2 | k = 0.3 | k = 0.45 | k = 0.6 | k = 1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **flange exterior** | | | | | | | |
| 15 | 12 / ok | 20 / ok | 25 / exterior fold | 30 / exterior fold | 26 / exterior fold | 23 / exterior fold | 17 / passage fold |
| 30 | 12 / ok | 22 / ok | 29 / ok | 34 / exterior fold | 32 / exterior fold | 31 / exterior fold | 30 / passage fold |
| 45 | 12 / ok | 22 / ok | 29 / ok | 43 / exterior fold | 45 / exterior fold | 45 / exterior fold | 45 / passage fold |
| 60 | 12 / ok | 22 / ok | 29 / ok | 43 / exterior fold | 60 / exterior fold | 60 / exterior fold | 60 / passage fold |
| 90 | 12 / ok | 22 / ok | 29 / exterior fold | 44 / exterior fold | 66 / exterior fold | 75 / exterior fold | 84 / passage fold |
| **offset exterior** | | | | | | | |
| 15 | 12 / ok | 20 / ok | 25 / ok | 30 / ok | 26 / exterior fold | 23 / exterior fold | 17 / passage fold |
| 30 | 12 / ok | 22 / ok | 29 / ok | 34 / ok | 32 / exterior fold | 31 / exterior fold | 30 / passage fold |
| 45 | 12 / ok | 22 / ok | 29 / ok | 43 / ok | 45 / exterior fold | 45 / exterior fold | 45 / passage fold |
| 60 | 12 / ok | 22 / ok | 29 / ok | 43 / ok | 60 / ok | 60 / exterior fold | 60 / passage fold |
| 90 | 12 / ok | 22 / ok | 29 / ok | 44 / ok | 66 / ok | 75 / exterior fold | 84 / passage fold |

- **Reading the table.** With the flange exterior, the mouth can turn 22 degrees fold-free at k = 0.15, or 29 degrees at k = 0.2, and no further. The offset exterior reaches 44 degrees at k = 0.3, and 60 to 66 degrees at k = 0.45 for aims of 60 to 90 degrees. At k = 1 the sections follow the tangent (up to 84 degrees), and the passage itself folds.
- **Turning left is worse.** For asked azimuths of -90 to 0 degrees, the mouth faces 6 to 31 degrees to the right at every k (at k = 0.3 it is 26 to 31; at k = 1 it is 6 to 17). The frames cannot be made to face left at all. This matches the empty left half of the polar maps in section 2.
- **Consequence for the design.** The azimuth of the jet is not a parameter of the current builder. The path turns, the mouth does not, and the sections between them are sheared. A split duct (two arms, one on each side of the nozzle) would need arms whose mouths face the nozzle from the left and from the right.

## 4. Why the mouth faces about 12 degrees whatever is asked

The mouth of fl05 is not aimed by the aim parameter. Its mouth plane faces +11.7 degrees, to the right, at every asked azimuth from -60 to +15 degrees with the default `k`. That number is the direction of the blower's entry. The frames start at the entry's yaw and cannot leave it fast enough, so the 11.7 degrees is inherited from the entry and is not a design choice.

The reason the frames cannot leave it fast enough is a rule of geometry. A section stays fold-free only while the bend radius of the path is at least the half width of the passage at that point, because the inside edge of a wide section would otherwise move backwards. Turning the mouth plane by an angle d_psi therefore needs about d_psi multiplied by the half width of path length. The passage is widest (a bowl, with a half width of 10 to 15 mm) exactly where the path has room to turn, and it is narrow only in the last few mm. The yaw-rate limit `path.yaw_rate_k` is this rule with a safety factor. At k = 1 the frames follow the tangent and the passage folds instead of the frames lagging behind it.

## 5. What that does to the search

The search space has `exit_x_center` in [-4, 4] mm, and `aim_az` is fixed at 0 (`duct/search_space.py`). The aim should point at the nozzle. From a mouth centre at (x_c, y), the azimuth of the nozzle tip is atan2(-x_c, y), which is the angle, measured from the direction away from the blower, of the line from the mouth to the tip. For fl05 (x_c = -3.67, y = 14.77) this is +14 degrees. The entry's 11.7 degrees therefore happens to be about right, and fl05 works.

To test this, only `exit.x_center` was changed on fl05, with the default frames and the flange exterior:

| x_c | mouth plane faces | needed to face the tip | off by | verdict |
| --- | --- | --- | --- | --- |
| -4 | +10.7 | +15.2 | -4.5 | ok |
| -2 | +11.3 | +7.7 | +3.6 | exterior-only fold |
| 0 | +12.0 | 0.0 | +12.0 | exterior-only fold |
| +2 | +12.6 | -7.7 | +20.3 | exterior-only fold |
| +4 | +13.3 | -15.2 | +28.4 | exterior-only fold |

A mouth at x_c = +4 needs -15 degrees and gets +13 degrees, so the jet crosses the nozzle's plane 7.5 mm to the side of the tip. The right half of the searched x range is therefore aimed away from the nozzle by construction. In the left half the aim is right only by accident.

Two grids confirm the picture.

- **Grid 1** (6,856 cells: aim azimuth -60 to 60 degrees, elevation 15 to 30 degrees, k from 0.08 to 1, a straight tube of 0, 4, 8 or 12 mm at the end of the path, and lead-in and lead-out factors). A cell counts when the verdict is ok and the mouth plane is within 2 degrees of the tangent. 27 cells do, all with a tube of 0 and an aim to the right (30 to 60 degrees, k from 0.2 to 0.45). With a tube of 4 mm, 2 of 1,716 cells count, and with tubes of 8 and 12 mm none do. The tube moves the bend into the bowl, so the passage folds even where the frames follow.
- **Grid 2** (1,920 cells, elevation 20.3 degrees, k of 0.45 and 1, shrink start from 0 to 0.85, shrink exponent from 0.5 to 4, and the lead factors as above). No cell is fold-free and facing the aim at any azimuth from -45 to +15 degrees. The cells that do face the aim (within 2 degrees) number 0 at -45, 8 at -30, 33 at -15, 80 at 0 and 151 at +15 degrees. Every one of them is a passage fold. The path handles and the shrink profile cannot produce a left-facing mouth.

## 6. Proposal (not built)

The items below are a proposal. None of them is in the code.

1. Derive the aim azimuth from the mouth centre, toward the nozzle tip with the PX offset (PX is the point on the nozzle axis, a little below the nozzle tip, that the jet is aimed at; the PX offset is how far below the tip that point is), instead of fixing it at 0. Add a check that fails when the mouth plane is more than 2 to 3 degrees off the aim. Today the frames lag silently. The parameter layers in [BUILDER_WALKTHROUGH.md](../BUILDER_WALKTHROUGH.md) require that a check fails rather than correcting silently.
2. Until the passage can turn, restrict `exit_x_center` to the side the entry yaw serves (x_c <= 0, about -6 to 0), or take the y range of the mouth into account.
3. To let the mouth face other directions, the width of the passage has to follow the path, so that the half width is at most the bend radius. The other option is to turn the entry first: a body whose width is limited by its curvature, or a second entry orientation for the mirrored arm of the split duct. The first option changes the passage layer and costs flow area where it applies. It needs the scorer, and it should be taken together with the scorer analysis.

**Three curves instead of one.** Section 3 suggested splitting the path the way the duct is built: an entry (a constant: the blower's rectangle, straight for a few mm), a body (a free curve that carries the air to the neighbourhood of the nozzle and folds only for geometric reasons), and a mouth (a short, nearly straight piece of fixed length whose axis is the aim, with walls that converge to the mouth). In this picture the jet follows the mouth segment by construction, and the yaw-rate limit only has to hold in the body, where the section is large and the turning gentle. This matches the control sections and loft stations of the design notes and the finding that the jet's direction is set by the last 3 to 6 mm of the walls (see [02_air_contact_and_coanda.md](02_air_contact_and_coanda.md)).

The simplest version of this split was built to test it: the last 4 to 12 mm of the path as a straight tube along the aim, and the body as a cubic curve that ends tangent to it (a `path.mouth` option in `_curve`, joined C1, meaning the direction and the bend are continuous at the join). It did not help, so it is not in the code. Grids 1 and 2 in section 5 are the measurements behind this.

## 7. The fold test and why 12 stations hide folds

The default `n_stations` is 12, and `RANGES` allows at most 60. The fold test (`geom.invariants.fold_report`, `path_study.fold_margins`) compares the outlines of consecutive stations, so it can only see what 12 polygons show. A polygon here is a closed outline of straight edges, one per station. The test therefore sees only the coarse sampling of a smooth design, not the design itself.

`path_study.fold_rate` repeats the test at any number of stations. It divides the advance of the worst vertex by the path length between the two stations. The number does not shrink as the stations get closer together. A rate of 1 means the vertex keeps up with the centre line, 0 means it stands still, and a rate below 0 means the loft folds back. The minimum rate at 12, 60 and 240 stations, for the air passage and for the outer shell, is:

| design | air | outer shell |
| --- | --- | --- |
| fl05 without walls (offset exterior) | +0.23 / +0.21 / +0.21 | +0.06 / +0.03 / +0.03 |
| fl05 with the flange exterior | +0.23 / +0.21 / +0.21 | +0.02 / **-0.001** / **-0.002** |
| mo_aim_25 | +0.21 / +0.19 / +0.19 | +0.04 / +0.002 / +0.001 |
| mo_aim_30 | +0.20 / +0.17 / +0.17 | +0.02 / **-0.03** / **-0.03** |
| mo_aim_40 | +0.16 / +0.12 / +0.12 | -0.05 / -0.08 / -0.08 |
| m_n_6 (exponent 6) | +0.22 / +0.20 / +0.20 | +0.02 / **-0.01** / **-0.01** |
| m_n_10 (exponent 10) | +0.21 / +0.19 / +0.19 | +0.01 / **-0.02** / **-0.02** |

The columns give the minimum rate at 12, 60 and 240 stations, in that order.

- The rate has converged at 60 stations: 60 and 240 agree to three decimals. So 60 is the cheap dense test, at about 0.5 s per design.
- Of the 16 designs checked (the reference, the aim, exponent and lip variants), 8 change their verdict between 12 and 60 stations. All 8 change from ok to a fold of the outer shell. The passage of the designs without a lip never folds (its air rate is 0.12 or more). The 12-station verdict is a statement about a 12-polygon loft, not about the smooth shape the parameters describe. Where the continuous design folds, the polygon loft cuts across the overlap.
- The designs with an exit lip (`co_lip*`, a rounded flare at the very end of the mouth) show passage folds at 24 stations and more. This comes from the builder, not from the design. The six flare stations of the lip start `lip_r` behind the exit, and when there are many stations the interior ones come closer than that, so the stations run out of order. Dense stations need the interior ones dropped inside `lip_r` of the exit.
- **Consequence for section 4.** The left-aim folds, all in the passage, are real at every station count tried: 12 to 60 stations, 272 cells, with margins of -1.2 to -0.3 mm and never positive. (The margin is reported as negative for a fold; its exact definition is in `path_study.fold_margins`.) The coarse test does not explain them. What it hides are smaller folds elsewhere.

## Limits of this analysis

- These are geometry results: whether an aim builds, and whether a loft folds. No airflow simulation is part of these sections, so they do not show that a turned mouth would cool better or worse.
- The polar maps in section 2 sample 13 azimuths and 14 elevations. The cells in between were not measured.
- The k table in section 3 is at one elevation (20.3 degrees). Grids 1 and 2 in section 5 cover the elevations and k values named there, and no others.
- The mouth-facing criterion within 2 degrees of the tangent is a choice made for the grids. It is not a tolerance from the builder.
- The fold-rate table covers the designs listed, not every design in the search. Of the 16 designs checked, 8 change verdict between 12 and 60 stations.
- The three-curve split was tested only in the simplest form, a straight tube at the end of the path. Other forms were not tested.
- The rule that the yaw rate is limited by the half width is the builder's rule with its default safety factor (`k` = 0.08). Its effect on the passage's flow is not measured here.

## Where the data comes from

- `docs/MOUTH_ANALYSIS.md`, sections 8, 9, 12 and 12.1 (the source of every number in this document).
- `duct/params/v2_fs_t35_fl05.json` (the reference design, `exit.y` and `exterior.mode offset` for the offset construction).
- `duct/search_space.py` (`exit_x_center` in [-4, 4] and `aim_az` fixed at 0).
- `duct/mouth_yaw_grid.py` (the second grid, section 5).
- `duct/base_v2_cq.py` (the builder functions `_curve`, `_frames_from` and `_frames3d`, and `frame_at`, as named in [BUILDER_WALKTHROUGH.md](../BUILDER_WALKTHROUGH.md)); `path.yaw_rate_k` and the `path.mouth` option.
- `geom.invariants.fold_report`, `path_study.fold_margins` and `path_study.fold_rate` (the fold tests of section 7).
- `tests/test_fold_rate.py` (the fold-rate measurements at 12, 60 and 240 stations).

<!-- unclear: the script that runs the aim scan of section 2 (13 azimuths by 14 elevations, three constructions) is not named in the source. -->
<!-- unclear: the script that runs the first grid (6,856 cells, section 5) is not named in the source; only the second grid's script is. -->