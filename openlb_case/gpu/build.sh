#!/bin/bash
# Build the GPU OpenLB tree and the GPU solver cases inside the CUDA 12.4 devel image (the last CUDA major with Pascal sm_61; it ships g++-11, make and nm, so no network is needed).
# usage: openlb_case/gpu/build.sh [case ...]   (default: stock_fan_gpu)   env: JOBS (default 2, about 1.5 GB per g++ job), MEM (default 3500m), CPUS (default 0,1),
#   NAME=<job>: run detached as container <job>, output in /home/claude/workspace/<job>.log (for builds longer than a few minutes)
# The OpenLB core and its embedded dependencies (zlib, tinyxml2) are rebuilt when config.mk (copied from third_party_config/openlb-gpu-config.mk) or the image
# changes (stamp: build/toolchain.stamp); libraries built against another glibc fail at the final link.
set -e; cd "$(dirname "$0")/../.."; ROOT=$(pwd); IMG=docker.io/nvidia/cuda:12.4.1-devel-ubuntu22.04
OLB=$(readlink -f third_party)/openlb-1.9.0-gpu; [ -d "$OLB" ] || { echo "no GPU OpenLB tree at $OLB (copy of the 1.9.0 release, see scripts/setup.sh)"; exit 1; }
cmp -s third_party_config/openlb-gpu-config.mk "$OLB/config.mk" || cp third_party_config/openlb-gpu-config.mk "$OLB/config.mk"
podman image exists $IMG || podman pull $IMG
CASES=${*:-stock_fan_gpu}; J=${JOBS:-2}
RUN=(podman run --rm); LOG=/dev/stdout; [ -n "${NAME:-}" ] && { RUN=(podman run -d --name "$NAME"); LOG=/home/claude/workspace/$NAME.log; }
exec "${RUN[@]}" --userns=keep-id --network=none --memory=${MEM:-3500m} --memory-swap=${MEM:-3500m} --cpuset-cpus=${CPUS:-0,1} \
  -v "$ROOT":"$ROOT" -v "$OLB":"$OLB" -v /home/claude/workspace:/home/claude/workspace -w "$ROOT" -e OLB_ROOT="$OLB" $IMG timeout 5400 bash -c "
  exec > $LOG 2>&1; set -ex; date
  STAMP=\"$IMG \$(md5sum < $OLB/config.mk)\"
  if [ \"\$(cat $OLB/build/toolchain.stamp 2>/dev/null)\" != \"\$STAMP\" ]; then make -C $OLB clean-core >/dev/null; make -C $OLB/external clean >/dev/null; make -C $OLB/external; make -C $OLB -j$J core; echo \"\$STAMP\" > $OLB/build/toolchain.stamp; fi
  for c in $CASES; do make -C openlb_case/\$c -j$J; done; date"
