"""LEGACY: retired, kept for old results only (see duct/LEGACY.md). Optuna search over the s1 (pro_like) duct parameters. Each trial writes duct/params/o<N>.json, runs duct/quick_stock.sh (guarded build, fit + clearance check, quick OpenLB run; Orca skipped), reads the metrics, and cleans the big files.
Score (maximise) = mean(ring, tip8, probe-box speed in m/s). Hard limits: heater-block clearance >= 3.0 mm and the outer floor above the bed, otherwise the trial is pruned before the sim.
usage (optuna venv): python -I duct/optimize.py <n_trials> [cores=0,1,2,3] [threads=4]       study storage: duct/out/optuna_s1.db (resumable); baseline s1 is enqueued as the first trial."""
import os, sys, json, subprocess, shutil, glob, copy
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..")); os.chdir(ROOT)
import optuna
N = int(sys.argv[1]); CORES = sys.argv[2] if len(sys.argv) > 2 else "0,1,2,3"; THREADS = sys.argv[3] if len(sys.argv) > 3 else "4"
BASE = json.load(open("duct/params/s1.json"))
SPACE = {"exit_y": (10.0, 15.0), "exit_z_bottom": (1.25, 3.0), "exit_w": (14.0, 28.0), "exit_h": (3.5, 8.0), "exit_x_center": (-4.0, 4.0), "lead_in": (5.0, 16.0), "lead_out": (5.0, 16.0), "shrink_start": (0.0, 0.5)}
def make_params(name, v, splitter):
    P = copy.deepcopy(BASE); P["name"] = name; e = P["exit"]
    e["y"], e["z_center"], e["w"], e["h"], e["x_center"] = v["exit_y"], v["exit_z_bottom"] + v["exit_h"] / 2, v["exit_w"], v["exit_h"], v["exit_x_center"]
    P["path"]["lead_in"], P["path"]["lead_out"], P["path"]["shrink_start"] = v["lead_in"], v["lead_out"], v["shrink_start"]; P["splitter"]["count"] = 1 if splitter else 0; return P
def clean(name):
    shutil.rmtree("openlb_case/stock_fan/duct_%s" % name, ignore_errors=True); shutil.rmtree("openlb_case/stock_stl/run_duct_%s" % name, ignore_errors=True)
    for f in glob.glob("runs/duct_%s_0.5_g0.3_res.npz" % name) + glob.glob("runs/duct_%s_0.5_g0.3.npz" % name): os.remove(f)
def objective(trial):
    v = {k: trial.suggest_float(k, *r) for k, r in SPACE.items()}; sp = trial.suggest_categorical("splitter", [0, 1]); name = "o%d" % trial.number
    P = make_params(name, v, sp); floor_z = v["exit_z_bottom"] - P["exit"]["floor_wall"]
    if floor_z < 0.05: trial.set_user_attr("reject", "outer floor %.2f mm above the tip is below the bed margin" % floor_z); raise optuna.TrialPruned()
    json.dump(P, open("duct/params/%s.json" % name, "w"), indent=1)
    env = dict(os.environ, NO_SLICE="1"); r = subprocess.run(["duct/quick_stock.sh", name, CORES, THREADS], env=env, capture_output=True, text=True); summ = open("duct/out/%s_summary.txt" % name).read() if os.path.exists("duct/out/%s_summary.txt" % name) else r.stdout + r.stderr
    trial.set_user_attr("summary", summ[-1200:])
    if r.returncode != 0 or not os.path.exists("runs/duct_%s_0.5_g0.3.metrics.json" % name): clean(name); trial.set_user_attr("reject", summ.strip().splitlines()[-1][:200] if summ.strip() else "pipeline failed"); raise optuna.TrialPruned()
    m = json.load(open("runs/duct_%s_0.5_g0.3.metrics.json" % name)); z = m["nozzles"][0]; q = [x for x in open("openlb_case/stock_fan/duct_%s/fan_state.txt" % name).read().split("\n") if x.strip()][-1].split()
    cl = [l for l in summ.splitlines() if "clearance duct -> heater block" in l]; clr = float(cl[0].split("heater block")[1].split("mm")[0]) if cl else float("nan")
    for k, val in (("Q_Ls", float(q[0])), ("dP_Pa", float(q[1])), ("ring", z["ring"]), ("tip8", z["tip8"]), ("probe", m["probe_box"]["mean_speed_ms"]), ("min_over_max", z["min_over_max"]), ("clearance_mm", clr)): trial.set_user_attr(k, val)
    clean(name); return (z["ring"] + z["tip8"] + m["probe_box"]["mean_speed_ms"]) / 3.0
if __name__ == "__main__":
    study = optuna.create_study(study_name=os.environ.get("STUDY", "s1_search2"), storage="sqlite:///duct/out/optuna_s1.db", direction="maximize", load_if_exists=True, sampler=optuna.samplers.TPESampler(seed=1, n_startup_trials=6))
    if len(study.trials) == 0:
        b = BASE; study.enqueue_trial({"exit_y": b["exit"]["y"], "exit_z_bottom": b["exit"]["z_center"] - b["exit"]["h"] / 2, "exit_w": b["exit"]["w"], "exit_h": b["exit"]["h"], "exit_x_center": b["exit"]["x_center"], "lead_in": b["path"]["lead_in"], "lead_out": b["path"]["lead_out"], "shrink_start": b["path"]["shrink_start"], "splitter": 0})
    study.optimize(objective, n_trials=N, catch=(Exception,))
    print("best", study.best_value, study.best_params)
    for t in study.trials: print(t.number, t.state.name, "score %s" % (round(t.value, 2) if t.value is not None else "-"), {k: (round(v, 2) if isinstance(v, float) else v) for k, v in t.user_attrs.items() if k not in ("summary",)})
