"""Cooling-fan designs to compare. Each: STL directory (assembly frame, from scripts/extract_head.py), optional second V6, fan outlet direction."""

import glob
import os
import sys

import numpy as np
import trimesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v6_grabcad  # noqa: E402  (needs the path line above)

HYB = dict(
    dir="data/hybrid_v2",
    fan_R=[[-1, 0, 0], [0, 0.42262, 0.90631], [0, 0.90631, -0.42262]],
    fan_t=[302.1119, -232.68016, 499.60655],
    x=(268, 346),
    y=(-298, -194),
)  # blower outlet faces down and toward -Y; long side of the outlet along X
PRO = dict(
    dir="data/pro",
    fan_R=[[0, 0, -1], [-1, 0, 0], [0, 1, 0]],
    fan_t=[260.42645, -258.19427, 496.19574],
    x=(236, 340),
    y=(-298, -230),
)
# fan moved so its three 3 mm ear holes meet the mount's matching holes (least squares over the three pairs, residual <= 0.5 mm); from the CAD hole axes, see NOTES.md
SEAT = [-0.23, 3.9, -2.3]
# "snug": SEAT plus 3.5 mm along the outlet direction (0,-0.423,-0.906), so the outlet face meets the channel rims (they sit 3.0-3.8 mm away); ear holes no longer line up (about 3.5 mm), the fan clips the mount
SNUG = [-0.23, 3.9 - 3.5 * 0.42262, -2.3 - 3.5 * 0.90631]
DESIGNS = {
    "hybrid_1v6_right": dict(
        HYB, note="Hybrid v2 as in the assembly: one V6 in the right-hand slot (x 325.9)", v6_shift=[0.0]
    ),
    "hybrid_1v6_left": dict(
        HYB, note="Hybrid v2 fan mount, the single V6 moved to the left slot (x 287.9)", v6_shift=[-38.0]
    ),
    "hybrid_2v6": dict(
        HYB,
        note="Hybrid v2 fan mount as designed: two V6 (x 325.9 and 287.9, as in the Titan Dual assembly)",
        v6_shift=[0.0, -38.0],
    ),
    "hybrid_1v6_right_seat": dict(
        HYB,
        note="as hybrid_1v6_right, fan reseated so its 3 mounting holes meet the mount's (moved 4.5 mm along its own axis)",
        v6_shift=[0.0],
        fan_shift=SEAT,
    ),
    "hybrid_1v6_left_seat": dict(
        HYB, note="as hybrid_1v6_left, fan reseated on the mount holes", v6_shift=[-38.0], fan_shift=SEAT
    ),
    "hybrid_2v6_seat": dict(
        HYB, note="as hybrid_2v6, fan reseated on the mount holes", v6_shift=[0.0, -38.0], fan_shift=SEAT
    ),
    "hybrid_1v6_right_snug": dict(
        HYB,
        note="as hybrid_1v6_right_seat, fan pushed 3.5 mm further along its outlet direction so the outlet meets the channel rims (clips the mount)",
        v6_shift=[0.0],
        fan_shift=SNUG,
    ),
    "hybrid_1v6_right_file": dict(
        HYB,
        note="stock Hybrid mount, file's solid fan block in its file position (front face on the mount plate), V6 right slot",
        v6_shift=[0.0],
    ),
    "hybrid_1v6_right_file_owner": dict(
        HYB,
        note="stock Hybrid mount, owner's hollow 4020 blower in the same pose, V6 right slot",
        v6_shift=[0.0],
        fan_model="owner",
    ),
    "pro_stock": dict(PRO, note="BigBox Pro stock single-head bracket (Fan Bracket Inlet + Outlet)", v6_shift=[0.0]),
}


def turn_hot_end(mesh, degrees):
    """a copy of `mesh` turned by `degrees` (counter-clockwise seen from above) about the vertical axis through the nozzle tip"""
    turned = mesh.copy()
    turned.apply_transform(trimesh.transformations.rotation_matrix(np.radians(degrees), [0.0, 0.0, 1.0], NOZZLE_TIP))
    return turned


def load_parts(d):
    """the parts of design `d` in the assembly frame; the V6 hot end is turned by the design's `hot_end_degrees` (default 0: the files are as in the stock assembly)"""
    out = {"v6": [], "fan": None, "body": [], "fan_fill": True}
    for f in sorted(glob.glob(d["dir"] + "/*.stl")):
        m = trimesh.load(f)
        n = os.path.basename(f)
        if n.startswith("fan_"):
            continue  # fan files in the alt assembly dirs are skipped; the fan comes from fan_model / the pose
        if "V6" in n or n.startswith("nozzle"):
            out["v6"].append(turn_hot_end(m, d["hot_end_degrees"]) if d.get("hot_end_degrees") else m)
        elif "4020fan" in n:
            if (
                d.get("fan_model") == "owner"
            ):  # the owner's hollow blower, same local frame as the file's fan block, placed with the design's fan pose
                R, t = fan_frame(d)
                o = trimesh.load("data/blower/owner_blower.stl")
                o.vertices = o.vertices @ R.T + t
                out["fan"] = o
                out["fan_fill"] = False
            else:
                out["fan"] = m.copy().apply_translation(d["fan_shift"]) if d.get("fan_shift") else m
        else:
            if ("Fan_Mount" in n or "shroud" in n) and d.get("mount_shift"):
                m = m.copy().apply_translation(d["mount_shift"])
            out["body"].append((n, m))
    if d.get("hot_end_model") == "grabcad":
        out.update(
            v6_grabcad.placed(
                d.get("hot_end_degrees", HOT_END_DEGREES), d.get("hot_end_fan_toward", v6_grabcad.FAN_TO_RIGHT_DEGREES)
            )
        )
    if out["fan"] is None and d.get("fan_model") == "owner":
        R, t = fan_frame(d)
        o = trimesh.load("data/blower/owner_blower.stl")
        o.vertices = o.vertices @ R.T + t
        out["fan"] = o
        out["fan_fill"] = False
    return out


# The fan model (both assemblies) is a solid 40.4 x 40.4 x 20 block in its own frame: x,y across the face, z = thickness 0..20. Its air exits through the notch below the block's -y face
# (face at y = -17, notch walls to y = -20, open for x -19..9). The simulated air inlet is a one-cell layer just outside that face; flow goes along local -y.

# the measured spout, the base cut plane and the fan models live in blower.py (no dependencies, so the search can import them);
# re-exported here because the pipeline scripts import them from `designs`
from blower import (  # noqa: F401
    BASE_CUT_Y,
    FAN_SLAB,
    HOT_END_DEGREES,
    NOZZLE_TIP,
    OUT_FACE_Y,
    OUT_X,
    OUT_Z,
    SPOUT_END_Y,
    SPOUT_WALL,
    SPOUT_X_LO,
    SPOUT_Z,
    duct_entry,
    fan_model,
    fan_slab,
    spout_x_hi,
)


def fan_frame(D):
    """(R, t) of the fan in the assembly frame: assembly point = R @ local + t, with the design's fan_shift applied."""
    return np.array(D["fan_R"], float), np.array(D["fan_t"], float) + np.array(D.get("fan_shift", [0, 0, 0]), float)


def inlet_quad(D, off=0.3):
    """Corners (assembly frame) of the inlet rectangle `off` mm outside the outlet face, its unit flow direction and its area in mm2."""
    R, t = fan_frame(D)
    y = OUT_FACE_Y - off
    loc = np.array([[OUT_X[0], y, OUT_Z[0]], [OUT_X[1], y, OUT_Z[0]], [OUT_X[1], y, OUT_Z[1]], [OUT_X[0], y, OUT_Z[1]]])
    return loc @ R.T + t, R @ np.array([0.0, -1.0, 0.0]), (OUT_X[1] - OUT_X[0]) * (OUT_Z[1] - OUT_Z[0])


# stock Hybrid mount + owner's hollow blower slid up the clamp's slots by s mm of slot travel (fan-local y = (0, 0.42262, 0.90631); 0 = file position, slot is 6.0 mm long)
YLOC = np.array([0.0, 0.42262, 0.90631])
for _k in range(0, 13):
    _s = _k * 0.5
    _v = (_s * YLOC).tolist()
    DESIGNS["stock_owner_s%g" % _s] = dict(
        HYB,
        note="stock Hybrid mount + owner's hollow blower, V6 turned to HOT_END_DEGREES, slid up %.1f mm along the slots (%.2f mm higher)"
        % (_s, _s * YLOC[2]),
        v6_shift=[0.0],
        hot_end_degrees=HOT_END_DEGREES,
        fan_model="owner",
        fan_shift=_v,
        mount_shift=_v,
    )

# BB Dual shroud (owner's file, placed on the stock mount holes) + V6 rotated 270 deg + owner's hollow blower in its file pose, all slid up the slots by s mm
for _k in range(0, 13):
    _s = _k * 0.5
    _v = (_s * YLOC).tolist()
    DESIGNS["bbdual_owner_s%g" % _s] = dict(
        HYB,
        x=(264, 358),
        dir="data/alt/assembly3",
        note="BB Dual shroud + owner's hollow blower, slid up %.1f mm along the slots (%.2f mm higher)"
        % (_s, _s * YLOC[2]),
        v6_shift=[0.0],
        fan_model="owner",
        fan_shift=_v,
        mount_shift=_v,
    )

# fan pushed 7.0 mm along its screws (toward the mount/shroud plate): its back face then rests on the clamp's ledge (face at w = +7.0 in the file-fan frame) and its body sits in the ring pocket (plate 7.7 mm thick, front face ~0.7 mm recessed)
AX = np.array(HYB["fan_R"], float)[:, 2]
for _k in range(0, 13):
    _s = _k * 0.5
    _v = (_s * YLOC).tolist()
    _f = (_s * YLOC + 7.0 * AX).tolist()
    DESIGNS["bbdual_owner7_s%g" % _s] = dict(
        DESIGNS["bbdual_owner_s%g" % _s],
        note="BB Dual shroud + owner's hollow blower with its back face on the clamp ledge (7.0 mm deeper than the file), slid up %.1f mm along the slots"
        % _s,
        fan_shift=_f,
    )
    DESIGNS["stock_owner7_s%g" % _s] = dict(
        DESIGNS["stock_owner_s%g" % _s],
        note="stock Hybrid mount + owner's hollow blower with its back face on the clamp ledge (7.0 mm deeper than the file), slid up %.1f mm along the slots"
        % _s,
        fan_shift=_f,
    )

# stock mount with the file's SOLID fan block (corrected pose, back face on the clamp ledge): same solids as the STL case in openlb_case/stock_stl
_d = dict(DESIGNS["stock_owner7_s0"])
_d.pop("fan_model", None)
_d["note"] = "stock Hybrid mount + the file's solid fan block, corrected pose"
DESIGNS["stock_solid7_s0"] = _d

# stock_owner7_s0 with the hot end from the owner's GrabCAD model (sim/v6_grabcad.py): heater block turned to HOT_END_DEGREES, the heat sink fan duct and its fan to the right seen from the front
_d = dict(DESIGNS["stock_owner7_s0"])
_d["hot_end_model"] = "grabcad"
_d["note"] = (
    "stock_owner7_s0 with the GrabCAD V6 hot end and its heat sink fan duct (fan to the right seen from the front)"
)
DESIGNS["stock_owner7_s0_v6g"] = _d
