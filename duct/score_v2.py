"""v2 scoring of one evaluated design. usage (lbm venv): python -I duct/score_v2.py <name> [flat|cone]   -> prints the JSON and a one-line verdict; import evaluate() / geometry_constraints() from a search.
Reads: duct/out/<name>_fit.json (clearances, full precision; falls back to the fit log), duct/out/<name>_overhang.json (print-frame overhang areas), duct/out/<name>_invariants.json (material audit), duct/out/<name>_check.log (real exit area),
<design dir>/sim/<scenario>_<fidelity>/res.metrics_v2.json (sim/post_v2.py; or the old runs/duct_<name>_... files).
REPORTED OBJECTIVES: cooling_power (max; band-mean speed^0.6) | uniformity8 (max; weakest / strongest of 8 sectors) | hotend_wash (min; shell speed around nozzle, heat break, heater block AND heat sink / band speed) | clearance_mm (max, capped 8) | support_outside_mm2 (min).
SEARCH OBJECTIVES (3, SEARCH_OBJECTIVES, option B of GEOMETRY_SEARCH_V2.md): net_score (max) | front_coverage (max; weakest three adjacent sectors over the mean, replaced uniformity8 on 2026-11-10) | passage30_mm2 (min: area of passage ceiling under 30 degrees in the print frame); clearance is a constraint, outside overhang and duct volume are reported only.
net_score = cooling_power - WASH_WEIGHT x (mean speed^0.6 on the hot-end shell below SHELL_ZMAX = 22 mm above the tip) [- MASS_WEIGHT x (duct mm3 - 4000)/1000]: one number with a negative modifier for air hitting the nozzle / heat sink.
CONSTRAINTS (value = amount over the limit, <= 0 feasible; `constraints_norm` divides by a scale so they are comparable): passage_overhang30_mm2 <= PASSAGE30_CAP (350; the truly flat ceilings, also an objective), Q >= 0.6 L/s, clearance >= 3.0 mm, duct >= 0.9 mm above the tip (duct/geom/limits.py),
exit area >= 40 mm2; optional: passage_overhang45_mm2 <= PASSAGE_TOL, hotend_wash <= WASH_LIMIT, thick_duct_mm3 <= MAX_THICK_MM3; and result_invalid (unloaded fan or duct missing from the solver grid) = 1."""

import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geom import limits as LIM
from geom import (
    paths as PA,
)  # design directory duct/out/d/<id>/ (frozen legacy designs fall back to the flat duct/out/<name>_* files)

PASSAGE30_CAP = float(
    os.environ.get("PASSAGE30_CAP", 350.0)
)  # hard cap on the 30 degree passage overhang area (mm2); the target itself is now an objective (option B, GEOMETRY_SEARCH_V2.md): 150 is unreachable in this space (min 190), 350 admits 136 of 138 built designs
PASSAGE_TOL = (
    float(os.environ["PASSAGE_TOL"]) if os.environ.get("PASSAGE_TOL") else None
)  # optional hard limit on the 45 degree passage area (R5.2 says 0; the single duct cannot reach it)
WASH_LIMIT = float(os.environ["WASH_LIMIT"]) if os.environ.get("WASH_LIMIT") else None
WASH_WEIGHT = float(os.environ.get("WASH_WEIGHT", 0.5))
MASS_WEIGHT = float(os.environ.get("MASS_WEIGHT", 0.0))  # off by default
DUCT_FLOOR_M2 = float(os.environ.get("DUCT_FLOOR_M2", 0.33))  # L/s of duct flow, fan model 2
DUCT_Q_MIN = (
    float(os.environ["DUCT_Q_MIN"]) if os.environ.get("DUCT_Q_MIN") else None
)  # optional floor on the flow the DUCT carries (sim/duct_flow.py; L/s). The fan-slab floor of 0.6 below stays until the owner replaces it: stored designs carry 0.37 to 0.45
MAX_THICK = float(os.environ["MAX_THICK_MM3"]) if os.environ.get("MAX_THICK_MM3") else None
DIRECTIONS = {
    "cooling_power": "max",
    "uniformity8": "max",
    "front_coverage": "max",
    "hotend_wash": "min",
    "clearance_mm": "max",
    "support_outside_mm2": "min",
}  # reported objectives
SEARCH_OBJECTIVES = {
    "net_score": "max",
    "front_coverage": "max",
    "passage30_mm2": "min",
}  # front_coverage replaced uniformity8 on 2026-11-10 (owner, after the external review): the weakest three ADJACENT sectors over the mean is what a split duct has to lift, and it is an average of three sectors, not a ratio of two noisy ones. A study made with the old objectives cannot be continued: new STUDY_TAG
SCALES = {
    "passage_overhang30_mm2": 150.0,
    "passage_overhang45_mm2": 150.0,
    "flow_Q_L_s": 0.6,
    "duct_flow_L_s": 0.4,
    "clearance_mm": 3.0,
    "lowest_above_tip_mm": 0.5,
    "exit_area_mm2": 40.0,
    "front_coverage": 1.0,
    "hotend_wash": 1.0,
    "thick_duct_mm3": 200.0,
    "result_invalid": 1.0,
}


def jload(path):
    with open(path) as f:
        return json.load(f)


SHELL_ZMAX = float(
    os.environ.get("SHELL_ZMAX", 22.0) or 0
)  # the hot-end wash is read on the shell below this height above the tip (mm). 22 since 2026-11-10 (owner, after the external review): the heat-sink part of the shell sees about 0.04 m/s in every run and only dilutes the mean. SHELL_ZMAX=0: the whole shell (the scores before that date)


def wash_of(M, name, scen):
    """the hot-end wash block the score uses: from the metrics (sim/post_v2.py writes hotend_wash_z22 since 2026-11-10), else from res.metrics_v2_zmax22.json of the same run (duct/post_zmax.sh, older results). Never the whole shell in place of the low one: the two are not comparable"""
    if not SHELL_ZMAX:
        return M["hotend_wash"]
    k = "hotend_wash_z%g" % SHELL_ZMAX
    if k in M:
        return M[k]
    zf = base_path(name, scen) + ".metrics_v2_zmax%g.json" % SHELL_ZMAX
    if os.path.exists(zf):
        J = jload(zf)
        if J.get("design_id") != M.get("design_id"):
            raise ValueError(
                "STALE_RESULT: %s is for design %s, the run's metrics for %s"
                % (zf, J.get("design_id"), M.get("design_id"))
            )
        return J["hotend_wash"]
    raise ValueError(
        "NO_LOW_SHELL: %s [%s] has no hot-end shell below %g mm (run duct/post_zmax.sh %s %s %g <run directory name>, or score with SHELL_ZMAX=0 for the whole shell)"
        % (name, scen, SHELL_ZMAX, name, scen, SHELL_ZMAX)
    )


def base_path(name, scen):
    return PA.run_base(
        name, scen
    )  # the run directory duct/out/d/<id>/sim/<scenario>_<fidelity>/res (fidelity from PHYS_T, default 0.036), else the old flat runs/duct_<name>_... files


def geometry_constraints(o30, o45, clearance, lowest, exit_area):
    """the constraints that are known before any sim, as {name: amount over the limit}"""
    con = {
        "passage_overhang30_mm2": o30 - PASSAGE30_CAP,
        "clearance_mm": LIM.CLEAR_MIN_MM - clearance,
        "lowest_above_tip_mm": LIM.TIP_MIN_MM - lowest,
        "exit_area_mm2": 40.0 - exit_area,
    }
    if PASSAGE_TOL is not None:
        con["passage_overhang45_mm2"] = o45 - PASSAGE_TOL
    return con


def normalise(con):
    return {k: v / SCALES.get(k, 1.0) for k, v in con.items()}


def read_fit(name, scen=None):
    """clearances and lowest point: the JSON written by check_duct (full precision), else the printed log"""
    fj = PA.art(name, "fit.json", "fit.json")
    if scen:  # a run at another mount height has its own fit (clearance moves with the slot)
        try:
            rj = os.path.join(PA.run_dir(name, scen), "fit.json")
            fj = rj if os.path.exists(rj) else fj
        except Exception:  # noqa: S110 - no run directory yet: use the design's own fit.json
            pass
    if os.path.exists(fj):
        j = jload(fj)
        return j["clearance_heater_block_mm"], j["lowest_above_tip_mm"]
    with open(PA.art(name, "fit.log", "fit.log")) as f:
        fit = f.read()
    return float(re.search(r"heater block ([\d.]+) mm", fit).group(1)), float(
        re.search(r"lowest point ([\d.]+) mm", fit).group(1)
    )


def exit_area_of(name, P):
    e = P["exit"]
    area = e["w"] * e["h"]
    cj = PA.art(name, "check.json", "check.json")
    ck = PA.art(
        name, "check.log", "check.log"
    )  # real outline area from duct/check_v2.py (rounded / roofed / aimed exits differ from w x h)
    if os.path.exists(cj):
        return float(jload(cj)["exit_area_mm2"])
    if os.path.exists(ck):
        mm = re.search(r"exit area ([\d.]+) mm2", open(ck).read())
        area = float(mm.group(1)) if mm else area
    return area


def evaluate(name, scen="cone"):
    P = jload("duct/params/%s.json" % name)
    M = jload(base_path(name, scen) + ".metrics_v2.json")
    O = jload(PA.art(name, "overhang.json", "overhang.json"))["overhang"]
    ip = PA.art(name, "invariants.json", "invariants.json")
    inv0 = jload(ip) if os.path.exists(ip) else {}
    if (
        isinstance(inv0, dict) and inv0.get("design_id") and M.get("design_id") and inv0["design_id"] != M["design_id"]
    ):  # the sim belongs to a different build of this name (for example geometry changed after the run): never mix
        raise ValueError(
            "STALE_RESULT: %s metrics are for design %s but the geometry files are for %s; re-run the sim"
            % (name, M["design_id"], inv0["design_id"])
        )
    if (
        P.get("builder") == "base_v2" and os.path.join(PA.OUT, "d") + os.sep in os.path.abspath(base_path(name, scen))
    ):  # design-directory layout: the spec, the geometry files and the metrics must all carry the id of the spec as written (a missing id used to skip the comparison); the frozen flat files predate ids
        from geom import spec as SPEC

        want = SPEC.design_id(P)
        for what, got in (
            ("metrics", M.get("design_id")),
            ("geometry files", inv0.get("design_id") if isinstance(inv0, dict) else None),
        ):
            if got != want:
                raise ValueError(
                    "STALE_RESULT: %s %s carry design id %s but duct/params/%s.json is design %s; rebuild and re-run"
                    % (name, what, got, name, want)
                )
        D_ = PA.design_dir(name, create=False, P=P)
        for st in ("fit", "overhang"):  # fit.json and overhang.json carry no id of their own: their stage records do
            sp = os.path.join(D_, "stage_%s.json" % st)
            if os.path.exists(sp) and jload(sp).get("design_id") != want:
                raise ValueError(
                    "STALE_RESULT: %s stage %s is for design %s, the spec is %s"
                    % (name, st, jload(sp).get("design_id"), want)
                )
    clr, low = read_fit(name, scen)
    area = exit_area_of(name, P)
    Q = M.get("fan", {}).get("Q_L_s", float("nan"))
    W = wash_of(M, name, scen)
    fc = M.get("front_coverage", {}).get("over_mean", float("nan"))
    obj = {
        "cooling_power": M["cooling_power_0.6"],
        "uniformity8": M["uniformity8"],
        "front_coverage": fc,
        "hotend_wash": W["ratio_to_band"],
        "clearance_mm": min(clr, 8.0),
        "support_outside_mm2": O["45"]["outside_mm2"],
    }
    con = geometry_constraints(O["30"]["passage_mm2"], O["45"]["passage_mm2"], clr, low, area)
    con["flow_Q_L_s"] = 0.6 - Q
    if (
        (M.get("run") or {}).get("fan_model", 1) >= 2
    ):  # fan model 2: the solver's slab figure is about 45 % above the flow the duct carries (the old handoff (`git show d1da8a3:designs/HANDOFF.md`) section 1d), so the 0.6 L/s floor on it (set for model 1, whose slab figure read 0.61 to 0.68) is meaningless: the floor is on the duct's own flow, 0.33 L/s (fl05 carries 0.383 at 0.036 s, the old floor corresponded to about 0.37 for the earlier designs)
        dq0 = M.get("duct_flow", {}).get("Q_L_s")
        con["flow_Q_L_s"] = DUCT_FLOOR_M2 - dq0 if isinstance(dq0, (int, float)) and dq0 == dq0 else DUCT_FLOOR_M2
    if WASH_LIMIT is not None:
        con["hotend_wash"] = obj["hotend_wash"] - WASH_LIMIT
    inv = inv0
    met = inv.get("metrics", {}) if isinstance(inv, dict) else {}
    net = (
        M["cooling_power_0.6"]
        - WASH_WEIGHT * W["mean_cp06"]
        - MASS_WEIGHT * (met.get("duct_mm3", 4000.0) - 4000.0) / 1000.0
    )
    if MAX_THICK is not None and "thick_mm3" in met:
        con["thick_duct_mm3"] = met["thick_mm3"] - MAX_THICK
    invalid = list(
        M.get("invalid", [])
    )  # sim/post_v2.py: unloaded fan, duct missing from the solver grid, mass balance: the numbers are meaningless
    if not (
        isinstance(Q, (int, float)) and Q == Q
    ):  # no usable fan flow: say so (a NaN made the design infeasible with no violation named)
        con["flow_Q_L_s"] = 0.6
        if not any(v["code"] == "SIM_NO_FAN" for v in invalid):
            invalid.append({"code": "SIM_NO_FAN", "message": "the metrics carry no fan flow"})
    dq = M.get("duct_flow", {}).get("Q_L_s")
    if DUCT_Q_MIN is not None:
        con["duct_flow_L_s"] = DUCT_Q_MIN - dq if isinstance(dq, (int, float)) and dq == dq else DUCT_Q_MIN
    if invalid:
        con["result_invalid"] = 1.0
    ev = {
        "name": name,
        "scenario": scen,
        "net_score": net,
        "invalid": [v["code"] for v in invalid],
        "objectives": obj,
        "constraints": con,
        "constraints_norm": normalise(con),
        "feasible": all(v <= 0 for v in con.values()),
        "violated": [k for k, v in con.items() if v > 0],
        "info": {
            "duct_mm3": met.get("duct_mm3"),
            "thick_mm3": met.get("thick_mm3"),
            "bond_mm3": met.get("overlap_mm3"),
            "passage45_mm2": O["45"]["passage_mm2"],
            "passage30_mm2": O["30"]["passage_mm2"],
            "aim_low_share": M.get("aim", {}).get("low_share"),
            "ring_inward_flux_L_s": M.get("radial_aim", {}).get("total_inward_flux_L_s"),
            "ring_low_share": M.get("radial_aim", {}).get("low_share_total"),
            "front_weakest3_over_mean": M.get("front_coverage", {}).get("over_mean"),
            "aim_flux_height_mm": M.get("aim", {}).get("flux_height_mm"),
            "heatsink_wash_speed": M["heatsink_wash"]["mean_speed"],
            "hotend_cp06": W["mean_cp06"],
            "shell_zmax_mm": SHELL_ZMAX or None,
            "band_mean_speed": M["band_mean_speed"],
            "cooling_power_0.5": M["cooling_power_0.5"],
            "cooling_power_0.8": M["cooling_power_0.8"],
            "uniformity8_cp06": M["uniformity8_cp06"],
            "Q": Q,
            "dP": M.get("fan", {}).get("dP_Pa"),
            "exit_area_mm2": area,
            "duct_Q": dq,
            "duct_share_of_fan": M.get("duct_flow", {}).get("share_of_fan"),
            "run": M.get("run"),
        },
    }
    return ev


def search_values(ev):
    return tuple(
        ev["net_score"] if k == "net_score" else ev["info"][k] if k == "passage30_mm2" else ev["objectives"][k]
        for k in SEARCH_OBJECTIVES
    )


if __name__ == "__main__":
    r = evaluate(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "cone")
    print(json.dumps(r, indent=1))
    print(
        "score %s [%s]: net %.3f | " % (r["name"], r["scenario"], r["net_score"])
        + " ".join("%s %.3g" % kv for kv in r["objectives"].items())
        + " | "
        + (
            "FEASIBLE"
            if r["feasible"]
            else "INFEASIBLE%s: " % (" (INVALID RESULT: %s)" % ",".join(r["invalid"]) if r["invalid"] else "")
            + ", ".join("%s +%.3g" % (k, r["constraints"][k]) for k in r["violated"])
        )
    )
