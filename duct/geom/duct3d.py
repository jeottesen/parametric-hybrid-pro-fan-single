"""The part of the builder that the simulated designs use, and nothing else: bezier3d path, flat roof (rectangle or superellipse), slab flange, tip clearance by floor cut. The split duct is to be built on THIS surface.
duct/base_v2_cq.py also carries the frozen legacy path, gable / teardrop roofs, ears, gusset, waypoint, roll, wall profile, splitter, smooth loft and the frozen whole-path lift; none of them has been through a simulation
(external review 2026-11-10) and each is a branch that can move a section after it is formed. This module does not re-implement the geometry (one implementation, so nothing can drift): it states what is supported,
refuses the rest, and checks the build against the spec.
  unsupported(P)   -> list of reasons a spec is outside the supported surface (empty = live)
  require_live(P)  -> raises SpecError(MODE_INVALID) with those reasons
  frames(P, t), section(P, t, air), stations(P), shells(P)   the builder's functions for a live spec
  built_vs_spec(P) -> {"entry_offset_mm", "mouth_offset_mm", "mouth_cut_mm", "entry_vs_blower_mm"}; assert_built(P) raises ValueError when the entry or the mouth is not where the spec puts it
Fixed geometry comes from named constants: the blower's spout and the base cut plane (sim/blower.py), the fit limits (geom/limits.py)."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..")); sys.path.insert(0, os.path.join(ROOT, "duct")); sys.path.insert(0, os.path.join(ROOT, "sim"))
from geom import spec as SPEC, limits as LIM
import blower as BL
ENTRY_TOL, MOUTH_TOL = 0.02, 0.15                # mm, as duct/check_v2.py
def unsupported(P):
    pa = P.get("path", {}); S = P.get("section", {}); F = P.get("flange", {}); out = []
    if pa.get("mode") != "bezier3d": out.append("path.mode %r (the legacy path is frozen)" % pa.get("mode", "legacy"))
    if pa.get("lift") != "floor_cut": out.append("no path.lift floor_cut (the frozen whole-path lift moves the entry and the mouth)")
    if (pa.get("waypoint") or {}).get("on"): out.append("path.waypoint")
    if S.get("roll_deg"): out.append("section.roll_deg")
    if (S.get("roof") or {}).get("style", "flat") != "flat": out.append("roof style %s" % S["roof"]["style"])
    for k in ("ears", "gusset"):
        if F.get(k): out.append("flange.%s" % k)
    if P.get("wall_profile"): out.append("wall_profile")
    if (P.get("splitter") or {}).get("count"): out.append("splitter")
    if P.get("smooth_loft"): out.append("smooth_loft")
    if P.get("floor_ramp"): out.append("floor_ramp")
    return out
def require_live(P):
    SPEC.validate(P); bad = unsupported(P)
    if bad: raise SPEC.SpecError("MODE_INVALID", "outside the simulated builder surface (duct/geom/duct3d.py): " + "; ".join(bad))
    return P
def _b():
    import base_v2_cq as b; return b
def resolve(P): return _b().resolve_placement(require_live(P))
def frames(P, t): return _b().frame_at(P, t)
def section(P, t, **kw): return _b().section_pts(P, t, **kw)
def stations(P): return _b().station_specs(P)
def shells(P):
    from geom import mesher; return mesher.shells(P)
def entry_vs_blower(P):
    """largest difference (mm) between the spec's entry and the blower's spout / base cut plane (sim/blower.py): 0 for a searched design; the hand-written and the earlier searched specs carry x -18.5..8.8, z 1.8..18.6"""
    e = P["entry"]; w = BL.duct_entry(); return float(max(abs(e["y"] - w["y"]), max(abs(a - b) for a, b in zip(e["x"], w["x"])), max(abs(a - b) for a, b in zip(e["z"], w["z"]))))
def built_vs_spec(P):
    """P with the placement solved. Entry: centre of the built section at t = 0 against the spec's entry. Mouth: centre of the built section at t = 1 against exit (x_center, y, z_center), and how far the tip clearance raised its floor"""
    b = _b(); r = b.lift_report(P); e = P["exit"]; c1 = np.asarray(b.frame_at(P, 1.0)[0], float)
    return {"entry_offset_mm": r["entry_offset_mm"], "mouth_offset_mm": float(np.linalg.norm(c1 - np.array([e["x_center"], e["y"], e["z_center"]]))), "mouth_cut_mm": r["cut_mouth_mm"], "entry_vs_blower_mm": entry_vs_blower(P)}
def assert_built(P):
    r = built_vs_spec(P)
    if r["entry_offset_mm"] > ENTRY_TOL: raise ValueError("ENTRY_MOVED: built entry %.2f mm from the spec's" % r["entry_offset_mm"])
    if r["mouth_offset_mm"] > MOUTH_TOL or r["mouth_cut_mm"] > MOUTH_TOL: raise ValueError("MOUTH_MOVED: built mouth centre %.2f mm from the spec's, floor raised %.2f mm" % (r["mouth_offset_mm"], r["mouth_cut_mm"]))
    return r
