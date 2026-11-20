"""Design spec: the ONE place that knows which keys a duct parameter file may carry, what they may combine with, and what identity a design has (DESIGN_REVIEW_opus.md, E2 and item 4).
load_spec(path) / validate(P) raise SpecError(code, message); codes: NAME_MISMATCH, UNKNOWN_KEY, MISSING, RANGE, MODE_INVALID. Nothing is repaired silently.
design_id(P) = sha1 of the canonical spec without name / note (floats rounded to 1e-6), so two files with the same geometry have the same id and any change of geometry changes it.
The builders still read defaults with .get(); this module only validates and identifies (defaults are documented in designs/split_duct_v0/BASE_V2_PARAMS.md)."""

import hashlib
import json
import os

SPEC_CODES = ("NAME_MISMATCH", "UNKNOWN_KEY", "MISSING", "RANGE", "MODE_INVALID")


class SpecError(Exception):
    def __init__(self, code, message):
        super().__init__("%s: %s" % (code, message))
        self.code = code
        self.message = message


# outer_wall: parameters of the outer wall that must NOT change the air passage (issue #5). They are left out of design_id, so a wall-only redesign keeps the id and the stored airflow result of its passage.
# A key may be added to SCHEMA["outer_wall"] only together with a sample value in OUTER_WALL_SAMPLES: tests/test_builder.py builds the air shell with and without it and fails if one vertex moves. The keys
# wall, wall_profile, exit.floor_wall and flange.* are NOT outer_wall keys (2026-11-15, fl05): they feed the frames (the yaw-rate limit uses the outline half width) and the station positions, so changing them moves the
# air shell by up to 0.5 mm; moving them here needs the builder to stop reading them for the passage first.
OUTER_WALL_SAMPLES = {}

# allowed keys, nested; None = leaf, a dict = sub-object, "*" = free-form list/value
SCHEMA = {
    "outer_wall": {},
    "exterior": {"mode": None},
    "name": None,
    "builder": None,
    "note": None,
    "wall": None,
    "wall_profile": None,
    "n_stations": None,
    "overlap": None,
    "z_min_above_tip": None,
    "smooth_loft": None,
    "entry": {"y": None, "x": None, "z": None},
    "exit": {
        "x_center": None,
        "y": None,
        "z_center": None,
        "w": None,
        "h": None,
        "floor_wall": None,
        "lip_r": None,
        "place": {"clearance_mm": None, "y_lo": None, "y_hi": None},
    },
    "path": {
        "mode": None,
        "lead_in": None,
        "lead_out": None,
        "shrink_start": None,
        "shrink_exp": None,
        "yaw_rate_k": None,
        "floor_blend": None,
        "aim": {"elev": None, "az": None},
        "waypoint": {"on": None, "pos": None, "tangent": None},
    },
    "flange": {
        "hold": None,
        "end": None,
        "side_lo": None,
        "side_hi": None,
        "u_lo": None,
        "u_hi": None,
        "smooth": None,
        "stations": None,
        "ears": {"height": None, "side_lo": None, "side_hi": None},
        "gusset": {"slope_deg": None},
    },
    "section": {
        "n": None,
        "entry_rect": {"n": None, "blend_mm": None},
        "r_floor": None,
        "nf": None,
        "roll_deg": None,
        "roof": {
            "style": None,
            "min_slope_deg": None,
            "margin_deg": None,
            "flat_top": None,
            "ramp": None,
            "max_rise": None,
            "shoulder_r": None,
            "apex_r": None,
            "rise": None,
            "taper": None,
        },
    },
    "splitter": {"count": None, "thickness": None, "t_start": None, "t_end": None},
    "floor_ramp": {"deg": None, "hold": None},
}
REQUIRED = ("builder", "wall", "n_stations", "entry", "exit", "path")  # exit needs y or exit.place
RANGES = {
    ("wall",): (0.8, 4.0),
    ("n_stations",): (4, 60),
    ("exit", "w"): (2.0, 40.0),
    ("exit", "h"): (2.5, 15.0),
    ("exit", "lip_r"): (0.0, 2.0),
    ("exit", "floor_wall"): (0.8, 4.0),
    ("path", "aim", "elev"): (-5.0, 45.0),
    ("path", "yaw_rate_k"): (0.0, 1.0),
    ("path", "floor_blend"): (0.0, 1.0),
    ("path", "shrink_start"): (0.0, 0.9),
    ("path", "shrink_exp"): (0.3, 4.0),
    ("section", "n"): (2.0, 20.0),
    ("section", "entry_rect", "n"): (20.0, 500.0),
    ("section", "entry_rect", "blend_mm"): (1.0, 40.0),
    ("flange", "hold"): (0.0, 0.5),
    ("flange", "end"): (0.0, 0.6),
    ("floor_ramp", "deg"): (0.0, 30.0),
    ("flange", "gusset", "slope_deg"): (40.0, 70.0),
    ("z_min_above_tip",): (0.3, 3.0),
}


def _walk(spec, schema, path=()):
    for k, v in spec.items():
        if k not in schema:
            raise SpecError(
                "UNKNOWN_KEY", "unknown key %s (allowed here: %s)" % (".".join(path + (k,)), ", ".join(sorted(schema)))
            )
        sub = schema[k]
        if isinstance(sub, dict):
            if not isinstance(v, dict):
                raise SpecError("UNKNOWN_KEY", "%s must be an object" % ".".join(path + (k,)))
            _walk(v, sub, path + (k,))


def _get(P, path):
    for k in path:
        if not isinstance(P, dict) or k not in P:
            return None
        P = P[k]
    return P


def validate(P, expect_name=None):
    """returns P unchanged if valid"""
    _walk(P, SCHEMA)
    for k in REQUIRED:
        if k not in P:
            raise SpecError("MISSING", "required key %s is missing" % k)
    if expect_name is not None and P.get("name") != expect_name:
        raise SpecError(
            "NAME_MISMATCH",
            "the file is called %s but its name field says %s (the builder writes its parts under the name field, so the pipeline would not find them)"
            % (expect_name, P.get("name")),
        )
    for path, (lo, hi) in RANGES.items():
        v = _get(P, path)
        if v is not None and not (isinstance(v, (int, float)) and lo <= v <= hi):
            raise SpecError("RANGE", "%s = %r is outside [%g, %g]" % (".".join(path), v, lo, hi))
    e0 = P["exit"]
    pl = e0.get("place")
    if pl is None and "y" not in e0:
        raise SpecError("MISSING", "exit.y is missing (give exit.y, or exit.place to solve it from a clearance target)")
    if pl is not None:
        if "y" in e0:
            raise SpecError(
                "MODE_INVALID",
                "exit.y and exit.place are both given: the exit distance is either a parameter or solved, not both",
            )
        if "clearance_mm" not in pl or not (3.2 <= pl["clearance_mm"] <= 10.0):
            raise SpecError(
                "RANGE", "exit.place.clearance_mm must be given and within [3.2, 10] (the hard limit is 3.0 mm)"
            )
        if P.get("path", {}).get("mode", "legacy") != "bezier3d":
            raise SpecError("MODE_INVALID", "exit.place needs path.mode bezier3d (the legacy path is frozen)")
    mode = P.get("path", {}).get("mode", "legacy")
    if mode not in ("legacy", "bezier3d"):
        raise SpecError("MODE_INVALID", "path.mode must be legacy or bezier3d, got %r" % mode)
    if mode == "legacy":
        for k in (
            ("path", "aim"),
            ("path", "waypoint"),
            ("path", "yaw_rate_k"),
            ("path", "floor_blend"),
        ):
            if _get(P, k) is not None:
                raise SpecError(
                    "MODE_INVALID", "%s needs path.mode bezier3d (the legacy path ignores it)" % ".".join(k)
                )
    S = P.get("section", {})
    Fl = P.get("flange", {})
    roof = S.get("roof", {})
    if Fl.get("gusset") and mode != "bezier3d":
        raise SpecError("MODE_INVALID", "flange.gusset needs path.mode bezier3d (the legacy sweep is frozen)")
    ext = P.get("exterior", {})
    if ext and ext.get("mode") not in ("flange", "offset"):
        raise SpecError(
            "MODE_INVALID",
            "exterior.mode must be flange (the flange blend, the default) or offset (the air shell grown by the wall: no flange)",
        )
    if ext.get("mode") == "offset" and mode != "bezier3d":
        raise SpecError("MODE_INVALID", "exterior.mode offset needs path.mode bezier3d")
    ER = S.get("entry_rect")
    if ER is not None:
        if not S.get("n"):
            raise SpecError("MODE_INVALID", "section.entry_rect needs section.n (the superellipse it blends into)")
        if mode != "bezier3d":
            raise SpecError(
                "MODE_INVALID", "section.entry_rect needs path.mode bezier3d (it is measured along the path)"
            )
        if set(ER) != {"n", "blend_mm"}:
            raise SpecError("MODE_INVALID", "section.entry_rect needs both n and blend_mm")
        if ER["n"] < S["n"]:
            raise SpecError("MODE_INVALID", "section.entry_rect.n %g is rounder than section.n %g" % (ER["n"], S["n"]))
    if S.get("n") and Fl.get("ears"):
        raise SpecError("MODE_INVALID", "flange.ears cannot be combined with section.n (superellipse)")
    if S.get("n") and roof.get("style", "flat") != "flat":
        raise SpecError("MODE_INVALID", "section.n (superellipse) needs roof.style flat")
    if roof.get("style", "flat") not in ("flat", "gable", "teardrop"):
        raise SpecError("MODE_INVALID", "roof.style must be flat, gable or teardrop")
    if (
        roof
        and roof.get("style", "flat") == "flat"
        and any(k in roof for k in ("taper", "ramp", "flat_top", "max_rise", "shoulder_r", "min_slope_deg"))
    ):
        raise SpecError("MODE_INVALID", "roof parameters set with roof.style flat have no effect")
    if Fl and Fl.get("end", 1) <= Fl.get("hold", 0):
        raise SpecError("RANGE", "flange.end must be greater than flange.hold")
    e = P["exit"]
    fw = e.get("floor_wall", P["wall"])
    lip = e.get("lip_r", 0.0)
    if lip > 0 and fw - lip < 1.0:
        raise SpecError(
            "RANGE",
            "exit.lip_r %.2f leaves a floor lip of %.2f mm at the mouth (needs >= 1.0): knife edge" % (lip, fw - lip),
        )
    return P


def load_spec(path):
    """read a params file; the name field must equal the file name"""
    P = json.load(open(path))
    return validate(P, expect_name=os.path.splitext(os.path.basename(path))[0])


def _canon(x):
    if isinstance(x, float):
        return round(x, 6)
    if isinstance(x, dict):
        return {k: _canon(v) for k, v in sorted(x.items()) if k not in ("name", "note")}
    if isinstance(x, (list, tuple)):
        return [_canon(v) for v in x]
    return x


ID_EXCLUDED = ("name", "note", "outer_wall")  # top-level keys that are not part of the identity
BUILDER_REV = 3  # part of the identity: bumped whenever the builder changes the geometry an existing spec produces, so results of the old build are refused as stale instead of being mistaken for the new one (2: the layered builder of 2026-11-16: the path, the passage and the mouth no longer depend on the walls, the flange or a tip-clearance correction; 3: the V6 hot end is turned to `blower.HOT_END_DEGREES` (270) in every build, so the clearance to the heater block, the fit checks and the simulated assembly differ from the 0 degree assembly of revision 2)


def design_id(P):
    """identity of the passage: sha1 of the canonical spec without name, note and outer_wall, first 12 hex digits"""
    return hashlib.sha1(
        json.dumps(
            _canon({"builder_rev": BUILDER_REV, **{k: v for k, v in P.items() if k not in ID_EXCLUDED}}), sort_keys=True
        ).encode(),
        usedforsecurity=False,
    ).hexdigest()[:12]
