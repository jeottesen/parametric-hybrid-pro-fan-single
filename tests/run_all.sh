#!/bin/bash
# Run the whole suite, each file under the venv that has its dependencies (about 2 minutes, no sims). usage: tests/run_all.sh [--fast]   (--fast skips tests/test_pipeline.py, about 1.5 minutes)
cd "$(dirname "$0")/.."; G=scripts/guard; HERO=${HERO_PY:-.venv-cq/bin/python}; LBM=.venv-lbm/bin/python; OPT=.venv-opt/bin/python; [ -x "$HERO" ] || ! podman image exists localhost/hybrid-fan-cq 2>/dev/null || HERO=tools/cadquery/python; fail=0
run() { local label=$1 py=$2 file=$3; printf "%-22s " "$label"; out=$($G -q --mem 3000 --time 900 --cpus 0,1 --threads 2 -- $py -I ${COV:+-m coverage run --rcfile=.coveragerc} $file 2>&1); rc=$?; echo "$out" | grep -E "^(Ran|OK|FAILED)" | tr '\n' ' '; echo; if [ $rc -ne 0 ]; then fail=1; echo "$out" | grep -E "^(FAIL|ERROR)|Error|assert" | head -8; fi; }
run "spec / search space" $LBM tests/test_spec.py
run "invariants (mesh)" $LBM tests/test_invariants.py
run "direct mesher" $LBM tests/test_mesher.py
run "score" $LBM tests/test_score.py
run "artifacts" $LBM tests/test_artifacts.py
run "docs index" $LBM tests/test_docs.py
run "gpu tools" $LBM tests/test_gpu_tools.py
run "guard (watchdog)" $LBM tests/test_guard.py
run "crop" $LBM tests/test_crop.py
run "duct flow" $LBM tests/test_flow.py
run "builder (cadquery)" $HERO tests/test_builder.py
run "search driver" $OPT tests/test_search.py
[ "${1:-}" != "--fast" ] && run "pipeline (geometry)" $LBM tests/test_pipeline.py
[ $fail -eq 0 ] && echo "ALL TESTS PASSED" || { echo "SOME TESTS FAILED"; exit 1; }
