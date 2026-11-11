"""Does the 0.036 s screening run rank designs like the settled 0.06 s run? usage (lbm venv): python -I duct/compare_fidelity.py
Reads the 0.06 s metrics backed up in designs/split_duct_v0/evidence/refold_t006/ and the current (0.036 s) run directories for the four designs of REFOLD_BATCH.md; prints per scenario the rank order and Kendall tau of net score, cooling power, 8-sector uniformity, hot-end wash and Q,
the mean relative bias of 0.036 against 0.06, and the wall time of the solver runs (from <run directory>/solver/status.txt; the cleanup keeps it)."""

import itertools
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT)
from geom import paths as PA

NAMES = ("v2_d0_b3d_c36", "v2_aim_a10t", "v2_cmb_c15", "v2_cmb_c20x")
W = 0.5


def load(p):
    with open(p) as f:
        return json.load(f)


def metrics(m):
    return {
        "net": m["cooling_power_0.6"] - W * m["hotend_wash"]["mean_cp06"],
        "cooling_power": m["cooling_power_0.6"],
        "uniformity8": m["uniformity8"],
        "hotend_wash": m["hotend_wash"]["ratio_to_band"],
        "Q": m["fan"]["Q_L_s"],
    }


def tau(a, b):
    c = d = 0
    for i, j in itertools.combinations(range(len(a)), 2):
        s = (a[i] - a[j]) * (b[i] - b[j])
        c += s > 0
        d += s < 0
    return (c - d) / max(c + d, 1)


def wall(run):
    p = run + "/solver/status.txt"
    if not os.path.exists(p):
        return None
    m = re.search(r"wall_s=([\d.]+)", open(p).read())
    return float(m.group(1)) if m else None


out = {}
for scen, suffix, _runsuf in (("flat", "_0.5_g0.3", ""), ("cone", "_cone12_0.5", "_cone12")):
    old = {
        n: metrics(load("designs/split_duct_v0/evidence/refold_t006/duct_%s%s.metrics_v2.json" % (n, suffix)))
        for n in NAMES
    }
    new = {n: metrics(load(PA.run_base(n, scen, 0.036) + ".metrics_v2.json")) for n in NAMES}
    print("== %s (0.06 s settled vs 0.036 s screening)" % scen)
    for k in ("net", "cooling_power", "uniformity8", "hotend_wash", "Q"):
        o = [old[n][k] for n in NAMES]
        w = [new[n][k] for n in NAMES]
        rank = lambda v, rev=True: [sorted(v, reverse=rev).index(x) + 1 for x in v]
        bias = sum((b - a) / a for a, b in zip(o, w)) / len(o)
        print(
            "  %-14s 0.06: %s | 0.036: %s | rank 0.06 %s 0.036 %s | tau %+.2f | mean bias %+.1f %%"
            % (
                k,
                " ".join("%.3f" % x for x in o),
                " ".join("%.3f" % x for x in w),
                rank(o, k != "hotend_wash"),
                rank(w, k != "hotend_wash"),
                tau(o, w),
                100 * bias,
            )
        )
        out[(scen, k)] = tau(o, w)
    ws = [wall(PA.run_dir(n, scen, 0.036)) for n in NAMES]
    print("  solver wall time of the 0.036 s runs (s): %s" % ws)
print(
    "ranking agreement (Kendall tau) net: flat %+.2f, cone %+.2f | cooling power: flat %+.2f, cone %+.2f"
    % (out[("flat", "net")], out[("cone", "net")], out[("flat", "cooling_power")], out[("cone", "cooling_power")])
)
