"""Geometry self-check for base v2 designs (cadquery venv, seconds, no sim): python -I duct/check_v2.py <name> [<name> ...] [--ref <pro_like name>]
Per design: solids valid with positive volume; at 41 stations the air outline lies inside the outer outline and the minimum wall >= 1.2 mm (nozzle frame, shapely);
smallest inner dimension >= 3 mm; exit area; roof rise range. With --ref: air/outer volumes against the pro_like builder for that param file (flat-roof legacy designs must match within 0.5 %).
Exit status 1 if any check fails."""
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..")); sys.path.insert(0, HERE); os.chdir(ROOT)
import numpy as np
from shapely.geometry import Polygon
import base_v2_cq as b
args = [a for a in sys.argv[1:] if not a.startswith("--")]; ref = sys.argv[sys.argv.index("--ref") + 1] if "--ref" in sys.argv else None
if ref: args.remove(ref)
MIN_WALL, MIN_INNER = 1.2, 3.0      # wall check has 0.05 mm slack for the chord error of filleted outlines
def to2d(pts, c, side, u): return [((p - c) @ side, (p - c) @ u) for p in pts]
ok_all = True
for name in args:
    P = json.load(open("duct/params/%s.json" % name)); fails = []; parts = b.build(P)
    for k, v in parts.items():
        s = v.val()
        if not s.isValid() or s.Volume() <= 0: fails.append("%s solid invalid or non-positive volume (%.0f)" % (k, s.Volume()))
    minwall, mininner, rises = 1e9, 1e9, []
    for t in np.linspace(0, 1, 41):
        c, n, side, u, _ = b.frame_at(P, t); A = Polygon(to2d(b.section_pts(P, t), c, side, u)); O = Polygon(to2d(b.section_pts(P, t, True), c, side, u)); rises.append(b.rise_at(P, t))
        if not (A.is_valid and O.is_valid): fails.append("t=%.2f outline invalid (self-intersecting)" % t); continue
        if not O.buffer(1e-6).contains(A): fails.append("t=%.2f air outline leaves the outer outline" % t)
        minwall = min(minwall, O.exterior.distance(A.exterior) if O.contains(A) else 0.0); mininner = min(mininner, min(np.ptp([q[0] for q in A.exterior.coords]), np.ptp([q[1] for q in A.exterior.coords])))
    if minwall < MIN_WALL - 0.05: fails.append("minimum wall %.2f mm < %.1f" % (minwall, MIN_WALL))
    if mininner < MIN_INNER: fails.append("smallest inner dimension %.2f mm < %.1f" % (mininner, MIN_INNER))
    Ax = Polygon(to2d(b.section_pts(P, 1.0), *b.frame_at(P, 1.0)[0:1], *b.frame_at(P, 1.0)[2:4]))
    msg = "%s: style %s mode %s | outer %.0f air %.0f mm3 | min wall %.2f inner %.2f | exit area %.1f mm2 | roof rise %.1f..%.1f mm" % (name, P.get("section", {}).get("roof", {}).get("style", "flat"), P["path"].get("mode", "legacy"), parts["outer"].val().Volume(), parts["air"].val().Volume(), minwall, mininner, Ax.area, min(rises), max(rises))
    if ref:
        import pro_like_cq as pl
        R = pl.build(json.load(open("duct/params/%s.json" % ref)))
        for k in ("outer", "air"):
            d = parts[k].val().Volume() / R[k].val().Volume() - 1; msg += " | %s vs %s %+.2f %%" % (k, ref, 100 * d)
            if abs(d) > 0.005: fails.append("%s volume differs from %s by %.2f %%" % (k, ref, 100 * d))
    print(msg); [print("   FAIL:", f) for f in fails]; ok_all &= not fails
print("ALL OK" if ok_all else "FAILED"); sys.exit(0 if ok_all else 1)
