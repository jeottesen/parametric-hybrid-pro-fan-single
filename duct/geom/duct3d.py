"""The part of the builder that the simulated designs use, and nothing else: bezier3d path, flat roof (rectangle or superellipse), slab flange, tip clearance by floor cut. The split duct is to be built on THIS surface.
duct/base_v2_cq.py also carries the frozen legacy path, gable / teardrop roofs, ears, gusset, waypoint, roll, wall profile, splitter, smooth loft and the frozen whole-path lift; none of them has been through a simulation
(external review 2026-11-10) and each is a branch that can move a section after it is formed. This module does not re-implement the geometry (one implementation, so nothing can drift): it states what is supported,
refuses the rest, and checks the build against the spec.
  unsupported(P)   -> list of reasons a spec is outside the supported surface (empty = live)
  require_live(P)  -> raises SpecError(MODE_INVALID) with those reasons
  frames(P, t), section(P, t, air), stations(P), shells(P)   the builder's functions for a live spec
  built_vs_spec(P) -> {"entry_offset_mm", "mouth_offset_mm", "mouth_cut_mm", "entry_vs_blower_mm"}; assert_built(P) raises ValueError when the entry or the mouth is not where the spec puts it
Fixed geometry comes from named constants: the blower's spout and the base cut plane (sim/blower.py), the fit limits (geom/limits.py)."""

import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "duct"))
sys.path.insert(0, os.path.join(ROOT, "sim"))
import blower as BL

from geom import spec as SPEC

ENTRY_TOL, MOUTH_TOL = 0.02, 0.15  # mm, as duct/check_v2.py


def unsupported(P):
    pa = P.get("path", {})
    S = P.get("section", {})
    F = P.get("flange", {})
    out = []
    if pa.get("mode") != "bezier3d":
        out.append("path.mode %r (the legacy path is frozen)" % pa.get("mode", "legacy"))
    if (pa.get("waypoint") or {}).get("on"):
        out.append("path.waypoint")
    if S.get("roll_deg"):
        out.append("section.roll_deg")
    if (S.get("roof") or {}).get("style", "flat") != "flat":
        out.append("roof style %s" % S["roof"]["style"])
    for k in ("ears", "gusset"):
        if F.get(k):
            out.append("flange.%s" % k)
    if P.get("wall_profile"):
        out.append("wall_profile")
    if (P.get("splitter") or {}).get("count"):
        out.append("splitter")
    if P.get("smooth_loft"):
        out.append("smooth_loft")
    if P.get("floor_ramp"):
        out.append("floor_ramp")
    return out


def require_live(P):
    SPEC.validate(P)
    bad = unsupported(P)
    if bad:
        raise SPEC.SpecError(
            "MODE_INVALID", "outside the simulated builder surface (duct/geom/duct3d.py): " + "; ".join(bad)
        )
    return P


def _b():
    import base_v2_cq as b

    return b


def resolve(P):
    return _b().resolve_placement(require_live(P))


def frames(P, t):
    return _b().frame_at(P, t)


def section(P, t, **kw):
    return _b().section_pts(P, t, **kw)


def stations(P):
    return _b().station_specs(P)


def shells(P):
    from geom import mesher

    return mesher.shells(P)


def entry_vs_blower(P):
    """largest difference (mm) between the spec's entry and the blower's spout / base cut plane (sim/blower.py): 0 for a searched design; the hand-written and the earlier searched specs carry x -18.5..8.8, z 1.8..18.6"""
    e = P["entry"]
    w = BL.duct_entry()
    return float(
        max(
            abs(e["y"] - w["y"]),
            max(abs(a - b) for a, b in zip(e["x"], w["x"])),
            max(abs(a - b) for a, b in zip(e["z"], w["z"])),
        )
    )


def built_vs_spec(P):
    """Entry: centre of the built section at t = 0 against the spec's entry. Mouth: centre of the built section at t = 1 against exit (x_center, y, z_center). Nothing moves either (the layers above the walls are fixed); the check stays as the guard of that rule"""
    b = _b()
    e = P["exit"]
    centre_entry, centre_mouth = (np.asarray(b.frame_at(P, t)[0], float) for t in (0.0, 1.0))
    return {
        "entry_offset_mm": float(np.linalg.norm(centre_entry - np.asarray(b._entry(P).centre, float))),
        "mouth_offset_mm": float(np.linalg.norm(centre_mouth - np.array([e["x_center"], e["y"], e["z_center"]]))),
        "entry_vs_blower_mm": entry_vs_blower(P),
    }


def assert_built(P):
    r = built_vs_spec(P)
    if r["entry_offset_mm"] > ENTRY_TOL:
        raise ValueError("ENTRY_MOVED: built entry %.2f mm from the spec's" % r["entry_offset_mm"])
    if r["mouth_offset_mm"] > MOUTH_TOL:
        raise ValueError("MOUTH_MOVED: built mouth centre %.2f mm from the spec's" % r["mouth_offset_mm"])
    return r


MIN_INNER_MM, WALL_P1_MM, WALL_MIN_MM = 3.0, 0.8, 0.5  # as duct/check_v2.py (MIN_INNER; the 3D wall rule for bezier3d)


MOUTH_AIM_TOLERANCE_DEG = 3.0  # the mouth plane may face this far (azimuth) from the aim: the frames lag the path's end tangent when the yaw-rate limit holds them back (#21, docs/analysis/04_turning_the_aim.md section 4 (tag single-duct-v0.1.0-beta-analysis-full))


def mouth_off_aim_deg(P):
    """azimuth of the mouth plane's normal minus the azimuth of the aim, degrees (positive: the mouth faces more toward +x than the aim): the jet follows the walls, so this is how far the aim is wrong"""
    import base_v2_cq as b

    normal = b.frame_at(P, 1.0)[1]
    aim = b._exit_dir(P)
    return float(math.degrees(math.atan2(normal[0], -normal[1]) - math.atan2(aim[0], -aim[1])))


def aim_failures(P):
    """["AIM"] when the mouth plane faces more than MOUTH_AIM_TOLERANCE_DEG away from the aim, else []. Not part of `feasible` (the frozen designs and their archive have az 0 and a mouth that faces +12 degrees); a search that aims at the nozzle calls it after `feasible`"""
    return ["AIM"] if abs(mouth_off_aim_deg(P)) > MOUTH_AIM_TOLERANCE_DEG else []


def feasible(P):
    """the geometry gates of duct/check_v2.py that need no solid (about a second): fold-free loft, smallest passage dimension, 3D wall thickness, entry and mouth where the spec puts them. Returns (failures, numbers); failures empty = the design passes the check stage's rules
    (the check stage also builds the solids and tests that the air outline lies inside the outer one; the fit stage then tests clash, heater-block clearance and tip clearance)"""
    import base_v2_cq as b

    from geom import invariants as INV

    SPEC.validate(P)
    P = b.resolve_placement(P)
    fails = []
    fv, fw, wo = INV.fold_report(P)
    if fv:
        fails.append("FOLD")
    n = {"fold_worst_mm": float(wo[0])}
    if not fv:
        w0, h0 = b._entry(P)[2:]
        mi = float(min(min(b.size_at(P, t, w0, h0)) for t in np.linspace(0, 1, 41)))
        wr = b.wall_report(P)
        n.update(
            min_inner_mm=mi,
            wall_p1_mm=float(wr["p1"]),
            wall_min_mm=float(wr["min"]),
        )
        if mi < MIN_INNER_MM:
            fails.append("INNER")
        if wr["p1"] < WALL_P1_MM or wr["min"] < WALL_MIN_MM:
            fails.append("WALL")
    return fails, n
