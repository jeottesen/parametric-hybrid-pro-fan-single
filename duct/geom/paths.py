"""Where a design's artifacts live (DESIGN_REVIEW_opus.md, E2): <artifact root>/d/<design id>/ (the root is outside the working tree: see artifact_root()), keyed by the geometry identity (geom/spec.design_id), so a changed spec gets a NEW directory and old results can never be mixed with new geometry.
Layout of a design directory:
  spec.json                    the validated spec this directory was built from
  parts/                       outer_mesh.npz air_mesh.npz [fins_mesh.npz] (exact meshes, authoritative), outer.stl air.stl (for tools), assembly_frame     [CadQuery path: parts/*.stl only]
  duct.stl duct_mesh.npz       the duct alone;  print.stl print_mesh.npz   the duct fused with the base (ONE part; the npz is what the CFD build loads)
  check.json mesh.json invariants.json fit.json overhang.json         stage results;   stage_<stage>.json   status / reason / metrics of every stage;   manifest_<scenario>.json   everything gathered
  *.log, summary_<scenario>.txt
  sim/<scenario>_<fidelity>/   one directory per simulation run (scenario = flat | the cone tag, fidelity = t036 for PHYS_T 0.036): res.json res.npz res_res.npz (grid), res.metrics_v2.json, pictures, run.json (which design, scenario and fidelity the run is and how to repeat it: write_run_json),
                               fluid/ solver/ (scratch: the fluid-domain STLs and the OpenLB VTK dumps, deleted after post-processing), logs.  There is no clean-up tool: delete only paths you created (issue #18)
  slice/<label>/               OrcaSlicer results for this design (orca/slice.py --design <name>): result.json orca.log process.json (keep), plate_1.gcode part.stl (regenerable)
Frozen legacy designs (d0 to d4 ...) keep the old flat files <artifact root>/<name>_*; art() finds either.
usage: python -I duct/geom/paths.py <name>   -> prints the design directory (creates it)"""

import glob
import hashlib
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "duct"))
from geom import artroot as ARTROOT
from geom import spec as SPEC


def artifact_root() -> str:
    """Where results live, outside the code tree: ARTIFACT_ROOT if set (the tests use their own), else the shared default of geom/artroot.py."""
    explicit = os.environ.get("ARTIFACT_ROOT")
    return os.path.abspath(explicit) if explicit else ARTROOT.default_root(ROOT)


OUT = artifact_root()
BASE_DIR = os.path.join(
    OUT, "base"
)  # base grids of the solver cases (rebuilt from data/ in seconds by sim/build_scene.py and make_cone_base.py)


def _load(name):
    with open(os.path.join(ROOT, "duct/params/%s.json" % name)) as f:
        return json.load(f)


def design_dir(name, create=True, P=None):
    """<artifact root>/d/<id>/ for the design with this name (id from duct/params/<name>.json unless the spec P is given)"""
    P = P or _load(name)
    d = os.path.join(OUT, "d", SPEC.design_id(P))
    if create:
        os.makedirs(os.path.join(d, "parts"), exist_ok=True)
        sp = os.path.join(d, "spec.json")
        if not os.path.exists(sp):
            with open(sp, "w") as f:
                json.dump(P, f, indent=1)
    return d


def art(name, new, legacy, P=None):
    """path of an artifact: in the design directory when it is there, else the frozen flat legacy file duct/out/<name>_<legacy>"""
    d = design_dir(name, create=False, P=P)
    p = os.path.join(d, new)
    return (
        p
        if os.path.exists(p) or not os.path.exists(os.path.join(OUT, "%s_%s" % (name, legacy)))
        else os.path.join(OUT, "%s_%s" % (name, legacy))
    )


def slice_dir(name, P=None, create=False):
    """duct/out/d/<id>/slice/ : where orca/slice.py puts the slices of this design (one <label> subdirectory per orientation)"""
    d = os.path.join(design_dir(name, create=create, P=P), "slice")
    if create:
        os.makedirs(d, exist_ok=True)
    return d


def fidelity(phys_t=None):
    """'t036' for a simulated time of 0.036 s (PHYS_T env, default 0.036)"""
    return "t%03d" % round(float(phys_t if phys_t is not None else os.environ.get("PHYS_T", "0.036")) * 1000)


def slot_mm(slot=None):
    """mount height setting: travel along the clamp slots in mm (SLOT_MM env, default 0 = the lowest, stock position); the mount, fan and duct move together, hot end and bed stay"""
    return float(slot if slot is not None else os.environ.get("SLOT_MM", 0) or 0)


def solver_platform(platform: str | None = None) -> str:
    """cpu | gpu: where the solver ran (or will run). SOLVER_PLATFORM env, else gpu when GPU is set (the switch of duct/quick_v2.sh and duct/run_crop.sh), else cpu.
    The CPU and GPU builds of OpenLB agree on totals but not on the jet's split between sectors (openlb_case/gpu/README.md), so their results are never interchangeable."""
    p = platform or os.environ.get("SOLVER_PLATFORM") or ("gpu" if os.environ.get("GPU") else "cpu")
    if p not in ("cpu", "gpu"):
        raise ValueError("solver platform must be cpu or gpu, not %r" % p)
    return p


def solver_precision(precision: str | None = None) -> str:
    """double | float: the precision of the solver's lattice. SOLVER_PRECISION env, default double (the default since 2026-11-14: float scatters up to 15 % per sector between platforms,
    double agrees across CPU and GPU). Results record it (run.precision); one without it comes from an older build."""
    p = precision or os.environ.get("SOLVER_PRECISION") or "double"
    if p not in ("double", "float"):
        raise ValueError("solver precision must be double or float, not %r" % p)
    return p


def scen_key(scenario, cone_tag=None, slot=None, dx=None, inlet_dx=None, fan=None, platform=None):
    """flat | cone tag, then _s<k> for a mount height other than 0, _d<dx> for a grid spacing other than 0.5 mm (DX env), _c<tag> for a cropped run (CROP_TAG env) and, for a cropped run only, _i<dx> when its inlet profile comes from a full run
    of a grid other than 0.5 mm (FULL_DX env), then _f<n> for a fan model other than 1 (FAN_MODEL env, default 2), then _gpu for a run on the GPU (solver_platform; every result before 2026-11-12 is CPU): two crops of one design that differ only in the inlet used to share a directory, and the second would have replaced the first (external review 2026-11-10)"""
    k = "flat" if scenario == "flat" else (cone_tag or os.environ.get("CONE_TAG", "cone12"))
    s = slot_mm(slot)
    d = float(dx if dx is not None else os.environ.get("DX", 0.5) or 0.5)
    c = os.environ.get("CROP_TAG", "")  # a cropped simulation (duct/geom/crop.py) has its own run directory
    i = float(inlet_dx if inlet_dx is not None else os.environ.get("FULL_DX", 0.5) or 0.5) if c else 0.5
    f = int(
        fan if fan is not None else os.environ.get("FAN_MODEL") or 2
    )  # fan model (sim/designs.py): 1 = the old names (every result before 2026-11-10), 2 and later carry _f<n>
    return (
        k
        + ("_s%g" % s if s else "")
        + ("_d%g" % d if abs(d - 0.5) > 1e-9 else "")
        + ("_c%s" % c if c else "")
        + ("_i%g" % i if abs(i - 0.5) > 1e-9 else "")
        + ("_f%d" % f if f != 1 else "")
        + ("_gpu" if solver_platform(platform) == "gpu" else "")
    )


def same_run(run_dir, nu, inlet_dx=None, fan_model=None, platform=None):
    """None when a new simulation may write into run_dir, else the reason it may not: the result already there records another viscosity, inlet grid, fan model or solver platform (sim/post_v2.py writes them into the metrics), and the directory name does not carry the viscosity.
    A result from before these were recorded cannot be compared and is let through (one without a platform is a CPU result)."""
    for f in ("res.metrics_v2.json", "prev.res.metrics_v2.json"):
        m = os.path.join(run_dir, f)
        if not os.path.exists(m):
            continue
        with open(m) as fh:
            r = json.load(fh).get("run") or {}
        if int(r.get("fan_model") or 1) != int(
            fan_model if fan_model is not None else os.environ.get("FAN_MODEL") or 2
        ):
            return "the result in %s was made with fan model %d, this run asks for %d" % (
                run_dir,
                int(r.get("fan_model") or 1),
                int(fan_model if fan_model is not None else os.environ.get("FAN_MODEL") or 2),
            )
        if (r.get("platform") or "cpu") != solver_platform(platform):
            return "the result in %s was made on the %s, this run asks for the %s" % (
                run_dir,
                (r.get("platform") or "cpu").upper(),
                solver_platform(platform).upper(),
            )
        if r.get("precision") != solver_precision():
            return (
                "the result in %s was made %s, this run asks for %s precision: older builds are not comparable, rerun (FORCE_RERUN=1 replaces it)"
                % (
                    run_dir,
                    "in %s precision" % r["precision"]
                    if r.get("precision")
                    else "by a build that did not record its precision (float)",
                    solver_precision(),
                )
            )
        if r.get("nu") is not None and abs(float(r["nu"]) - float(nu)) > 1e-9 * max(abs(float(nu)), 1e-12) + 1e-12:
            return "the result in %s was made with viscosity %g, this run asks for %g" % (run_dir, r["nu"], float(nu))
        if (
            r.get("inlet_dx") is not None
            and inlet_dx is not None
            and abs(float(r["inlet_dx"]) - float(inlet_dx)) > 1e-9
        ):
            return "the result in %s took its inlet from a %g mm run, this run asks for %g" % (
                run_dir,
                r["inlet_dx"],
                float(inlet_dx),
            )
        return None
    return None


def run_dir(name, scenario, phys_t=None, cone_tag=None, P=None, create=False):
    """duct/out/d/<id>/sim/<scenario>_<fidelity>/ of one simulation run of this design"""
    d = os.path.join(
        design_dir(name, create=create, P=P), "sim", "%s_%s" % (scen_key(scenario, cone_tag), fidelity(phys_t))
    )
    if create:
        os.makedirs(d, exist_ok=True)
    return d


def run_base(name, scenario, phys_t=None, cone_tag=None, P=None):
    """prefix of a run's result files (<prefix>.json, _res.npz, .metrics_v2.json): the run directory when the run is there, else the old flat runs/duct_<name>_... files (frozen designs and runs not yet migrated)"""
    try:
        new = os.path.join(run_dir(name, scenario, phys_t, cone_tag, P=P), "res")
    except Exception:
        new = None  # a frozen pro_like design: no base_v2 spec, no design id
    if new and os.path.exists(new + ".json"):
        return new
    old = (
        os.path.join(ROOT, "runs/duct_%s_%s_0.5" % (name, scen_key(scenario, cone_tag, fan=1)))
        if scenario != "flat"
        else os.path.join(ROOT, "runs/duct_%s_0.5_g0.3" % name)
    )
    return old if (os.path.exists(old + ".json") or not new) else new


def write_run_json(name, scenario):
    """write run.json into the run directory of a finished run: design, scenario, fidelity, code hash, time and the command that repeats it; returns the run directory"""
    r = run_dir(name, scenario, create=True)
    did = os.path.basename(os.path.dirname(os.path.dirname(r)))
    tag, fid = os.path.basename(r).rsplit("_", 1)
    phys_t = int(fid[1:]) / 1000.0
    record = {
        "design_id": did,
        "name": name,
        "scenario": scenario,
        "scenario_key": tag,
        "fidelity": fid,
        "phys_t": phys_t,
        "code_hash": code_hash(),
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "regenerate": "SCENARIO=%s PHYS_T=%s CONE_TAG=%s SLOT_MM=%s DX=%s duct/quick_v2.sh %s"
        % (
            scenario,
            phys_t,
            re.split(r"_(?:[sd][0-9]|c[a-z])", tag)[0],
            (re.search(r"_s([0-9.]+)", tag) or [0, 0])[1],
            (re.search(r"_d([0-9.]+)", tag) or [0, 0.5])[1],
            name,
        ),
    }
    with open(os.path.join(r, "run.json"), "w") as f:
        json.dump(record, f, indent=1)
    return r


def code_hash():
    h = hashlib.sha1(usedforsecurity=False)
    for f in sorted(glob.glob(os.path.join(ROOT, "duct/geom/*.py"))) + [
        os.path.join(ROOT, p)
        for p in (
            "duct/base_v2_cq.py",
            "duct/pro_like_cq.py",
            "duct/build_stock_like.py",
            "duct/check_v2.py",
            "duct/check_duct.py",
            "duct/mesh_build.py",
            "sim/post_v2.py",
            "sim/duct_flow.py",
            "sim/designs.py",
        )
    ]:
        if os.path.exists(f):
            with open(f, "rb") as fh:
                h.update(fh.read())
    return h.hexdigest()[:12]


def write_stage(d, stage, status="ok", reason=None, wall_s=None, **metrics):
    """duct/out/d/<id>/stage_<stage>.json: {stage, status ok|reject|error, reason, metrics, design_id, code_hash, time}"""
    sid = os.path.basename(os.path.abspath(d))
    with open(os.path.join(d, "stage_%s.json" % stage), "w") as f:
        json.dump(
            {
                "stage": stage,
                "status": status,
                "reason": reason,
                "design_id": sid,
                "code_hash": code_hash(),
                "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                "wall_s": wall_s,
                "metrics": metrics,
            },
            f,
            indent=1,
        )


if __name__ == "__main__":
    if (
        len(sys.argv) > 3 and sys.argv[1] == "same-run"
    ):  # paths.py same-run <run dir> <nu> [<inlet dx>]  -> exit 1 and the reason when the directory holds a result made differently
        why = same_run(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] else None)
        if why:
            print(why)
            sys.exit(1)
    elif len(sys.argv) > 3 and sys.argv[2] == "run":
        print(
            run_dir(sys.argv[1], sys.argv[3], create=True)
        )  # paths.py <name> run <scenario>  -> the run directory (created)
    elif len(sys.argv) > 3 and sys.argv[1] == "run-json":  # paths.py run-json <name> <scenario>  -> writes run.json
        print(write_run_json(sys.argv[2], sys.argv[3]))
    elif sys.argv[1] == "root":  # paths.py root  -> the artifact root (for the shell scripts)
        print(OUT)
    elif sys.argv[1] == "base":  # paths.py base  -> the base grid directory (created)
        os.makedirs(BASE_DIR, exist_ok=True)
        print(BASE_DIR)
    else:
        print(design_dir(sys.argv[1]))
