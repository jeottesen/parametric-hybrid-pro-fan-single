# How the v0 duct changed

Six steps from the stock parts to the v0 duct, one picture each, then two animations that flip through every duct. Every picture is a simulation or a render made at the time; the [findings](FINDINGS_0.1.0.md) say what the final duct achieved and the [history](../HISTORY.md) tells the story around it.

## 2 Nov 2026 · The stock duct
The stock Hybrid mount puts four narrow stripes of fast air on the bed, with the mouths in a row beside the nozzle. This run has the fan seated 7 mm deeper, the mount in its original slot, a 0.5 mm grid and the bed 0.3 mm below the nozzle.

![Air speed over the bed and a section through the stock mount](../../runs/stock_owner7_s0_0.5_g0.3.png)

*Look at the four separate stripes of fast air and how little of the bed they cover.*

Putting the parts together was hard for Claude. In these early renders of the semicircular shroud the fan is mounted wrong in both, and in the first one shown the V6 hot end clips through the shroud. The rest of the printhead came already placed from the manufacturer's STEP file, so only the parts Claude added went wrong. Claude believed the assembly was right until renders were made to check it, which is why every later stage was checked with renders.

![The semicircular shroud on the carriage, with the hot end clipping through it](../../runs/alt_assembly2_bb_dual_shroud.png)

*Look at the V6 hot end inside the shroud and the fan mounted in the wrong place.*

![The semicircular shroud on the carriage, another wrong fan placement](../../runs/alt_assembly_bb_dual_shroud.png)

*Look at the fan, mounted wrongly again.*

## 2 Nov 2026 · The duct split off the mount
The mount was cut into a common base and a duct, so a new duct could be tried without redesigning the mount. The same cut was made on the stock mount and on the semicircular alternative.

![The stock mount and the semicircular alternative split into base and duct](../../runs/split_proposal_views.png)

*Look at the blue base, which stays, and the orange duct, which is what changes.*

## 6 Nov 2026 · Fin dropped, first search
The first ducts of our own have one wedge-shaped branch and no fin inside. Five of them were simulated with different mouth sizes; this is the second.

![A first duct on the mount base](../../designs/single_exit_v1/results/images/d1_part_views.png)

*Look at the single branch that flares from the mount into a flat rectangular mouth.*

Air speed of each of the five ducts (bottom row) against the stock Pro bracket and the semicircular shroud:

![Air speed of the five first ducts against the stock ducts](../images/evolution/flow_first_ducts.gif)

*Look at the bottom row: one strong jet along the bed where the stock ducts scatter the air.*

![Vertical air-speed sections of the stock ducts and the five first ducts](../../designs/single_exit_v1/results/images/airflow_sections_compare.png)

*Look at the single yellow jet in the rows of the new ducts.*

![Air speed at three heights above the bed](../../designs/single_exit_v1/results/images/layer_slices_compare.png)

*Look at the narrow band that curves past the nozzle and widens with height.*

![Streamlines of the stock ducts and the five first ducts](../../designs/single_exit_v1/results/images/airflow_streamlines_compare.png)

*Look at the tight bundle of streamlines in the new ducts against the scattered flow of the stock ones.*

## 7 Nov 2026 · Mouth longer, lower, narrower
The same duct was run over a flat bed and over a cone, which stands in for a print that rises toward the nozzle.

![The same duct over a flat bed and over a cone bed](../images/evolution/bed_shapes.gif)

*Look at how the jet reaches the cone in the right half of each picture.*

## 7 to 8 Nov 2026 · Aim on the bed
The jet was hitting the heater block and the bed was poorly cooled. Aiming the duct and thinning the mouth lowered the jet. Each picture sets a changed duct (left) against the control (right), the unchanged reference design run in the same batch.

![Aimed ducts against the control, flat and cone beds](../images/evolution/control_runs.gif)

*Look at the jet in the top views: it stays lower and flatter in the aimed duct.*

## 9 Nov 2026 · The bulge
A full search found trial 35, a smooth scoop whose floor bulges toward the bed because the mouth was fixed in place while the path ran low. Blending the floor up by about 1 mm (orange) trimmed the bulge.

![Trial 35 and the same duct with its floor trimmed](../../designs/split_duct_v0/images/fs_t35_vs_fl10_silhouettes.png)

*Look at the floor, where the orange outline sits above the grey one.*

## 11 Nov 2026 · The final v0 duct
A gentler floor blend (0.5) of the same trial gave the duct chosen as v0: a low, smooth, thin-mouthed scoop close to the bed.

![The final v0 duct on the mount base](../../designs/split_duct_v0/images/candidates_2026-11-11/v2_fs_t35_fl05_part_views.png)

*Look at the thin mouth and the smooth floor compared with the first duct above.*

Air speed of the three final candidates over a cone bed, the v0 duct last:

![Airflow of the final candidates](../images/evolution/candidate_flow.gif)

*Look at the bright jet along the bed, much the same in all three.*

## Flip through the designs

The ten-view renders of the duct alone, nine ducts in date order, from the first wedge-shaped duct to the final v0 duct.

![The duct alone, nine designs in date order](../images/evolution/part_views.gif)

*Look at how the mouth gets thinner and lower and how the duct turns into a smooth scoop.*

The six-view renders of the same ducts on the mount with the hot end, the blower and the bed.

![The duct on the mount, nine designs in date order](../images/evolution/assembly_views.gif)

*Look at how the duct stays close to the bed while the mount stays the same.*
