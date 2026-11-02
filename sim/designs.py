"""Cooling-fan designs to compare. Each: STL directory (assembly frame, from scripts/extract_head.py), optional second V6, fan outlet direction."""
import glob, os, numpy as np, trimesh
HYB = dict(dir="data/hybrid_v2", fan_dir=(0, -0.4, -0.9), fan_long=(1, 0, 0), x=(268, 346), y=(-298, -194))   # blower outlet faces down and toward -Y; long side of the outlet along X
PRO = dict(dir="data/pro", fan_dir=(0, 0, -1), fan_long=(0, 1, 0), x=(236, 340), y=(-298, -230))
DESIGNS = {
    "hybrid_1v6_right": dict(HYB, note="Hybrid v2 as in the assembly: one V6 in the right-hand slot (x 325.9)", v6_shift=[0.0]),
    "hybrid_1v6_left":  dict(HYB, note="Hybrid v2 fan mount, the single V6 moved to the left slot (x 287.9)", v6_shift=[-38.0]),
    "hybrid_2v6":       dict(HYB, note="Hybrid v2 fan mount as designed: two V6 (x 325.9 and 287.9, as in the Titan Dual assembly)", v6_shift=[0.0, -38.0]),
    "pro_stock":        dict(PRO, note="BigBox Pro stock single-head bracket (Fan Bracket Inlet + Outlet)", v6_shift=[0.0]),
}
def load_parts(d):
    out = {"v6": [], "fan": None, "body": []}
    for f in sorted(glob.glob(d["dir"] + "/*.stl")):
        m = trimesh.load(f); n = os.path.basename(f)
        if "V6" in n: out["v6"].append(m)
        elif "4020fan" in n: out["fan"] = m
        else: out["body"].append((n, m))
    return out
