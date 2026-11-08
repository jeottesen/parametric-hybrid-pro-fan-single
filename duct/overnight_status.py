"""LEGACY: retired, kept for old results only (see duct/LEGACY.md). Quick status of the overnight study: counts, best so far, last log lines. usage (optuna venv): python -I duct/overnight_status.py"""
import os, shutil, json, subprocess
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..")); os.chdir(ROOT)
import optuna; optuna.logging.set_verbosity(optuna.logging.ERROR)
s = optuna.load_study(study_name="overnight", storage="sqlite:///duct/out/optuna_s1.db"); T = s.trials
c = [t for t in T if t.state.name == "COMPLETE"]; p = [t for t in T if t.state.name == "PRUNED"]; r = [t for t in T if t.state.name == "RUNNING"]
print("trials: %d complete, %d rejected, %d running, %d total started" % (len(c), len(p), len(r), len(T)))
print("pareto front size %d; best first-layer speed %.2f (trial %d), best uniformity %.2f (trial %d)" % (len(s.best_trials), max(t.values[0] for t in c), max(c, key=lambda t: t.values[0]).number, max(t.values[1] for t in c), max(c, key=lambda t: t.values[1]).number) if c else "no completed trials yet")
rej = {}
for t in p: k = (t.user_attrs.get("reject") or "?")[:70]; rej[k] = rej.get(k, 0) + 1
for k, v in sorted(rej.items(), key=lambda kv: -kv[1])[:4]: print("  rejected x%d: %s" % (v, k))
print("disk free %.0f GB, load %s, ABORT file %s, STOP file %s" % (shutil.disk_usage(".").free / 1e9, os.getloadavg()[0].__round__(1), os.path.exists("duct/out/ABORT"), os.path.exists("duct/out/STOP")))
print("".join(open("duct/out/overnight.log").readlines()[-4:]) if os.path.exists("duct/out/overnight.log") else "")
