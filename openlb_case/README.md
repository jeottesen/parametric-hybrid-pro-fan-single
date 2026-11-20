# OpenLB stock-mount case

`stock/export_voxels.py` writes the voxel geometry of a numba-solver run, `stock/stock.cpp` runs it in OpenLB 1.9.0 (D3Q19, float, Smagorinsky BGK, SI units), `stock/postprocess.py` converts the time-averaged VTK back to the numba `_res.npz`
layout so `sim/post.py` / `sim/render_flow.py` give identical metrics. Build: `make -j4` in `stock/`. Run: `LATTICE_U=0.06 OMP_NUM_THREADS=4 ./stock --GEOM_DIR run_s0 --MAX_PHYS_T 0.06 --PHYS_CHAR_VISCOSITY 3e-4`.

Lessons: (1) real air viscosity is unstable at 0.5 mm cells (tau -> 0.5; cell Re ~400), so use ~20x air like the numba runs; (2) `boundary::LocalVelocity` on a tilted staircase inlet sheet delivered only 13% of the commanded velocity,
`dynamics::EquilibriumBoundarySecondOrder` (fixed rho and u every step) works; (3) steady state at 88 MLUPS on 4 threads, 6000 steps in about 3 min.
Result vs the numba solver, same voxels and flow: sector speeds, ring, probe box and plenum pressure all within 18-20% with identical side ratios (weakest/strongest 0.32 in both).
