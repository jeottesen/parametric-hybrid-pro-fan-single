"""LEGACY: retired, kept for old results only (see duct/LEGACY.md). One-branch, stock-style duct for the BigBox Hybrid fan: a box (rectangular sections) that moves and shrinks from the fan outlet to an exit pocket near the nozzle, with optional slanted fins.
Built in the FAN-LOCAL frame (flow toward -y; see stock_duct/review_brief.md); writes the solids as STL for duct/build_stock_like.py (manifold3d booleans, pose, fuse with the stock base).
usage: python -I duct/stock_like_cq.py duct/params/<name>.json   -> duct/out/<name>_parts/{outer,air,fins}.stl   (fan-local frame)"""
import sys, os, json
import numpy as np, cadquery as cq
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

def section(P, s):
    """air rectangle (x0, x1, z0, z1) at the fraction s (0 = entry, 1 = exit) along the duct; each edge holds its entry value until hold[edge] then moves linearly to the exit value."""
    e, x, h = P["entry"], P["exit"], P["hold"]
    def edge(a, b, k): f = 0.0 if s <= h[k] else (s - h[k]) / (1 - h[k]); return a + (b - a) * f
    return edge(e["x"][0], x["x"][0], "x_min"), edge(e["x"][1], x["x"][1], "x_max"), edge(e["z"][0], x["z"][0], "z_min"), edge(e["z"][1], x["z"][1], "z_max")
def y_at(P, s): return P["entry"]["y"] + (P["exit"]["y"] - P["entry"]["y"]) * s
def rect(P, s, grow=0.0):
    x0, x1, z0, z1 = section(P, s); y = y_at(P, s); g = grow
    return cq.Wire.makePolygon([cq.Vector(x0 - g, y, z0 - g), cq.Vector(x1 + g, y, z0 - g), cq.Vector(x1 + g, y, z1 + g), cq.Vector(x0 - g, y, z1 + g)], close=True)
def loft(wires): return cq.Workplane("XY").add(cq.Solid.makeLoft(wires, True))

def fin_wire(P, F, s):
    x0, x1, z0, z1 = section(P, s); y = y_at(P, s); th = F["thickness"]; hgt = (z1 - z0) + 1.0; xf = x0 + F["foot_frac"] * (x1 - x0); dxh = hgt / np.tan(np.radians(F["angle_deg"]))
    zb = z0 - 0.5
    return cq.Wire.makePolygon([cq.Vector(xf, y, zb), cq.Vector(xf + th, y, zb), cq.Vector(xf + th + dxh, y, zb + hgt), cq.Vector(xf + dxh, y, zb + hgt)], close=True)

def outer_rect(P, s, ov=0.0):
    """outer wall rectangle at fraction s: air + wall, except near the entry where it blends from the stock mount's frame (flange that overlaps the base lugs) to air + wall"""
    x0, x1, z0, z1 = section(P, s); t = P["wall"]; ax0, ax1, az0, az1 = x0 - t, x1 + t, z0 - t, z1 + t; Fl = P.get("flange")
    if Fl:
        u = 1.0 if s >= Fl["end_frac"] else (0.0 if s <= Fl["hold_frac"] else (s - Fl["hold_frac"]) / (Fl["end_frac"] - Fl["hold_frac"]))
        fx, fz = Fl["x"], Fl["z"]; ax0, ax1, az0, az1 = fx[0] + (ax0 - fx[0]) * u, fx[1] + (ax1 - fx[1]) * u, fz[0] + (az0 - fz[0]) * u, fz[1] + (az1 - fz[1]) * u
    y = y_at(P, s) + ov
    return cq.Wire.makePolygon([cq.Vector(ax0, y, az0), cq.Vector(ax1, y, az0), cq.Vector(ax1, y, az1), cq.Vector(ax0, y, az1)], close=True)
def air_rect(P, s, ov=0.0):
    x0, x1, z0, z1 = section(P, s); y = y_at(P, s) + ov
    return cq.Wire.makePolygon([cq.Vector(x0, y, z0), cq.Vector(x1, y, z0), cq.Vector(x1, y, z1), cq.Vector(x0, y, z1)], close=True)

def build(P):
    n = P["n_stations"]; ss = np.linspace(0, 1, n); ov = P.get("overlap", 0.0)                 # overlap: the entry stations are repeated `ov` mm up into the base so the fuse has real volume contact
    fl = P.get("flange"); extra = sorted({round(v, 4) for v in ([fl["hold_frac"], fl["end_frac"]] if fl else [])}); ss_o = sorted(set(ss.tolist()) | set(extra))
    outer = loft(([outer_rect(P, 0.0, ov)] if ov else []) + [outer_rect(P, s) for s in ss_o]); air = loft([air_rect(P, 0.0, ov + 0.6)] + ([air_rect(P, 0.0, ov)] if ov else []) + [air_rect(P, s) for s in ss] + [air_rect(P, 1.0, -1.0)])
    parts = {"outer": outer, "air": air}    
    parts = {"outer": outer, "air": air}          # the air solid sticks out past both end planes so the subtraction really opens the ends
    F = P.get("fin")
    if F and F.get("count", 0) >= 1:
        fs = np.linspace(F["start_frac"], F["end_frac"], max(2, int(round(n * (F["end_frac"] - F["start_frac"])))) + 1); parts["fins"] = loft([fin_wire(P, F, s) for s in fs])
    return parts
if __name__ == "__main__":
    P = json.load(open(sys.argv[1])); out = os.path.join(ROOT, "duct/out", P["name"] + "_parts"); os.makedirs(out, exist_ok=True)
    for k, v in build(P).items():
        cq.exporters.export(v, os.path.join(out, k + ".stl"), tolerance=0.02, angularTolerance=0.1); print(k, "valid", v.val().isValid(), "volume %.0f mm3" % v.val().Volume())
