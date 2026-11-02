#!/bin/bash
# re-run the post-processing (metrics + maps) on finished runs: sim/repost.sh <base> [<base> ...]   (base = runs/<design>_<dx>_g<gap>)
cd "$(dirname "$0")/.."; export MPLCONFIGDIR=${TMPDIR:-/tmp}/mpl
for b in "$@"; do /home/claude/workspace/herome-analysis/.venv/bin/python -I sim/post.py $b > $b.post.txt 2>&1 || echo "failed: $b"; done
