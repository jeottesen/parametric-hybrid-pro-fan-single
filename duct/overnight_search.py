"""LEGACY: retired, kept for old results only (see duct/LEGACY.md). Overnight multi-objective search over the s1 (pro_like) duct parameters, run in chunks (background tasks here are limited to 2 h): each call continues the same study (duct/out/optuna_s1.db, study 'overnight') until the chunk time is up or TOTAL trials are done.
Objectives (all maximised): (1) first-layer speed = mean speed 0-1 mm above the bed, r 3-12 mm around the nozzle; (2) uniformity = weakest / strongest quadrant speed in that same band; (3) heater-block clearance in mm (capped at 8).
Hard limits (the trial is dropped before the sim): clearance >= 3.0 mm (BigBox Pro stock bracket is 0.9), duct lowest point >= 0.5 mm above the tip (never below the nozzle), valid watertight build, no clash with any other part.
First 15 trials after the baseline are a Latin-hypercube sample (scipy.stats.qmc), then multi-objective TPE. usage (optuna venv): python -I duct/overnight_search.py <total_trials=60> <chunk_minutes=100> [cores] [threads]; create duct/out/STOP to end cleanly."""
import os, sys, json, subprocess, shutil, glob, copy, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..")); os.chdir(ROOT)
import optuna, numpy as np
from scipy.stats import qmc
TOTAL = int(sys.argv[1]) if len(sys.argv) > 1 else 60; CHUNK = float(sys.argv[2]) if len(sys.argv) > 2 else 100; CORES = sys.argv[3] if len(sys.argv) > 3 else "0,1,2,3"; THREADS = sys.argv[4] if len(sys.argv) > 4 else "4"
BASE = json.load(open("duct/params/s1.json")); BASE["exit"]["z_center"] = 1.7 + BASE["exit"]["h"] / 2           # s1 with the exit raised so the whole duct stays >= 0.5 mm above the tip
SPACE = {"exit_y": (10.0, 15.0), "exit_z_bottom": (1.7, 3.2), "exit_w": (14.0, 28.0), "exit_h": (3.5, 8.0), "exit_x_center": (-4.0, 4.0), "lead_in": (8.0, 16.0), "lead_out": (5.0, 16.0), "shrink_start": (0.0, 0.5)}
LOG = "duct/out/overnight.log"
def log(msg):
    with open(LOG, "a") as f: f.write("%s  %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))
def make_params(name, v, splitter):
    P = copy.deepcopy(BASE); P["name"] = name; e = P["exit"]
    e["y"], e["z_center"], e["w"], e["h"], e["x_center"] = v["exit_y"], v["exit_z_bottom"] + v["exit_h"] / 2, v["exit_w"], v["exit_h"], v["exit_x_center"]
    P["path"]["lead_in"], P["path"]["lead_out"], P["path"]["shrink_start"] = v["lead_in"], v["lead_out"], v["shrink_start"]; P["splitter"]["count"] = 1 if splitter else 0; return P
def clean(name):
    shutil.rmtree("openlb_case/stock_fan/duct_%s" % name, ignore_errors=True); shutil.rmtree("openlb_case/stock_stl/run_duct_%s" % name, ignore_errors=True)
    for f in glob.glob("runs/duct_%s_0.5_g0.3_res.npz" % name) + glob.glob("runs/duct_%s_0.5_g0.3.npz" % name): os.remove(f)
def num(summ, key, after, unit):
    for l in summ.splitlines():
        if key in l: return float(l.split(after)[1].split(unit)[0])
    return float("nan")
def objective(trial):
    v = {k: trial.suggest_float(k, *r) for k, r in SPACE.items()}; sp = trial.suggest_categorical("splitter", [0, 1]); name = "n%d" % trial.number
    P = make_params(name, v, sp); json.dump(P, open("duct/params/%s.json" % name, "w"), indent=1)
    r = subprocess.run(["duct/quick_stock.sh", name, CORES, THREADS], env=dict(os.environ, NO_SLICE="1"), capture_output=True, text=True)
    summ = open("duct/out/%s_summary.txt" % name).read() if os.path.exists("duct/out/%s_summary.txt" % name) else r.stdout + r.stderr; trial.set_user_attr("summary", summ[-1500:])
    mj = "runs/duct_%s_0.5_g0.3.metrics.json" % name
    if r.returncode != 0 or not os.path.exists(mj):
        reason = [l for l in summ.splitlines() if "STOPPED" in l or "FAILED" in l]; reason = reason[-1][:240] if reason else ("pipeline failed: " + (r.stderr.strip().splitlines() or ["?"])[-1][:160])
        trial.set_user_attr("reject", reason); trial.set_user_attr("hard_reject", ("STOPPED" in reason)); clean(name); log("trial %d REJECT %s" % (trial.number, reason)); raise optuna.TrialPruned()
    m = json.load(open(mj)); z = m["nozzles"][0]; q = [x for x in open("openlb_case/stock_fan/duct_%s/fan_state.txt" % name).read().split("\n") if x.strip()][-1].split()
    clr = num(summ, "clearance duct -> heater block", "heater block", "mm"); low = num(summ, "lowest point", "lowest point", "mm")
    for k, val in (("Q_Ls", float(q[0])), ("dP_Pa", float(q[1])), ("ring", z["ring"]), ("tip8", z["tip8"]), ("probe", m["probe_box"]["mean_speed_ms"]), ("layer", z["layer"]), ("uniformity", z["layer_min_over_max"]), ("clearance_mm", clr), ("lowest_mm", low), ("sectors", z["layer_sectors"])): trial.set_user_attr(k, val)
    clean(name); log("trial %d layer %.2f uniformity %.2f clearance %.1f | Q %.2f dP %.0f ring %.2f tip8 %.2f probe %.2f" % (trial.number, z["layer"], z["layer_min_over_max"], clr, float(q[0]), float(q[1]), z["ring"], z["tip8"], m["probe_box"]["mean_speed_ms"]))
    return z["layer"], z["layer_min_over_max"], min(clr, 8.0)
def done(study): return len([t for t in study.trials if t.state.name in ("COMPLETE", "PRUNED", "FAIL")])
def stopper(study, trial):
    if os.path.exists("duct/out/STOP"): log("STOP file found, ending the chunk"); study.stop()
    if shutil.disk_usage(".").free < 5e9: log("less than 5 GB free disk, ending"); study.stop()
    recent = [t for t in study.trials[-5:]]
    if len(recent) == 5 and all(t.state.name == "PRUNED" and not t.user_attrs.get("hard_reject", False) for t in recent): log("5 consecutive non-limit failures: probably a bug, ending"); open("duct/out/ABORT", "w").write("5 consecutive pipeline failures, see overnight.log"); study.stop()
if __name__ == "__main__":
    study = optuna.create_study(study_name="overnight", storage="sqlite:///duct/out/optuna_s1.db", directions=["maximize"] * 3, load_if_exists=True, sampler=optuna.samplers.TPESampler(seed=1, n_startup_trials=16))
    if len(study.trials) == 0:
        b = BASE; study.enqueue_trial({"exit_y": b["exit"]["y"], "exit_z_bottom": 1.7, "exit_w": b["exit"]["w"], "exit_h": b["exit"]["h"], "exit_x_center": b["exit"]["x_center"], "lead_in": b["path"]["lead_in"], "lead_out": b["path"]["lead_out"], "shrink_start": b["path"]["shrink_start"], "splitter": 0})
        pts = qmc.scale(qmc.LatinHypercube(d=len(SPACE) + 1, seed=7, optimization="random-cd").random(15), [r[0] for r in SPACE.values()] + [0.0], [r[1] for r in SPACE.values()] + [1.0])
        for p in pts: d = dict(zip(SPACE.keys(), [float(x) for x in p[:-1]])); d["splitter"] = int(p[-1] >= 0.5); study.enqueue_trial(d)
        log("study created: baseline + 15 Latin-hypercube trials enqueued")
    remaining = TOTAL - done(study); log("chunk start: %d trials done, %d remaining, chunk %.0f min" % (done(study), max(0, remaining), CHUNK))
    if remaining > 0 and not os.path.exists("duct/out/ABORT"): study.optimize(objective, n_trials=remaining, timeout=CHUNK * 60, callbacks=[stopper], catch=(Exception,))
    n = done(study); print("DONE %d/%d trials%s" % (n, TOTAL, " ABORTED" if os.path.exists("duct/out/ABORT") else "")); log("chunk end: %d/%d done" % (n, TOTAL))
