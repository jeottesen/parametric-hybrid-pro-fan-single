"""Compare two res.metrics_v2.json files (e.g. a GPU run against the stored CPU run of the same design, scenario and grid).
Prints every numeric metric with both values and the relative difference, largest first; exits 1 if any |rel diff| exceeds --tol on a metric
whose reference magnitude is at least --floor (tiny values such as near-zero sector speeds give meaningless ratios).
usage: python -I compare_metrics.py <reference.json> <candidate.json> [--tol 0.05] [--floor 0.05]"""

import argparse
import json


def flat(d, p=""):
    for k, v in d.items():
        key = f"{p}{k}"
        if isinstance(v, bool):
            continue
        if isinstance(v, (int, float)):
            yield key, float(v)
        elif isinstance(v, list) and v and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v):
            for i, x in enumerate(v):
                yield f"{key}[{i}]", float(x)
        elif isinstance(v, dict):
            yield from flat(v, key + ".")


a = argparse.ArgumentParser()
(
    a.add_argument("ref"),
    a.add_argument("cand"),
    a.add_argument("--tol", type=float, default=0.05),
    a.add_argument("--floor", type=float, default=0.05),
)
o = a.parse_args()
R, C = dict(flat(json.load(open(o.ref)))), dict(flat(json.load(open(o.cand))))
rows = []
for k in sorted(set(R) & set(C)):
    r, c = R[k], C[k]
    rel = (c - r) / abs(r) if r else (0.0 if c == r else float("inf"))
    rows.append((abs(rel) if abs(r) >= o.floor else 0.0, k, r, c, rel))
rows.sort(reverse=True)
bad = [x for x in rows if x[0] > o.tol]
print(
    f"{len(rows)} common metrics, {len(bad)} beyond {o.tol:.0%} (reference magnitude >= {o.floor}); only in reference: {len(set(R) - set(C))}, only in candidate: {len(set(C) - set(R))}"
)
print(f"{'metric':44s} {'reference':>11s} {'candidate':>11s} {'rel':>8s}")
for _, k, r, c, rel in rows:
    print(f"{k:44s} {r:11.4g} {c:11.4g} {rel:+8.1%}")
raise SystemExit(1 if bad else 0)
