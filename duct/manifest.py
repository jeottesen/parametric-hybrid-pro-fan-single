"""One manifest per evaluated design: gathers the JSON results of every stage so a run can be audited and reproduced without reading logs. usage (any venv): python -I duct/manifest.py <name> [flat|cone]
-> duct/out/<name>_<scenario>_manifest.json: design id and spec hash, the spec itself, builder/code hash (a hash of duct/geom, base_v2_cq.py, build_stock_like.py), per-stage status (present / missing), the stage JSONs, and the sim metrics with their design id.
A manifest whose sim design id differs from the geometry design id is marked stale."""
import os, sys, json, glob, hashlib, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..")); os.chdir(ROOT); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geom import spec as SPEC
def jload(p):
    with open(p) as f: return json.load(f)
def code_hash():
    h = hashlib.sha1()
    for f in sorted(glob.glob("duct/geom/*.py")) + ["duct/base_v2_cq.py", "duct/build_stock_like.py", "duct/check_v2.py", "sim/post_v2.py"]:
        with open(f, "rb") as fh: h.update(fh.read())
    return h.hexdigest()[:12]
def build(name, scen="cone"):
    P = jload("duct/params/%s.json" % name); did = SPEC.design_id(P); o = "duct/out/%s" % name; tag = os.environ.get("CONE_TAG", "cone12"); mb = "runs/duct_%s_%s_0.5" % (name, tag) if scen == "cone" else "runs/duct_%s_0.5_g0.3" % name
    stages = {"check": o + "_check.json", "invariants": o + "_invariants.json", "fit": o + "_fit.json", "overhang": o + "_overhang.json", "sim_metrics": mb + ".metrics_v2.json"}
    M = {"name": name, "scenario": scen, "design_id": did, "built": time.strftime("%Y-%m-%d %H:%M:%S"), "code_hash": code_hash(), "spec": P, "stages": {}}
    for k, p in stages.items(): M["stages"][k] = {"file": p, "status": "present" if os.path.exists(p) else "missing", "data": jload(p) if os.path.exists(p) else None}
    inv = (M["stages"]["invariants"]["data"] or {}).get("design_id"); sim = (M["stages"]["sim_metrics"]["data"] or {}).get("design_id")
    M["geometry_design_id"] = inv; M["sim_design_id"] = sim; M["stale"] = bool(inv and sim and inv != sim); M["geometry_matches_spec"] = (inv == did) if inv else None
    return M
if __name__ == "__main__":
    name = sys.argv[1]; scen = sys.argv[2] if len(sys.argv) > 2 else "cone"; M = build(name, scen); out = "duct/out/%s_%s_manifest.json" % (name, scen)
    with open(out, "w") as f: json.dump(M, f, indent=1)
    print("%s: design %s | stages %s | geometry matches spec: %s | sim stale: %s -> %s" % (name, M["design_id"], ",".join("%s=%s" % (k, v["status"][0]) for k, v in M["stages"].items()), M["geometry_matches_spec"], M["stale"], out))
