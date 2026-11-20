"""One manifest per evaluated design: gathers the JSON results of every stage so a run can be audited and reproduced without reading logs. usage (any venv): python -I duct/manifest.py <name> [flat|cone]
-> duct/out/<name>_<scenario>_manifest.json: design id and spec hash, the spec itself, builder/code hash (a hash of duct/geom, base_v2_cq.py, build_stock_like.py), per-stage status (present / missing), the stage JSONs, and the sim metrics with their design id.
A manifest whose sim design id differs from the geometry design id is marked stale."""

import glob
import json
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geom import paths as PA
from geom import spec as SPEC


def jload(p):
    with open(p) as f:
        return json.load(f)


code_hash = PA.code_hash


def build(name, scen="cone"):
    P = jload("duct/params/%s.json" % name)
    did = SPEC.design_id(P)
    D = PA.design_dir(name, create=False, P=P)
    mb = PA.run_base(name, scen, P=P)
    stages = {k: os.path.join(D, "%s.json" % k) for k in ("check", "mesh", "invariants", "fit", "overhang")}
    stages["sim_metrics"] = mb + ".metrics_v2.json"
    stage_files = {os.path.basename(f)[6:-5]: jload(f) for f in sorted(glob.glob(os.path.join(D, "stage_*.json")))}
    M = {
        "name": name,
        "scenario": scen,
        "design_id": did,
        "directory": os.path.relpath(D, ROOT),
        "built": time.strftime("%Y-%m-%d %H:%M:%S"),
        "code_hash": code_hash(),
        "spec": P,
        "stage_status": {k: v["status"] for k, v in stage_files.items()},
        "stage_files": stage_files,
        "stages": {},
    }
    for k, p in stages.items():
        M["stages"][k] = {
            "file": p,
            "status": "present" if os.path.exists(p) else "missing",
            "data": jload(p) if os.path.exists(p) else None,
        }
    inv = (M["stages"]["invariants"]["data"] or {}).get("design_id")
    sim = (M["stages"]["sim_metrics"]["data"] or {}).get("design_id")
    M["geometry_design_id"] = inv
    M["sim_design_id"] = sim
    M["stale"] = bool(inv and sim and inv != sim)
    M["geometry_matches_spec"] = (inv == did) if inv else None
    return M


if __name__ == "__main__":
    name = sys.argv[1]
    scen = sys.argv[2] if len(sys.argv) > 2 else "cone"
    M = build(name, scen)
    out = os.path.join(PA.design_dir(name), "manifest_%s.json" % scen)
    with open(out, "w") as f:
        json.dump(M, f, indent=1)
    print(
        "%s: design %s | stages %s | geometry matches spec: %s | sim stale: %s -> %s"
        % (
            name,
            M["design_id"],
            ",".join("%s=%s" % (k, v["status"][0]) for k, v in M["stages"].items()),
            M["geometry_matches_spec"],
            M["stale"],
            out,
        )
    )
