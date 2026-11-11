"""Geometry self-check for base v2 designs (cadquery venv, seconds, no sim): python -I duct/check_v2.py <name> [<name> ...] [--ref <pro_like name>]
Per design: solids valid with positive volume; at 41 stations the air outline lies inside the outer outline and the minimum wall >= 1.2 mm (nozzle frame, shapely);
smallest inner dimension >= 3 mm; exit area; roof rise range. With --ref: air/outer volumes against the pro_like builder for that param file (flat-roof legacy designs must match within 0.5 %).
With --variants: builds one in-memory variant per feature (superellipse, wall profile, exit lip, contraction exponent, smooth loft, smooth flange, floor fillet, waypoint, exit aim, roll, teardrop on bezier3d) and checks each.
Exit status 1 if any check fails."""

import sys, os, json, math

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
os.chdir(ROOT)
import numpy as np
from shapely.geometry import Polygon
import base_v2_cq as b
from geom import invariants as INV

args = [a for a in sys.argv[1:] if not a.startswith("--")]
ref = sys.argv[sys.argv.index("--ref") + 1] if "--ref" in sys.argv else None
if ref:
    args.remove(ref)
MIN_WALL, MIN_INNER = 1.2, 3.0  # wall check has 0.05 mm slack for the chord error of filleted outlines


def to2d(pts, c, side, u):
    return [((p - c) @ side, (p - c) @ u) for p in pts]


ENTRY_TOL, MOUTH_TOL = (
    0.02,
    0.15,
)  # mm: how far the built entry may sit from the spec's entry (floor_cut designs: zero by construction), and how far the tip clearance may raise the mouth floor (the smoothing tail of a mid-path cut is about 0.06)


def check(name, P, ref=None, write=True):
    P0 = P
    P = b.resolve_placement(
        P
    )  # exit.place: the exit distance is solved from the clearance target (cached in the design directory)
    fails = []
    parts = b.build(P)
    for k, v in parts.items():
        sd = v.val()
        if not sd.isValid() or sd.Volume() <= 0:
            fails.append("%s solid invalid or non-positive volume (%.0f)" % (k, sd.Volume()))
    fv, fw, fworst = INV.fold_report(P)  # station-advance (fold) predictor on the stations that will be lofted
    fails += ["%s: %s" % (v.code, v.message) for v in fv[:3]] + (
        ["FOLD: ... and %d more fold violation(s)" % (len(fv) - 3)] if len(fv) > 3 else []
    )
    minwall, mininner, rises = 1e9, 1e9, []
    for t in np.linspace(0, 1, 41):
        c, n, side, u, _ = b.frame_at(P, t)
        A = Polygon(to2d(b.section_pts(P, t), c, side, u))
        O = Polygon(to2d(b.section_pts(P, t, True), c, side, u))
        rises.append(b.rise_at(P, t))
        if not (A.is_valid and O.is_valid):
            fails.append("t=%.2f outline invalid (self-intersecting)" % t)
            continue
        if not O.buffer(1e-6).contains(A):
            fails.append("t=%.2f air outline leaves the outer outline" % t)
        minwall = min(minwall, O.exterior.distance(A.exterior) if O.contains(A) else 0.0)
        mininner = min(
            mininner, min(np.ptp([q[0] for q in A.exterior.coords]), np.ptp([q[1] for q in A.exterior.coords]))
        )
    if minwall < MIN_WALL - 0.05:
        fails.append("minimum wall %.2f mm < %.1f" % (minwall, MIN_WALL))
    if mininner < MIN_INNER:
        fails.append("smallest inner dimension %.2f mm < %.1f" % (mininner, MIN_INNER))
    c1, _, s1, u1, _ = b.frame_at(P, 1.0)
    Ax = Polygon(to2d(b.section_pts(P, 1.0), c1, s1, u1))
    msg = (
        "%s: style %s mode %s | outer %.0f air %.0f mm3 | min wall %.2f inner %.2f | exit area %.1f mm2 | roof rise %.1f..%.1f mm"
        % (
            name,
            P.get("section", {}).get("roof", {}).get("style", "flat"),
            P["path"].get("mode", "legacy"),
            parts["outer"].val().Volume(),
            parts["air"].val().Volume(),
            minwall,
            mininner,
            Ax.area,
            min(rises),
            max(rises),
        )
    )
    if ref:
        import pro_like_cq as pl

        R = pl.build(json.load(open("duct/params/%s.json" % ref)))
        for k in ("outer", "air"):
            d = parts[k].val().Volume() / R[k].val().Volume() - 1
            msg += " | %s vs %s %+.2f %%" % (k, ref, 100 * d)
            if abs(d) > 0.005:
                fails.append("%s volume differs from %s by %.2f %%" % (k, ref, 100 * d))
    lr = b.lift_report(P)  # the build against the spec: where the tip clearance moved the entry or the mouth
    if lr["entry_offset_mm"] > ENTRY_TOL:
        fails.append(
            "ENTRY_MOVED: the built entry section is %.2f mm from the spec's entry (limit %.2f): the tip-clearance lift moved the whole path; use path.lift floor_cut"
            % (lr["entry_offset_mm"], ENTRY_TOL)
        ) if P["path"].get("lift") else None
    if lr["cut_mouth_mm"] > MOUTH_TOL:
        fails.append(
            "MOUTH_MOVED: the mouth floor is raised %.2f mm above the spec (limit %.2f): exit.z_center asks for a mouth under z_min_above_tip"
            % (lr["cut_mouth_mm"], MOUTH_TOL)
        )
    msg += " | entry moved %.2f mm, mouth lifted %.2f / floor cut %.2f mm (cut max %.2f)" % (
        lr["entry_offset_mm"],
        lr["mouth_mm"],
        lr["cut_mouth_mm"],
        lr["cut_max_mm"],
    )
    wr = b.wall_report(P)
    strict = (
        P["path"].get("mode", "legacy") == "bezier3d" or bool(os.environ.get("STRICT_WALL"))
    )  # true 3D wall (the 2D minimum above misses shear and tilt): enforced for bezier3d, reported for the frozen legacy sweeps
    if strict and (wr["p1"] < 0.8 or wr["min"] < 0.5):
        fails.append(
            "WALL_THIN: 3D wall thickness p1 %.2f mm (needs >= 0.8), min %.2f mm (needs >= 0.5); %.1f %% of passage points under 1 mm"
            % (wr["p1"], wr["min"], 100 * wr["share_below_1mm"])
        )
    msg += " | 3D wall min %.2f p1 %.2f (%.1f %% < 1 mm)%s" % (
        wr["min"],
        wr["p1"],
        100 * wr["share_below_1mm"],
        "" if strict else " [legacy: reported only]",
    )
    msg += " | fold: worst advance %.2f mm" % fworst[0] + (" (%d spacing warning(s))" % len(fw) if fw else "")
    if os.environ.get("ALLOW_FOLD"):
        fails = [f for f in fails if not f.startswith("FOLD")]
        msg += " [ALLOW_FOLD]"
    if write:  # machine-readable result in the design directory (nothing downstream has to regex the text)
        from geom import paths as PA

        CD = PA.design_dir(name, P=P0)
        json.dump(
            {
                "name": name,
                "exit_area_mm2": float(Ax.area),
                "min_wall_2d_mm": float(minwall),
                "min_inner_mm": float(mininner),
                "wall_3d": wr,
                "fold_worst_advance_mm": float(fworst[0]),
                "fold_violations": len(fv),
                "tip_clearance": lr,
                "outer_mm3": float(parts["outer"].val().Volume()),
                "air_mm3": float(parts["air"].val().Volume()),
                "failures": fails,
            },
            open(os.path.join(CD, "check.json"), "w"),
            indent=1,
        )
        PA.write_stage(
            CD,
            "check",
            "reject" if fails else "ok",
            reason="; ".join(f.split(":")[0] for f in fails) or None,
            exit_area_mm2=float(Ax.area),
            wall_p1_mm=wr["p1"],
            fold_worst_advance_mm=float(fworst[0]),
        )
    print(msg)
    [print("   FAIL:", f) for f in fails]
    return not fails


def variants():
    """one in-memory variant per v2 feature, all derived from v2_d0_flat; every one must build and pass the checks"""
    import copy

    B = json.load(open("duct/params/v2_d0_flat.json"))
    out = {}

    def v(nm, f):
        P = copy.deepcopy(B)
        P["name"] = "var_" + nm
        f(P)
        out[nm] = P

    v("superellipse_n4", lambda P: P.setdefault("section", {}).update(n=4))
    v("superellipse_n2.5", lambda P: P.setdefault("section", {}).update(n=2.5))
    v("wall_profile", lambda P: P.update(wall_profile=[2.4, 2.0, 1.6]))
    v("exit_lip", lambda P: P["exit"].update(lip_r=0.8))
    v("shrink_exp", lambda P: P["path"].update(shrink_exp=1.6))
    v("smooth_loft", lambda P: P.update(smooth_loft=True))
    v("flange_smooth", lambda P: P["flange"].update(smooth=True, stations=3))
    v("floor_fillet", lambda P: P.setdefault("section", {}).update(r_floor=1.5))
    v(
        "b3d_waypoint",
        lambda P: P["path"].update(mode="bezier3d", waypoint={"on": True, "pos": [-14.0, 23.0, 8.5], "tangent": 8}),
    )
    v("b3d_aim", lambda P: P["path"].update(mode="bezier3d", aim={"elev": 15, "az": 10}))
    v("b3d_roll", lambda P: (P["path"].update(mode="bezier3d"), P.setdefault("section", {}).update(roll_deg=4)))
    v(
        "gable_teardrop_b3d",
        lambda P: (P["path"].update(mode="bezier3d"), P.setdefault("section", {}).update(roof={"style": "teardrop"})),
    )
    return out


if "--variants" in sys.argv:
    os.environ["ALLOW_FOLD"] = (
        ""  # folds are reported as REJECTED designs (aggressive settings the check refuses), not as code failures; anything else failing is a failure
    )
    import io, contextlib

    res = {}
    rejected = []
    for k, P in variants().items():
        fv, fw, fworst = INV.fold_report(P)
        if fv:
            rejected.append(k)
            os.environ["ALLOW_FOLD"] = "1"
        res[k] = check(k, P, write=False)
        os.environ["ALLOW_FOLD"] = ""
        if fv:
            print(
                "   REJECTED by the fold check (worst advance %.2f mm): aggressive setting, not a builder failure"
                % fworst[0]
            )
    bad = [k for k, ok in res.items() if not ok]
    print(
        "VARIANTS: %d/%d ok, %d rejected by the fold check (%s)%s"
        % (
            len(res) - len(bad),
            len(res),
            len(rejected),
            ", ".join(rejected),
            (" FAILED: " + ", ".join(bad)) if bad else "",
        )
    )
    sys.exit(1 if bad else 0)
from geom import spec as SPEC

ok_all = all([check(nm, SPEC.load_spec("duct/params/%s.json" % nm), ref) for nm in args])
print("ALL OK" if ok_all else "FAILED")
sys.exit(0 if ok_all else 1)
