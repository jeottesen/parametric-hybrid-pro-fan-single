# aneurysm3d STL example: OpenLB vs lbmpy (4 threads, 12000 steps = 0.5 s physical, same units/BCs/inflow ramp)

| | OpenLB 1.9.0 (stock example, unmodified) | lbmpy 2.1.1 (my port, cumulant) |
|---|---|---|
| wall time | 190 s (180 s measured) | 647 s (571 s of stepping + setup) |
| steps per second | ~67 | 21 |
| grid handled | sparse cuboids, ~1.2M nodes of 2.0M | dense 152x99x133 = 2.0M cells (1.5% fluid) |
| throughput | 3.3 MLUPs (per fluid voxel) | 42 MLUPS (dense cells), 0.63 (fluid cells) |
| flow at physT 0.4 s | avgRho 1.0222, avgEnergy 8.72e-5, max CFL 0.075 (sensible) | DIVERGED: avgRho 116 (12152 at the end) |

lbmpy diverged: density rises from the start near the inlet (max 1.02 at step 100, 2.2 at step 600), min stays exactly 1.0. Geometry checked: inlet and all four outlets touch the one main
fluid region (29780 of 29938 cells). So the likely culprit is my boundary setup (FixedDensity outlets / UBB cap cells), not verified. Per-step cost numbers are still valid.
