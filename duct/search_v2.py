"""Optuna search over base v2 single-duct parameters with the v2 scoring (duct/score_v2.py). Two stages, one study each:
  geometry  (no sim, about 20 s per trial): minimise passage overhang and outside overhang, maximise heater-block clearance; clash / clearance / self-check failures are infeasible. Use it first to find out whether
            support-free passages exist at all (roof style, taper, ramp, contraction) before spending any solver time.
  full      (sim, about 15 min per trial at 0.036 s on the cone): the 5 objectives of score_v2 with the hard constraints as Optuna constraints (infeasible-by-overhang trials are NOT simulated: they complete
            with worst-case objectives and their violation, so the sampler still learns where the passages stop needing support).
usage (optuna venv): python -I duct/search_v2.py <stage> <total_trials> [chunk_minutes=100] [cores=0,1] [threads=2]    env SCENARIO (full stage, default cone), PHYS_T; create duct/out/STOP to end a chunk.
Chunked like the old search (background tasks die after 2 h): each call continues the same study (duct/out/search_v2.db). Nothing here runs by itself; the first call is the owner's decision."""
import os, sys, json, subprocess, shutil, glob, copy, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..")); os.chdir(ROOT)
import optuna, numpy as np
STAGE = sys.argv[1] if len(sys.argv) > 1 else "geometry"; TOTAL = int(sys.argv[2]) if len(sys.argv) > 2 else 40; CHUNK = float(sys.argv[3]) if len(sys.argv) > 3 else 100; CORES = sys.argv[4] if len(sys.argv) > 4 else "0,1"; THREADS = sys.argv[5] if len(sys.argv) > 5 else "2"
SC = os.environ.get("SCENARIO", "cone"); BASE = json.load(open("duct/params/v2_d0_flat.json")); LOG = "duct/out/search_v2.log"
SPACE = {"exit_y": (10.0, 15.0), "exit_z_bottom": (1.7, 3.2), "exit_w": (14.0, 28.0), "exit_h": (3.5, 8.0), "exit_x_center": (-4.0, 4.0), "lead_in": (8.0, 16.0), "lead_out": (5.0, 16.0), "shrink_start": (0.0, 0.5),
         "shrink_exp": (0.7, 2.0), "wall": (1.6, 2.4), "floor_wall": (1.2, 2.0), "lip_r": (0.0, 1.0), "r_floor": (0.0, 2.0), "taper": (0.15, 0.6), "ramp_end": (0.25, 0.5), "flat_top": (1.0, 6.0), "min_slope": (40.0, 50.0)}
def log(msg):
    with open(LOG, "a") as f: f.write("%s  %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))
def make_params(name, v, roof, shape_n, flange_smooth):
    P = copy.deepcopy(BASE); P["name"] = name; e = P["exit"]
    e["y"], e["z_center"], e["w"], e["h"], e["x_center"] = v["exit_y"], v["exit_z_bottom"] + v["exit_h"] / 2, v["exit_w"], v["exit_h"], v["exit_x_center"]; e["floor_wall"] = min(v["floor_wall"], v["wall"]); e["lip_r"] = v["lip_r"]
    P["path"].update(lead_in=v["lead_in"], lead_out=v["lead_out"], shrink_start=v["shrink_start"], shrink_exp=v["shrink_exp"]); P["wall"] = v["wall"]; P["flange"]["smooth"] = flange_smooth
    P["section"] = {"r_floor": v["r_floor"], "roof": {"style": roof, "taper": v["taper"], "ramp": [0.18, v["ramp_end"]], "flat_top": v["flat_top"], "min_slope_deg": v["min_slope"]}}
    if shape_n and roof == "flat": P["section"]["n"] = shape_n
    return P
def clean(name):
    for d in ("openlb_case/stock_fan/duct_%s", "openlb_case/stock_fan/duct_%s_cone", "openlb_case/stock_stl/run_duct_%s", "openlb_case/stock_stl/run_duct_%s_cone"): shutil.rmtree(d % name, ignore_errors=True)
    for f in glob.glob("runs/duct_%s_*_res.npz" % name) + glob.glob("runs/duct_%s_*.npz" % name): os.remove(f)
def suggest(trial):
    v = {k: trial.suggest_float(k, *r) for k, r in SPACE.items()}; roof = trial.suggest_categorical("roof", ["flat", "gable", "teardrop"]); n = trial.suggest_categorical("shape_n", [0.0, 3.0, 4.0, 6.0]); fs = trial.suggest_categorical("flange_smooth", [False, True])
    return v, roof, n, fs
def run(trial, env):
    v, roof, n, fs = suggest(trial); name = "w%d" % trial.number; P = make_params(name, v, roof, n, fs); json.dump(P, open("duct/params/%s.json" % name, "w"), indent=1)
    r = subprocess.run(["duct/quick_v2.sh", name, CORES, THREADS], env=dict(os.environ, **env), capture_output=True, text=True); summ = open("duct/out/%s_%s_summary.txt" % (name, SC)).read() if os.path.exists("duct/out/%s_%s_summary.txt" % (name, SC)) else r.stdout + r.stderr
    trial.set_user_attr("summary", summ[-1500:]); return name, r, summ
def num(summ, pat):
    import re; m = re.search(pat, summ); return float(m.group(1)) if m else float("nan")
def objective_geometry(trial):
    name, r, summ = run(trial, {"NO_SIM": "1"})
    oh = os.path.exists("duct/out/%s_overhang.json" % name)
    if r.returncode != 0 or not oh:
        reason = [l for l in summ.splitlines() if "STOPPED" in l or "FAILED" in l]; reason = reason[-1][:240] if reason else "pipeline failed"; trial.set_user_attr("reject", reason); log("geometry trial %d REJECT %s" % (trial.number, reason)); raise optuna.TrialPruned()
    O = json.load(open("duct/out/%s_overhang.json" % name))["overhang"]["45"]; clr = num(summ, r"heater block ([\d.]+) mm"); trial.set_user_attr("passage45", O["passage_mm2"]); trial.set_user_attr("outside45", O["outside_mm2"]); trial.set_user_attr("clearance", clr)
    log("geometry trial %d passage45 %.1f outside45 %.1f clearance %.1f" % (trial.number, O["passage_mm2"], O["outside_mm2"], clr))
    for f in glob.glob("duct/out/%s.stl" % name) + glob.glob("duct/out/%s_print.stl" % name): os.remove(f)                      # keep params, logs and the overhang json; the big meshes are rebuilt from the params
    shutil.rmtree("duct/out/%s_parts" % name, ignore_errors=True); return O["passage_mm2"], O["outside_mm2"], min(clr, 8.0)
WORST = {"cooling_power": 0.0, "uniformity8": 0.0, "hotend_wash": 2.0, "clearance_mm": 0.0, "support_outside_mm2": 2000.0}
def objective_full(trial):
    import score_v2
    v, roof, n, fs = suggest(trial); name = "w%d" % trial.number; P = make_params(name, v, roof, n, fs); json.dump(P, open("duct/params/%s.json" % name, "w"), indent=1)
    pre = subprocess.run(["duct/quick_v2.sh", name, CORES, THREADS], env=dict(os.environ, NO_SIM="1", SCENARIO=SC), capture_output=True, text=True); pf = "duct/out/%s_overhang.json" % name
    if pre.returncode != 0 or not os.path.exists(pf):
        summ = open("duct/out/%s_%s_summary.txt" % (name, SC)).read() if os.path.exists("duct/out/%s_%s_summary.txt" % (name, SC)) else ""; reason = [l for l in summ.splitlines() if "STOPPED" in l or "FAILED" in l]; trial.set_user_attr("reject", reason[-1][:240] if reason else "pipeline failed"); log("trial %d REJECT %s" % (trial.number, trial.user_attrs["reject"])); raise optuna.TrialPruned()
    O = json.load(open(pf))["overhang"]["45"]; trial.set_user_attr("passage45", O["passage_mm2"])
    if O["passage_mm2"] > score_v2.PASSAGE_TOL:                                            # not simulated: worst-case objectives, violation recorded for the sampler
        con = [O["passage_mm2"] - score_v2.PASSAGE_TOL]; trial.set_user_attr("constraints", con); trial.set_user_attr("simulated", False); log("trial %d passage overhang %.1f mm2 > tol: not simulated" % (trial.number, O["passage_mm2"]))
        return tuple(WORST[k] if k != "support_outside_mm2" else O["outside_mm2"] for k in score_v2.DIRECTIONS)
    sim = subprocess.run(["duct/quick_v2.sh", name, CORES, THREADS], env=dict(os.environ, SCENARIO=SC, PHYS_T=os.environ.get("PHYS_T", "0.036")), capture_output=True, text=True)
    try: ev = score_v2.evaluate(name, SC)
    except Exception as ex: trial.set_user_attr("reject", "sim/score failed: %s" % ex); clean(name); log("trial %d sim failed: %s" % (trial.number, ex)); raise optuna.TrialPruned()
    trial.set_user_attr("constraints", list(ev["constraints"].values())); trial.set_user_attr("simulated", True); trial.set_user_attr("eval", ev); clean(name); log("trial %d %s | %s" % (trial.number, " ".join("%s %.3g" % kv for kv in ev["objectives"].items()), "feasible" if ev["feasible"] else "violates " + ",".join(ev["violated"])))
    return tuple(ev["objectives"][k] for k in score_v2.DIRECTIONS)
def done(study): return len([t for t in study.trials if t.state.name in ("COMPLETE", "PRUNED", "FAIL")])
def stopper(study, trial):
    if os.path.exists("duct/out/STOP"): log("STOP file found, ending the chunk"); study.stop()
    if shutil.disk_usage(".").free < 5e9: log("less than 5 GB free disk, ending"); study.stop()
if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import score_v2
    if STAGE == "geometry": dirs, fn, name = ["minimize", "minimize", "maximize"], objective_geometry, "geometry"; cf = None
    else: dirs = [d.replace("max", "maximize").replace("min", "minimize") for d in score_v2.DIRECTIONS.values()]; fn, name = objective_full, "full_" + SC; cf = lambda t: t.user_attrs.get("constraints", [0.0])
    sampler = optuna.samplers.TPESampler(seed=7, n_startup_trials=20, multivariate=True, **({"constraints_func": cf} if cf else {}))
    study = optuna.create_study(study_name=name, storage="sqlite:///duct/out/search_v2.db", directions=dirs, load_if_exists=True, sampler=sampler)
    if len(study.trials) == 0:
        b = {"exit_y": BASE["exit"]["y"], "exit_z_bottom": 1.7, "exit_w": BASE["exit"]["w"], "exit_h": BASE["exit"]["h"], "exit_x_center": BASE["exit"]["x_center"], "lead_in": BASE["path"]["lead_in"], "lead_out": BASE["path"]["lead_out"], "shrink_start": BASE["path"]["shrink_start"],
             "shrink_exp": 1.0, "wall": BASE["wall"], "floor_wall": 1.2, "lip_r": 0.0, "r_floor": 0.0, "taper": 0.35, "ramp_end": 0.4, "flat_top": 1.0, "min_slope": 45.0, "roof": "flat", "shape_n": 0.0, "flange_smooth": False}
        b["exit_z_bottom"] = BASE["exit"]["z_center"] - BASE["exit"]["h"] / 2; study.enqueue_trial(b); log("study %s created: d0 baseline enqueued" % name)
    remaining = TOTAL - done(study); log("chunk start (%s): %d done, %d remaining, chunk %.0f min" % (name, done(study), max(0, remaining), CHUNK))
    if remaining > 0: study.optimize(fn, n_trials=remaining, timeout=CHUNK * 60, callbacks=[stopper], catch=(Exception,))
    print("DONE %d/%d trials" % (done(study), TOTAL)); log("chunk end: %d/%d done" % (done(study), TOTAL))
