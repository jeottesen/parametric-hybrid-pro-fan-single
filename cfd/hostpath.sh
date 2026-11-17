# shellcheck shell=bash
# sourced by the cfd tasks: what the container command line needs to run from Git Bash / MSYS2 on Windows as well as on Linux
export MSYS_NO_PATHCONV=1 # Git Bash rewrites arguments that look like a Linux path (-w /work, /cfd-stub:ro) into C:/Program Files/Git/work
export MSYS2_ARG_CONV_EXCL="*"

# the form of a folder that podman or docker takes in -v: C:/Users/me/repo on Windows (cygpath -m: drive letter, forward slashes, no /c/ prefix), unchanged elsewhere
host_path() {
  if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s\n' "$1"; fi
}

# watch_container <container> <out folder> [seconds]: while the container runs, every few seconds one line of <out>/metrics.csv (time, CPU %, memory in use and the cgroup's
# peak so far, both in MB) and, at the end, <out>/memory_peak.txt with the highest peak seen and the number of processes the kernel killed for memory.
# memory.peak is the cgroup's own high-water mark since the container started (the mesher's peak included), so a sample can only miss it when the container ends between two samples
watch_container() {
  local name=$1 out=$2 every=${3:-15} peak=0 kills=0 status=starting value current cpu
  echo "time,cpu_percent,mem_mb,peak_mb" >"$out/metrics.csv"
  while [ "$status" = starting ] || [ "$status" = running ]; do
    status=$($CONTAINER inspect "$name" --format '{{.State.Status}}' 2>/dev/null || echo gone)
    if [ "$status" = running ]; then
      value=$($CONTAINER exec "$name" cat /sys/fs/cgroup/memory.peak 2>/dev/null || echo 0)
      current=$($CONTAINER exec "$name" cat /sys/fs/cgroup/memory.current 2>/dev/null || echo 0)
      cpu=$($CONTAINER stats --no-stream --format '{{.CPUPerc}}' "$name" 2>/dev/null | tr -d '%')
      if [ "$value" -gt "$peak" ]; then peak=$value; fi
      kills=$($CONTAINER exec "$name" sh -c "grep '^oom_kill ' /sys/fs/cgroup/memory.events" 2>/dev/null | cut -d' ' -f2) || true
      echo "$(date +%T),${cpu:-0},$((current / 1048576)),$((value / 1048576))" >>"$out/metrics.csv"
      sleep "$every"
    elif [ "$status" = starting ]; then
      sleep 2
    fi
  done
  echo "peak_mb $((peak / 1048576)) oom_kills ${kills:-0}" >"$out/memory_peak.txt"
}
