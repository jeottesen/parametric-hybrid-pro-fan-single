"""What every file of a design and of a simulation run is, and what may be deleted. One place instead of filename patterns written at the moment of a clean-up.
Classes: keep (results, metrics, pictures, logs, specs: cannot be recreated cheaply or are the record) | regenerable (big, recreated by a stated command: grids, meshes, STLs) | scratch (intermediate: fluid-domain STLs, solver VTK dumps).
usage (any venv): python -I duct/artifacts.py <command>
  list [name]                       sizes per design and run, by class
  stamp <name> <scenario>           write run.json of a finished run (called by quick_v2.sh)
  prune <name> [--scratch-only]     delete the scratch (and regenerable) files of a design, keep the rest (used by the search after scoring a trial)
  gc [--apply] [--regenerable] [--keep-days N]   all designs; DRY RUN unless --apply; never touches `keep`; --regenerable also deletes grids/meshes; --keep-days leaves designs touched in the last N days
  prune-bin [--apply] [--keep-days N]   compiled solver binaries in <root>/bin/<key>/ (shared by every worktree, filled by cpu:build and gpu:build) not used for N days (default 30); DRY RUN unless --apply
  verify                            every run's metrics belong to its design directory; files in runs/ that belong to no run directory are listed
  migrate [--apply]                 move the old flat runs/duct_<v2 name>_* files into run directories (DRY RUN unless --apply)
Only files a classification below names are ever removed; an unknown file is `keep`."""

import fnmatch
import glob
import json
import os
import re
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import contextlib

from geom import paths as PA
from geom import spec as SPEC

RUN_RULES = [
    ("fluid/*", "scratch"),
    ("fluid", "scratch"),
    ("solver/tmp*", "scratch"),
    ("solver/stock_fan", "scratch"),
    ("solver/stock_crop", "scratch"),
    ("solver/libolbcuda.so", "scratch"),
    ("res.npz", "regenerable"),
    ("res_res.npz", "regenerable"),
]  # everything else in a run directory is keep
SLICE_RULES = [
    ("*.gcode", "regenerable"),
    ("part.stl", "regenerable"),
]  # an OrcaSlicer result directory: result.json, orca.log, process.json are the record
DESIGN_RULES = [
    ("parts/*", "regenerable"),
    ("*.stl", "regenerable"),
    ("*_mesh.npz", "regenerable"),
]  # everything else (spec, stage JSON, logs) is keep


def classify(rel, rules):
    for pat, cls in rules:
        if fnmatch.fnmatch(rel, pat):
            return cls
    return "keep"


def _size(p):
    if os.path.isfile(p):
        return os.path.getsize(p)
    return sum(
        os.path.getsize(os.path.join(a, f)) for a, _, fs in os.walk(p) for f in fs if os.path.exists(os.path.join(a, f))
    )


def entries(root, rules):
    """(relative path, class, bytes) of the top-level removable items under root: a scratch/regenerable directory counts once"""
    out = []
    for dp, dn, fn in os.walk(root):
        rel_d = os.path.relpath(dp, root)
        if rules is DESIGN_RULES and rel_d == ".":
            dn[:] = [x for x in dn if x not in ("sim", "slice")]  # runs and slices are classified by their own rules
        for n in list(dn) + fn:
            rel = os.path.normpath(os.path.join(rel_d, n))
            cls = classify(rel, rules)
            if cls != "keep":
                out.append((rel, cls, _size(os.path.join(root, rel))))
            if cls != "keep" and n in dn:
                dn.remove(n)
    return out


def designs():
    return sorted(d for d in glob.glob(os.path.join(PA.OUT, "d/*")) if os.path.isdir(d))


def runs_of(d):
    return sorted(r for r in glob.glob(os.path.join(d, "sim/*")) if os.path.isdir(r))


def slices_of(d):
    return sorted(r for r in glob.glob(os.path.join(d, "slice/*")) if os.path.isdir(r))


def refs():
    return sorted(
        r for r in glob.glob(os.path.join(ROOT, "orca/out/*")) if os.path.isdir(r)
    )  # slices of reference and frozen parts (no design id)


def parts_of(d):
    return [(d, DESIGN_RULES)] + [(r, RUN_RULES) for r in runs_of(d)] + [(r, SLICE_RULES) for r in slices_of(d)]


def stamp(name, scenario):
    """run.json: which design, scenario and fidelity this run is, what its files are and how to recreate the regenerable ones"""
    R = PA.run_dir(name, scenario, create=True)
    did = os.path.basename(os.path.dirname(os.path.dirname(R)))
    tag, fid = os.path.basename(R).rsplit("_", 1)
    files = {}
    for dp, _dn, fn in os.walk(R):
        for n in fn:
            rel = os.path.relpath(os.path.join(dp, n), R)
            if rel != "run.json":
                files[rel] = classify(rel, RUN_RULES)
    J = {
        "design_id": did,
        "name": name,
        "scenario": scenario,
        "scenario_key": tag,
        "fidelity": fid,
        "phys_t": int(fid[1:]) / 1000.0,
        "code_hash": PA.code_hash(),
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "files": files,
        "regenerate": "SCENARIO=%s PHYS_T=%s CONE_TAG=%s SLOT_MM=%s DX=%s duct/quick_v2.sh %s"
        % (
            scenario,
            int(fid[1:]) / 1000.0,
            re.split(r"_(?:[sd][0-9]|c[a-z])", tag)[0],
            (re.search(r"_s([0-9.]+)", tag) or [0, 0])[1],
            (re.search(r"_d([0-9.]+)", tag) or [0, 0.5])[1],
            name,
        ),
    }
    with open(os.path.join(R, "run.json"), "w") as f:
        json.dump(J, f, indent=1)
    return R


def prune(name, scratch_only=False, P=None):
    """delete scratch (and regenerable) items of the design directory and its runs; returns bytes freed"""
    d = PA.design_dir(name, create=False, P=P)
    return _delete(d, ("scratch",) if scratch_only else ("scratch", "regenerable"), True)


def _delete(d, classes, apply):
    freed = 0
    for root, rules in parts_of(d):
        for rel, cls, n in entries(root, rules):
            if cls in classes:
                freed += n
                if apply:
                    p = os.path.join(root, rel)
                    shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)
    return freed


def _delete_dir(root, rules, classes, apply):
    freed = 0
    for rel, cls, n in entries(root, rules):
        if cls in classes:
            freed += n
            if apply:
                p = os.path.join(root, rel)
                shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)
    return freed


def cmd_list(name=None):
    tot = {"keep": 0, "regenerable": 0, "scratch": 0}
    for d in designs():
        rs = runs_of(d)
        keep = _size(d)
        reg = sum(n for _, c, n in entries(d, DESIGN_RULES) if c == "regenerable")
        scr = 0
        for r, rl in parts_of(d)[1:]:
            e = entries(r, rl)
            reg += sum(n for _, c, n in e if c == "regenerable")
            scr += sum(n for _, c, n in e if c == "scratch")
        nm = ""
        with contextlib.suppress(Exception):
            nm = json.load(open(os.path.join(d, "spec.json"))).get("name", "")
        if name and name != nm:
            continue
        print(
            "%-14s %-24s runs %-2d  total %6.1f MB  regenerable %6.1f MB  scratch %5.1f MB  %s"
            % (
                os.path.basename(d),
                nm,
                len(rs),
                keep / 1e6,
                reg / 1e6,
                scr / 1e6,
                " ".join(os.path.basename(r) for r in rs)
                + ("  slices: " + " ".join(os.path.basename(r) for r in slices_of(d)) if slices_of(d) else ""),
            )
        )
        tot["regenerable"] += reg
        tot["scratch"] += scr
        tot["keep"] += keep
    if not name:
        rr = refs()
        reg = sum(n for r in rr for _, c, n in entries(r, SLICE_RULES) if c == "regenerable")
        tot["regenerable"] += reg
        tot["keep"] += sum(_size(r) for r in rr)
        print(
            "%-14s %-24s slices %-2d  total %6.1f MB  regenerable %6.1f MB   (reference and frozen parts, orca/out)"
            % ("orca/out", "", len(rr), sum(_size(r) for r in rr) / 1e6, reg / 1e6)
        )
    print(
        "TOTAL %.1f MB (of which regenerable %.1f MB, scratch %.1f MB)"
        % (tot["keep"] / 1e6, tot["regenerable"] / 1e6, tot["scratch"] / 1e6)
    )


def _newest(d):
    return max([os.path.getmtime(os.path.join(a, f)) for a, _, fs in os.walk(d) for f in fs] or [0])


def cmd_gc(apply, regen, keep_days):
    freed = 0
    now = time.time()
    if regen:  # reference slices: G-code and part.stl only (the results stay)
        n = sum(_delete_dir(r, SLICE_RULES, ("regenerable",), apply) for r in refs())
        if n:
            print("%s orca/out: %.1f MB" % ("freed" if apply else "would free", n / 1e6))
        freed += n
    for d in designs():
        if keep_days and _newest(d) > now - keep_days * 86400:
            continue
        n = _delete(d, ("scratch", "regenerable") if regen else ("scratch",), apply)
        if n:
            print("%s %s: %.1f MB" % ("freed" if apply else "would free", os.path.basename(d), n / 1e6))
        freed += n
    print(
        "%s %.1f MB%s" % ("FREED" if apply else "WOULD FREE", freed / 1e6, "" if apply else "   (dry run: add --apply)")
    )


BIN_KEY = re.compile(
    r"[0-9a-f]{16}"
)  # <root>/bin/<key>/: the key of scripts/olb-store; nothing else in bin/ is ever removed


def stale_binaries(root, keep_days, now=None):
    """[(path, bytes)] of the stored solver binaries (directories named by a store key) whose last use is older than keep_days. olb_restore and olb_save touch the directory, so its mtime is the last use."""
    now = time.time() if now is None else now
    bin_dir = os.path.join(root, "bin")
    if not os.path.isdir(bin_dir):
        return []
    stale = []
    for name in sorted(os.listdir(bin_dir)):
        path = os.path.join(bin_dir, name)
        if BIN_KEY.fullmatch(name) and os.path.isdir(path) and os.path.getmtime(path) < now - keep_days * 86400:
            stale.append((path, _size(path)))
    return stale


def cmd_prune_bin(apply, keep_days=30):
    stale = stale_binaries(PA.OUT, keep_days)
    for path, size in stale:
        print("%s %s: %.1f MB" % ("deleted" if apply else "would delete", os.path.basename(path), size / 1e6))
        if apply:
            shutil.rmtree(path)
    total = sum(size for _, size in stale)
    print(
        "%s %.1f MB in %d stored binaries unused for %d days%s"
        % (
            "FREED" if apply else "WOULD FREE",
            total / 1e6,
            len(stale),
            keep_days,
            "" if apply else "   (dry run: add --apply)",
        )
    )


def cmd_verify():
    bad = 0
    for d in designs():
        did = os.path.basename(d)
        for r in runs_of(d):
            m = os.path.join(r, "res.metrics_v2.json")
            if not os.path.exists(m):
                print("INCOMPLETE %s (no metrics)" % os.path.relpath(r, ROOT))
                bad += 1
                continue
            mid = json.load(open(m)).get("design_id")
            if mid is None and os.path.basename(r).endswith("_legacy"):
                continue  # migrated before metrics carried a design id
            if mid != did:
                print("MISMATCH   %s: metrics are for design %s" % (os.path.relpath(r, ROOT), mid))
                bad += 1
            if not os.path.exists(os.path.join(r, "run.json")):
                print("NO run.json %s" % os.path.relpath(r, ROOT))
                bad += 1
    orphans = sorted(
        {
            re.sub(r"(\.metrics_v2)?(\.(json|npz|png|post\.txt|flow\.png)|_res\.npz)$", "", os.path.basename(f))
            for f in glob.glob(os.path.join(ROOT, "runs/duct_v2_*"))
        }
    )
    for o in orphans:
        print(
            "UNATTACHED runs/%s (metrics of another spec, or a run of a retired design; not part of any run directory)"
            % o
        )
    print("verify: %d problems, %d unattached flat runs in runs/ (informational)" % (bad, len(orphans)))
    return bad


def cmd_migrate(apply):
    """flat runs/duct_<name>_<tag>_0.5.* (and _0.5_g0.3 for flat) of base_v2 designs -> <design dir>/sim/<scenario>_<fid>/res.*. The fidelity is not recorded in old files: runs written after the 2026-11-08 screening regeneration (18:40) are t036,
    older ones go to <scenario>_legacy (settled 0.06 s or unknown). A run whose metrics belong to a different design id than the current spec of that name is left where it is (stale)."""
    moved = 0
    stale = []
    cut = time.mktime((2026, 11, 8, 18, 40, 0, 0, 0, -1))
    for pj in sorted(glob.glob(os.path.join(ROOT, "duct/params/*.json"))):
        name = os.path.basename(pj)[:-5]
        try:
            P = json.load(open(pj))
        except (OSError, ValueError) as e:
            print("skipping unreadable spec %s: %s" % (pj, e), file=sys.stderr)
            continue
        if P.get("builder") != "base_v2":
            continue
        did = SPEC.design_id(P)
        for scen, base in (("cone", "runs/duct_%s_cone12_0.5" % name), ("flat", "runs/duct_%s_0.5_g0.3" % name)):
            if not os.path.exists(os.path.join(ROOT, base + ".json")):
                continue
            mp = os.path.join(ROOT, base + ".metrics_v2.json")
            if os.path.exists(mp) and json.load(open(mp)).get("design_id") not in (None, did):
                stale.append(base)
                continue
            fid = "t036" if os.path.getmtime(os.path.join(ROOT, base + ".json")) >= cut else "legacy"
            dst = os.path.join(
                PA.design_dir(name, create=False, P=P), "sim", "%s_%s" % ("flat" if scen == "flat" else "cone12", fid)
            )
            for f in glob.glob(os.path.join(ROOT, base + "*")):
                rel = os.path.basename(f)[
                    len(os.path.basename(base)) :
                ]  # ".json", ".npz", "_res.npz", ".metrics_v2.json", ".png" ...
                if apply:
                    os.makedirs(dst, exist_ok=True)
                    shutil.move(f, os.path.join(dst, "res" + rel))
                moved += 1
            print("%s %s -> %s" % ("moved" if apply else "would move", base, os.path.relpath(dst, ROOT)))
            if apply and fid == "legacy":
                json.dump(
                    {
                        "design_id": did,
                        "name": name,
                        "scenario": scen,
                        "fidelity": "legacy",
                        "note": "migrated from runs/; simulated time not recorded (settled 0.06 s or unknown)",
                    },
                    open(os.path.join(dst, "run.json"), "w"),
                    indent=1,
                )
    if apply:
        for d in designs():
            for r in runs_of(d):
                if not os.path.exists(os.path.join(r, "run.json")) and os.path.exists(os.path.join(r, "res.json")):
                    nm = json.load(open(os.path.join(d, "spec.json"))).get("name")
                    tag, fid = os.path.basename(r).rsplit("_", 1)
                    os.environ["PHYS_T"] = str(int(fid[1:]) / 1000.0)
                    os.environ["CONE_TAG"] = tag
                    stamp(nm, "flat" if tag == "flat" else "cone")
    print(
        "%s %d files; %d stale runs left in runs/%s"
        % ("moved" if apply else "would move", moved, len(stale), (": " + ", ".join(stale)) if stale else "")
    )


if __name__ == "__main__":
    a = sys.argv[1:]
    c = a[0] if a else "list"
    if c == "list":
        cmd_list(a[1] if len(a) > 1 else None)
    elif c == "stamp":
        print(stamp(a[1], a[2]))
    elif c == "prune":
        print("freed %.1f MB" % (prune(a[1], "--scratch-only" in a) / 1e6))
    elif c == "gc":
        cmd_gc("--apply" in a, "--regenerable" in a, int(a[a.index("--keep-days") + 1]) if "--keep-days" in a else 0)
    elif c == "prune-bin":
        cmd_prune_bin("--apply" in a, int(a[a.index("--keep-days") + 1]) if "--keep-days" in a else 30)
    elif c == "verify":
        sys.exit(1 if cmd_verify() else 0)
    elif c == "migrate":
        cmd_migrate("--apply" in a)
    else:
        print(__doc__)
