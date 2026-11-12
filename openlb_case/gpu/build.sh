#!/bin/bash
# Build the GPU OpenLB tree and the GPU solver cases inside the toolchain container (openlb_case/gpu/Containerfile; built on first use, needs the network).
# usage: openlb_case/gpu/build.sh [case ...]   (default: stock_fan_gpu)   env: JOBS (default 2, about 1.5 GB per g++ job), MEM (default 3500m), CPUS (default 0,1)
# The OpenLB core is rebuilt only when build/lib/libolbcore.a is missing or older than config.mk (it is copied from third_party_config/openlb-gpu-config.mk).
set -e; cd "$(dirname "$0")/../.."; ROOT=$(pwd); IMG=hfa-openlb-gpu
OLB=$(readlink -f third_party)/openlb-1.9.0-gpu; [ -d "$OLB" ] || { echo "no GPU OpenLB tree at $OLB (copy of the 1.9.0 release, see scripts/setup.sh)"; exit 1; }
cmp -s third_party_config/openlb-gpu-config.mk "$OLB/config.mk" || cp third_party_config/openlb-gpu-config.mk "$OLB/config.mk"
podman image exists $IMG || podman build -t $IMG --network=pasta:-T,3128 --build-arg http_proxy=http://127.0.0.1:3128 --build-arg https_proxy=http://127.0.0.1:3128 openlb_case/gpu
CASES=${*:-stock_fan_gpu}; J=${JOBS:-2}
exec podman run --rm --userns=keep-id --network=none --memory=${MEM:-3500m} --memory-swap=${MEM:-3500m} --cpuset-cpus=${CPUS:-0,1} \
  -v "$ROOT":"$ROOT" -v "$OLB":"$OLB" -w "$ROOT" -e OLB_ROOT="$OLB" $IMG timeout 5400 bash -c "
  set -e
  if [ ! -f $OLB/build/lib/libolbcore.a ] || [ $OLB/config.mk -nt $OLB/build/lib/libolbcore.a ]; then make -C $OLB clean-core >/dev/null; make -C $OLB -j$J core; fi
  for c in $CASES; do make -C openlb_case/\$c -j$J; done"
