"""Fold census of the search space: draws N designs with search_space.RandomSampler, solves the exit placement and runs the fold predictor.
usage (herome venv): python -I duct/fold_census.py <first_seed> <n>   -> fold-free share, the fold-free seeds (for tests/helpers.py FOLD_FREE_SEEDS), and a few folded ones. Re-run it whenever the path layer, the sections or the search space change."""

import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base_v2_cq as B
import search_space as SS
from geom import invariants as I

s0, n = int(sys.argv[1]), int(sys.argv[2])
t0 = time.time()
ok, bad, err = [], [], []
for seed in range(s0, s0 + n):
    try:
        P = B.resolve_placement(SS.sample_spec("zt%d" % seed, SS.RandomSampler(seed)))
        fv, fw, wo = I.fold_report(P)
    except Exception as e:
        err.append((seed, str(e)[:60]))
        continue
    (ok if not fv else bad).append(seed)
print(
    "seeds %d..%d: fold-free %d (%.0f %%), folded %d, errors %d | fold-free seeds %s | folded seeds %s | %.0f s"
    % (s0, s0 + n - 1, len(ok), 100 * len(ok) / n, len(bad), len(err), ok, bad[:4], time.time() - t0)
)
if err:
    print("errors:", err[:4])
