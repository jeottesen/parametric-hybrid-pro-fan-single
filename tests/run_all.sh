#!/bin/bash
# Run the whole suite, each file under the interpreter that has its dependencies (scripts/py: the container or the pixi environment; the search tests: .pixi/envs/opt) (about 2 minutes, no sims). usage: tests/run_all.sh [--fast]   (--fast skips tests/test_pipeline.py, about 1.5 minutes)
cd "$(dirname "$0")/.." || exit 1
LBM=scripts/py
HERO=scripts/py
OPT=.pixi/envs/opt/bin/python
fail=0
needs_files=() # one line per file: how many of its tests were skipped for want of a third-party file (a warning, not a failure)
run() {
  local label=$1 py=$2 file=$3
  printf "%-22s " "$label"
  if [ "$py" = scripts/py ]; then pre="env PY_MEM=3000m PY_TIME=900 PY_CPUS=0,1 PY_THREADS=2"; else pre="env OMP_NUM_THREADS=2 timeout 900"; fi
  out=$($pre $py -I ${COV:+-m coverage run --rcfile=.coveragerc} $file -v 2>&1)
  rc=$?
  echo "$out" | grep -E "^(Ran|OK|FAILED)" | tr '\n' ' '
  echo
  local skipped
  skipped=$(echo "$out" | grep -c "skipped 'third-party file") || true
  [ "$skipped" -eq 0 ] || needs_files+=("$label: $skipped skipped, $(echo "$out" | grep -o "third-party file [^ ]*" | sort -u | tr '\n' ' ')")
  if [ $rc -ne 0 ]; then
    fail=1
    echo "$out" | grep -E "^(FAIL|ERROR)|Error|assert" | head -8
  fi
}
run "spec / search space" $LBM tests/test_spec.py
run "invariants (mesh)" $LBM tests/test_invariants.py
run "direct mesher" $LBM tests/test_mesher.py
run "score" $LBM tests/test_score.py
run "artifact root" $LBM tests/test_artroot.py
run "docs index" $LBM tests/test_docs.py
run "fetched models" $LBM tests/test_models.py
run "fan mount base" $HERO tests/test_mount_base.py
run "GrabCAD V6 roles" $LBM tests/test_v6_roles.py
run "GrabCAD V6 hot end" $HERO tests/test_v6_grabcad.py
run "gpu tools" $LBM tests/test_gpu_tools.py
run "crop" $LBM tests/test_crop.py
run "pipeline driver" $LBM tests/test_pipeline_driver.py
run "post_v2 golden master" $LBM tests/test_post_v2_golden.py
run "duct flow" $LBM tests/test_flow.py
run "builder (cadquery)" $HERO tests/test_builder.py
run "section outlines (golden)" $HERO tests/test_sections_golden.py
run "path frames (golden)" $HERO tests/test_frames_golden.py
run "print frame (issue #4)" $HERO tests/test_printframe.py
run "flow diff" $HERO tests/test_flow_diff.py
run "exit placement" $HERO tests/test_place_exit.py
run "parameter layers" $HERO tests/test_layers.py
run "entry rectangle (issue #4)" $HERO tests/test_entry_rect.py
run "exterior offset" $HERO tests/test_exterior_offset.py
run "mouth aim gate" $HERO tests/test_mouth_aim.py
run "fold rate" $HERO tests/test_fold_rate.py
run "hot end orientation" $HERO tests/test_hot_end.py
run "stray solid guard" $LBM tests/test_stray_solid.py
run "fold bound and repair" $HERO tests/test_foldbound.py
run "figures core" $LBM tests/test_figures.py
run "search driver" $OPT tests/test_search.py
[ "${1:-}" != "--fast" ] && run "pipeline (geometry)" $LBM tests/test_pipeline.py
if [ ${#needs_files[@]} -gt 0 ]; then
  echo
  echo "== WARNING: tests that need third-party files that are not in the repository (data/NOTES.md); they run where the files are =="
  printf '%s\n' "${needs_files[@]}"
fi
[ $fail -eq 0 ] && echo "ALL TESTS PASSED" || {
  echo "SOME TESTS FAILED"
  exit 1
}
