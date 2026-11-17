# shellcheck shell=bash
# sourced by the cfd tasks: what the container command line needs to run from Git Bash / MSYS2 on Windows as well as on Linux
export MSYS_NO_PATHCONV=1 # Git Bash rewrites arguments that look like a Linux path (-w /work, /cfd-stub:ro) into C:/Program Files/Git/work
export MSYS2_ARG_CONV_EXCL="*"

# the form of a folder that podman or docker takes in -v: C:/Users/me/repo on Windows (cygpath -m: drive letter, forward slashes, no /c/ prefix), unchanged elsewhere
host_path() {
  if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s\n' "$1"; fi
}
