#!/bin/bash
# Lint and format check with ruff (config: ruff.toml; ruff comes from mise, .mise.toml).
# usage: scripts/lint.sh          check only (what CI runs): exits non-zero when something is unformatted or a rule is broken
#        scripts/lint.sh --fix    format the code and apply the safe lint fixes
cd "$(dirname "$0")/.."
R="mise exec -- ruff"; command -v ruff >/dev/null 2>&1 && R=ruff
if [ "${1:-}" = "--fix" ]; then $R check --fix; $R format; else $R check && $R format --check; fi
