"""Fit report for a fan + mount design: contact checks (not just overlap volume). usage: fit_report.py <design> [<design> ...]  -> prints and writes runs/fit_<design>.txt
Frame: w = distance along the screw (ear) axis from the FILE fan's back face (z=0); the clamp ledge is at w = 7.0, the mount/shroud lug plate bottom at w = 20.0 in the correct stack."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "sim")); os.chdir(os.path.join(HERE, ".."))
import numpy as np, trimesh
from scipy import ndimage
from scipy.spatial import cKDTree
from designs import DESIGNS, load_parts, fan_frame, inlet_quad
R0 = np.array(DESIGNS["hybrid_1v6_right"]["fan_R"], float); t0 = np.array(DESIGNS["hybrid_1v6_right"]["fan_t"], float); AX = R0[:, 2]; YF = R0[:, 1]
EARS = np.array([[-17.0, 17.0], [17.7, 17.0], [17.71, -17.68]])      # screw lines (fan-local x, y) at rest: the clamp slot bottoms and the stock/shroud lug holes
def wcoord(p): return (p - t0) @ AX
def perp(p, ctr): d = p - ctr; return np.linalg.norm(d - (d @ AX)[:, None] * AX, axis=1)
def near(m, ctrs, rmax, sign):
    c = m.triangles_center; n = m.face_normals @ AX; a = m.area_faces; sel = np.zeros(len(c), bool)
    for e in ctrs: sel |= perp(c, e) < rmax
    sel &= (n * sign > 0.98); return wcoord(c[sel]), a[sel]
def loops(m, w, ctrs_plane, Xf, Yf, tf):
    s = m.section(plane_origin=t0 + w * AX, plane_normal=AX); out = []
    if s is None: return out
    for e in s.discrete:
        if len(e) < 8: continue
        c = e.mean(0); r = np.linalg.norm(e - c, axis=1)
        if 1.2 < r.mean() < 2.4 and r.std() < .25: out.append(((c - tf) @ Xf, (c - tf) @ Yf))
    return out
def report(name):
    D = DESIGNS[name]; P = load_parts(D); R, tf = fan_frame(D); Xf, Yf = R[:, 0], R[:, 1]; L = []; flags = []
    def add(tag, txt, st=None):
        L.append("%-5s %s" % (st or "     ", txt)); (flags.append(st) if st else None)
    def rate(v, ok, warn, lo=False): return "PASS" if ok(v) else ("WARN" if warn(v) else "FAIL")
    fan = P["fan"]; mount = [m for n, m in P["body"] if "Fan_Mount" in n or "shroud" in n][0]; clamp = [m for n, m in P["body"] if "Bearing_Trap_Rear" in n or n.startswith("trap_rear")][0]
    ears_world = [tf + R @ np.array([x, y, 0]) for x, y in ([-17.7, 17.7], [17.7, 17.7], [17.7, -17.7])]   # ear positions of the fan model (file)
    screw_world = [t0 + (np.array(D.get("mount_shift", [0, 0, 0])) ) + x * R0[:, 0] + y * R0[:, 1] for x, y in EARS]       # screw lines: rest positions moved with the slot shift
    L.append("== fit report: %s  (%s)" % (name, D["note"])); fv = wcoord(fan.vertices); back, front = fv.min(), fv.max()
    # A. clamp ledge vs fan back face
    wl, al = near(clamp, screw_world, 14, +1); led = np.round(wl * 2) / 2; cand = {k: al[led == k].sum() for k in np.unique(led) if 3 < k < 11}; ledge = max(cand, key=cand.get) if cand else float("nan")
    g = back - ledge; add("A", "fan back face w = %+.1f, clamp ledge w = %+.1f  ->  gap %+.1f mm (negative = fan is inside the clamp)" % (back, ledge, g), rate(abs(g), lambda v: v <= .3, lambda v: v <= 1.0))
    # B. ear tops vs lug bottoms
    wt, at = near(fan, ears_world, 3.2, +1); eartop = wt[at > 1].max() if (at > 1).any() else float("nan")
    wb, ab = near(mount, screw_world, 5.0, -1); lugb = wb[(ab > 1) & (wb > ledge + 3)].min() if ((ab > 1) & (wb > ledge + 3)).any() else float("nan")
    g2 = lugb - eartop; add("B", "ear tops w = %+.1f, lug plate bottom w = %+.1f  ->  gap %+.1f mm (negative = ears pushed into the plate)" % (eartop, lugb, g2), rate(g2, lambda v: -.3 <= v <= .5, lambda v: -1.5 <= v <= 1.5))
    # C. front face vs plate outer face
    wo, ao = near(mount, screw_world, 14, +1); oc = np.round(wo * 2) / 2; cd = {k: ao[oc == k].sum() for k in np.unique(oc) if k > lugb + 3}; outer = max(cd, key=cd.get) if cd else float("nan")
    add("C", "fan front face w = %+.1f, plate outer face w = %+.1f  ->  fan face is %.1f mm %s the plate's outer face (info)" % (front, outer, abs(outer - front), "below" if outer >= front else "proud of"))
    # D. screw hole alignment fan ear holes vs mount lug holes
    fh = loops(fan, back + 5.0, None, Xf, Yf, tf); mh = loops(mount, lugb + 2.0, None, Xf, Yf, tf)
    if fh and mh:
        offs = [min(np.hypot(a - c, b - d) for c, d in mh) for a, b in fh]; add("D", "fan ear holes vs mount lug holes (%d / %d found): offsets %s mm" % (len(fh), len(mh), ", ".join("%.2f" % o for o in offs)), rate(max(offs), lambda v: v <= .8, lambda v: v <= 1.2))
    else: add("D", "hole loops not found (fan %d, mount %d)" % (len(fh), len(mh)), "WARN")
    # E. slot range
    s = float((tf - t0) @ YF); add("E", "slot travel s = %.2f mm (slots allow 0 .. 6.0)" % s, "PASS" if -0.05 <= s <= 6.05 else "FAIL")
    # F. outlet coverage of the mount mouth
    pm, _ = trimesh.sample.sample_surface(mount, 1_500_000, seed=0); tree = cKDTree(pm); q, n0, _a = inlet_quad(D, off=0.0); hits = []
    for x in np.linspace(q[1, 0], q[0, 0], 14)[1:-1]:
        for b in np.linspace(0.05, 0.95, 10):
            p = q[1] + (q[3] - q[1]) * b; p = np.array([x, p[1], p[2]]); z = 0.0
            while z < 30 and tree.query(p + n0 * z)[0] > 0.35: z += 0.25
            hits.append(z)
    h = np.array(hits); cov = 100 * (h >= 10).mean(); blk = 100 * (h < 6).mean()
    add("F", "outlet flow: %.0f%% enters the mount mouth (>= 10 mm free), %.0f%% hits a wall within 6 mm, median free path %.1f mm" % (cov, blk, np.median(h)), rate(cov, lambda v: v >= 75, lambda v: v >= 50))
    # G. clash volumes
    DX = .4; allm = [fan, mount, clamp] + P["v6"] + [m for n, m in P["body"] if m is not mount and m is not clamp]; lo = np.min([m.bounds[0] for m in allm], 0) - 3; hi = np.max([m.bounds[1] for m in allm], 0) + 3; shp = np.ceil((hi - lo) / DX).astype(int)
    def vox(m, fill=True):
        p, _ = trimesh.sample.sample_surface(m, int(m.area / (DX * .4) ** 2) + 1000, seed=1); i = np.floor((p - lo) / DX).astype(int); ok = ((i >= 0) & (i < shp)).all(1); g_ = np.zeros(shp, bool); g_[tuple(i[ok].T)] = True
        return ndimage.binary_fill_holes(g_) if fill else g_
    Fv, Mv, Cv = vox(fan, P["fan_fill"]), vox(mount), vox(clamp); V6 = np.zeros(shp, bool)
    for m in P["v6"]: V6 |= vox(m)
    Oth = np.zeros(shp, bool)
    for n, m in P["body"]:
        if m is not mount and m is not clamp: Oth |= vox(m)
    c = lambda a, b: (a & b).sum() * DX ** 3
    add("G", "clash volumes (mm3, info): fan-mount %.0f | fan-clamp %.0f | mount-clamp %.0f | mount-V6 %.0f | mount-carriage/traps/IR %.0f | fan-carriage/traps/IR %.0f" % (c(Fv, Mv), c(Fv, Cv), c(Mv, Cv), c(Mv, V6), c(Mv, Oth), c(Fv, Oth)))
    # H. bed standoff
    tip = min(m.bounds[0, 2] for m in P["v6"]); bed = tip - 0.3; so = mount.bounds[0, 2] - bed
    add("H", "mount lowest point is %.2f mm above the bed (bed 0.3 mm under the tip)" % so, rate(so, lambda v: v >= 1.0, lambda v: v >= 0))
    st = "PASS" if all(f == "PASS" for f in flags) else ("FAIL" if "FAIL" in flags else "WARN")
    L.append("== overall: %s (%d pass, %d warn, %d fail)" % (st, flags.count("PASS"), flags.count("WARN"), flags.count("FAIL")))
    txt = "\n".join(L); print(txt + "\n"); open("runs/fit_%s.txt" % name, "w").write(txt + "\n"); return name, flags
res = [report(n) for n in sys.argv[1:]]
print("summary  (A ledge, B ear/lug, D holes, E slot, F outlet, H bed)")
for n, f in res: print("  %-26s %s" % (n, " ".join(f)))
