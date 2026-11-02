"""Printability check for a fan-mount/shroud part (FDM), judged against known-printed reference parts. Works on the UNION of the given meshes (e.g. base + parametric duct).
usage: printability.py <label> <stl> [<stl> ...] [--dx 0.25] [--wall 0.8] [--gap 1.0] [--overhang 50] [--bed 300x200x300] [--save-ref]
Metrics: closed meshes, bed fit, wall-thickness profile, narrow air passages, trapped cavities, and per candidate print orientation: support volume (45-degree rule), longest unsupported
reach, first-layer area. Ratings are relative to data/print_refs.json (written with --save-ref for parts you have printed): PASS <= 1.1 x the worst reference, WARN <= 1.6 x, else FAIL."""
import os, sys, json, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "sim")); os.chdir(os.path.join(HERE, ".."))
import numpy as np, trimesh
from scipy import ndimage
ap = argparse.ArgumentParser(); ap.add_argument("label"); ap.add_argument("stl", nargs="+"); ap.add_argument("--dx", type=float, default=0.25); ap.add_argument("--wall", type=float, default=0.8); ap.add_argument("--gap", type=float, default=1.0)
ap.add_argument("--overhang", type=float, default=50.0); ap.add_argument("--bed", default="300x200x300"); ap.add_argument("--fanframe", default="data/alt/split/cut.json"); ap.add_argument("--save-ref", action="store_true"); a = ap.parse_args()
meshes = [trimesh.load(f) for f in a.stl]; allm = trimesh.util.concatenate(meshes); DX = a.dx; out = []; REF = "data/print_refs.json"
refs = json.load(open(REF)) if os.path.exists(REF) else {}
dirs = {}
for nm, v in (("+Z", [0, 0, 1]), ("-Z", [0, 0, -1]), ("+X", [1, 0, 0]), ("-X", [-1, 0, 0]), ("+Y", [0, 1, 0]), ("-Y", [0, -1, 0])): dirs["world " + nm] = np.array(v, float)
if os.path.exists(a.fanframe):
    R = np.array(json.load(open(a.fanframe))["R"])
    for k, nm in enumerate("xyz"):
        for s in (1, -1): dirs["fan %s%s" % ("+" if s > 0 else "-", nm)] = s * R[:, k]
def voxelize(m, up, pad=3):
    z = up / np.linalg.norm(up); x = np.cross(z, [0.3, 0.5, 0.8]); x /= np.linalg.norm(x); y = np.cross(z, x); Rm = np.stack([x, y, z]); mm = m.copy(); mm.vertices = mm.vertices @ Rm.T
    lo = mm.bounds[0] - pad * DX; hi = mm.bounds[1] + pad * DX; shp = np.ceil((hi - lo) / DX).astype(int); g = np.zeros(shp, bool)
    n = int(mm.area / (DX * .4) ** 2) + 1000
    for c0 in range(0, n, 2_000_000):
        p, _ = trimesh.sample.sample_surface(mm, min(2_000_000, n - c0), seed=c0 + 1); i = np.floor((p - lo) / DX).astype(int); g[tuple(i.T)] = True
    return ndimage.binary_fill_holes(g), mm
M = {}                                                                           # the metrics of this part
solid, mm = voxelize(allm, list(dirs.values())[0]); vol = float(solid.sum() * DX ** 3); bb = sorted(mm.bounds[1] - mm.bounds[0], reverse=True); bed = sorted(map(float, a.bed.split("x")), reverse=True)
M["volume"] = vol; M["bbox"] = [round(float(b), 1) for b in bb]; M["fits_bed"] = bool(all(bb[i] <= bed[i] for i in range(3))); M["closed"] = bool(all(m.is_watertight for m in meshes))
edt = ndimage.distance_transform_edt(solid); prof = {}
for t in (0.6, 0.8, 1.0, 1.2, 1.6, 2.4):
    r = t / 2 / DX; opened = ndimage.distance_transform_edt(~(edt > r)) <= r; prof[t] = float((solid & opened).sum() * DX ** 3 / vol)
M["wall_profile"] = {str(k): round(v, 3) for k, v in prof.items()}; M["thin_pct"] = round(100 * (1 - prof[min(prof, key=lambda k: abs(k - a.wall))]), 2)   # share of the volume thinner than --wall
air = ~solid; ra = a.gap / 2 / DX; eda = ndimage.distance_transform_edt(air); opa = ndimage.distance_transform_edt(~(eda > ra)) <= ra; thin_air = air & ~opa
nbr = ndimage.uniform_filter(solid.astype(np.float32), size=max(3, int(round(3.0 / DX)))); thin_air &= nbr > 0.40; la, na = ndimage.label(thin_air); sa = ndimage.sum(thin_air, la, range(1, na + 1)) * DX ** 3 if na else np.array([]); M["narrow_air_mm3"] = round(float(sa[sa > 3.0].sum()), 1)
lab2, n2 = ndimage.label(air); M["trapped_mm3"] = round(float((air & (lab2 != lab2[0, 0, 0])).sum() * DX ** 3), 1)
del edt, eda, opa, thin_air, nbr
res = []; tanth = np.tan(np.radians(a.overhang)); reach_c = max(1, int(round(tanth))); st = ndimage.generate_binary_structure(2, 1)
for nm, up in dirs.items():
    s, _ = voxelize(allm, up); nz = s.shape[2]; carry = np.zeros(s.shape[:2], bool); supp = 0; reach = 0.0; ovc = 0
    for k in range(nz - 1, 0, -1):
        below = ndimage.binary_dilation(s[:, :, k - 1], structure=st, iterations=reach_c) if s[:, :, k - 1].any() else np.zeros(s.shape[:2], bool); ov = s[:, :, k] & ~below
        supp += int((carry & ~s[:, :, k]).sum()); carry = (carry & ~s[:, :, k]) | ov; ovc += int(ov.sum())
        if ov.any():
            sup_cells = s[:, :, k] & below; d = ndimage.distance_transform_edt(~sup_cells) if sup_cells.any() else np.full(ov.shape, 99.0); reach = max(reach, float(d[ov].max()) * DX)
    supp += int(carry.sum()); z0 = s.any((0, 1)).argmax(); fl = float(s[:, :, z0:z0 + max(1, int(round(0.4 / DX)))].any(2).sum() * DX ** 2)
    res.append(dict(orientation=nm, support_mm3=supp * DX ** 3, reach_mm=reach, first_layer_mm2=fl, overhang_mm2=ovc * DX ** 2)); del s
res.sort(key=lambda r: r["support_mm3"]); best = res[0]; M["best"] = {k: (round(v, 1) if isinstance(v, float) else v) for k, v in best.items()}; M["support_pct"] = round(100 * best["support_mm3"] / vol, 1); M["orientations"] = res
def rate(v, key, lower_is_better=True):
    if key not in {k for r in refs.values() for k in r}: return "     "
    vals = [r[key] for r in refs.values() if key in r]
    if lower_is_better: w = max(vals); return "PASS" if v <= 1.1 * w + 1e-6 else ("WARN" if v <= 1.6 * w + 1e-6 else "FAIL")
    w = min(vals); return "PASS" if v >= 0.9 * w - 1e-6 else ("WARN" if v >= 0.6 * w - 1e-6 else "FAIL")
def say(st, txt): out.append("%-5s %s" % (st, txt)); print(out[-1])
out.append("== printability: %s  (%s; voxel %.2f mm; %d reference part(s): %s)" % (a.label, ", ".join(os.path.basename(f) for f in a.stl), DX, len(refs), ", ".join(refs) or "none")); print(out[0])
say("PASS" if M["closed"] else "WARN", "closed meshes: %s" % ("yes" if M["closed"] else "no (open edges: fine for the sim, must be closed before slicing)"))
say("PASS" if M["fits_bed"] else "FAIL", "volume %.0f mm3, bounding box %.0f x %.0f x %.0f mm, bed %s" % (vol, *M["bbox"], a.bed))
refm = lambda k: ", ".join("%s %s" % (n, r[k]) for n, r in refs.items() if k in r)
say(rate(M["thin_pct"], "thin_pct"), "volume thinner than %.1f mm: %.1f%%   (wall profile, share of volume at least this thick: %s)%s" % (a.wall, M["thin_pct"], ", ".join("%.1f mm %.0f%%" % (float(k), 100 * v) for k, v in M["wall_profile"].items()), ("   refs: " + refm("thin_pct")) if refs else ""))
say(rate(M["narrow_air_mm3"], "narrow_air_mm3"), "narrow air passages (< %.1f mm, walled both sides): %.0f mm3%s" % (a.gap, M["narrow_air_mm3"], ("   refs: " + refm("narrow_air_mm3")) if refs else ""))
say("PASS" if M["trapped_mm3"] < 1 else "WARN", "trapped air cavities: %.0f mm3" % M["trapped_mm3"])
out.append("orientations (support volume mm3 | longest unsupported reach mm | first-layer area mm2):")
for r_ in res: out.append("      %-10s %7.0f | %5.1f | %6.0f" % (r_["orientation"], r_["support_mm3"], r_["reach_mm"], r_["first_layer_mm2"])); print(out[-1])
say(rate(M["support_pct"], "support_pct"), "best orientation %s: support %.0f mm3 = %.0f%% of the part%s" % (best["orientation"], best["support_mm3"], M["support_pct"], ("   refs: " + refm("support_pct")) if refs else ""))
M["reach_mm"] = round(best["reach_mm"], 1); M["first_layer_mm2"] = round(best["first_layer_mm2"], 0)
say(rate(M["reach_mm"], "reach_mm"), "longest unsupported reach in that orientation: %.1f mm%s" % (M["reach_mm"], ("   refs: " + refm("reach_mm")) if refs else ""))
say(rate(M["first_layer_mm2"], "first_layer_mm2", False), "first-layer contact area: %.0f mm2%s" % (M["first_layer_mm2"], ("   refs: " + refm("first_layer_mm2")) if refs else ""))
flags = [l.split()[0] for l in out if l[:4] in ("PASS", "WARN", "FAIL")]; ov = "FAIL" if "FAIL" in flags else ("WARN" if "WARN" in flags else "PASS"); out.append("== overall: %s (%d pass, %d warn, %d fail)" % (ov, flags.count("PASS"), flags.count("WARN"), flags.count("FAIL"))); print(out[-1])
open("runs/print_%s.txt" % a.label, "w").write("\n".join(out) + "\n"); json.dump(M, open("runs/print_%s.json" % a.label, "w"), indent=1)
if a.save_ref:
    refs[a.label] = {k: M[k] for k in ("thin_pct", "narrow_air_mm3", "support_pct", "reach_mm", "first_layer_mm2", "volume")}; json.dump(refs, open(REF, "w"), indent=1); print("saved as a printability reference ->", REF)
