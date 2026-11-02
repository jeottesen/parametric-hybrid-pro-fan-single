# hybrid-fan-airflow

Local-only repo (no remote on purpose): CPU lattice-Boltzmann airflow test of the BigBox Hybrid print-cooling fans over a simulated print bed.
Geometry comes from the E3D BigBox model and the owner's files (personal use); it is tracked in `data/`; solver grids and fields (`runs/*.npz`) are not.
Solver and memory cap are carried over from `docs/airflow-sim` of the Hero Me analysis (D3Q19 BGK, numba). Read its limits before trusting any number:
imposed flow, artificially high viscosity, 1 mm-class cells, approximate sock.
