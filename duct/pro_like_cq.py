"""FROZEN REFERENCE (d0 to d4 and the legacy path of base v2; do not extend, see duct/LEGACY.md). One-sided, low, Pro-style duct for the Hybrid fan, built in the ASSEMBLY frame (z up): a rectangular-section channel that leaves the fan outlet plane, turns to horizontal and contracts to a wide low exit facing -Y at the nozzle, with an optional vertical splitter.
Path in the nozzle frame (origin on the nozzle axis at the tip): a cubic Bezier in the y-z plane from the entry centre to the exit centre; x moves smoothly from the entry x to the exit x. Section axes: side = -x, u = the path normal rotated +90 deg about x, n = flow.
usage: python -I duct/pro_like_cq.py duct/params/<name>.json -> duct/out/<name>_parts/{outer,air,fins}.stl (assembly frame) + marker file 'assembly_frame'"""

import json
import os
import sys

import numpy as np

try:
    import cadquery as cq  # optional: only the CadQuery solids / STEP export need it; the direct mesher (duct/geom/mesher.py) and all checks run without it
except ImportError:
    cq = None
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
NOZ = np.array([325.88, -258.65, 458.45])
cut = json.load(open(os.path.join(ROOT, "data/alt/split/cut.json")))
RF = np.array(
    cut["R"], float
)  # fan-local -> assembly rotation of the cut frame (the stock design's frame adds fan_shift; see FAN_T)
FAN_T = None


def fan_pose():
    sys.path.insert(0, os.path.join(ROOT, "sim"))
    from designs import DESIGNS, fan_frame

    return fan_frame(DESIGNS["stock_owner7_s0"])


def smooth(t):
    return t * t * (3 - 2 * t)


def bez(p0, c1, c2, p3, t):
    t = np.asarray(t)[..., None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t**2 * c2 + t**3 * p3


def dbez(p0, c1, c2, p3, t):
    t = np.asarray(t)[..., None]
    return 3 * (1 - t) ** 2 * (c1 - p0) + 6 * (1 - t) * t * (c2 - c1) + 3 * t**2 * (p3 - c2)


def frame_at(P, t):
    """centre (nozzle frame), flow n, side, u at the path parameter t"""
    R, tt = fan_pose()
    e = P["entry"]
    ex = P["exit"]
    loc = np.array([sum(e["x"]) / 2, e["y"], sum(e["z"]) / 2])
    c0 = R @ loc + tt - NOZ
    n0 = R @ np.array([0, -1.0, 0])
    w0 = e["x"][1] - e["x"][0]
    h0 = e["z"][1] - e["z"][0]
    c3 = np.array([ex["x_center"], ex["y"], ex["z_center"]])
    n3 = np.array([0, -1.0, 0])
    a, b = P["path"]["lead_in"], P["path"]["lead_out"]
    p0, p3 = c0[1:], c3[1:]
    c1 = p0 + n0[1:] * a
    c2 = p3 - n3[1:] * b
    yz = bez(p0, c1, c2, p3, t)
    d = dbez(p0, c1, c2, p3, t)
    d = d / np.linalg.norm(d)
    x = c0[0] + (c3[0] - c0[0]) * smooth(t)
    n = np.array([0.0, d[0], d[1]])
    u = np.array([0.0, -n[2], n[1]])  # rotate n by +90 deg about x: (y,z) -> (-z,y)
    side = np.cross(u, n)
    c = np.array([x, yz[0], yz[1]])
    w0, h0 = P["entry"]["x"][1] - P["entry"]["x"][0], P["entry"]["z"][1] - P["entry"]["z"][0]
    zmin = P.get("z_min_above_tip")
    if (
        zmin is not None
    ):  # keep the lowest outer corner of this section at least zmin above the tip: lift the section if it dips (the whole duct then stays above the nozzle tip by construction)
        w, h = size_at(P, t, w0, h0)
        tp, tm, ts = walls_at(P, t)
        cor = [c + side * a + u * b for a in (-w / 2 - ts, w / 2 + ts) for b in (-h / 2 - tm, h / 2 + tp)]
        deficit = zmin - min(q[2] for q in cor)
        if deficit > 0:
            c = c + np.array([0.0, 0.0, deficit])
    return c, n, side, u, (w0, h0)


def size_at(P, t, w0, h0):
    ex = P["exit"]
    s = smooth(min(1, max(0, (t - P["path"]["shrink_start"]) / (1 - P["path"]["shrink_start"]))))
    return w0 + (ex["w"] - w0) * s, h0 + (ex["h"] - h0) * s


def walls_at(P, t):
    """wall thickness on the +u side, the -u side, and the sides: floor lip thinner at the exit (the +u side points down at the exit)"""
    tw = P["wall"]
    f = P["exit"].get("floor_wall", tw)
    s = smooth(t)
    return tw + (f - tw) * s, tw, tw


def rect(P, t, grow=False, ext=0.0):
    c, n, side, u, (w0, h0) = frame_at(P, t)
    w, h = size_at(P, t, w0, h0)
    c = c + n * ext
    if not grow:
        lo_s, hi_s, lo_u, hi_u = -w / 2, w / 2, -h / 2, h / 2
    else:
        tp, tm, ts = walls_at(P, t)
        lo_s, hi_s, lo_u, hi_u = -w / 2 - ts, w / 2 + ts, -h / 2 - tm, h / 2 + tp
        Fl = P.get("flange")
        if Fl:  # near the entry the outer wall blends from the stock frame (flange over the base lugs) to air + walls
            u_ = 1.0 if t >= Fl["end"] else (0.0 if t <= Fl["hold"] else (t - Fl["hold"]) / (Fl["end"] - Fl["hold"]))
            lo_s, hi_s, lo_u, hi_u = [
                Fl[k] + (v - Fl[k]) * u_
                for k, v in zip(("side_lo", "side_hi", "u_lo", "u_hi"), (lo_s, hi_s, lo_u, hi_u))
            ]
    pts = [
        c + side * a + u * b for a, b in ((lo_s, lo_u), (lo_s, hi_u), (hi_s, hi_u), (hi_s, lo_u))
    ]  # winding chosen so the lofts come out with positive volume
    return cq.Wire.makePolygon([cq.Vector(*(p + NOZ)) for p in pts], close=True)


def loft(w):
    return cq.Workplane("XY").add(cq.Solid.makeLoft(w, True))


def build(P):
    n = P["n_stations"]
    ts = np.linspace(0, 1, n)
    Fl = P.get("flange")
    to = sorted(set(ts.tolist()) | ({Fl["hold"], Fl["end"]} if Fl else set()))
    ov = P.get("overlap", 0.0)
    outer = loft(([rect(P, 0.0, True, -ov)] if ov else []) + [rect(P, t, True) for t in to])
    air = loft(
        [rect(P, 0.0, False, -(ov + 0.6))]
        + ([rect(P, 0.0, False, -ov)] if ov else [])
        + [rect(P, t) for t in ts]
        + [rect(P, 1.0, False, 1.0)]
    )
    parts = {"outer": outer, "air": air}
    S = P.get("splitter")
    if S and S.get("count", 0) >= 1:
        sts = np.linspace(S["t_start"], S["t_end"], 8)
        wires = []
        for t in sts:
            c, nn, side, u, (w0, h0) = frame_at(P, t)
            w, h = size_at(P, t, w0, h0)
            th = S["thickness"]
            pts = [
                c + side * a + u * b
                for a, b in (
                    (-th / 2, -h / 2 - 0.5),
                    (-th / 2, h / 2 + 0.5),
                    (th / 2, h / 2 + 0.5),
                    (th / 2, -h / 2 - 0.5),
                )
            ]
            wires.append(cq.Wire.makePolygon([cq.Vector(*(p + NOZ)) for p in pts], close=True))
        parts["fins"] = loft(wires)
    return parts


if __name__ == "__main__":
    P = json.load(open(sys.argv[1]))
    out = os.path.join(ROOT, "duct/out", P["name"] + "_parts")
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "assembly_frame"), "w").write("1")
    for k, v in build(P).items():
        cq.exporters.export(v, os.path.join(out, k + ".stl"), tolerance=0.02, angularTolerance=0.1)
        print(k, "valid", v.val().isValid(), "volume %.0f mm3" % v.val().Volume())
