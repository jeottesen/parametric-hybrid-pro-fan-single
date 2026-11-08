"""v2 scoring of one evaluated design (post-sim). usage (lbm venv): python -I duct/score_v2.py <name> [flat|cone]   -> prints the JSON and a one-line verdict; import evaluate() from a search.
Reads: duct/out/<name>_fit.log (clearance, lowest point), duct/out/<name>_overhang.json (print-frame overhang areas at 45 deg), runs/duct_<name>_cone12_0.5 | _0.5_g0.3 .metrics_v2.json (sim/post_v2.py), duct/params/<name>.json (exit area).
OBJECTIVES (direction): cooling_power (max; band-mean speed^0.6, R2) | uniformity8 (max; weakest / strongest of 8 sectors, R1) | hotend_wash (min; speed in a 1.5 mm shell around the nozzle, heat break, heater block AND heat sink / band speed: air on the hot end causes heat creep and clogs) | clearance_mm (max; heater block, capped at 8) | support_outside_mm2 (min; outside overhang <45 deg, R5.2).
CONSTRAINTS (violation = amount over the limit; <= 0 is feasible): passage_overhang_mm2 <= PASSAGE_TOL (hard rule R5.2: support inside a passage cannot be removed; default tolerance 0), Q >= 0.6 L/s, clearance >= 3.0 mm, duct >= 0.5 mm above the tip,
exit area >= 40 mm2, and hotend_wash <= WASH_LIMIT when set (limit to be taken from the baseline, R1).
net_score = cooling_power - WASH_WEIGHT x (mean speed^0.6 on the hot-end shell), WASH_WEIGHT default 0.5: one number that takes a negative modifier for air hitting the nozzle / heat sink, used to rank small batches (the search keeps the objectives separate)."""
import os, sys, json, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..")); os.chdir(ROOT)
PASSAGE_TOL = float(os.environ.get("PASSAGE_TOL", 0.0)); WASH_LIMIT = float(os.environ["WASH_LIMIT"]) if os.environ.get("WASH_LIMIT") else None
WASH_WEIGHT = float(os.environ.get("WASH_WEIGHT", 0.5))
MASS_WEIGHT = float(os.environ.get("MASS_WEIGHT", 0.0))                              # net_score -= MASS_WEIGHT x (duct volume - 4000 mm3) / 1000: off by default
MAX_THICK = float(os.environ["MAX_THICK_MM3"]) if os.environ.get("MAX_THICK_MM3") else None           # optional constraint on duct material in regions >= 3 mm thick (d0: about 1,200; ear flange: about 600)
DIRECTIONS = {"cooling_power": "max", "uniformity8": "max", "hotend_wash": "min", "clearance_mm": "max", "support_outside_mm2": "min"}      # the order the search uses
def base_path(name, scen): return "runs/duct_%s_%s_0.5" % (name, os.environ.get("CONE_TAG", "cone12")) if scen == "cone" else "runs/duct_%s_0.5_g0.3" % name
def evaluate(name, scen="cone"):
    P = json.load(open("duct/params/%s.json" % name)); M = json.load(open(base_path(name, scen) + ".metrics_v2.json")); fit = open("duct/out/%s_fit.log" % name).read(); O = json.load(open("duct/out/%s_overhang.json" % name))["overhang"]["45"]
    clr = float(re.search(r"heater block ([\d.]+) mm", fit).group(1)); low = float(re.search(r"lowest point ([\d.]+) mm", fit).group(1)); e = P["exit"]; area = e["w"] * e["h"]; ck = "duct/out/%s_check.log" % name
    if os.path.exists(ck):                                                                 # real exit outline area from duct/check_v2.py (base_v2 designs: rounded / roofed exits are smaller or larger than w x h)
        mm = re.search(r"exit area ([\d.]+) mm2", open(ck).read()); area = float(mm.group(1)) if mm else area
    Q = M.get("fan", {}).get("Q_L_s", float("nan"))
    obj = {"cooling_power": M["cooling_power_0.6"], "uniformity8": M["uniformity8"], "hotend_wash": M["hotend_wash"]["ratio_to_band"], "clearance_mm": min(clr, 8.0), "support_outside_mm2": O["outside_mm2"]}
    con = {"passage_overhang_mm2": O["passage_mm2"] - PASSAGE_TOL, "flow_Q_L_s": 0.6 - Q, "clearance_mm": 3.0 - clr, "lowest_above_tip_mm": 0.5 - low, "exit_area_mm2": 40.0 - area}
    if WASH_LIMIT is not None: con["hotend_wash"] = obj["hotend_wash"] - WASH_LIMIT
    inv = json.load(open("duct/out/%s_invariants.json" % name)) if os.path.exists("duct/out/%s_invariants.json" % name) else {}; met = inv.get("metrics", {}) if isinstance(inv, dict) else {}
    net = M["cooling_power_0.6"] - WASH_WEIGHT * M["hotend_wash"]["mean_cp06"] - MASS_WEIGHT * (met.get("duct_mm3", 4000.0) - 4000.0) / 1000.0
    if MAX_THICK is not None and "thick_mm3" in met: con["thick_duct_mm3"] = met["thick_mm3"] - MAX_THICK
    invalid = M.get("invalid", [])                                                          # sim/post_v2.py: unloaded fan or duct missing from the solver grid: the numbers are meaningless
    if invalid: con["result_invalid"] = 1.0
    return {"name": name, "scenario": scen, "net_score": net, "invalid": [v["code"] for v in invalid], "objectives": obj, "constraints": con, "feasible": all(v <= 0 for v in con.values()), "violated": [k for k, v in con.items() if v > 0],
            "info": {"duct_mm3": met.get("duct_mm3"), "thick_mm3": met.get("thick_mm3"), "bond_mm3": met.get("overlap_mm3"), "aim_low_share": M.get("aim", {}).get("low_share"), "aim_flux_height_mm": M.get("aim", {}).get("flux_height_mm"), "heatsink_wash_speed": M["heatsink_wash"]["mean_speed"], "hotend_cp06": M["hotend_wash"]["mean_cp06"], "band_mean_speed": M["band_mean_speed"], "cooling_power_0.5": M["cooling_power_0.5"], "cooling_power_0.8": M["cooling_power_0.8"], "uniformity8_cp06": M["uniformity8_cp06"], "Q": Q, "dP": M.get("fan", {}).get("dP_Pa"), "passage_overhang_mm2": O["passage_mm2"], "exit_area_mm2": area}}
if __name__ == "__main__":
    r = evaluate(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "cone"); print(json.dumps(r, indent=1))
    print("score %s [%s]: net %.3f | " % (r["name"], r["scenario"], r["net_score"]) + " ".join("%s %.3g" % kv for kv in r["objectives"].items()) + " | " + ("FEASIBLE" if r["feasible"] else "INFEASIBLE%s: " % (" (INVALID RESULT: %s)" % ",".join(r["invalid"]) if r["invalid"] else "") + ", ".join("%s +%.3g" % (k, r["constraints"][k]) for k in r["violated"])))
