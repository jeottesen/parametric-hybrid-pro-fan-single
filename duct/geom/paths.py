"""Where a design's artifacts live (DESIGN_REVIEW_opus.md, E2): duct/out/d/<design id>/ , keyed by the geometry identity (geom/spec.design_id), so a changed spec gets a NEW directory and old results can never be mixed with new geometry.
Layout of a design directory:
  spec.json                    the validated spec this directory was built from
  parts/                       outer_mesh.npz air_mesh.npz [fins_mesh.npz] (exact meshes, authoritative), outer.stl air.stl (for tools), assembly_frame     [CadQuery path: parts/*.stl only]
  duct.stl duct_mesh.npz       the duct alone;  print.stl print_mesh.npz   the duct fused with the base (ONE part; the npz is what the CFD build loads)
  check.json mesh.json invariants.json fit.json overhang.json         stage results;   stage_<stage>.json   status / reason / metrics of every stage;   manifest_<scenario>.json   everything gathered
  *.log, summary_<scenario>.txt
Simulation outputs stay in runs/ and openlb_case/ (named by design name) and carry the design id in their metrics.
Frozen legacy designs (d0 to d4 ...) keep the old flat files duct/out/<name>_*; art() finds either.
usage: python -I duct/geom/paths.py <name>   -> prints the design directory (creates it)"""
import os, sys, json, time, hashlib, glob
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "duct"))
from geom import spec as SPEC
def _load(name):
    with open(os.path.join(ROOT, "duct/params/%s.json" % name)) as f: return json.load(f)
def design_dir(name, create=True, P=None):
    """duct/out/d/<id>/ for the design with this name (id from duct/params/<name>.json unless the spec P is given)"""
    P = P or _load(name); d = os.path.join(ROOT, "duct/out/d", SPEC.design_id(P))
    if create:
        os.makedirs(os.path.join(d, "parts"), exist_ok=True); sp = os.path.join(d, "spec.json")
        if not os.path.exists(sp):
            with open(sp, "w") as f: json.dump(P, f, indent=1)
    return d
def art(name, new, legacy, P=None):
    """path of an artifact: in the design directory when it is there, else the frozen flat legacy file duct/out/<name>_<legacy>"""
    d = design_dir(name, create=False, P=P); p = os.path.join(d, new)
    return p if os.path.exists(p) or not os.path.exists(os.path.join(ROOT, "duct/out/%s_%s" % (name, legacy))) else os.path.join(ROOT, "duct/out/%s_%s" % (name, legacy))
def code_hash():
    h = hashlib.sha1()
    for f in sorted(glob.glob(os.path.join(ROOT, "duct/geom/*.py"))) + [os.path.join(ROOT, p) for p in ("duct/base_v2_cq.py", "duct/build_stock_like.py", "duct/check_v2.py", "duct/mesh_build.py", "sim/post_v2.py")]:
        if os.path.exists(f):
            with open(f, "rb") as fh: h.update(fh.read())
    return h.hexdigest()[:12]
def write_stage(d, stage, status="ok", reason=None, wall_s=None, **metrics):
    """duct/out/d/<id>/stage_<stage>.json: {stage, status ok|reject|error, reason, metrics, design_id, code_hash, time}"""
    sid = os.path.basename(os.path.abspath(d))
    with open(os.path.join(d, "stage_%s.json" % stage), "w") as f: json.dump({"stage": stage, "status": status, "reason": reason, "design_id": sid, "code_hash": code_hash(), "time": time.strftime("%Y-%m-%d %H:%M:%S"), "wall_s": wall_s, "metrics": metrics}, f, indent=1)
if __name__ == "__main__":
    print(design_dir(sys.argv[1]))
