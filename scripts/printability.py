"""Printability check for a fan-mount/shroud part (FDM), judged against known-printed reference parts. Mesh-surface based (the source meshes are not closed solids).
Works on the UNION of the given meshes (e.g. base + parametric duct). usage: printability.py <label> <stl> [<stl> ...] [--wall 0.8] [--gap 1.0] [--overhang 50] [--bed 300x200x300] [--save-ref]
Metrics: bed fit; wall thickness (ray from each surface point inward to the opposite surface); narrow air gaps (ray outward to the next surface); per candidate print orientation: overhang area
(faces leaning more than --overhang degrees from vertical, facing down), support volume (overhang area x free drop to the part below or the bed), first-layer contact area.
Ratings are relative to data/print_refs.json (parts you have printed; written with --save-ref): PASS <= 1.1 x the worst reference, WARN <= 1.6 x, else FAIL."""
import os, sys, json, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "sim")); os.chdir(os.path.join(HERE, ".."))
import time as _t
_T0 = _t.time()
def log(m): print("[%5.0fs] %s" % (_t.time() - _T0, m), file=sys.stderr, flush=True)
import numpy as np, trimesh
from scipy.spatial import cKDTree
ap = argparse.ArgumentParser(); ap.add_argument("label"); ap.add_argument("stl", nargs="+"); ap.add_argument("--wall", type=float, default=1.2); ap.add_argument("--gap", type=float, default=1.5)
ap.add_argument("--overhang", type=float, default=50.0); ap.add_argument("--bed", default="300x200x300"); ap.add_argument("--fanframe", default="data/alt/split/cut.json"); ap.add_argument("--save-ref", action="store_true"); ap.add_argument("--n", type=int, default=100000); a = ap.parse_args()
meshes = [trimesh.load(f) for f in a.stl]; allm = trimesh.util.concatenate(meshes); REF = "data/print_refs.json"; refs = json.load(open(REF)) if os.path.exists(REF) else {}; out = []; M = {}
pts, fi = trimesh.sample.sample_surface(allm, a.n, seed=3); nrm = allm.face_normals[fi]; wgt = allm.area / a.n
if allm.volume < 0: nrm = -nrm                                    # outward normals (signed volume check)
log("sampled points"); cloud, _ = trimesh.sample.sample_surface(allm, 1_500_000, seed=7); log("cloud sampled"); tree = cKDTree(cloud); TOL = 0.12; log("kd-tree built")
def march(p, d, s0, smax, step):
    dist = np.full(len(p), np.inf); act = np.arange(len(p)); s = s0
    while len(act) and s <= smax:
        hit = tree.query(p[act] + d[act] * s)[0] < TOL; dist[act[hit]] = s; act = act[~hit]; s += step
    return dist
tin = march(pts, -nrm, 0.3, 6.0, 0.1); log("wall thickness done"); tout = march(pts, nrm, 0.3, 12.0, 0.1); log("gap rays done")
bb = sorted(allm.bounds[1] - allm.bounds[0], reverse=True); bed = sorted(map(float, a.bed.split("x")), reverse=True)
M["bbox"] = [round(float(b), 1) for b in bb]; M["fits_bed"] = bool(all(bb[i] <= bed[i] for i in range(3))); M["closed"] = bool(all(m.is_watertight for m in meshes)); M["area"] = round(float(allm.area), 0)
fin = np.isfinite(tin); M["wall_median"] = round(float(np.median(tin[fin])), 2) if fin.any() else None
M["thin_pct"] = round(100 * float(((tin < a.wall) & fin).sum() / len(pts)), 2)               # share of the surface backed by a wall thinner than --wall
M["wall_hist"] = {"<0.6": round(100 * float(((tin < 0.6) & fin).mean()), 1), "<0.9": round(100 * float(((tin < 0.9) & fin).mean()), 1), "<1.2": round(100 * float(((tin < 1.2) & fin).mean()), 1), "<2.0": round(100 * float(((tin < 2.0) & fin).mean()), 1), "no opposite face <6": round(100 * float((~fin).mean()), 1)}
M["narrow_gap_pct"] = round(100 * float((tout < a.gap).sum() / len(pts)), 2)                  # share of the surface facing another surface closer than --gap (air channels / slits that could fuse or clog)
dirs = {}
for nm, v in (("world +Z", [0, 0, 1]), ("world -Z", [0, 0, -1]), ("world +X", [1, 0, 0]), ("world -X", [-1, 0, 0]), ("world +Y", [0, 1, 0]), ("world -Y", [0, -1, 0])): dirs[nm] = np.array(v, float)
if os.path.exists(a.fanframe):
    R = np.array(json.load(open(a.fanframe))["R"])
    for k, nm in enumerate("xyz"):
        for s in (1, -1): dirs["fan %s%s" % ("+" if s > 0 else "-", nm)] = s * R[:, k]
sin_t = np.sin(np.radians(a.overhang)); res = []
for nm, up in dirs.items():
    up = up / np.linalg.norm(up); c = nrm @ up; ov = c < -sin_t; z = pts @ up; zmin = z.min(); free = np.zeros(len(pts))
    idx = np.where(ov)[0]; sc = 1.0
    if len(idx) > 12000: sub = np.random.default_rng(0).choice(idx, 12000, replace=False); sc = len(idx) / 12000.0; idx_full = idx; idx = sub
    d = np.tile(-up, (len(idx), 1)); drop = march(pts[idx], d, 0.8, 120.0, 1.0); drop = np.where(np.isfinite(drop), drop, z[idx] - zmin); free[idx] = np.minimum(drop, z[idx] - zmin) * sc
    fl = float(wgt * ((c < -0.98) & (z - zmin < 0.3)).sum())
    log("orientation " + nm); res.append(dict(orientation=nm, overhang_mm2=round(float(wgt * ov.sum()), 0), support_mm3=round(float(wgt * free.sum()), 0), first_layer_mm2=round(fl, 0)))
res.sort(key=lambda r: r["support_mm3"]); best = res[0]; M["best"] = best; M["support_mm3"] = best["support_mm3"]; M["overhang_mm2"] = best["overhang_mm2"]; M["first_layer_mm2"] = best["first_layer_mm2"]; M["orientations"] = res
def rate(v, key, lower=True):
    vals = [r[key] for r in refs.values() if key in r]
    if not vals: return "     "
    if lower: w = max(vals); return "PASS" if v <= 1.1 * w + 1e-6 else ("WARN" if v <= 1.6 * w + 1e-6 else "FAIL")
    w = min(vals); return "PASS" if v >= 0.9 * w - 1e-6 else ("WARN" if v >= 0.6 * w - 1e-6 else "FAIL")
def say(st, txt): out.append("%-5s %s" % (st, txt)); print(out[-1])
rf = lambda k: ("   refs: " + ", ".join("%s %s" % (n, r[k]) for n, r in refs.items() if k in r)) if any(k in r for r in refs.values()) else ""
out.append("== printability: %s  (%s; %d reference part(s): %s)" % (a.label, ", ".join(os.path.basename(f) for f in a.stl), len(refs), ", ".join(refs) or "none")); print(out[0])
say("PASS" if M["closed"] else "WARN", "closed meshes: %s" % ("yes" if M["closed"] else "no (open edges: fine for the sim, must be closed before slicing)"))
say("PASS" if M["fits_bed"] else "FAIL", "bounding box %.0f x %.0f x %.0f mm, bed %s; surface area %.0f mm2" % (*M["bbox"], a.bed, M["area"]))
say(rate(M["thin_pct"], "thin_pct"), "walls thinner than %.1f mm: %.1f%% of the surface (median wall %.2f mm; share thinner than 0.6 / 0.9 / 1.2 / 2.0 mm: %s)%s" % (a.wall, M["thin_pct"], M["wall_median"] or 0, " / ".join(str(M["wall_hist"][k]) + "%" for k in ("<0.6", "<0.9", "<1.2", "<2.0")), rf("thin_pct")))
say(rate(M["narrow_gap_pct"], "narrow_gap_pct"), "surface facing another surface closer than %.1f mm (narrow channels/slits): %.1f%%%s" % (a.gap, M["narrow_gap_pct"], rf("narrow_gap_pct")))
out.append("orientations (overhang area mm2 | support volume mm3 | first-layer area mm2):")
for r_ in res: out.append("      %-10s %6.0f | %7.0f | %5.0f" % (r_["orientation"], r_["overhang_mm2"], r_["support_mm3"], r_["first_layer_mm2"])); print(out[-1])
say(rate(M["support_mm3"], "support_mm3"), "best orientation %s: overhang %.0f mm2, support volume %.0f mm3%s" % (best["orientation"], best["overhang_mm2"], best["support_mm3"], rf("support_mm3")))
say(rate(M["first_layer_mm2"], "first_layer_mm2", False), "first-layer contact area in that orientation: %.0f mm2%s" % (M["first_layer_mm2"], rf("first_layer_mm2")))
flags = [l.split()[0] for l in out if l[:4] in ("PASS", "WARN", "FAIL")]; ov = "FAIL" if "FAIL" in flags else ("WARN" if "WARN" in flags else "PASS"); out.append("== overall: %s (%d pass, %d warn, %d fail)" % (ov, flags.count("PASS"), flags.count("WARN"), flags.count("FAIL"))); print(out[-1])
open("runs/print_%s.txt" % a.label, "w").write("\n".join(out) + "\n"); json.dump(M, open("runs/print_%s.json" % a.label, "w"), indent=1)
if a.save_ref:
    refs[a.label] = {k: M[k] for k in ("thin_pct", "narrow_gap_pct", "support_mm3", "first_layer_mm2")}; json.dump(refs, open(REF, "w"), indent=1); print("saved as a printability reference ->", REF)
