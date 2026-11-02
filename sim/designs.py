"""Cooling-fan designs to compare. Each: STL directory (assembly frame, from scripts/extract_head.py), optional second V6, fan outlet direction."""
import glob, os, numpy as np, trimesh
HYB = dict(dir="data/hybrid_v2", fan_dir=(0, -0.4, -0.9), fan_long=(1, 0, 0), x=(268, 346), y=(-298, -194))   # blower outlet faces down and toward -Y; long side of the outlet along X
PRO = dict(dir="data/pro", fan_dir=(0, 0, -1), fan_long=(0, 1, 0), x=(236, 340), y=(-298, -230))
# fan moved so its three 3 mm ear holes meet the mount's matching holes (least squares over the three pairs, residual <= 0.5 mm); from the CAD hole axes, see NOTES.md
SEAT = [-0.23, 3.9, -2.3]
DESIGNS = {
    "hybrid_1v6_right": dict(HYB, note="Hybrid v2 as in the assembly: one V6 in the right-hand slot (x 325.9)", v6_shift=[0.0]),
    "hybrid_1v6_left":  dict(HYB, note="Hybrid v2 fan mount, the single V6 moved to the left slot (x 287.9)", v6_shift=[-38.0]),
    "hybrid_2v6":       dict(HYB, note="Hybrid v2 fan mount as designed: two V6 (x 325.9 and 287.9, as in the Titan Dual assembly)", v6_shift=[0.0, -38.0]),
    "hybrid_1v6_right_seat": dict(HYB, note="as hybrid_1v6_right, fan reseated so its 3 mounting holes meet the mount's (moved 4.5 mm along its own axis)", v6_shift=[0.0], fan_shift=SEAT),
    "hybrid_1v6_left_seat":  dict(HYB, note="as hybrid_1v6_left, fan reseated on the mount holes", v6_shift=[-38.0], fan_shift=SEAT),
    "hybrid_2v6_seat":       dict(HYB, note="as hybrid_2v6, fan reseated on the mount holes", v6_shift=[0.0, -38.0], fan_shift=SEAT),
    "pro_stock":        dict(PRO, note="BigBox Pro stock single-head bracket (Fan Bracket Inlet + Outlet)", v6_shift=[0.0]),
}
def load_parts(d):
    out = {"v6": [], "fan": None, "body": []}
    for f in sorted(glob.glob(d["dir"] + "/*.stl")):
        m = trimesh.load(f); n = os.path.basename(f)
        if "V6" in n: out["v6"].append(m)
        elif "4020fan" in n: out["fan"] = m.copy().apply_translation(d["fan_shift"]) if d.get("fan_shift") else m
        else: out["body"].append((n, m))
    return out

def inlet_rect(fan, D):
    """The fan's outlet footprint used as the airflow inlet: (4 corners just under the outlet face, unit flow direction)."""
    n0 = np.array(D["fan_dir"], float); n0 /= np.linalg.norm(n0); e1 = np.array(D["fan_long"], float); e1 -= e1 @ n0 * n0; e1 /= np.linalg.norm(e1); e2 = np.cross(n0, e1)
    c = fan.triangles_center; pr = c @ n0; sel = fan.face_normals @ n0 > 0.98; mx = pr[sel].max(); face = c[sel & (pr > mx - 1.5)]
    u, v = face @ e1, face @ e2; t = mx + 0.5
    return np.array([a * e1 + b * e2 + t * n0 for a, b in ((u.min(), v.min()), (u.max(), v.min()), (u.max(), v.max()), (u.min(), v.max()))]), n0
