# OpenLB on the GPU (GTX 1070 Ti, Pascal sm_61)

`third_party/openlb-1.9.0-gpu` is a second copy of the OpenLB 1.9.0 release, configured by `third_party_config/openlb-gpu-config.mk`: `CPU_SISD GPU_CUDA`, float, `CUDA_ARCH=61`, mixed mode (g++-11 compiles the case, nvcc compiles the CUDA kernels it needs into `libolbcuda.so`). Everything builds and runs in `docker.io/nvidia/cuda:12.4.1-devel-ubuntu22.04`, the last CUDA major that supports Pascal, which already ships g++-11, make and nm (Ubuntu's apt mirrors are not on this machine's allowlist).

- `build.sh [case ...]`: builds the core, its embedded zlib/tinyxml2 and the cases (default `stock_fan_gpu`) inside the image. `NAME=<job>` runs it detached with a log in `/home/claude/workspace/<job>.log`. The core and deps rebuild when the image or the config changes (libraries built against another glibc break the final link).
- `run.sh <case> <run dir> -- <solver args>`: runs a GPU case with the GPU passed through, log in `<run dir>/run.log`; refuses to start while another container uses the GPU.
- `compare_metrics.py <ref.json> <cand.json>`: every metric of two `res.metrics_v2.json` files side by side, largest relative difference first.
- `snapshot_spread.sh <design> <run dir> [solver dir]`: post-processes every dump of a run on its own (how steady the averaged metrics are).
- `run.sh` and `build.sh` take `NAME=<job>` to run detached.
- `../stock_fan_gpu/`: the `stock_fan` case built for the GPU (its `stock_fan.cpp` is a symlink to the CPU case).

## Check against the CPU (2026-11-12)

fl05 (`v2_fs_t35_fl05`, cone, 0.5 mm, 0.06 s = 6000 steps, fan model 1, same fluid domain and post-processing; the CPU run's results were post-processed again with today's `sim/post_v2.py`):

| | CPU (2 threads, float) | GPU | difference |
|---|---|---|---|
| wall time | 845 s | 164 s (144 s with uncompressed dumps) | 5.2x (5.9x) faster |
| solver throughput | 23.6 MLUPS | 137 MLUPS average, about 207 between VTK dumps | |
| fan Q / dP | 0.626 L/s / 70.19 Pa | 0.622 L/s / 70.34 Pa | -0.6 % / +0.2 % |
| duct flow | 0.373 L/s | 0.369 L/s | -1.2 % |
| band mean speed / cooling power 0.6 | 1.932 / 1.325 | 1.941 / 1.331 | +0.5 % / +0.4 % |
| nozzle wash / hot-end wash | 0.274 / 0.119 m/s | 0.273 / 0.119 m/s | -0.5 % / -0.3 % |
| front_coverage over_mean | 0.560 | 0.577 | +3.0 % |
| single sector speeds | | | -9 % to +14 % |

Totals agree within about 1 %. Single sectors move by up to 14 % in both directions while their sum stays put, i.e. the jet's footprint shifts a little between sectors.

**Where the sector differences come from (2026-11-12).**
- Not averaging noise: the seven snapshots of each run differ by under 1 % per sector (`snapshot_spread.sh`).
- Not an unsettled run: a 0.24 s GPU run moves further from the CPU (sector 4: 3.25 at 0.06 s, 3.35 at 0.18-0.24 s and still rising; CPU 2.84). The flow has a slow mode, so sector values at 0.06 s are not fully settled on any platform.
- Same source on both sides (stock_fan.cpp unchanged since 2026-11-03, identical run headers). The fan-flow histories run parallel with the GPU about 0.6 % low from the first readings, which looks like a systematic difference rather than chaos.
- The GPU binary on OpenLB's plain CPU path (`OLB_PLATFORM=sisd`, one core, stopped after 600 steps) matches the GPU, not the stored CPU run:

| t | GPU | CPU_SISD (same binary) | stored CPU run (CPU_SIMD build) |
|---|---|---|---|
| 0.003 s | 0.0741935 L/s | 0.0741915 (-0.003 %) | 0.0742848 (+0.12 %) |
| 0.006 s | 0.244839 | 0.244649 (-0.08 %) | 0.245671 (+0.34 %) |

So the stored CPU results are the outlier, and the GPU agrees with OpenLB's reference scalar path. The CPU build differs in three ways: the vectorised CPU_SIMD collision, `FLOATING_POINT_TYPE=double` for the host-side arithmetic (the unit converter, functors, the fan force), and `-march=native`. Which one causes it is still open. Either way, single-sector metrics (and front_coverage, which is built from them) move by around 10 % on implementation details alone; the totals do not. `radial_aim.sector_low_share[5]` reads 0.77 against 0 because that sector's inward flux is about 1e-6 L/s in both runs (a ratio of noise).

**Repeatability and speed.**
- The GPU is repeatable, not bit-identical: two identical runs give the same fan state to six digits and every metric within 0.05 % (largest single-cell difference about 0.5 % of the peak speed; the reductions sum in a different order). Compare GPU results with GPU results.
- The VTK dumps were zlib-compressed by default, which took about 4 of the 7 s per dump and saved only a quarter of the disk (376 MB against 508 MB for seven dumps). `DUMP_COMPRESS` is now off by default (`=1` turns it back on; post-processing reads both and gives the same metrics). fl05 at 0.06 s: 144 s wall instead of 164 s, of which about 22 s setup (STL and curved walls), 97 s stepping (about 200 MLUPS, 9x the CPU) and 20 s dumps. Averaging on the device would save at most about 17 s more, so that was not done.
- Switches in `stock_fan.cpp` (defaults keep the old behaviour, except compression): `DUMP_FROM` (start of the dumps as a fraction of the run, default 0.75), `DUMP_DIV` (one dump every nT / DUMP_DIV steps, 24), `DUMP_COMPRESS` (0), `OLB_PLATFORM=sisd` (plain CPU path in any build). The fan ramps over the first quarter of the run, so runs of different length are not continuations of each other.

## Memory and the 0.25 mm grid (2026-11-12)

- fl05 at 0.5 mm (3.4 M cells): host 550 MB fixed (CUDA context and libraries) plus about 290 MB, VRAM 775 MB.
- fl05 at 0.25 mm (27 M cells, 312 x 416 x 209): VRAM was 2.7 GB during setup (the 8 GB card is not the limit), but host memory reached 3.65 GB and the run was killed (OOM) during lattice setup at limits of 3.5 GB and 4.5 GB, before step 0. OpenLB's setup (geometry, STL reader, Bouzidi walls) peaks above 4.5 GB on the host, which this 5.8 GB machine cannot give it next to the Claude container. So the full 0.25 mm domain does not run here, on the GPU or the CPU; the cropped window (`stock_crop`) is the route for fine grids.
