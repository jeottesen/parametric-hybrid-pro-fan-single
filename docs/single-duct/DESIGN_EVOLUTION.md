# How the v0 duct changed

Six steps from the stock parts to the v0 duct, one picture each, then two animations that flip through every duct. Every picture is a simulation or a render made at the time; the [findings](FINDINGS_0.1.0.md) say what the final duct achieved and the [history](../HISTORY.md) tells the story around it.

## 2 Nov 2026 · The stock duct
The stock Hybrid mount puts four narrow stripes of fast air on the bed, with the mouths in a row beside the nozzle. This run has the fan seated 7 mm deeper, the mount in its original slot, a 0.5 mm grid and the bed 0.3 mm below the nozzle.

![Air speed over the bed and a section through the stock mount](../../runs/stock_owner7_s0_0.5_g0.3.png)

*Look at the four separate stripes of fast air and how little of the bed they cover.*

## 2 Nov 2026 · The duct split off the mount
The mount was cut into a common base and a duct, so a new duct could be tried without redesigning the mount. The same cut was made on the stock mount and on the semicircular alternative.

![The stock mount and the semicircular alternative split into base and duct](../../runs/split_proposal_views.png)

*Look at the blue base, which stays, and the orange duct, which is what changes.*

## 6 Nov 2026 · Fin dropped, first search
The first ducts of our own have one wedge-shaped branch and no fin inside. Five of them were simulated with different mouth sizes; this is the second.

![A first duct on the mount base](../../designs/single_exit_v1/results/images/d1_part_views.png)

*Look at the single branch that flares from the mount into a flat rectangular mouth.*

## 7 to 8 Nov 2026 · Aim on the bed
The jet was hitting the heater block and the bed was poorly cooled. Aiming the duct 20 degrees and thinning the mouth gave a lower, flatter jet over a cone-shaped test bed (the combined batch, left; the control is on the right).

![An aimed duct against the control over a cone bed](../../designs/split_duct_v0/images/cmb_c20x_vs_control_cone.png)

*Look at the jet in the top views: it stays lower and flatter in the aimed duct.*

## 9 Nov 2026 · The bulge
A full search found trial 35, a smooth scoop whose floor bulges toward the bed because the mouth was fixed in place while the path ran low. Blending the floor up by about 1 mm (orange) trimmed the bulge.

![Trial 35 and the same duct with its floor trimmed](../../designs/split_duct_v0/images/fs_t35_vs_fl10_silhouettes.png)

*Look at the floor, where the orange outline sits above the grey one.*

## 11 Nov 2026 · The final v0 duct
A gentler floor blend (0.5) of the same trial gave the duct chosen as v0: a low, smooth, thin-mouthed scoop close to the bed.

![The final v0 duct on the mount base](../../designs/split_duct_v0/images/candidates_2026-11-11/v2_fs_t35_fl05_part_views.png)

*Look at the thin mouth and the smooth floor compared with the first duct above.*

## Flip through the designs

The ten-view renders of the duct alone, nine ducts in date order, from the first wedge-shaped duct to the final v0 duct.

![The duct alone, nine designs in date order](../images/evolution/part_views.gif)

*Look at how the mouth gets thinner and lower and how the duct turns into a smooth scoop.*

The six-view renders of the same ducts on the mount with the hot end, the blower and the bed.

![The duct on the mount, nine designs in date order](../images/evolution/assembly_views.gif)

*Look at how the duct stays close to the bed while the mount stays the same.*
