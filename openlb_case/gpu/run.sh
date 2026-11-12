#!/bin/bash
# Run a GPU solver case in the CUDA 12.4 image with the GPU passed through: openlb_case/gpu/run.sh <case> <run dir> -- <solver args>
# e.g. openlb_case/gpu/run.sh stock_fan_gpu duct/out/d/<id>/sim/<run>/solver_gpu -- --GEOM_DIR <abs fluid dir> --MAX_PHYS_T 0.06 --PHYS_CHAR_VISCOSITY 3e-4
# Copies the binary and libolbcuda.so into <run dir> (tmp/ there gets the VTK output), log in <run dir>/run.log. The FAN_*, DUMP_*, LATTICE_U and OLB_PLATFORM variables pass through.
# env: MEM (default 2500m, host-side memory), CPUS (default 2,3), TIME (seconds, default 3600), NAME=<job> (run detached as container <job>; wait with podman wait). Only one GPU container at a time: refuses to start if another uses the GPU.
set -e; cd "$(dirname "$0")/../.."; ROOT=$(pwd); IMG=docker.io/nvidia/cuda:12.4.1-devel-ubuntu22.04
C=$1; D=$(mkdir -p "$2" && cd "$2" && pwd); shift 2; [ "${1:-}" = "--" ] && shift
B=openlb_case/$C; [ -x $B/${C%_gpu} ] || { echo "no binary $B/${C%_gpu}: build with openlb_case/gpu/build.sh $C"; exit 1; }
for id in $(podman ps -q); do podman inspect $id --format '{{range .HostConfig.Devices}}{{.PathOnHost}} {{end}}' | grep -q nvidia && { echo "another container is using the GPU: $(podman inspect $id --format '{{.Name}}')"; exit 1; }; done
mkdir -p $D/tmp; cp $B/${C%_gpu} $B/libolbcuda.so $D/
ENVS=(); for v in $(env | grep -oE "^(FAN_[A-Z_]+|DUMP_[A-Z]+|LATTICE_U|OLB_PLATFORM|INLET_[A-Z]+|CLOSE_YMAX|NO_BOUZIDI)="); do ENVS+=(-e "${v%=}"); done
RUN=(podman run --rm); [ -n "${NAME:-}" ] && RUN=(podman run -d --name "$NAME")
"${RUN[@]}" --userns=keep-id --device nvidia.com/gpu=all --security-opt=label=disable --network=none --entrypoint= \
  --memory=${MEM:-2500m} --memory-swap=${MEM:-2500m} --cpuset-cpus=${CPUS:-2,3} -v /home/claude/workspace:/home/claude/workspace -w "$D" \
  -e LD_LIBRARY_PATH=. "${ENVS[@]}" $IMG bash -c 'exec timeout '${TIME:-3600}' "$@" > run.log 2>&1' _ ./${C%_gpu} "$@"
