# OpenLB on the GPU (GTX 1070 Ti, Pascal sm_61)

`third_party/openlb-1.9.0-gpu` is a second copy of the OpenLB 1.9.0 release, configured by `third_party_config/openlb-gpu-config.mk`: `CPU_SISD GPU_CUDA`, float, `CUDA_ARCH=61`, mixed mode (g++-11 compiles the case, nvcc compiles the CUDA kernels it needs into `libolbcuda.so`). Everything builds and runs in `docker.io/nvidia/cuda:12.4.1-devel-ubuntu22.04`, the last CUDA major that supports Pascal, which already ships g++-11, make and nm (Ubuntu's apt mirrors are not on this machine's allowlist).

- `build.sh [case ...]`: builds the core, its embedded zlib/tinyxml2 and the cases (default `stock_fan_gpu`) inside the image. `NAME=<job>` runs it detached with a log in `/home/claude/workspace/<job>.log`. The core and deps rebuild when the image or the config changes (libraries built against another glibc break the final link).
- `run.sh <case> <run dir> -- <solver args>`: runs a GPU case with the GPU passed through, log in `<run dir>/run.log`; refuses to start while another container uses the GPU.
- `compare_metrics.py <ref.json> <cand.json>`: every metric of two `res.metrics_v2.json` files side by side, largest relative difference first.
- `../stock_fan_gpu/`: the `stock_fan` case built for the GPU (its `stock_fan.cpp` is a symlink to the CPU case).

## Check against the CPU (2026-11-12)

fl05 (`v2_fs_t35_fl05`, cone, 0.5 mm, 0.06 s = 6000 steps, fan model 1, same fluid domain and post-processing; the CPU run's results were post-processed again with today's `sim/post_v2.py`):

| | CPU (2 threads, float) | GPU | difference |
|---|---|---|---|
| wall time | 845 s | 164 s | 5.2x faster |
| solver throughput | 23.6 MLUPS | 137 MLUPS average, about 207 between VTK dumps | |
| fan Q / dP | 0.626 L/s / 70.19 Pa | 0.622 L/s / 70.34 Pa | -0.6 % / +0.2 % |
| duct flow | 0.373 L/s | 0.369 L/s | -1.2 % |
| band mean speed / cooling power 0.6 | 1.932 / 1.325 | 1.941 / 1.331 | +0.5 % / +0.4 % |
| nozzle wash / hot-end wash | 0.274 / 0.119 m/s | 0.273 / 0.119 m/s | -0.5 % / -0.3 % |
| front_coverage over_mean | 0.560 | 0.577 | +3.0 % |
| single sector speeds | | | -9 % to +14 % |

Totals agree within about 1 %. Single sectors move by up to 14 % in both directions while their sum stays put, i.e. the jet's footprint shifts a little between sectors. Whether that is the flow's own unsteadiness (the average covers only six snapshots in the last quarter) or a GPU/CPU difference is not settled yet. `radial_aim.sector_low_share[5]` reads 0.77 against 0 because that sector's inward flux is about 1e-6 L/s in both runs (a ratio of noise).

Of the GPU wall time, about 45 s are the six VTK dumps (the host writes them single-threaded); the stepping alone runs at about 207 MLUPS, 9x the CPU.
