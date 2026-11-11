"""Compare a cropped simulation with the FULL-domain run of the same design, scenario and fidelity (the check that the crop does not change the answer).
usage (lbm venv): python -I duct/compare_crop.py <name> <flat|cone> <window tag> [PHYS_T=0.06] [DX of the cropped run, default 0.5] [shell zmax mm]
Prints the headline metrics of both, the relative difference, and the largest sector-speed difference; exit code 1 when a headline metric differs by more than 3 % (net score, cooling power, hot-end ratio) or the uniformity by more than 0.02."""

import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geom import paths as PA

n, sc, tag = sys.argv[1:4]
pt = float(sys.argv[4]) if len(sys.argv) > 4 else 0.06
dxc = sys.argv[5] if len(sys.argv) > 5 else "0.5"
for k in ("DX", "CROP_TAG"):
    os.environ.pop(k, None)
if os.environ.get("FULL_DX"):
    os.environ["DX"] = os.environ["FULL_DX"]  # FULL_DX: grid spacing of the full run to compare with (default 0.5)
full = PA.run_base(n, sc, pt)
os.environ["CROP_TAG"] = tag
os.environ["DX"] = dxc
crop = PA.run_base(n, sc, pt)
SUF = (
    ".metrics_v2.json" if len(sys.argv) < 7 else ".metrics_v2_zmax%g.json" % float(sys.argv[6])
)  # arg 6: hot-end shell height limit (post_v2.py --shell-zmax) for both runs
A = json.load(open(full + SUF))
B = json.load(open(crop + SUF))


def net(m):
    return m["cooling_power_0.6"] - 0.5 * m["hotend_wash"]["mean_cp06"]


rows = [
    ("net score", net(A), net(B)),
    ("cooling power", A["cooling_power_0.6"], B["cooling_power_0.6"]),
    ("uniformity8", A["uniformity8"], B["uniformity8"]),
    ("hot-end ratio", A["hotend_wash"]["ratio_to_band"], B["hotend_wash"]["ratio_to_band"]),
    ("band mean speed", A["band_mean_speed"], B["band_mean_speed"]),
    ("Q L/s", A.get("fan", {}).get("Q_L_s", float("nan")), B.get("fan", {}).get("Q_L_s", float("nan"))),
]
bad = False
print(
    "%s %s: full %s vs cropped %s (window %s, %s mm)"
    % (n, sc, os.path.relpath(full, ROOT).split("/sim/")[1], os.path.relpath(crop, ROOT).split("/sim/")[1], tag, dxc)
)
for k, a, b in rows:
    d = 100 * (b - a) / a if a else float("nan")
    print("  %-16s full %8.4f  cropped %8.4f  (%+.1f %%)" % (k, a, b, d))
    if k in ("net score", "cooling power", "hot-end ratio") and abs(d) > 3:
        bad = True
    if k == "uniformity8" and abs(b - a) > 0.02:
        bad = True
sa, sb = A["sector_speed"], B["sector_speed"]
print("  sector speeds full    ", [round(x, 2) for x in sa])
print("  sector speeds cropped ", [round(x, 2) for x in sb])
print("  largest sector difference %.2f m/s" % max(abs(x - y) for x, y in zip(sa, sb)))
print(
    "VERDICT: %s"
    % (
        "DIFFERS (see above)"
        if bad
        else "within the limits (3 % on net / cooling power / hot-end ratio, 0.02 on uniformity)"
    )
)
sys.exit(1 if bad else 0)
