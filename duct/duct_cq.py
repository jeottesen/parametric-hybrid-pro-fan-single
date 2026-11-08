"""LEGACY: retired, kept for old results only (see duct/LEGACY.md). Parametric print-cooling duct for the BigBox Hybrid Pro (duct only; the fixed base is the ring-plate part of the BB Dual / stock mount).
usage: python -I duct/duct_cq.py duct/params/<name>.json [outdir]  -> <outdir>/<name>.stl and .step (assembly frame, mm)
Frames: assembly (z up); N = nozzle frame (origin on the nozzle axis at the tip, z up); the interface is the plane y = -20.5 in the fan-local frame of data/alt/split/cut.json."""
import sys, os, json
import numpy as np, cadquery as cq
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
cut = json.load(open(os.path.join(ROOT, "data/alt/split/cut.json"))); RF = np.array(cut["R"], float); TF = np.array(cut["t"], float)
NOZ = np.array([325.88, -258.65, 458.45])
# air section at the interface (fan-local), measured from the BB Dual duct at y = -23: x -21.4..11.4, z 2.9..20.0
IFACE_X, IFACE_Z, IFACE_Y = (-21.4, 11.4), (2.9, 20.0), -20.5

def loc2n(p): return RF @ np.asarray(p, float) + TF - NOZ          # fan-local -> nozzle frame
def n2a(p): return np.asarray(p, float) + NOZ

def rect_wire(center, normal, up, w, h):
    """Rectangle w x h centred at `center` in the plane normal to `normal` (h along the projection of `up`), as a cq Wire."""
    normal = np.asarray(normal, float) / np.linalg.norm(normal); up = np.asarray(up, float) - np.dot(up, normal) * normal; up /= np.linalg.norm(up)
    side = np.cross(up, normal)
    pts = [np.asarray(center) + sx * w / 2 * side + sy * h / 2 * up for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return cq.Wire.makePolygon([cq.Vector(*p) for p in pts], close=True)

def loft_chain(stations, wall_out):
    return cq.Workplane("XY").add(cq.Solid.makeLoft([rect_wire(c, n, up, w + 2 * wall_out, h + 2 * wall_out) for c, n, up, w, h in stations], False))

def sector(r0, r1, z0, z1, a0, a1):
    """annular sector solid about the nozzle axis (nozzle frame), angles in degrees from +X, a1 > a0."""
    prof = cq.Workplane("XZ").polyline([(r0, z0), (r1, z0), (r1, z1), (r0, z1)]).close()
    return prof.revolve(a1 - a0, (0, 0, 0), (0, 1, 0)).rotate((0, 0, 0), (0, 0, 1), a0)

def build(P):
    t = P["wall"]; R = P["ring"]; A = P["arm"]
    rb = R["r_bore"]; gap = R["gap"]
    r_air0, r_air1 = rb + t, rb + t + gap            # annular air channel
    r_out = r_air1 + t
    a0 = R["gap_center_deg"] + R["gap_deg"] / 2; a1 = R["gap_center_deg"] - R["gap_deg"] / 2 + 360   # ring spans the angles outside the gap (from gap end, counter-clockwise)
    cap_deg = np.degrees(t / (r_air0 + gap / 2))
    zb = R["z_bot"]; zt = R["z_top"]; eg = min(R.get("exit_gap", gap), gap); th = R.get("taper_h", 0.0)      # exit_gap: width of the slot at the bottom (next to the inner skirt); it widens to `gap` over taper_h mm
    def revolve(pts, ang0, ang1): return cq.Workplane("XZ").polyline(pts).close().revolve(ang1 - ang0, (0, 0, 0), (0, 1, 0)).rotate((0, 0, 0), (0, 0, 1), ang0)
    outer_pts = [(rb, zb), (r_air0 + eg + t, zb)] + ([(r_out, zb + th)] if th > 0 and eg < gap else [(r_out, zb)]) + [(r_out, zt), (rb, zt)]
    air_pts = [(r_air0, zb - 1.0), (r_air0 + eg, zb - 1.0), (r_air0 + eg, zb)] + ([(r_air1, zb + th)] if th > 0 and eg < gap else [(r_air1, zb)]) + [(r_air1, zt - t), (r_air0, zt - t)]
    ring_out = revolve(outer_pts, a0 - cap_deg, a1 + cap_deg); air = revolve(air_pts, a0, a1)
    # arm: rectangular sections from the interface to the ring entry
    c0 = loc2n([sum(IFACE_X) / 2, IFACE_Y, sum(IFACE_Z) / 2]); n0 = RF @ np.array([0, -1.0, 0]); up0 = RF @ np.array([0, 0, 1.0]); w0 = IFACE_X[1] - IFACE_X[0]; h0 = IFACE_Z[1] - IFACE_Z[0]
    ea = np.radians(A["entry_deg"]); rm = r_air0 + gap / 2
    c2 = np.array([rm * np.cos(ea), rm * np.sin(ea), A["entry_z"]]); tang = np.array([-np.sin(ea), np.cos(ea), 0.0])   # enters the ring tangentially... (flow direction chosen below)
    cm = c0 + (c2 - c0) * A["mid_frac"] + np.array([0, 0, A["mid_lift"]])
    d01 = (cm - c0) / np.linalg.norm(cm - c0); d12 = (c2 - cm) / np.linalg.norm(c2 - cm)
    zhat = np.array([0, 0, 1.0])
    st = [(c0 + n0 * -0.5, n0, up0, w0, h0), (cm, (d01 + d12) / np.linalg.norm(d01 + d12), zhat, A["w_mid"], A["h_mid"]), (c2, d12, zhat, A["w_end"], A["h_end"])]
    arm_air = loft_chain(st, 0.0)
    arm_out = loft_chain(st, t)
    bore = cq.Workplane("XY").circle(rb).extrude(zt + 5).translate((0, 0, zb - 2))             # nozzle bore: cut from the arm first so no boolean sees coincident cylinder faces
    arm_out2 = arm_out.cut(bore, clean=False); arm_air2 = arm_air.cut(bore, clean=False)
    body = ring_out.union(arm_out2, clean=False).cut(air, clean=False).cut(arm_air2, clean=False)
    parts = {"ring_out": ring_out, "air": air, "arm_out": arm_out, "arm_air": arm_air, "bore": bore}
    return body.translate(tuple(NOZ)), {k: v.translate(tuple(NOZ)) for k, v in parts.items()}

if __name__ == "__main__":
    P = json.load(open(sys.argv[1])); out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "duct/out"); os.makedirs(out, exist_ok=True)
    b, parts = build(P); name = P["name"]
    pd = os.path.join(out, name + "_parts"); os.makedirs(pd, exist_ok=True)
    for k, v in parts.items(): cq.exporters.export(v, os.path.join(pd, k + ".stl"), tolerance=0.02, angularTolerance=0.1)   # the solids; duct/build_duct.py combines them with manifold3d (robust, watertight)
    s = b.val(); print(name, "cadquery body valid", s.isValid(), "volume %.0f mm3" % s.Volume(), "(STEP written only if valid; the STL used downstream comes from build_duct.py)")
    if s.isValid(): cq.exporters.export(b, os.path.join(out, name + ".step"))
