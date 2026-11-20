#!/bin/bash
# Build and run tests/gpu/cuda_smoke.c in a sibling container with the GPU passed through (CDI). No network, 1800 MB limit, 120 s timeout.
# usage: tests/gpu/run_cuda_smoke.sh [image]   (default localhost/claude-base: needs gcc; libcuda comes from the host via CDI)
cd "$(dirname "$0")/../.." || exit 1
ROOT=$(pwd)
IMG=${1:-localhost/claude-base}
exec podman run --rm --userns=keep-id --device nvidia.com/gpu=all --security-opt=label=disable \
  --memory=1800m --memory-swap=1800m --network=none \
  -v "$ROOT":"$ROOT" -w "$ROOT" "$IMG" \
  sh -c 'D=$(find / -name libcuda.so.1 2>/dev/null | head -1); [ -n "$D" ] || { echo "FAIL libcuda.so.1 not found (GPU not passed through?)"; exit 1; }
         mkdir -p /tmp/gpu && gcc -O2 -o /tmp/gpu/cuda_smoke tests/gpu/cuda_smoke.c -lm "$D" && timeout 120 /tmp/gpu/cuda_smoke'
