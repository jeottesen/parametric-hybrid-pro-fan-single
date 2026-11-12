"""Slice a part in every candidate print orientation with headless Orca and rank them. usage: [ORCA_DESIGN=<name>] orient_sweep.py <label> <stl> [<stl> ...]   -> orca/out/<label>_sweep.json (with ORCA_DESIGN: duct/out/d/<id>/slice/<label>_sweep.json) + a printed table
Orientations: world +-X/+-Y/+-Z and the fan-frame axes (ear axis = ring plate flat, fan up, fan x), from data/alt/split/cut.json."""

import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.environ.get("HERO_PY") or os.path.join(os.path.dirname(HERE), ".venv-cq/bin/python")
label, stls = sys.argv[1], sys.argv[2:]
DES = os.environ.get("ORCA_DESIGN")
sys.path.insert(0, os.path.join(HERE, "..", "duct"))
if DES:
    from geom import paths as PA

    OUT = PA.slice_dir(DES, create=True)
else:
    OUT = os.path.join(HERE, "out")
R = json.load(open(os.path.join(HERE, "..", "data/alt/split/cut.json")))["R"]
dirs = {
    "world +Z": (0, 0, 1),
    "world -Z": (0, 0, -1),
    "world +X": (1, 0, 0),
    "world -X": (-1, 0, 0),
    "world +Y": (0, 1, 0),
    "world -Y": (0, -1, 0),
}
names = {0: "fan x", 1: "fan up", 2: "ear axis"}
for k in range(3):
    for s in (1, -1):
        dirs["%s %s" % ("+" if s > 0 else "-", names[k])] = tuple(s * R[i][k] for i in range(3))
rows = []
for nm, up in dirs.items():
    t = time.time()
    tag = "%s_%s" % (label, nm.replace(" ", "_").replace("+", "p").replace("-", "m"))
    r = subprocess.run(  # noqa: S603 - fixed argument list, the repo's own slice.py
        [PY, "-I", os.path.join(HERE, "slice.py"), tag, *stls, "--up=" + ",".join("%.5f" % v for v in up)]
        + (["--design", DES] if DES else []),
        capture_output=True,
        text=True,
    )
    try:
        res = json.load(open(os.path.join(OUT, tag, "result.json")))
        res["orientation"] = nm
        res["seconds"] = round(time.time() - t)
        rows.append(res)
    except Exception:
        rows.append({"orientation": nm, "error": (r.stdout + r.stderr)[-200:]})
    print(nm, rows[-1].get("support_mm3"), rows[-1].get("est_time"), "(%.0fs)" % (time.time() - t), flush=True)
ok = sorted([r for r in rows if "support_mm3" in r], key=lambda r: r["support_mm3"])
json.dump(rows, open(os.path.join(OUT, label + "_sweep.json"), "w"), indent=1)
print("\nranked by support volume (mm3 | % of part | est. time | filament g | layers)")
for r in ok:
    print(
        "  %-10s %7d | %6.1f%% | %-9s | %5s | %s"
        % (r["orientation"], r["support_mm3"], r["support_pct_of_part"], r["est_time"], r["filament_g"], r["layers"])
    )
