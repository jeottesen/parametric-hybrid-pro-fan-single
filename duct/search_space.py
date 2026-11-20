"""Search space for the v2 duct search, without any optimizer dependency (so tests can sample it): SPACE (continuous), CATEGORIES, sample_from(rng_or_trial) and build_spec(values) -> a validated spec dict.
Ranges were narrowed after a fold census (120 random draws from the first, wider space: 3 % fold-free; the fold-free ones had lead_out 5.8-7.3, exit_y 12.2-14.2, exit_z_bottom 2.0-2.6: a long straight exit lead forces a tight bend earlier in the path). exit_y is no longer a parameter: the exit distance is solved from `clearance_mm` (heater-block clearance target), which removes the aim/exit_y/clearance coupling.
Design rules (DESIGN_REVIEW_opus.md, D2/D3): conditional parameters exist only when they act (roof parameters only for gable/teardrop, the superellipse exponent only for a flat roof and no ears), the lip radius is a FRACTION of the room the floor wall leaves
(lip_r = frac x (floor_wall - 1.0), so a knife edge cannot be sampled), the path mode is bezier3d with an exit aim. Base design: v2_cmb_c20x.
`suggest(x)` takes anything with suggest_float(name, lo, hi) and suggest_categorical(name, choices): an Optuna trial, or RandomSampler below. A draw is not built as drawn: only about 2 to 5 % of random draws have a loft that does not fold, so the search moves a draw whose loft would fold
toward the nearest design that does not (duct/repair_spec.py with the anchors of duct/fold_anchors.json; the cheap bend bound of duct/geom/foldbound.py refuses most of the folding ones first). In the census of 2026-11-16, 82 % of the draws came out fold-free after the repair."""

import copy
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "sim"))
import blower as BL
from geom import limits as LIM
from geom import spec as SPEC

BASE_NAME = "v2_cmb_c20x"
SPACE = {
    "exit_y": (
        12.0,
        16.2,
    ),  # the exit distance from the nozzle axis is a parameter (layer 1): the clearance to the heater block it gives is a check (CLEARANCE), no longer a target solved into it
    "exit_z_bottom": (1.7, 5.0),
    "floor_blend": (0.0, 1.0),
    "exit_w": (14.0, 26.0),
    "exit_h": (3.0, 7.0),
    "exit_x_center": (-4.0, 4.0),
    "lead_in": (10.0, 16.0),
    "lead_out": (5.0, 9.0),
    "shrink_start": (0.0, 0.5),
    "shrink_exp": (0.7, 2.0),
    "wall": (1.6, 2.4),
    "floor_wall": (1.2, 2.0),
    "lip_frac": (0.0, 1.0),
    "aim_elev": (0.0, 30.0),
}
COND = {
    "roof": {"taper": (0.15, 0.6), "ramp_end": (0.25, 0.5), "flat_top": (1.0, 6.0), "min_slope": (40.0, 50.0)},
    "super": {"n": (2.5, 6.0)},
}
CATEGORIES = {"section": ["rect", "super"], "flange_smooth": [False, True]}
FIXED = {
    "roof": "flat",
    "flange": "slab",
}  # since 2026-11-10 the search samples only what has been through a simulation (duct/geom/duct3d.py): in the study full_cone_v2 all 13 gable / teardrop trials were rejected before simulation and 26 of 27 simulated designs had the slab flange. Roofs and ears stay in the builder (build_spec still accepts them) for a later, separate study


def suggest(x):
    """the superellipse section only exists with a flat roof AND the slab flange (the spec forbids it with ears), so the section choice is only asked then: a categorical that cannot act is an inert dimension (the first geometry search had 136 'super' designs with no exponent)"""
    v = {k: x.suggest_float(k, *r) for k, r in SPACE.items()}
    c = dict(FIXED, flange_smooth=x.suggest_categorical("flange_smooth", CATEGORIES["flange_smooth"]))
    if c["roof"] != "flat":
        v.update({k: x.suggest_float(k, *r) for k, r in COND["roof"].items()})
    c["section"] = (
        x.suggest_categorical("section", CATEGORIES["section"])
        if (c["roof"] == "flat" and c["flange"] == "slab")
        else "rect"
    )
    if c["section"] == "super":
        v["n"] = x.suggest_float("n", *COND["super"]["n"])
    return v, c


class RandomSampler:  # same interface as an Optuna trial, for tests
    def __init__(self, seed):
        self.r = random.Random(seed)  # noqa: S311 - reproducible search sampling, not security

    def suggest_float(self, name, lo, hi):
        return self.r.uniform(lo, hi)

    def suggest_categorical(self, name, choices):
        return self.r.choice(choices)


def base_spec():
    with open(os.path.join(ROOT, "duct/params/%s.json" % BASE_NAME)) as f:
        return json.load(f)


def toward_tip_azimuth(x_center: float, y: float) -> float:
    """aim azimuth (degrees from -y, positive toward +x) that points the mouth at the nozzle axis from a mouth centre at (x_center, y): the jet should arrive where the nozzle is, wherever the mouth sits. Not wired into `build_spec` yet (it fixes az 0): docs/analysis/04_turning_the_aim.md section 6 (tag single-duct-v0.1.0-beta-analysis-full) proposes it together with the AIM gate"""
    return round(math.degrees(math.atan2(-x_center, y)), 4)


def build_spec(name, v, c, base=None):
    P = copy.deepcopy(base or base_spec())
    P["name"] = name
    P["note"] = "search design"
    e = P["exit"]
    P["entry"] = BL.duct_entry()  # the entry is the blower's spout (sim/blower.py), not a free field of the base design
    fw = min(v["floor_wall"], v["wall"])
    zb = max(
        v["exit_z_bottom"], LIM.BUILD_TIP_MM + fw + 0.02
    )  # the mouth's floor cannot be lower than the tip limit plus its own wall: asking for less made the builder raise the mouth, so exit_z_bottom was not the mouth height
    e.pop("place", None)
    e.update(
        y=round(v["exit_y"], 4),
        z_center=zb + v["exit_h"] / 2,
        w=v["exit_w"],
        h=v["exit_h"],
        x_center=v["exit_x_center"],
    )
    e["floor_wall"] = fw
    e["lip_r"] = (
        math.floor(v["lip_frac"] * max(0.0, fw - 1.0) * 1e4) / 1e4
    )  # rounded DOWN: rounding to nearest could leave a floor lip of 0.99999 mm, which the spec rejects as a knife edge (v2_h08, 2026-11-11)
    P["z_min_above_tip"] = (
        LIM.BUILD_TIP_MM
    )  # built to the fit limit (duct/geom/limits.py), not to the base design's 0.6
    P["wall"] = v["wall"]
    P["path"].update(
        lead_in=v["lead_in"],
        lead_out=v["lead_out"],
        shrink_start=v["shrink_start"],
        shrink_exp=v["shrink_exp"],
        aim={"elev": v["aim_elev"], "az": 0},
        floor_blend=round(v["floor_blend"], 4),
    )  # nothing moves the path to keep the tip clearance: it is a check on the outer shell (fit stage)
    P["flange"] = {k: x for k, x in P["flange"].items() if k not in ("ears",)}
    P["flange"]["smooth"] = c["flange_smooth"]
    if c["flange"] == "ears":
        P["flange"]["ears"] = {"height": 7.6, "side_lo": -25.15, "side_hi": 17.95}
    S = {"r_floor": P.get("section", {}).get("r_floor", 0.0)}
    if c["roof"] != "flat":
        S["roof"] = {
            "style": c["roof"],
            "taper": v["taper"],
            "ramp": [0.18, v["ramp_end"]],
            "flat_top": v["flat_top"],
            "min_slope_deg": v["min_slope"],
        }
    else:
        S["roof"] = {"style": "flat"}
    if "n" in v:
        S["n"] = v["n"]
    P["section"] = S
    return P


def sample_spec(name, x):
    v, c = suggest(x)
    return SPEC.validate(build_spec(name, v, c), expect_name=name)


def baseline_trial():
    """the base design expressed in this space, to enqueue as trial 0"""
    b = base_spec()
    e = b["exit"]
    return {
        "exit_y": e["y"],
        "exit_z_bottom": e["z_center"] - e["h"] / 2,
        "exit_w": e["w"],
        "exit_h": e["h"],
        "exit_x_center": e["x_center"],
        "lead_in": b["path"]["lead_in"],
        "lead_out": b["path"]["lead_out"],
        "shrink_start": b["path"]["shrink_start"],
        "shrink_exp": b["path"].get("shrink_exp", 1.0),
        "wall": b["wall"],
        "floor_wall": e.get("floor_wall", b["wall"]),
        "lip_frac": 0.0,
        "aim_elev": b["path"].get("aim", {}).get("elev", 0.0),
        "floor_blend": b["path"].get("floor_blend", 0.0),
        "section": "rect",
        "flange_smooth": bool(b["flange"].get("smooth", False)),
    }


# Known fold-free aimed designs, to warm-start the search. A random draw of the space almost never lands on an aimed, thin-mouthed design that does not fold (geometry search 2026-11-08: 1 of 21 draws with aim >= 15 degrees built, 7 of 25 with a mouth under 5 mm),
# so the search would never see the region the CFD says is best; these four are enqueued first so the sampler learns around them. Clearance target = what each design measures (check_duct).
WARM = ["v2_d0_b3d_c36", "v2_aim_a10t", "v2_cmb_c15", "v2_cmb_c20x", "v2_fs_t35", "v2_fs_t35_fl05"]


def trial_from_spec(name):
    with open(os.path.join(ROOT, "duct/params/%s.json" % name)) as f:
        b = json.load(f)
    e = b["exit"]
    return {
        "exit_y": e["y"],
        "exit_z_bottom": e["z_center"] - e["h"] / 2 if "z_center" in e else 2.0,
        "exit_w": e["w"],
        "exit_h": e["h"],
        "exit_x_center": e["x_center"],
        "lead_in": b["path"]["lead_in"],
        "lead_out": b["path"]["lead_out"],
        "shrink_start": b["path"]["shrink_start"],
        "shrink_exp": b["path"].get("shrink_exp", 1.0),
        "wall": b["wall"],
        "floor_wall": e.get("floor_wall", b["wall"]),
        "lip_frac": 0.0,
        "aim_elev": b["path"].get("aim", {}).get("elev", 0.0),
        "floor_blend": b["path"].get("floor_blend", 0.0),
        "flange_smooth": bool(b["flange"].get("smooth", False)),
    }


def warm_start_trials():
    return [trial_from_spec(n) for n in WARM]
